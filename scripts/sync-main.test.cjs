const assert = require("node:assert/strict");
const { execFileSync, spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

// scripts/sync-main brings the MAIN product checkouts up to date. These tests
// drive the real script against real git checkouts with bare local origins, and
// against fakes for the three things it must not run for real here:
//
//   uv    a venv realizes a requirements.txt iff it was installed from one with
//         the same content; every install lands where --python resolves
//   npm   node_modules realizes a lockfile iff `npm ci` last ran against one
//         with the same content
//   ha    the main hub's scripts/ha: prints a canned `mounts --porcelain` and
//         logs every call, so a restart is observable without a container

const SOURCE_ROOT = path.resolve(__dirname, "..");

const MAIN_PINS = "homeassistant==2026.9.3\nfpdf2==2.8.7\n";
const BUMPED_PINS = "homeassistant==2026.9.3\nfpdf2==2.8.8\n";
const LOCK_A = '{"lockfileVersion":3,"packages":{"lit":"3.2.0"}}\n';
const LOCK_B = '{"lockfileVersion":3,"packages":{"lit":"3.3.0"}}\n';

const NEW_HOOKS = "repos:\n  - repo: local\n    hooks:\n      - id: pytest\n        entry: python3 .github/scripts/run_venv_tool.py pytest\n";
const OLD_HOOKS = "repos:\n  - repo: local\n    hooks:\n      - id: pytest\n        entry: ../../.venv/bin/pytest\n";

const REPOS = {
  backend: { name: "growspace_manager", branch: "prerelease" },
  tc: { name: "growspace_manager_tc", branch: "main" },
  card: { name: "lovelace-growspace-manager-card", branch: "dev" },
  vision: { name: "growspace_manager_vision", branch: "main" },
};

const FAKE_PYTHON =
  "#!/usr/bin/env bash\n" +
  'if [ "${1:-}" = "-c" ]; then echo /tmp/package_constraints.txt; exit 0; fi\n';

const FAKE_UV = `#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$FAKE_UV_LOG"
case "$1" in
  venv)
    dest="\${@: -1}"
    [ -e "$dest" ] && { echo "A virtual environment already exists at $dest" >&2; exit 2; }
    mkdir -p "$dest/bin"
    printf '%s' "$FAKE_PYTHON_SOURCE" > "$dest/bin/python"
    chmod +x "$dest/bin/python"
    ;;
  pip)
    shift 2
    py="" req="" dry=0
    while [ $# -gt 0 ]; do
      case "$1" in
        --python) py="$2"; shift ;;
        -r) req="$2"; shift ;;
        --dry-run) dry=1 ;;
      esac
      shift
    done
    venv="$(dirname "$(dirname "$py")")"
    [ -n "$req" ] || exit 0
    if [ "$dry" = 1 ]; then
      if cmp -s "$venv/pins" "$req"; then echo "Would make no changes"
      else echo "Would install 1 package"; echo " + fpdf2==2.8.8"; fi
      exit 0
    fi
    cp "$req" "$venv/pins"
    ;;
esac
`;

const FAKE_NPM = `#!/usr/bin/env bash
[ "$1" = ci ] || exit 0
case " $* " in
  *" --dry-run "*)
    echo "npm warn this line is not JSON"
    if [ -d node_modules ] && cmp -s node_modules/.lock package-lock.json; then
      echo '{"added":0,"changed":0,"removed":0}'
    else
      echo '{"added":1,"changed":2,"removed":0}'
    fi
    ;;
  *)
    printf 'ci %s\\n' "$PWD" >> "$FAKE_NPM_LOG"
    rm -rf node_modules
    mkdir node_modules
    cp package-lock.json node_modules/.lock
    ;;
esac
`;

// \`dev mounts\` heads its report with the container's state; a fixture with
// mounts but no stated state is a running container.
const FAKE_HA = `#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$FAKE_HA_LOG"
case "$*" in
  "dev mounts --porcelain") [ -f "$FAKE_HA_MOUNTS" ] && cat "$FAKE_HA_MOUNTS" ;;
  "dev mounts")
    if [ -f "$FAKE_HA_MOUNTS" ]; then echo "growspace-ha-dev (\${FAKE_HA_STATE:-running})"
    else echo "growspace-ha-dev: no container — the next start mounts the main checkouts"; fi
    ;;
esac
`;

function executable(file, contents) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, contents, { mode: 0o755 });
}

