const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const { fixtureEnv, releaseTag, StepError } = require("./card-contract-fixtures.cjs");

const SCRIPT = path.join(__dirname, "card-contract-fixtures.cjs");

const WORKFLOW = `
      - name: Fetch GSM and TC contract fixtures
        env:
          RELEASE_TAG: \${{ steps.gsm-release.outputs.tag }}
        run: node scripts/fetch-contract-fixtures.mjs

      - name: Diff fixture and schema key sets
        env:
          GSM_MAIN_GROWSPACE_FIXTURE: \${{ runner.temp }}/gsm-main-growspace.json
          TC_MAIN_PAIRINGS_FIXTURE: \${{runner.temp}}/tc-main-pairings.json
          SOMETHING_ELSE: \${{ github.token }}
        run: npm run test:contract-fixture
`;

function tmp(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "card-contract-fixtures-test-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

/** A directory holding one executable stub, to put first on PATH. */
function stubBin(t, name, body) {
  const bin = tmp(t);
  fs.writeFileSync(path.join(bin, name), `#!/bin/sh\n${body}\n`, { mode: 0o755 });
  return bin;
}

test("exports each runner.temp fixture the workflow names, into the given directory", () => {
  assert.deepEqual(fixtureEnv(WORKFLOW, "/x"), {
    GSM_MAIN_GROWSPACE_FIXTURE: "/x/gsm-main-growspace.json",
    TC_MAIN_PAIRINGS_FIXTURE: "/x/tc-main-pairings.json",
  });
});

test("an explicit GSM_RELEASE_TAG is used without asking gh", () => {
  assert.equal(releaseTag({ GSM_RELEASE_TAG: "v9.9.9b1", PATH: "" }), "v9.9.9b1");
});

test("a gh that cannot answer is refused with the way out", (t) => {
  const bin = stubBin(t, "gh", 'echo "not logged in" >&2; exit 4');
  assert.throws(
    () => releaseTag({ PATH: `${bin}:${process.env.PATH}` }),
    (error) =>
      error instanceof StepError &&
      /not logged in/.test(error.message) &&
      /GSM_RELEASE_TAG/.test(error.message),
  );
});

test("a gh that finds no prerelease is refused rather than fetching 'null'", (t) => {
  const bin = stubBin(t, "gh", "echo null");
  assert.throws(() => releaseTag({ PATH: `${bin}:${process.env.PATH}` }), StepError);
});

/** A card checkout whose fetch script and contract test are stand-ins. */
function fakeCard(t, { fetchExit = 0 } = {}) {
  const card = tmp(t);
  fs.mkdirSync(path.join(card, ".github/workflows"), { recursive: true });
  fs.writeFileSync(path.join(card, ".github/workflows/contract-fixture.yml"), WORKFLOW);
  fs.mkdirSync(path.join(card, "scripts"));
  fs.writeFileSync(
    path.join(card, "scripts/fetch-contract-fixtures.mjs"),
    `import { writeFileSync } from 'node:fs';
     writeFileSync(process.env.RUNNER_TEMP + '/gsm-main-growspace.json', process.env.RELEASE_TAG);
     writeFileSync(process.env.RUNNER_TEMP + '/tc-main-pairings.json', '{}');
     process.exit(${fetchExit});`,
  );
  // The "test" proves what it was handed: the fetched file, at the exported path.
  fs.writeFileSync(
    path.join(card, "check-env.cjs"),
    `const fs = require('node:fs');
     const tag = fs.readFileSync(process.env.GSM_MAIN_GROWSPACE_FIXTURE, 'utf8');
     fs.writeFileSync(__dirname + '/seen.txt', tag + ' ' + path(process.env.TC_MAIN_PAIRINGS_FIXTURE));
     function path(p) { return fs.existsSync(p) ? 'present' : 'missing'; }`,
  );
  fs.writeFileSync(
    path.join(card, "package.json"),
    JSON.stringify({ scripts: { "test:contract-fixture": "node check-env.cjs" } }),
  );
  return card;
}

function runScript(card, env = {}) {
  return spawnSync("node", [SCRIPT, card], {
    encoding: "utf8",
    env: { ...process.env, GSM_RELEASE_TAG: "v1.2.3b4", ...env },
  });
}

test("fetches for the tag, runs the test with every fixture exported, then cleans up", (t) => {
  const card = fakeCard(t);
  const before = new Set(fs.readdirSync(os.tmpdir()));
  const result = runScript(card);
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /GSM contract fixtures from v1\.2\.3b4/);
  assert.equal(fs.readFileSync(path.join(card, "seen.txt"), "utf8"), "v1.2.3b4 present");
  const left = fs
    .readdirSync(os.tmpdir())
    .filter((name) => name.startsWith("card-contract-fixtures-") && !before.has(name));
  assert.deepEqual(left, []);
});

test("a failed fetch fails the stage and never runs the test", (t) => {
  const card = fakeCard(t, { fetchExit: 3 });
  const result = runScript(card);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /fetch-contract-fixtures\.mjs failed fetching the fixtures for v1\.2\.3b4/);
  assert.equal(fs.existsSync(path.join(card, "seen.txt")), false);
});

test("a directory that is not a card checkout is refused", (t) => {
  const result = runScript(tmp(t));
  assert.equal(result.status, 1);
  assert.match(result.stderr, /contract-fixture\.yml not found/);
});
