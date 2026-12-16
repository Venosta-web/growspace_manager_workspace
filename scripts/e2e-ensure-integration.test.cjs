const assert = require('node:assert/strict');
const test = require('node:test');
const { createIntegrationEntry, ensureIntegration } = require('./e2e-ensure-integration.cjs');
const { validateBackendPayloads } = require('./e2e-preflight.cjs');

test('reuses the one loaded integration entry', async () => {
  const result = await ensureIntegration({
    listEntries: async () => [{ entry_id: 'entry-1', state: 'loaded' }],
    post: async () => assert.fail('must not open a config flow'),
  });
  assert.deepEqual(result, { created: false, entryId: 'entry-1' });
});

test('creates the entry of an older backend that finishes after the user form', async () => {
  const requests = [];
  const result = await ensureIntegration({
    baseUrl: 'http://ha.local',
    token: 'secret',
    listEntries: async () => [],
    post: async (...args) => {
      requests.push(args.slice(2));
      if (requests.length === 1) return { type: 'form', step_id: 'user', flow_id: 'flow-1' };
      return { type: 'create_entry', result: { entry_id: 'entry-1' } };
    },
  });
  assert.deepEqual(result, { created: true, entryId: 'entry-1' });
  assert.deepEqual(requests, [
    ['/api/config/config_entries/flow', { handler: 'growspace_manager' }],
    ['/api/config/config_entries/flow/flow-1', { name: 'Growspace Manager' }],
  ]);
});

test('submits the first growspace when the backend asks for one', async () => {
  const requests = [];
  const result = await ensureIntegration({
    baseUrl: 'http://ha.local',
    token: 'secret',
    listEntries: async () => [],
    post: async (...args) => {
      requests.push(args.slice(2));
      if (requests.length === 1) return { type: 'form', step_id: 'user', flow_id: 'flow-1' };
      if (requests.length === 2) return { type: 'form', step_id: 'add_growspace', flow_id: 'flow-1' };
      return { type: 'create_entry', result: { entry_id: 'entry-1' } };
    },
  });
  assert.deepEqual(result, { created: true, entryId: 'entry-1' });
  assert.deepEqual(requests, [
    ['/api/config/config_entries/flow', { handler: 'growspace_manager' }],
    ['/api/config/config_entries/flow/flow-1', { name: 'Growspace Manager' }],
    [
      '/api/config/config_entries/flow/flow-1',
      { name: 'First Run', rows: 1, plants_per_row: 1, setup_preset: 'simple_soil_tent' },
    ],
  ]);
});

// Preflight reads an undeclared `E2E ...` growspace as a duplicated profile, so
// a first growspace named like one would fail the provision that created it.
test('names the first growspace so preflight does not take it for a profile', async () => {
  const steps = [
    { type: 'form', step_id: 'user', flow_id: 'flow-1' },
    { type: 'form', step_id: 'add_growspace', flow_id: 'flow-1' },
    { type: 'create_entry', result: { entry_id: 'entry-1' } },
  ];
  let name;
  await createIntegrationEntry(async (pathname, data) => {
    name = data.name;
    return steps.shift();
  });
  const slug = name.toLowerCase().replaceAll(' ', '_');
  assert.deepEqual(
    validateBackendPayloads({ profiles: [] }, [
      { entity_id: `sensor.${slug}_overview`, state: 'ok', attributes: { identity: { name } } },
    ]),
    [],
  );
});

test('names the entry and its first growspace for the caller', async () => {
  const submitted = [];
  const steps = [
    { type: 'form', step_id: 'user', flow_id: 'flow-1' },
    { type: 'form', step_id: 'add_growspace', flow_id: 'flow-1' },
    { type: 'create_entry', result: { entry_id: 'entry-1' } },
  ];
  await createIntegrationEntry(
    async (pathname, data) => {
      submitted.push(data.name);
      return steps.shift();
    },
    { name: 'Upgrade', firstGrowspace: 'Upgrade first run' },
  );
  assert.deepEqual(submitted, [undefined, 'Upgrade', 'Upgrade first run']);
});

for (const [name, answers] of Object.entries({
  'a first growspace the backend refuses': [
    { type: 'form', step_id: 'add_growspace', flow_id: 'flow-1' },
    { type: 'form', step_id: 'add_growspace', flow_id: 'flow-1', errors: { base: 'unknown' } },
  ],
  'a step it does not know': [{ type: 'form', step_id: 'something_new', flow_id: 'flow-1' }],
})) {
  test(`reports ${name} instead of resubmitting`, async () => {
    const steps = [{ type: 'form', step_id: 'user', flow_id: 'flow-1' }, ...answers];
    await assert.rejects(
      ensureIntegration({ listEntries: async () => [], post: async () => steps.shift() }),
      (error) =>
        error.message.startsWith('Could not create Growspace Manager config entry') &&
        error.message.includes(JSON.stringify(answers.at(-1))),
    );
    assert.deepEqual(steps, []);
  });
}

test('waits for an entry that is still setting up', async () => {
  const states = ['setup_in_progress', 'setup_in_progress', 'loaded'];
  let slept = 0;
  const result = await ensureIntegration({
    listEntries: async () => [{ entry_id: 'entry-1', state: states.shift() }],
    post: async () => assert.fail('must not open a config flow'),
    intervalMs: 5,
    sleep: async () => {
      slept += 1;
    },
  });
  assert.deepEqual(result, { created: false, entryId: 'entry-1' });
  assert.equal(slept, 2);
});

test('gives up on an entry that never loads', async () => {
  let ticks = 0;
  await assert.rejects(
    ensureIntegration({
      listEntries: async () => [{ entry_id: 'entry-1', state: 'setup_retry' }],
      timeoutMs: 30,
      intervalMs: 10,
      sleep: async () => {},
      now: () => (ticks += 10),
    }),
    /still setup_retry/,
  );
});

test('refuses duplicate integration entries', async () => {
  await assert.rejects(
    ensureIntegration({ listEntries: async () => [{}, {}] }),
    /found 2/,
  );
});