function git(repository, ...args) {
  return execFileSync("git", ["-C", repository, ...args], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
}

function identify(repository) {
  git(repository, "config", "user.email", "tests@example.com");
  git(repository, "config", "user.name", "Hub tooling tests");
}

function commitAll(repository, files, message = "fixture") {
  for (const [name, contents] of Object.entries(files)) {
    const file = path.join(repository, name);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, contents);
  }
  git(repository, "add", ".");
  git(repository, "commit", "-q", "--allow-empty", "-m", message);
}

function makeVenv(venv, pins) {
  executable(path.join(venv, "bin", "python"), FAKE_PYTHON);
  fs.writeFileSync(path.join(venv, "pins"), pins);
}

function makeModules(checkout, lock) {
  const modules = path.join(checkout, "node_modules");
  fs.mkdirSync(modules, { recursive: true });
  fs.writeFileSync(path.join(modules, ".lock"), lock);
}

const INITIAL = {
  backend: { "requirements.txt": MAIN_PINS, ".pre-commit-config.yaml": NEW_HOOKS },
  tc: { "requirements.txt": MAIN_PINS, ".pre-commit-config.yaml": NEW_HOOKS },
  card: { "package-lock.json": LOCK_A, "package.json": "{}\n" },
  vision: { "pyproject.toml": '[project]\nname = "growspace-vision"\n' },
};

// A hub holding sync-main, the resolver, and a fake scripts/ha; and beside it a
// main checkout per requested repository, on its integration branch, level with
// a bare origin, with an environment that realizes its own pins.
function fixture(t, which = Object.keys(REPOS)) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "growspace-sync-main-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));

  const hub = path.join(root, "growspace_manager_workspace");
  for (const script of ["sync-main", "growspace-repos", "card-node-modules"]) {
    const destination = path.join(hub, "scripts", script);
    fs.mkdirSync(path.dirname(destination), { recursive: true });
    fs.copyFileSync(path.join(SOURCE_ROOT, "scripts", script), destination);
    fs.chmodSync(destination, 0o755);
  }
  executable(path.join(hub, "scripts", "ha"), FAKE_HA);

  const bin = path.join(root, "bin");
  executable(path.join(bin, "uv"), FAKE_UV);
  executable(path.join(bin, "npm"), FAKE_NPM);

  const f = { root, hub, bin, checkouts: {}, seeds: {}, logs: {} };
  for (const kind of which) {
    const { name, branch } = REPOS[kind];
    const origin = path.join(root, "origins", `${name}.git`);
    execFileSync("git", ["init", "-q", "--bare", "-b", branch, origin]);
    const seed = path.join(root, "seed", name);
    execFileSync("git", ["init", "-q", "-b", branch, seed]);
    identify(seed);
    commitAll(seed, {
      ".gitignore": ".venv\nnode_modules\n.worktrees/\n",
      ...INITIAL[kind],
    });
    git(seed, "remote", "add", "origin", origin);
    git(seed, "push", "-q", "origin", branch);

    const main = path.join(root, name);
    execFileSync("git", ["clone", "-q", origin, main]);
    identify(main);
    if (kind === "backend" || kind === "tc") makeVenv(path.join(main, ".venv"), MAIN_PINS);
    if (kind === "card") makeModules(main, LOCK_A);
    f.checkouts[kind] = main;
    f.seeds[kind] = seed;
  }
  for (const log of ["uv", "npm", "ha"]) f.logs[log] = path.join(root, `${log}.log`);
  f.mounts = path.join(root, "mounts");
  return f;
}

// Something lands on the integration branch upstream.
function land(f, kind, files) {
  const seed = f.seeds[kind];
  commitAll(seed, files, `land ${Object.keys(files).join(" ")}`);
  git(seed, "push", "-q", "origin", REPOS[kind].branch);
}

// A scripts/feature-layout worktree of a main checkout.
function worktree(f, kind, name, files = {}) {
  const main = f.checkouts[kind];
  const wt = path.join(main, ".worktrees", name);
  git(main, "worktree", "add", "-q", "-b", `feature/${name}`, wt);
  identify(wt);
  if (Object.keys(files).length) commitAll(wt, files);
  return wt;
}

