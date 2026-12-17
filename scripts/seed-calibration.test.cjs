const assert = require("node:assert/strict");
const { execFile, execFileSync, spawnSync } = require("node:child_process");
const fs = require("node:fs");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const SOURCE_ROOT = path.resolve(__dirname, "..");
const SCRIPT = path.join(SOURCE_ROOT, "scripts", "seed-calibration");

// The evidence is whatever the backend makes of the declared readings, so this
// asks a real checkout. CI has none, and skips; `GROWSPACE_BACKEND` picks one.
function backendUnavailable() {
  const backend =
    process.env.GROWSPACE_BACKEND ??
    execFileSync(
      path.join(SOURCE_ROOT, "scripts", "growspace-repos"),
      ["growspace_manager"],
      { encoding: "utf8" },
    ).trim();
  const python = path.join(backend, ".venv", "bin", "python");
  const module = path.join(
    backend,
    "custom_components/growspace_manager/domain/unattributed_flow.py",
  );
  for (const needed of [python, module]) {
    if (!fs.existsSync(needed)) return { skip: `no ${needed}` };
  }
  return { python, backend };
}

const BACKEND = backendUnavailable();

const PRELUDE = `
import asyncio, importlib.machinery, importlib.util, json, sys, tempfile
from dataclasses import replace
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
loader = importlib.machinery.SourceFileLoader("seed_calibration", sys.argv[1])
spec = importlib.util.spec_from_loader(loader.name, loader)
seed = importlib.util.module_from_spec(spec)
sys.modules[loader.name] = seed
loader.exec_module(seed)
gsm = seed.load_backend()
tent = seed.Tent(
    growspace_id="demo", pump="switch.pump", meter="sensor.meter",
    meter_attributes={"device_class": "water", "state_class": "total_increasing",
                      "unit_of_measurement": "L"},
    tank="input_number.tank", tank_liters=100.0,
    zones=(seed.Zone("default", "", ("switch.v1",), 15.0),
           seed.Zone("b", "", ("switch.v2",), 15.0)),
    timezone=ZoneInfo("Europe/Berlin"),
)
today = datetime.now(tent.timezone).date()
def empty():
    record, _ = gsm.disagreement.TankPumpDisagreement().watching(
        [tent.tank], today, flow_rate_ml_per_sec=15.0)
    return seed.Evidence((), record, gsm.flow.UnattributedFlow().added(
        tent.meter, [(today, 0.0)]))
def out(value): print(json.dumps(value))
`;

function python(body) {
  const result = spawnSync(BACKEND.python, ["-c", PRELUDE + body, SCRIPT], {
    encoding: "utf8",
    env: {
      ...process.env,
      GROWSPACE_BACKEND: BACKEND.backend,
      PYTHONDONTWRITEBYTECODE: "1",
    },
  });
  assert.equal(result.status, 0, result.stderr);
  return JSON.parse(result.stdout.trim().split("\n").at(-1));
}

test(
  "the backend reads the demo's story out of the declared readings",
  { skip: BACKEND.skip },
  () => {
    // Both sides of a year of days: a DST change moves local midnight, and the
    // evidence is judged by local day.
    const blocks = python(`
blocks = []
for day in (today, date(2026, 3, 31), date(2026, 10, 27), date(2027, 1, 3)):
    blocks.append(seed.view(gsm, tent, seed.build(gsm, tent, day), day))
out([[seed.shortfalls(block), block] for block in blocks])
`);
    for (const [missing, block] of blocks) {
      assert.deepEqual(missing, []);
      assert.deepEqual(
        block.zones.map((zone) => [zone.stage, zone.evidence_count]),
        [
          ["verified", 10],
          ["disputed", 10],
        ],
      );
      const signal = block.tank_pump_disagreement;
      assert.deepEqual(
        signal.days.map((day) => day.verdict),
        ["agrees", "agrees", "agrees", "disagrees", "disagrees", "disagrees"],
      );
      assert.equal(signal.raised_on, signal.days[4].date);
      const leaks = block.unattributed_flow[0].days.filter(
        (day) => day.unattributed_l > 0,
      );
      assert.deepEqual(
        leaks.map((day) => [day.date, day.unattributed_l]),
        signal.days.slice(3).map((day) => [day.date, 2]),
      );
    }
  },
);

test(
  "the disputed zone earns a proposal a grower can apply",
  { skip: BACKEND.skip },
  () => {
    const proposal = python(`
import custom_components.growspace_manager.domain.calibration_proposal as proposals
held = seed.build(gsm, tent, today)
first, second = [
    proposals.meter_sourced_proposal(c, configured_ml_per_sec=15.0)
    for c in gsm.confidence.growspace_confidence(tent.growspace, held.attempts)]
out([first is None, second.applicable, second.proposed_ml_per_sec])
`);
    assert.deepEqual(proposal, [true, true, 21]);
  },
);

test(
  "the evidence survives the integration's own store",
  { skip: BACKEND.skip },
  () => {
    const [same, missing] = python(`
async def main():
    with tempfile.TemporaryDirectory() as config:
        def record():
            return seed.DeliveryRecord(gsm, config, "entry", "demo", tent.timezone)
        seeded = seed.merged(gsm, empty(), seed.build(gsm, tent, today))
        await record().write(seeded)
        held = await record().read()
        return [held == seeded, seed.shortfalls(seed.view(gsm, tent, held, today))]
out(asyncio.run(main()))
`);
    assert.equal(same, true);
    assert.deepEqual(missing, []);
  },
);

