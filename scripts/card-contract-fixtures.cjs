#!/usr/bin/env node
// Run the card's contract-fixture test the way its CI job does.
//
//   node scripts/card-contract-fixtures.cjs <card-checkout>
//
// `npm run test:contract-fixture` reads every fixture it parses from a
// `GSM_*_FIXTURE` / `TC_*_FIXTURE` path, and nothing local sets them, so
// `./scripts/check card full` failed that stage on every branch with
// "GSM_MAIN_GROWSPACE_FIXTURE must name a fetched GSM contract fixture". CI's
// `contract-fixture.yml` does three things first, and so does this:
//
//   1. resolves the latest published GSM prerelease, with the same `gh api`
//      query (GSM_RELEASE_TAG overrides it, to pin a tag or work offline);
//   2. runs the card's own `scripts/fetch-contract-fixtures.mjs` into a fresh
//      temporary directory, as CI does into `runner.temp`;
//   3. exports each variable the workflow names as `${{ runner.temp }}/<file>`.
//
// The variables are read out of the card checkout's workflow rather than listed
// here, so a fixture the card registers is fetched and exported without this
// file changing — a list kept in two repositories is the drift the hub keeps
// paying for. Every failure says which step it was; none is retried.
"use strict";

const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const WORKFLOW = ".github/workflows/contract-fixture.yml";
const FETCH_SCRIPT = "scripts/fetch-contract-fixtures.mjs";
// CI's own query: the newest published, non-draft prerelease.
const RELEASE_QUERY = [
  "api",
  "repos/Venosta-web/growspace_manager/releases?per_page=100",
  "--jq",
  "map(select(.prerelease and (.draft | not)))[0].tag_name",
];

/**
 * The fixture variables a contract-fixture workflow sets, each pointed into
 * `dir`: every `NAME_FIXTURE: ${{ runner.temp }}/<file>` line, in order.
 */
function fixtureEnv(workflow, dir) {
  const env = {};
  const line = /^\s*([A-Z0-9_]+_FIXTURE):\s*\$\{\{\s*runner\.temp\s*\}\}\/(\S+)\s*$/gm;
  for (const [, name, file] of workflow.matchAll(line)) {
    env[name] = path.join(dir, file);
  }
  return env;
}

class StepError extends Error {}

function releaseTag(env = process.env) {
  if (env.GSM_RELEASE_TAG) return env.GSM_RELEASE_TAG;
  const result = spawnSync("gh", RELEASE_QUERY, { encoding: "utf8", env });
  const tag = (result.stdout || "").trim();
  if (result.error || result.status !== 0 || !tag || tag === "null") {
    const why = result.error
      ? result.error.message
      : (result.stderr || "").trim() || "no published prerelease";
    throw new StepError(
      `could not resolve the latest GSM prerelease with gh (${why}); ` +
        "sign in with `gh auth login`, or set GSM_RELEASE_TAG",
    );
  }
  return tag;
}

function main(card, env = process.env) {
  const workflowPath = path.join(card, WORKFLOW);
  if (!fs.existsSync(workflowPath)) {
    throw new StepError(`${workflowPath} not found: is ${card} a card checkout?`);
  }
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "card-contract-fixtures-"));
  try {
    const fixtures = fixtureEnv(fs.readFileSync(workflowPath, "utf8"), dir);
    if (Object.keys(fixtures).length === 0) {
      throw new StepError(`${WORKFLOW} names no \${{ runner.temp }} fixture`);
    }
    const tag = releaseTag(env);
    console.log(`GSM contract fixtures from ${tag}`);
    const fetched = spawnSync("node", [FETCH_SCRIPT], {
      cwd: card,
      stdio: "inherit",
      env: { ...env, RELEASE_TAG: tag, RUNNER_TEMP: dir },
    });
    if (fetched.status !== 0) {
      throw new StepError(`${FETCH_SCRIPT} failed fetching the fixtures for ${tag}`);
    }
    const tested = spawnSync("npm", ["run", "--silent", "test:contract-fixture"], {
      cwd: card,
      stdio: "inherit",
      env: { ...env, ...fixtures },
    });
    return tested.status ?? 1;
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

if (require.main === module) {
  const card = process.argv[2];
  if (!card) {
    console.error("usage: card-contract-fixtures.cjs <card-checkout>");
    process.exit(2);
  }
  try {
    process.exit(main(path.resolve(card)));
  } catch (error) {
    if (!(error instanceof StepError)) throw error;
    console.error(`ERROR: ${error.message}`);
    process.exit(1);
  }
}

module.exports = { fixtureEnv, releaseTag, main, StepError };