function mounts(f, rows) {
  fs.writeFileSync(f.mounts, rows.map((row) => row.join("\t")).join("\n") + "\n");
}

function sync(f, ...args) {
  return syncWith(f, {}, ...args);
}

function syncWith(f, extra, ...args) {
  const env = { ...process.env };
  for (const key of Object.keys(env)) {
    if (key.startsWith("GROWSPACE_")) delete env[key];
  }
  Object.assign(env, {
    PATH: `${f.bin}:${process.env.PATH}`,
    FAKE_UV_LOG: f.logs.uv,
    FAKE_NPM_LOG: f.logs.npm,
    FAKE_HA_LOG: f.logs.ha,
    FAKE_HA_MOUNTS: f.mounts,
    FAKE_PYTHON_SOURCE: FAKE_PYTHON,
    ...extra,
  });
  const result = spawnSync(path.join(f.hub, "scripts", "sync-main"), args, {
    cwd: f.hub,
    encoding: "utf8",
    env,
  });
  const strip = (text) => text.replace(/\x1b\[[0-9;]*m/g, "");
  return { status: result.status, stdout: strip(result.stdout), stderr: strip(result.stderr) };
}

function log(f, name) {
  return fs.existsSync(f.logs[name]) ? fs.readFileSync(f.logs[name], "utf8") : "";
}

function head(f, kind) {
  return git(f.checkouts[kind], "rev-parse", "HEAD");
}

function originHead(f, kind) {
  return git(f.seeds[kind], "rev-parse", "HEAD");
}

function pins(venv) {
  return fs.readFileSync(path.join(venv, "pins"), "utf8");
}

// ── refusals ────────────────────────────────────────────────────────────────

test("a dirty main checkout is refused and named, and nothing in the run changes it", (t) => {
  const f = fixture(t, ["backend", "tc"]);
  land(f, "backend", { "requirements.txt": BUMPED_PINS });
  land(f, "tc", { "feature.py": "landed\n" });
  const before = head(f, "backend");
  fs.writeFileSync(path.join(f.checkouts.backend, "requirements.txt"), "homeassistant==2026.9.3\n");

  const result = sync(f);

  assert.equal(result.status, 1);
  assert.match(result.stderr, new RegExp(`refused: ${f.checkouts.backend} has local changes`));
  assert.match(result.stderr, /M requirements\.txt/);
  assert.equal(head(f, "backend"), before);
  assert.equal(pins(path.join(f.checkouts.backend, ".venv")), MAIN_PINS);
  assert.ok(!log(f, "uv").includes(`${f.checkouts.backend}/`), "the refused checkout's venv was asked about");
  // The other checkout is still synced.
  assert.equal(head(f, "tc"), originHead(f, "tc"));
});

test("untracked files alone do not hold a checkout back", (t) => {
  const f = fixture(t, ["tc"]);
  land(f, "tc", { "feature.py": "landed\n" });
  fs.writeFileSync(path.join(f.checkouts.tc, "scratch.txt"), "mine\n");

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.equal(head(f, "tc"), originHead(f, "tc"));
  assert.ok(fs.existsSync(path.join(f.checkouts.tc, "scratch.txt")));
});

test("a main checkout off its integration branch is refused and named", (t) => {
  const f = fixture(t, ["card"]);
  land(f, "card", { "src.ts": "landed\n" });
  git(f.checkouts.card, "switch", "-q", "-c", "fix/something");
  const before = head(f, "card");

  const result = sync(f);

  assert.equal(result.status, 1);
  assert.match(result.stderr, new RegExp(`refused: ${f.checkouts.card} is on fix/something, not dev`));
  assert.equal(head(f, "card"), before);
  assert.equal(git(f.checkouts.card, "symbolic-ref", "--short", "HEAD"), "fix/something");
  assert.equal(log(f, "npm"), "");
});

test("a detached main checkout is refused as one", (t) => {
  const f = fixture(t, ["tc"]);
  git(f.checkouts.tc, "checkout", "-q", "--detach", "HEAD");

  const result = sync(f);

  assert.equal(result.status, 1);
  assert.match(result.stderr, /is on a detached HEAD, not main/);
});

test("a main checkout carrying commits of its own is refused, not merged", (t) => {
  const f = fixture(t, ["tc"]);
  land(f, "tc", { "upstream.py": "landed\n" });
  commitAll(f.checkouts.tc, { "local.py": "mine\n" }, "local work");
  const before = head(f, "tc");

  const result = sync(f);

  assert.equal(result.status, 1);
  assert.match(result.stderr, /has 1 commit origin\/main does not — not a fast-forward/);
  assert.equal(head(f, "tc"), before);
});

// ── fast-forward and the checkout's own environment ─────────────────────────

test("a clean checkout is fast-forwarded and an environment that still holds is left alone", (t) => {
  const f = fixture(t, ["backend"]);
  land(f, "backend", { "feature.py": "landed\n" });
  land(f, "backend", { "other.py": "landed\n" });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.equal(head(f, "backend"), originHead(f, "backend"));
  assert.match(result.stdout, /fast-forwarded 2 commits/);
  assert.match(result.stdout, /venv: +realizes requirements\.txt/);
  assert.doesNotMatch(log(f, "uv"), /^pip install (?!.*--dry-run)/m);
});

test("moved Python pins refresh the main venv in place, two-phase, from its own requirements", (t) => {
  const f = fixture(t, ["backend"]);
  land(f, "backend", { "requirements.txt": BUMPED_PINS });
  const venv = path.join(f.checkouts.backend, ".venv");

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /requirements\.txt moved/);
  assert.match(result.stdout, /venv: +refreshed from its own requirements\.txt/);
  assert.equal(pins(venv), BUMPED_PINS);
  assert.equal(fs.lstatSync(venv).isSymbolicLink(), false);
  const installs = log(f, "uv").split("\n").filter((line) => /^pip install/.test(line) && !/--dry-run/.test(line));
  assert.equal(installs.length, 2);
  assert.match(installs[0], /homeassistant==2026\.9\.3$/);
  assert.match(installs[1], /-r .*growspace_manager\/requirements\.txt -c \/tmp\/package_constraints\.txt/);
  // Never recreated: the venv other worktrees may run through stays where it is.
  assert.doesNotMatch(log(f, "uv"), /^venv /m);
});