test(
  "clearing leaves what the instance gathered itself, and nothing seeded",
  { skip: BACKEND.skip },
  () => {
    const result = python(`
own = empty()
yesterday = today - timedelta(days=1)
real = replace(seed.build(gsm, tent, today).attempts[0], attempt_id="a-real-shot")
own = replace(own, attempts=(real,),
              unattributed=own.unattributed.added(tent.meter, [(yesterday, 0.4)]))
seeded = seed.merged(gsm, own, seed.build(gsm, tent, today))
cleared = seed.without_seeded(gsm, tent, seeded, today)
out([cleared.attempts == own.attempts, cleared.disagreement == own.disagreement,
     [[d.day.isoformat(), d.liters] for d in cleared.unattributed.days],
     yesterday.isoformat(), today.isoformat(),
     seed.without_seeded(gsm, tent, own, today) == own])
`);
    const [attempts, disagreement, flow, yesterday, today, untouched] = result;
    assert.equal(attempts, true);
    assert.equal(disagreement, true);
    assert.deepEqual(flow, [
      [yesterday, 0.4],
      [today, 0],
    ]);
    assert.equal(untouched, true);
  },
);

test(
  "faded evidence is noticed, and its orphaned signal can still be cleared",
  { skip: BACKEND.skip },
  () => {
    const [early, late, orphaned, cleared] = python(`
held = seed.build(gsm, tent, today - timedelta(days=6))
def aged(days):
    now = today - timedelta(days=6) + timedelta(days=days)
    horizon = datetime.combine(now, datetime.min.time(), tent.timezone) - timedelta(days=7)
    record = held.disagreement
    for day in record.due_days(now):
        record, _ = record.judged(gsm.disagreement.compare_day(
            day, tank_drop_l=0, hand_watering_l=0, pump_l=0, actuated=False,
            tank_unknown=False))
    return seed.Evidence(
        tuple(a for a in held.attempts if a.last_seen_at >= horizon), record,
        held.unattributed.kept(now)), now
def missing(days):
    evidence, now = aged(days)
    return seed.shortfalls(seed.view(gsm, tent, evidence, now))
last, _ = aged(6)
last = replace(last, attempts=())
out([missing(2), missing(6), seed.outlived(last),
     seed.without_seeded(gsm, tent, last, today).disagreement.raised_on])
`);
    assert.deepEqual(early, []);
    assert.notDeepEqual(late, []);
    assert.equal(orphaned, true);
    assert.equal(cleared, null);
  },
);

// --------------------------------------------------------------------------
// seed-demo calls it, and can be told not to
// --------------------------------------------------------------------------
async function seedDemo(t, ...args) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "growspace-seed-demo-"));
  const hub = path.join(root, "growspace_manager_workspace");
  const log = path.join(root, "calls.log");
  fs.mkdirSync(path.join(hub, "scripts"), { recursive: true });
  for (const script of ["seed-demo", "growspace-repos"]) {
    fs.copyFileSync(
      path.join(SOURCE_ROOT, "scripts", script),
      path.join(hub, "scripts", script),
    );
  }
  fs.cpSync(path.join(SOURCE_ROOT, "e2e"), path.join(hub, "e2e"), {
    recursive: true,
  });
  for (const script of [
    "seed-vision-history",
    "seed-calibration",
    "seed-tc-world",
  ]) {
    fs.writeFileSync(
      path.join(hub, "scripts", script),
      // Python, because seed-demo runs its delegates with its own interpreter.
      [
        "import os, sys",
        'with open(os.environ["CALLS"], "a") as log:',
        `    print("${script}", *sys.argv[1:], file=log)`,
        "",
      ].join("\n"),
      { mode: 0o755 },
    );
  }
  const identity = (growspace_id, name) => ({
    entity_id: `sensor.${growspace_id}`,
    attributes: { identity: { growspace_id, name } },
  });
  const server = http.createServer((request, response) => {
    const body = {
      "/api/services": [{ domain: "growspace_manager" }],
      "/api/states": [identity("gs1", "Demo Tent"), identity("gs2", "E2E Vision")],
    }[request.url];
    request.resume();
    response.setHeader("Content-Type", "application/json");
    response.end(JSON.stringify(body ?? {}));
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => {
    server.close();
    fs.rmSync(root, { recursive: true, force: true });
  });
  await new Promise((resolve, reject) =>
    execFile(
      path.join(hub, "scripts", "seed-demo"),
      args,
      {
        env: {
          ...process.env,
          CALLS: log,
          HA_ACCESS_TOKEN: "token",
          HA_BASE_URL: `http://127.0.0.1:${server.address().port}`,
        },
      },
      (error, stdout, stderr) =>
        error ? reject(new Error(stdout + stderr)) : resolve(),
    ),
  );
  return fs.existsSync(log)
    ? fs.readFileSync(log, "utf8").trim().split("\n")
    : [];
}

test("seed-demo seeds the Calibration evidence before the bench", async (t) => {
  assert.deepEqual(await seedDemo(t), [
    "seed-vision-history --growspace gs1",
    "seed-calibration --growspace gs1",
    "seed-tc-world",
  ]);
});

test("seed-demo --clear clears the Calibration evidence too", async (t) => {
  assert.deepEqual(await seedDemo(t, "--clear", "--no-vision", "--no-tc"), [
    "seed-calibration --growspace gs1 --clear",
  ]);
});

test("seed-demo leaves it out on request, and for any other growspace", async (t) => {
  const others = ["--no-vision", "--no-tc"];
  assert.deepEqual(await seedDemo(t, "--no-calibration", ...others), []);
  assert.deepEqual(
    await seedDemo(t, "--growspace", "E2E Vision", ...others),
    [],
  );
});