test("a main checkout with no venv gets one built from its own pins", (t) => {
  const f = fixture(t, ["tc"]);
  fs.rmSync(path.join(f.checkouts.tc, ".venv"), { recursive: true });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(log(f, "uv"), /^venv --python 3\.14 .*growspace_manager_tc\/\.venv$/m);
  assert.equal(pins(path.join(f.checkouts.tc, ".venv")), MAIN_PINS);
});

test("a moved card lockfile reinstalls the main node_modules from it", (t) => {
  const f = fixture(t, ["card"]);
  land(f, "card", { "package-lock.json": LOCK_B });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /package-lock\.json moved/);
  assert.match(result.stdout, /deps: +reinstalled from its own package-lock\.json/);
  assert.equal(log(f, "npm"), `ci ${f.checkouts.card}\n`);
  assert.equal(fs.readFileSync(path.join(f.checkouts.card, "node_modules", ".lock"), "utf8"), LOCK_B);
});

test("a level checkout is reported up to date and nothing is installed", (t) => {
  const f = fixture(t, ["card", "vision"]);

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /dev +up to date/);
  assert.match(result.stdout, /main +up to date/);
  assert.equal(log(f, "npm"), "");
});

test("a checkout that is not cloned is skipped, not refused", (t) => {
  const f = fixture(t, ["tc"]);

  const result = sync(f, "tc", "vision");

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /vision .*\n +not cloned — skipped/);
});

test("only the named checkouts are synced", (t) => {
  const f = fixture(t, ["backend", "tc"]);
  land(f, "backend", { "a.py": "x\n" });
  land(f, "tc", { "b.py": "x\n" });
  const before = head(f, "backend");

  const result = sync(f, "tc");

  assert.equal(result.status, 0, result.stderr);
  assert.equal(head(f, "backend"), before);
  assert.equal(head(f, "tc"), originHead(f, "tc"));
});

test("an unknown checkout name is a usage error", (t) => {
  const f = fixture(t, ["tc"]);
  const result = sync(f, "hub");
  assert.equal(result.status, 2);
  assert.match(result.stderr, /usage/);
});

test("--dry-run says what would move and changes nothing", (t) => {
  const f = fixture(t, ["backend"]);
  land(f, "backend", { "requirements.txt": BUMPED_PINS });
  const before = head(f, "backend");

  const result = sync(f, "--dry-run");

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /would fast-forward 1 commit/);
  assert.match(result.stdout, /requirements\.txt would move/);
  assert.equal(head(f, "backend"), before);
  assert.equal(pins(path.join(f.checkouts.backend, ".venv")), MAIN_PINS);
  assert.equal(log(f, "ha"), "");
});

// ── worktrees the move invalidated ──────────────────────────────────────────

test("card worktrees whose shared link no longer holds are listed with their fix, untouched", (t) => {
  const f = fixture(t, ["card"]);
  const main = f.checkouts.card;
  const linked = worktree(f, "card", "linked");
  fs.symlinkSync(path.join(main, "node_modules"), path.join(linked, "node_modules"));
  const privateWt = worktree(f, "card", "private");
  makeModules(privateWt, LOCK_A);
  const stale = worktree(f, "card", "stale", { "package-lock.json": LOCK_B.replace("3.3.0", "9.9.9") });
  fs.symlinkSync(path.join(main, "node_modules"), path.join(stale, "node_modules"));
  land(f, "card", { "package-lock.json": LOCK_B });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /2 worktrees no longer match the shared node_modules — none was changed/);
  assert.match(result.stdout, new RegExp(`${linked} +\\(invalidated by this sync\\)`));
  assert.match(result.stdout, new RegExp(`fix: \\(cd ${linked} && rm node_modules && npm ci\\)`));
  assert.match(result.stdout, new RegExp(`${stale} +\\(already broken before this sync\\)`));
  assert.doesNotMatch(result.stdout, new RegExp(`${privateWt} `));
  assert.equal(fs.readlinkSync(path.join(linked, "node_modules")), path.join(main, "node_modules"));
  assert.equal(fs.readlinkSync(path.join(stale, "node_modules")), path.join(main, "node_modules"));
  assert.equal(log(f, "npm"), `ci ${main}\n`);
});

test("a card worktree that still matches after the move is not listed", (t) => {
  const f = fixture(t, ["card"]);
  const wt = worktree(f, "card", "linked");
  fs.symlinkSync(path.join(f.checkouts.card, "node_modules"), path.join(wt, "node_modules"));
  land(f, "card", { "src.ts": "landed\n" });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.doesNotMatch(result.stdout, /no longer match/);
});

test("Python worktrees borrowing the main venv are listed when it stops realizing their pins", (t) => {
  const f = fixture(t, ["backend"]);
  const main = f.checkouts.backend;
  // Linked .venv, new-form hooks: setup converts it.
  const linked = worktree(f, "backend", "linked");
  fs.symlinkSync(path.join(main, ".venv"), path.join(linked, ".venv"));
  // Fixed-path hooks: commits run ../../.venv, i.e. the main venv, by path.
  const oldHooks = worktree(f, "backend", "old-hooks", { ".pre-commit-config.yaml": OLD_HOOKS });
  makeVenv(path.join(oldHooks, ".venv"), MAIN_PINS);
  // Private venv on new-form hooks: borrows nothing.
  const privateWt = worktree(f, "backend", "private");
  makeVenv(path.join(privateWt, ".venv"), MAIN_PINS);
  land(f, "backend", { "requirements.txt": BUMPED_PINS });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /2 worktrees no longer realized by the shared venv — none was changed/);
  assert.match(result.stdout, new RegExp(`${linked} +\\(invalidated by this sync\\)`));
  assert.match(result.stdout, /fix: \.\/scripts\/feature env linked +# from the main hub checkout/);
  assert.match(result.stdout, new RegExp(`${oldHooks} +\\(invalidated by this sync\\)`));
  assert.match(result.stdout, /its hooks run the main venv by path; rebase it onto origin\/prerelease, then/);
  assert.match(result.stdout, /fix: \.\/scripts\/feature env old-hooks/);
  assert.doesNotMatch(result.stdout, new RegExp(`${privateWt} `));
  assert.equal(fs.readlinkSync(path.join(linked, ".venv")), path.join(main, ".venv"));
  assert.equal(pins(path.join(oldHooks, ".venv")), MAIN_PINS);
  assert.equal(pins(path.join(privateWt, ".venv")), MAIN_PINS);
});

test("a borrowing worktree on the new pins is not invalidated by the move — it is repaired by it", (t) => {
  const f = fixture(t, ["backend"]);
  const wt = worktree(f, "backend", "ahead", { "requirements.txt": BUMPED_PINS });
  fs.symlinkSync(path.join(f.checkouts.backend, ".venv"), path.join(wt, ".venv"));
  land(f, "backend", { "requirements.txt": BUMPED_PINS });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.doesNotMatch(result.stdout, /no longer realized/);
});

test("a Codex-managed worktree's fix names its own setup", (t) => {
  const f = fixture(t, ["tc"]);
  const pair = path.join(f.hub, "worktrees", "codex-abc");
  const wt = path.join(pair, "tc");
  fs.mkdirSync(pair, { recursive: true });
  git(f.checkouts.tc, "worktree", "add", "-q", "-b", "codex/abc", wt);
  fs.symlinkSync(path.join(f.checkouts.tc, ".venv"), path.join(wt, ".venv"));
  land(f, "tc", { "requirements.txt": BUMPED_PINS });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, new RegExp(`fix: \\(cd ${f.hub} && \\./scripts/codex-worktree setup\\)`));
});

// ── the runtime ─────────────────────────────────────────────────────────────

test("moved backend code served from main: restart is reported, not done", (t) => {
  const f = fixture(t, ["backend"]);
  mounts(f, [
    ["backend", "main", `${f.checkouts.backend}/custom_components/growspace_manager`],
    ["tc", "main", "/somewhere/tc"],
    ["card", "main", "/somewhere/card/dist"],
  ]);
  land(f, "backend", { "custom_components/growspace_manager/feature.py": "landed\n" });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /:8123 serves the main backend checkout, which moved — it needs a restart/);
  assert.match(result.stdout, /run: \.\/scripts\/ha dev restart +# or rerun with --restart/);
  assert.doesNotMatch(log(f, "ha"), /restart/);
});

test("--restart restarts the runtime through the main hub checkout", (t) => {
  const f = fixture(t, ["backend"]);
  mounts(f, [["backend", "main", `${f.checkouts.backend}/custom_components/growspace_manager`]]);
  land(f, "backend", { "custom_components/growspace_manager/feature.py": "landed\n" });

  const result = sync(f, "--restart");

  assert.equal(result.status, 0, result.stderr);
  assert.match(log(f, "ha"), /^dev restart$/m);
});

test("a moved checkout the runtime does not serve needs no restart", (t) => {
  const f = fixture(t, ["backend"]);
  mounts(f, [["backend", "override", "/worktree/custom_components/growspace_manager"]]);
  land(f, "backend", { "custom_components/growspace_manager/feature.py": "landed\n" });

  const result = sync(f, "--restart");

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /:8123 serves a backend override, not the main checkout — unaffected/);
  assert.match(result.stdout, /:8123 needs no restart/);
  assert.doesNotMatch(log(f, "ha"), /restart/);
});

test("a moved card names the build its dist needs before a restart can serve it", (t) => {
  const f = fixture(t, ["card"]);
  mounts(f, [["card", "main", `${f.checkouts.card}/dist`]]);
  land(f, "card", { "src.ts": "landed\n" });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, new RegExp(`serves ${f.checkouts.card}/dist, which a pull does not rebuild`));
  assert.match(result.stdout, new RegExp(`run: \\(cd ${f.checkouts.card} && npm run build\\) && \\./scripts/ha dev restart`));
  // The build line is the instruction; nothing may contradict it.
  assert.doesNotMatch(result.stdout, /needs no restart/);
});

test("a moved Vision checkout names the image build", (t) => {
  const f = fixture(t, ["vision"]);
  land(f, "vision", { "src.py": "landed\n" });

  const result = sync(f);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Vision App runs a built image: \.\/scripts\/vision build && \.\/scripts\/ha dev restart/);
});

test("no container means nothing to restart", (t) => {
  const f = fixture(t, ["backend"]);
  land(f, "backend", { "custom_components/growspace_manager/feature.py": "landed\n" });

  const result = sync(f, "--restart");

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /no ha-dev container — the next \.\/scripts\/ha dev up serves the moved backend/);
  assert.doesNotMatch(log(f, "ha"), /restart/);
});

test("nothing moved means nothing to say about the runtime", (t) => {
  const f = fixture(t, ["backend"]);
  mounts(f, [["backend", "main", `${f.checkouts.backend}/custom_components/growspace_manager`]]);

  const result = sync(f, "--restart");

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /nothing moved — :8123 needs no restart/);
  assert.equal(log(f, "ha"), "");
});

test("a backend move outside custom_components/ needs no restart", (t) => {
  const f = fixture(t, ["backend"]);
  mounts(f, [["backend", "main", `${f.checkouts.backend}/custom_components/growspace_manager`]]);
  land(f, "backend", { "tests/test_feature.py": "landed\n" });

  const result = sync(f, "--restart");

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /backend moved nothing under custom_components\/ — nothing :8123 runs/);
  assert.match(result.stdout, /:8123 needs no restart/);
  assert.doesNotMatch(log(f, "ha"), /restart/);
});

// --porcelain lists a stopped container's mounts too; restarting it would start it.
test("a stopped container is not restarted, only named", (t) => {
  const f = fixture(t, ["backend"]);
  mounts(f, [["backend", "main", `${f.checkouts.backend}/custom_components/growspace_manager`]]);
  land(f, "backend", { "custom_components/growspace_manager/feature.py": "landed\n" });

  const result = syncWith(f, { FAKE_HA_STATE: "exited" }, "--restart");

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /ha-dev is stopped — the next \.\/scripts\/ha dev up serves the moved backend/);
  assert.doesNotMatch(log(f, "ha"), /restart/);
});

// A base-branch override chooses where a worktree starts; one left set must not
// carry the shared checkout onto another branch.
test("a worktree base-branch override does not redirect the main checkout", (t) => {
  const f = fixture(t, ["tc"]);
  land(f, "tc", { "feature.py": "landed\n" });
  git(f.seeds.tc, "push", "-q", "origin", "main:elsewhere");

  const result = syncWith(f, { GROWSPACE_TC_BASE_BRANCH: "elsewhere" });

  assert.equal(result.status, 0, result.stderr);
  assert.equal(git(f.checkouts.tc, "symbolic-ref", "--short", "HEAD"), "main");
  assert.equal(head(f, "tc"), originHead(f, "tc"));
});

test("without uv the venv is not judged, and no borrower is called broken", (t) => {
  const f = fixture(t, ["backend"]);
  const wt = worktree(f, "backend", "linked");
  fs.symlinkSync(path.join(f.checkouts.backend, ".venv"), path.join(wt, ".venv"));
  land(f, "backend", { "requirements.txt": BUMPED_PINS });
  fs.rmSync(path.join(f.bin, "uv"));
  // Every directory on PATH that holds a uv is dropped; git and node stay.
  const bare = process.env.PATH.split(":")
    .filter((dir) => !fs.existsSync(path.join(dir, "uv")))
    .concat(path.dirname(process.execPath));

  const result = syncWith(f, { PATH: `${f.bin}:${bare.join(":")}` });

  assert.equal(result.status, 0, result.stderr);
  assert.equal(head(f, "backend"), originHead(f, "backend"));
  assert.match(result.stdout, /no uv binary — the venv and the worktrees borrowing it were not checked/);
  assert.doesNotMatch(result.stdout, /no longer realized/);
});

// The card tracks its bundle for one commit per release, so a build there reads
// as local changes. It is still refused — but the way out names it.
test("a card refused only for a rebuilt tracked dist/ says so", (t) => {
  const f = fixture(t, ["card"]);
  commitAll(f.seeds.card, { "dist/growspace-manager-card.js": "release\n" }, "release");
  git(f.seeds.card, "push", "-q", "origin", "dev");
  git(f.checkouts.card, "pull", "-q", "--ff-only");
  fs.writeFileSync(path.join(f.checkouts.card, "dist", "growspace-manager-card.js"), "local build\n");

  const result = sync(f);

  assert.equal(result.status, 1);
  assert.match(result.stderr, /only dist\/ differs — a build over a release commit's tracked bundle/);
  assert.match(result.stderr, new RegExp(`git -C ${f.checkouts.card} checkout -- dist`));
});
