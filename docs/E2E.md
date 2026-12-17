# End-to-end test environment

The Playwright suite in `lovelace-growspace-manager-card/tests/e2e` runs against
a **real Home Assistant instance** — the dev runtime on :8123. Three things have
to exist before it can run, and all three are reproducible from scripts.

The supported operator path is [the reproducible E2E workflow](E2E-WORKFLOW.md).
`./scripts/e2e provision` owns generation, restart, profile setup, dashboards,
and the final live health verdict.

For the irrigation fault and recovery run, see [Irrigation safety commissioning](COMMISSIONING.md).

## 1. Simulated sensors

`./scripts/gen-e2e-sensors` writes `ha-dev/packages/e2e_simulated_sensors.yaml`,
loaded via `homeassistant.packages` in `ha-dev/configuration.yaml`.

The executable contract in `e2e/entity_coverage.py` owns the entity inventory,
every capability-profile instance, their setup payloads, and the roles reserved
for the later simulator tickets. The generated package, the card setup manifest,
and this coverage table are checked against it by `./scripts/check-e2e-coverage`
— which `./scripts/check` runs as a refusal, before any stage, on its `backend`,
`card` and `all` targets. Regenerate all three adapters with one command:

```bash
./scripts/gen-e2e-sensors --card-root <path-to-card-checkout>
```

The card manifest is the reason `--card-root` exists and the reason `backend` is
guarded: it is committed to a **different repository**, so a declaration edited
here goes stale over there, and the refusal that follows blocks that repo's
entire validation until someone regenerates
([card#884](https://github.com/Venosta-web/lovelace-growspace-manager-card/issues/884)).
The failure names this command with the card checkout already filled in.

### Cross-repository revision pairing and recovery

Treat `e2e/entity_coverage.py`, the two generated hub files, and the card's
generated manifest as one revision set. A card branch can contain a manifest
generated from a hub change that has not reached the hub checkout in front of
you yet. In that state the declarations can be internally valid while every
adapter is stale, and regenerating from the older hub would remove the newer
profile instead of repairing it.

Before regenerating, fetch both repositories and select compatible revisions.
For ordinary validation that means fresh `origin/main` in the hub and fresh
`origin/dev` in the card; for an unmerged contract change it means the paired
hub and card branches from that change. Then regenerate from the selected hub
worktree into the selected card worktree and review both repositories:

```bash
./scripts/gen-e2e-sensors --card-root <path-to-card-worktree>
./scripts/check-e2e-coverage --card-root <path-to-card-worktree>
git diff -- ha-dev/packages/e2e_simulated_sensors.yaml docs/E2E.md
git -C <path-to-card-worktree> diff -- \
  tests/e2e/fixtures/e2e-entity-coverage.generated.json
```

If only a shared checkout is dirty, do not overwrite it to make the refusal go
away. Reproduce the check in clean worktrees at the intended upstream refs
first. A clean pair that passes identifies the dirty checkout or revision skew
as the problem; preserve unrelated edits, update the stale checkout, and rerun
the same generator command. A second generation must produce no diff.

<!-- BEGIN GENERATED E2E ENTITY COVERAGE -->
<!-- Regenerate with ./scripts/gen-e2e-sensors; do not edit this table. -->

| Role | Category | Capability profile | Entity naming rule | Domain | Cardinality | Behavior | Delivery |
|---|---|---|---|---|---|---|---|
| `environment.temperature` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.temperature` | environment | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.temperature` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.temperature` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.temperature` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.temperature` | environment | `vision` (vision) | `sensor.e2e_{slug}_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.temperature` | environment | `demo` (demo) | `sensor.e2e_{slug}_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.temperature` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_temperature{ordinal_suffix}` | `sensor` | one or more (2) | read-only | covered |
| `environment.temperature` | environment | `climate_plain` (climate_plain) | `input_number.e2e_{slug}_temperature` | `input_number` | one or more (1) | controllable | covered |
| `environment.temperature` | environment | `ac_infinity` (ac_infinity) | `input_number.e2e_{slug}_temperature` | `input_number` | one or more (1) | controllable | covered |
| `environment.humidity` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_humidity` | `sensor` | one or more (1) | read-only | covered |
| `environment.humidity` | environment | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_humidity` | `sensor` | one or more (1) | read-only | covered |
| `environment.humidity` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_humidity` | `sensor` | one or more (1) | read-only | covered |
| `environment.humidity` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_humidity` | `sensor` | one or more (1) | read-only | covered |
| `environment.humidity` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_humidity` | `sensor` | one or more (1) | read-only | covered |
| `environment.humidity` | environment | `vision` (vision) | `sensor.e2e_{slug}_humidity` | `sensor` | one or more (1) | read-only | covered |
| `environment.humidity` | environment | `demo` (demo) | `sensor.e2e_{slug}_humidity` | `sensor` | one or more (1) | read-only | covered |
| `environment.humidity` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_humidity{ordinal_suffix}` | `sensor` | one or more (2) | read-only | covered |
| `environment.humidity` | environment | `climate_plain` (climate_plain) | `input_number.e2e_{slug}_humidity` | `input_number` | one or more (1) | controllable | covered |
| `environment.humidity` | environment | `ac_infinity` (ac_infinity) | `input_number.e2e_{slug}_humidity` | `input_number` | one or more (1) | controllable | covered |
| `environment.vpd` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_vpd` | `sensor` | one or more (1) | read-only | covered |
| `environment.vpd` | environment | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_vpd` | `sensor` | one or more (1) | read-only | covered |
| `environment.vpd` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_vpd` | `sensor` | one or more (1) | read-only | covered |
| `environment.vpd` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_vpd` | `sensor` | one or more (1) | read-only | covered |
| `environment.vpd` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_vpd` | `sensor` | one or more (1) | read-only | covered |
| `environment.vpd` | environment | `vision` (vision) | `sensor.e2e_{slug}_vpd` | `sensor` | one or more (1) | read-only | covered |
| `environment.vpd` | environment | `demo` (demo) | `sensor.e2e_{slug}_vpd` | `sensor` | one or more (1) | read-only | covered |
| `environment.vpd` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_vpd{ordinal_suffix}` | `sensor` | one or more (2) | read-only | covered |
| `environment.vpd` | environment | `climate_plain` (climate_plain) | `input_number.e2e_{slug}_vpd` | `input_number` | one or more (1) | controllable | covered |
| `environment.vpd` | environment | `ac_infinity` (ac_infinity) | `input_number.e2e_{slug}_vpd` | `input_number` | one or more (1) | controllable | covered |
| `environment.co2` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `climate_plain` (climate_plain) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `ac_infinity` (ac_infinity) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `vision` (vision) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `demo` (demo) | `sensor.e2e_{slug}_co2` | `sensor` | exactly one (1) | read-only | covered |
| `environment.co2` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_co2{ordinal_suffix}` | `sensor` | exactly one (1) | read-only | covered |
| `irrigation.feed_ec` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_feed_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.feed_ec` | irrigation | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_feed_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.feed_ec` | irrigation | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_feed_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.feed_ec` | irrigation | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_feed_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.feed_ec` | irrigation | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_feed_ec{ordinal_suffix}` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.bulk_ec` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_bulk_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.bulk_ec` | irrigation | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_bulk_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.bulk_ec` | irrigation | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_bulk_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.bulk_ec` | irrigation | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_bulk_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.bulk_ec` | irrigation | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_bulk_ec{ordinal_suffix}` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.pore_ec` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_pore_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.pore_ec` | irrigation | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_pore_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.pore_ec` | irrigation | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_pore_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.pore_ec` | irrigation | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_pore_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.pore_ec` | irrigation | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_pore_ec{ordinal_suffix}` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.runoff_ec` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_runoff_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.runoff_ec` | irrigation | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_runoff_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.runoff_ec` | irrigation | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_runoff_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.runoff_ec` | irrigation | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_runoff_ec` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.runoff_ec` | irrigation | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_runoff_ec{ordinal_suffix}` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.ph` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_ph` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.ph` | irrigation | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_ph` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.ph` | irrigation | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_ph` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.ph` | irrigation | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_ph` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.ph` | irrigation | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_ph{ordinal_suffix}` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `climate_plain` (climate_plain) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `ac_infinity` (ac_infinity) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `vision` (vision) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `demo` (demo) | `sensor.e2e_{slug}_substrate_temperature` | `sensor` | one or more (1) | read-only | covered |
| `environment.substrate_temperature` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_substrate_temperature{ordinal_suffix}` | `sensor` | one or more (2) | read-only | covered |
| `environment.substrate_moisture` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `vwc` (vwc_veg, vwc_flower) | `input_number.e2e_{slug}_substrate_moisture` | `input_number` | exactly one (1) | controllable | covered |
| `environment.substrate_moisture` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `climate_plain` (climate_plain) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `ac_infinity` (ac_infinity) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `vision` (vision) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `demo` (demo) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_substrate_moisture{ordinal_suffix}` | `sensor` | exactly one (1) | read-only | covered |
| `environment.substrate_moisture` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_substrate_moisture` | `sensor` | exactly one (1) | read-only | covered |
| `environment.power` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `climate_plain` (climate_plain) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `ac_infinity` (ac_infinity) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `vision` (vision) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `demo` (demo) | `sensor.e2e_{slug}_power` | `sensor` | one or more (1) | read-only | covered |
| `environment.power` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_power{ordinal_suffix}` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `lighting` (lighting) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `climate_plain` (climate_plain) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `ac_infinity` (ac_infinity) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `vision` (vision) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `demo` (demo) | `sensor.e2e_{slug}_energy` | `sensor` | one or more (1) | read-only | covered |
| `environment.energy` | environment | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_energy{ordinal_suffix}` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.drain_volume` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_drain_volume` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.drain_volume` | irrigation | `irrigation_monitored` (irrigation_monitored) | `input_number.e2e_{slug}_drain_volume` | `input_number` | one or more (1) | controllable | covered |
| `irrigation.flow` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_irrigation_flow` | `sensor` | exactly one (1) | read-only | covered |
| `irrigation.flow` | irrigation | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_irrigation_flow` | `sensor` | exactly one (1) | read-only | covered |
| `irrigation.tank_level` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_irrigation_tank` | `sensor` | one or more (1) | read-only | covered |
| `irrigation.tank_level` | irrigation | `vwc` (vwc_veg, vwc_flower) | `input_number.e2e_{slug}_irrigation_tank` | `input_number` | one or more (1) | controllable | covered |
| `irrigation.tank_level` | irrigation | `irrigation_tanks` (irrigation_tanks) | `input_number.e2e_{slug}_irrigation_tank{ordinal_suffix}` | `input_number` | one or more (2) | controllable | covered |
| `irrigation.tank_level` | irrigation | `demo` (demo) | `input_number.e2e_{slug}_irrigation_tank` | `input_number` | one or more (1) | controllable | covered |
| `environment.light` | lighting | `stage` (veg, clone, mother, flower, dry, cure) | `sensor.e2e_{slug}_light` | `sensor` | one or more (1) | read-only | covered |
| `environment.light` | lighting | `vwc` (vwc_veg, vwc_flower) | `sensor.e2e_{slug}_light` | `sensor` | one or more (1) | read-only | covered |
| `environment.light` | lighting | `irrigation_monitored` (irrigation_monitored) | `sensor.e2e_{slug}_light` | `sensor` | one or more (1) | read-only | covered |
| `environment.light` | lighting | `irrigation_tanks` (irrigation_tanks) | `sensor.e2e_{slug}_light` | `sensor` | one or more (1) | read-only | covered |
| `environment.light` | lighting | `climate_plain` (climate_plain) | `sensor.e2e_{slug}_light` | `sensor` | one or more (1) | read-only | covered |
| `environment.light` | lighting | `ac_infinity` (ac_infinity) | `sensor.e2e_{slug}_light` | `sensor` | one or more (1) | read-only | covered |
| `environment.light` | lighting | `vision` (vision) | `sensor.e2e_{slug}_light` | `sensor` | one or more (1) | read-only | covered |
| `environment.light` | lighting | `telemetry_multi` (telemetry_multi) | `sensor.e2e_{slug}_light{ordinal_suffix}` | `sensor` | one or more (2) | read-only | covered |
| `irrigation.water_meter` | irrigation | `demo` (demo) | `sensor.e2e_{slug}_water_meter` | `sensor` | exactly one (1) | read-only | covered |
| `simulation.water_meter_input` | internal | `demo` (demo) | `input_number.sim_e2e_{slug}_water_meter` | `input_number` | exactly one (1) | controllable | covered |
| `irrigation.zone_valve` | irrigation | `demo` (demo) | `switch.sim_e2e_{slug}_zone_valve{ordinal_suffix}` | `switch` | one or more (2) | controllable | covered |
| `simulation.zone_valve_state` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_zone_valve{ordinal_suffix}` | `input_boolean` | one or more (2) | controllable | covered |
| `irrigation.irrigation_pump` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `switch.sim_e2e_{slug}_irrigation_pump` | `switch` | exactly one (1) | controllable | covered |
| `irrigation.irrigation_pump` | irrigation | `vwc` (vwc_veg, vwc_flower) | `switch.sim_e2e_{slug}_irrigation_pump` | `switch` | exactly one (1) | controllable | covered |
| `irrigation.irrigation_pump` | irrigation | `irrigation_monitored` (irrigation_monitored) | `switch.sim_e2e_{slug}_irrigation_pump` | `switch` | exactly one (1) | controllable | covered |
| `irrigation.irrigation_pump` | irrigation | `irrigation_tanks` (irrigation_tanks) | `switch.sim_e2e_{slug}_irrigation_pump` | `switch` | exactly one (1) | controllable | covered |
| `irrigation.irrigation_pump` | irrigation | `demo` (demo) | `switch.sim_e2e_{slug}_irrigation_pump` | `switch` | exactly one (1) | controllable | covered |
| `irrigation.drain_pump` | irrigation | `stage` (veg, clone, mother, flower, dry, cure) | `switch.sim_e2e_{slug}_drain_pump` | `switch` | exactly one (1) | controllable | covered |
| `irrigation.drain_pump` | irrigation | `vwc` (vwc_veg, vwc_flower) | `switch.sim_e2e_{slug}_drain_pump` | `switch` | exactly one (1) | controllable | covered |
| `irrigation.drain_pump` | irrigation | `irrigation_monitored` (irrigation_monitored) | `switch.sim_e2e_{slug}_drain_pump` | `switch` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_stuck` | internal | `vwc` (vwc_veg, vwc_flower) | `switch.sim_e2e_{slug}_irrigation_pump_stuck` | `switch` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_error` | internal | `vwc` (vwc_veg, vwc_flower) | `switch.sim_e2e_{slug}_irrigation_pump_error` | `switch` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_stuck_state` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_irrigation_pump_stuck` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_state` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_irrigation_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_state` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_irrigation_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_state` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_irrigation_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_state` | internal | `irrigation_tanks` (irrigation_tanks) | `input_boolean.sim_e2e_{slug}_irrigation_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.irrigation_pump_state` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_irrigation_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.drain_pump_state` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_drain_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.drain_pump_state` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_drain_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.drain_pump_state` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_drain_pump` | `input_boolean` | exactly one (1) | controllable | covered |
| `lighting.state` | lighting | `lighting` (lighting) | `binary_sensor.e2e_{slug}_light_state` | `binary_sensor` | one or more (1) | read-only | covered |
| `lighting.state` | lighting | `demo` (demo) | `binary_sensor.e2e_{slug}_light_state` | `binary_sensor` | one or more (1) | read-only | covered |
| `lighting.growlight_switch` | lighting | `lighting` (lighting) | `switch.e2e_{slug}_growlight_switch` | `switch` | one or more (1) | controllable | covered |
| `lighting.growlight_dimmable` | lighting | `lighting` (lighting) | `light.e2e_{slug}_growlight_dimmable` | `light` | one or more (1) | controllable | covered |
| `simulation.growlight_switch_state` | internal | `lighting` (lighting) | `input_boolean.e2e_{slug}_growlight_switch` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.growlight_dimmable_state` | internal | `lighting` (lighting) | `input_boolean.e2e_{slug}_growlight_dimmable` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.growlight_dimmable_brightness` | internal | `lighting` (lighting) | `input_number.e2e_{slug}_growlight_dimmable_brightness` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.temperature_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_temperature{ordinal_suffix}` | `input_number` | one or more (2) | controllable | covered |
| `simulation.humidity_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_humidity{ordinal_suffix}` | `input_number` | one or more (2) | controllable | covered |
| `simulation.vpd_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_vpd{ordinal_suffix}` | `input_number` | one or more (2) | controllable | covered |
| `simulation.co2_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_co2{ordinal_suffix}` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.feed_ec_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_feed_ec{ordinal_suffix}` | `input_number` | one or more (1) | controllable | covered |
| `simulation.bulk_ec_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_bulk_ec{ordinal_suffix}` | `input_number` | one or more (1) | controllable | covered |
| `simulation.pore_ec_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_pore_ec{ordinal_suffix}` | `input_number` | one or more (1) | controllable | covered |
| `simulation.runoff_ec_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_runoff_ec{ordinal_suffix}` | `input_number` | one or more (1) | controllable | covered |
| `simulation.ph_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_ph{ordinal_suffix}` | `input_number` | one or more (1) | controllable | covered |
| `simulation.substrate_temperature_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_substrate_temperature{ordinal_suffix}` | `input_number` | one or more (2) | controllable | covered |
| `simulation.substrate_moisture_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_substrate_moisture{ordinal_suffix}` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.substrate_moisture_input` | internal | `irrigation_monitored` (irrigation_monitored) | `input_number.sim_e2e_{slug}_substrate_moisture` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.power_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_power{ordinal_suffix}` | `input_number` | one or more (1) | controllable | covered |
| `simulation.energy_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_energy{ordinal_suffix}` | `input_number` | one or more (1) | controllable | covered |
| `simulation.irrigation_flow_input` | internal | `irrigation_monitored` (irrigation_monitored) | `input_number.sim_e2e_{slug}_irrigation_flow` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.light_input` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_light{ordinal_suffix}` | `input_number` | one or more (2) | controllable | covered |
| `simulation.manual_telemetry` | internal | `telemetry_multi` (telemetry_multi) | `input_boolean.sim_e2e_{slug}_manual_telemetry` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.manual_telemetry` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_manual_telemetry` | `input_boolean` | exactly one (1) | controllable | covered |
| `climate.circulation_percentage` | climate | `climate_plain` (climate_plain) | `fan.e2e_{slug}_circulation_fan_percentage` | `fan` | one or more (1) | controllable | covered |
| `climate.circulation_numeric` | climate | `climate_plain` (climate_plain) | `input_number.e2e_{slug}_circulation_fan_speed` | `input_number` | one or more (1) | controllable | covered |
| `climate.circulation_binary` | climate | `climate_plain` (climate_plain) | `switch.e2e_{slug}_circulation_fan_switch` | `switch` | one or more (1) | controllable | covered |
| `climate.exhaust_percentage` | climate | `climate_plain` (climate_plain) | `fan.e2e_{slug}_exhaust_fan_percentage` | `fan` | one or more (1) | controllable | covered |
| `climate.exhaust_numeric` | climate | `climate_plain` (climate_plain) | `input_number.e2e_{slug}_exhaust_fan_speed` | `input_number` | one or more (1) | controllable | covered |
| `climate.exhaust_binary` | climate | `climate_plain` (climate_plain) | `switch.e2e_{slug}_exhaust_fan_switch` | `switch` | one or more (1) | controllable | covered |
| `climate.humidifier_native` | climate | `climate_plain` (climate_plain) | `humidifier.e2e_{slug}_humidifier_native` | `humidifier` | one or more (1) | controllable | covered |
| `climate.humidifier_switch` | climate | `climate_plain` (climate_plain) | `switch.e2e_{slug}_humidifier_switch` | `switch` | one or more (1) | controllable | covered |
| `climate.dehumidifier_native` | climate | `climate_plain` (climate_plain) | `humidifier.e2e_{slug}_dehumidifier_native` | `humidifier` | one or more (1) | controllable | covered |
| `climate.dehumidifier_switch` | climate | `climate_plain` (climate_plain) | `switch.e2e_{slug}_dehumidifier_switch` | `switch` | one or more (1) | controllable | covered |
| `simulation.circulation_percentage_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_circulation_fan_percentage` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.circulation_binary_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_circulation_fan_switch` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.exhaust_percentage_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_exhaust_fan_percentage` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.exhaust_binary_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_exhaust_fan_switch` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.humidifier_native_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_humidifier_native` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.humidifier_switch_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_humidifier_switch` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dehumidifier_native_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_dehumidifier_native` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dehumidifier_switch_state` | internal | `climate_plain` (climate_plain) | `input_boolean.e2e_{slug}_dehumidifier_switch` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.circulation_percentage_value` | internal | `climate_plain` (climate_plain) | `input_number.e2e_{slug}_circulation_fan_percentage_value` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.exhaust_percentage_value` | internal | `climate_plain` (climate_plain) | `input_number.e2e_{slug}_exhaust_fan_percentage_value` | `input_number` | exactly one (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `stage` (veg, clone, mother, flower, dry, cure) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `vwc` (vwc_veg, vwc_flower) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `telemetry_multi` (telemetry_multi) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `irrigation_monitored` (irrigation_monitored) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `irrigation_tanks` (irrigation_tanks) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `lighting` (lighting) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `vision` (vision) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.exhaust_fan` | climate | `demo` (demo) | `number.sim_e2e_{slug}_exhaust_fan` | `number` | one or more (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `vwc` (vwc_veg, vwc_flower) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `irrigation_monitored` (irrigation_monitored) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `irrigation_tanks` (irrigation_tanks) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `lighting` (lighting) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `vision` (vision) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_exhaust_fan_level` | internal | `demo` (demo) | `input_number.sim_e2e_{slug}_exhaust_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `stage` (veg, clone, mother, flower, dry, cure) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `vwc` (vwc_veg, vwc_flower) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `telemetry_multi` (telemetry_multi) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `irrigation_monitored` (irrigation_monitored) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `irrigation_tanks` (irrigation_tanks) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `lighting` (lighting) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `vision` (vision) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.circulation_fan` | climate | `demo` (demo) | `number.sim_e2e_{slug}_circulation_fan` | `number` | one or more (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `vwc` (vwc_veg, vwc_flower) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `irrigation_monitored` (irrigation_monitored) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `irrigation_tanks` (irrigation_tanks) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `lighting` (lighting) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `vision` (vision) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_circulation_fan_level` | internal | `demo` (demo) | `input_number.sim_e2e_{slug}_circulation_fan_level` | `input_number` | exactly one (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `stage` (veg, clone, mother, flower, dry, cure) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `vwc` (vwc_veg, vwc_flower) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `telemetry_multi` (telemetry_multi) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `irrigation_monitored` (irrigation_monitored) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `irrigation_tanks` (irrigation_tanks) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `lighting` (lighting) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `vision` (vision) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.humidifier` | climate | `demo` (demo) | `number.sim_e2e_{slug}_humidifier` | `number` | one or more (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `vwc` (vwc_veg, vwc_flower) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `irrigation_monitored` (irrigation_monitored) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `irrigation_tanks` (irrigation_tanks) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `lighting` (lighting) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `vision` (vision) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_humidifier_level` | internal | `demo` (demo) | `input_number.sim_e2e_{slug}_humidifier_level` | `input_number` | exactly one (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `stage` (veg, clone, mother, flower, dry, cure) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `vwc` (vwc_veg, vwc_flower) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `telemetry_multi` (telemetry_multi) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `irrigation_monitored` (irrigation_monitored) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `irrigation_tanks` (irrigation_tanks) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `climate_plain` (climate_plain) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `vision` (vision) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `dashboard_equipment.growlight` | lighting | `demo` (demo) | `number.sim_e2e_{slug}_growlight` | `number` | one or more (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `vwc` (vwc_veg, vwc_flower) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `telemetry_multi` (telemetry_multi) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `irrigation_monitored` (irrigation_monitored) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `irrigation_tanks` (irrigation_tanks) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `climate_plain` (climate_plain) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `vision` (vision) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `simulation.dashboard_growlight_level` | internal | `demo` (demo) | `input_number.sim_e2e_{slug}_growlight_level` | `input_number` | exactly one (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `stage` (veg, clone, mother, flower, dry, cure) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `vwc` (vwc_veg, vwc_flower) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `telemetry_multi` (telemetry_multi) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `irrigation_monitored` (irrigation_monitored) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `irrigation_tanks` (irrigation_tanks) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `lighting` (lighting) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `vision` (vision) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `dashboard_equipment.dehumidifier` | climate | `demo` (demo) | `switch.sim_e2e_{slug}_dehumidifier` | `switch` | one or more (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `telemetry_multi` (telemetry_multi) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `irrigation_tanks` (irrigation_tanks) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `lighting` (lighting) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `vision` (vision) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.dashboard_dehumidifier_state` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_dehumidifier` | `input_boolean` | exactly one (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `telemetry_multi` (telemetry_multi) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_tanks` (irrigation_tanks) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `lighting` (lighting) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vision` (vision) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_exhaust_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `telemetry_multi` (telemetry_multi) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_tanks` (irrigation_tanks) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `lighting` (lighting) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vision` (vision) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_circulation_fan_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `telemetry_multi` (telemetry_multi) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_tanks` (irrigation_tanks) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `lighting` (lighting) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vision` (vision) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_humidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `telemetry_multi` (telemetry_multi) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_tanks` (irrigation_tanks) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `climate_plain` (climate_plain) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vision` (vision) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_growlight_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `stage` (veg, clone, mother, flower, dry, cure) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vwc` (vwc_veg, vwc_flower) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `telemetry_multi` (telemetry_multi) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_monitored` (irrigation_monitored) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `irrigation_tanks` (irrigation_tanks) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `lighting` (lighting) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `vision` (vision) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `simulation.manual_equipment` | internal | `demo` (demo) | `input_boolean.sim_e2e_{slug}_dehumidifier_manual` | `input_boolean` | one or more (1) | controllable | covered |
| `ac_infinity.circulation.mode_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `select.e2e_{slug}_circulation_active_mode` | `select` | exactly one (1) | controllable | covered |
| `ac_infinity.circulation.speed_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `number.e2e_{slug}_circulation_speed` | `number` | exactly one (1) | controllable | covered |
| `ac_infinity.exhaust.mode_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `select.e2e_{slug}_exhaust_active_mode` | `select` | exactly one (1) | controllable | covered |
| `ac_infinity.exhaust.speed_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `number.e2e_{slug}_exhaust_speed` | `number` | exactly one (1) | controllable | covered |
| `ac_infinity.humidifier.mode_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `select.e2e_{slug}_humidifier_active_mode` | `select` | exactly one (1) | controllable | covered |
| `ac_infinity.humidifier.speed_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `number.e2e_{slug}_humidifier_speed` | `number` | exactly one (1) | controllable | covered |
| `ac_infinity.dehumidifier.mode_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `select.e2e_{slug}_dehumidifier_active_mode` | `select` | exactly one (1) | controllable | covered |
| `ac_infinity.dehumidifier.speed_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `number.e2e_{slug}_dehumidifier_speed` | `number` | exactly one (1) | controllable | covered |
| `ac_infinity.growlight.mode_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `select.e2e_{slug}_growlight_active_mode` | `select` | exactly one (1) | controllable | covered |
| `ac_infinity.growlight.on_time_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `time.e2e_{slug}_growlight_on_time` | `time` | exactly one (1) | controllable | covered |
| `ac_infinity.growlight.off_time_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `time.e2e_{slug}_growlight_off_time` | `time` | exactly one (1) | controllable | covered |
| `ac_infinity.growlight.power_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `number.e2e_{slug}_growlight_on_power` | `number` | exactly one (1) | controllable | covered |
| `ac_infinity.growlight.sunrise_switch_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `switch.e2e_{slug}_growlight_sunrise_enabled` | `switch` | exactly one (1) | controllable | covered |
| `ac_infinity.growlight.sunrise_duration_entity` | ac_infinity | `ac_infinity` (ac_infinity) | `number.e2e_{slug}_growlight_sunrise_duration` | `number` | exactly one (1) | controllable | covered |
| `source_air.temperature` | source_air | `source_air` (source_air) | `input_number.e2e_{slug}_temperature` | `input_number` | exactly one (1) | controllable | covered |
| `source_air.humidity` | source_air | `source_air` (source_air) | `input_number.e2e_{slug}_humidity` | `input_number` | exactly one (1) | controllable | covered |
| `source_air.weather` | source_air | `source_air` (source_air) | `weather.e2e_outdoor_conditions` | `weather` | exactly one (1) | read-only | covered |
| `vision.camera` | vision | `vision` (vision) | `camera.e2e_{slug}_{ordinal}` | `camera` | one or more (2) | read-only | covered |

<!-- END GENERATED E2E ENTITY COVERAGE -->

Waveforms are a pure function of `now()` — a sine between a per-signal low/high
over a per-signal period, with a 10-minute phase offset per growspace so the
spaces do not move in lockstep. Being time-derived, they are reproducible: the
same clock gives the same reading.

`energy` is the exception — it is `total_increasing` and must never decrease, so
it is a daily ramp rather than a sine.

Signals: temperature, humidity, vpd, co2, light, feed_ec, bulk_ec, pore_ec,
runoff_ec, ph, substrate_temperature, substrate_moisture, power, energy,
drain_volume, irrigation_flow, irrigation_tank.

```bash
./scripts/gen-e2e-sensors && ./scripts/ha dev restart
```

### Mirrored sensors: driveable and still alive

A waveform cannot be driven and a writable helper does not move on its own, and
the `telemetry_multi` profile needs both — a test must be able to set a
representative reading, while the dashboard must keep showing plausible,
continuously changing data. It also needs real `sensor.*` entities: only those
carry a device class and a state class, so only those are selectable in Home
Assistant's entity pickers, recorded as long-term statistics, and formatted by
the card the way production hardware is.

So every reading in that profile is a **mirrored sensor**: a template
`sensor.e2e_telemetry_multi_<signal>[_n]` whose state is

```
the writable input, if the gate is on — otherwise this signal's waveform
```

with `input_number.sim_e2e_telemetry_multi_<signal>[_n]` as the writable half
and `input_boolean.sim_e2e_telemetry_multi_manual_telemetry` as the gate. The
gate is **off** by default, so an untouched instance free-runs. Its template
block re-renders every 30 s *and* on any write to the gate or to a backing
input, so a pinned value lands at once instead of up to a tick later.

Paired sensors are offset by a quarter of their period and start at different
points in their range, so a category configured with two sensors never reads the
same value twice — an aggregate of two identical readings would prove nothing.

`e2e/entity_coverage.py` derives each backing input and each gate from the
mirror assignment that declares the sensor, and refuses to generate a mirror
whose backing input or gate does not exist. Adding a signal to the profile is one
`_telemetry_role(...)` call.

> Pumps must be declared under the `template:` key. The legacy
> `switch: - platform: template` form is rejected by current HA:
> *"Configuring the template integration under the switch platform key is not
> supported."*

### Plain climate actuators

The `climate_plain` profile owns one writable example of every fan mode the
card classifies: a percentage `fan`, a 0–10 `input_number`, and a binary
`switch`, independently for circulation and exhaust. Template fans and
switches use profile-local helpers, while native humidifier and dehumidifier
entities use Generic Hygrostat over their own profile-local backing inputs.
No actuator ID is shared with another growspace or controller.

Setup sends only the contract-derived plural entity arrays and the controller
fields this profile owns. Circulation and exhaust receive deterministic
targets and hysteresis; humidification and dehumidification receive explicit
flower-stage day/night thresholds. The three writable environmental inputs let
the E2E spec drive controller demand without physical sensors.

### Source air and outdoor conditions

The install-wide source-air fixture is deliberately not a growspace. It exposes
`input_number.e2e_source_air_temperature` and
`input_number.e2e_source_air_humidity`, and setup links those helpers plus
`weather.e2e_outdoor_conditions` through Growspace Manager's global settings.
Setup uses the integration's options flow, preserves unrelated top-level options
and existing global fields, and overwrites only these three fixture-owned entity
references.

The weather entity uses Home Assistant's modern template-weather schema and is
fully local: cloudy, 12 °C and 85% humidity. Its temperature is intentionally
below the default 18 °C minimum source-air temperature, so the stable outdoor
fixture cannot unexpectedly win a recommendation while a test varies the lung
room.

The documented neutral lung-room baseline is **24 °C / 60% RH**. Both helper
`initial` values use it, and tests or maintainers can restore it idempotently:

```yaml
action: script.e2e_reset_source_air
```

`source-air-conditions.spec.ts` drives four explicit cases against the
`climate_plain` growspace: helpful lung-room air, unhelpful air, air below the
minimum temperature, and a critical high-temperature breach that must bypass
the Source-Air Gate. The same scenarios assert the backend air-exchange
recommendation and all three exhaust actuator forms where applicable.

### Deterministic cameras

The vision profile uses two Local File config entries,
`camera.e2e_vision_1` and `camera.e2e_vision_2`. Their distinct JPEG sources
live under `ha-dev/www/e2e-camera-assets/`, so both the sources and snapshots
under `ha-dev/www/growspace_manager/snapshots/` are host-visible through the
`/config` bind mount.

`e2e-setup` creates the camera entries through Home Assistant's config flow and
reuses them on subsequent runs. It also repairs their source paths through the
Local File update action, assigns both cameras to the vision growspace, sets a
six-hour snapshot interval, and configures a representative Vision Checkup
schedule. Manual snapshots need no AI agent; the no-AI checkup case stops at
the integration's availability gate before any external request.

The development runtime also starts the production Growspace Vision App image with
host-owned options. `./scripts/vision smoke` sends these same two JPEGs through the
authenticated `/analyze` boundary and requires an analyzed 384-value embedding from
each; `./scripts/e2e smoke` runs that black-box check before its browser scenarios.

Both frames are drawn by `./scripts/gen-e2e-camera-assets`, not photographed:
640x480 grow-tent scenes built from seeded noise, mylar streaks and procedural
fan leaves under a camera HUD.

* **vision_1** — a wide canopy reference view.
* **vision_2** — a contrasting close lower-canopy view with visibly different
  colour, posture and markings.

The HUD is deliberately neutral: it identifies the camera and framing but never
paints a diagnosis, confidence score or health verdict onto the source. V1's
output is scene-change evidence, not symptom classification. The acceptance
runner can generate a separate uniformly-dark variant to exercise the Frame
Quality Gate without changing that contract.

Both carry a `SIMULATED FIXTURE` tag, so a frame that reaches that dialog can
never be mistaken for a real capture. Every random draw is seeded and the HUD
clock is a fixed string, so rerunning the script reproduces the frames; the
suite only depends on both being valid JPEGs whose bytes differ.

The frames are tracked, so `./scripts/e2e provision` does not regenerate them
and does not depend on Pillow. Run the script by hand after changing what a
frame should depict, then reload the two Local File entries — an entry that was
set up while its file was missing stays `unavailable` until it is reloaded.

### The demo growspace

The `demo` profile owns **Demo Tent** — the growspace a demo walks a person
through. It is declared here for one reason: it used to be hand-made in
gitignored storage and wired to another growspace's sensors, so it was the one
growspace no regeneration reached. When the simulated equipment changed shape
from on/off switches to free-running 0-10 `number` entities, every declared
profile followed and Demo Tent was left pointing at four entity IDs that no
longer existed.

It therefore carries no faithful hardware of its own and takes the generic
telemetry and simulated-equipment families whole, under its own `e2e_demo`
entity IDs. Two shapes are specific to it:

* Its grow light is the simulated 0-10 `number`, whose intensity tracks a
  photoperiod and reaches zero, rather than the AC Infinity port bundle — a
  demo wants a moving dial, not a faithful vendor.
* It senses its light cycle through `binary_sensor.e2e_demo_light_state`, which
  reads that grow light above zero. That is why the numeric light family
  excludes it: two light sources would give one growspace two answers.

Its service defaults are the climate and lighting profiles' verbatim, so every
one of the five controllers runs at tuning those profiles already test. The
consequence is deliberate: a controller writing a simulated device trips that
device's manual gate, and the value becomes controller output rather than a
free-running waveform. That is the product demoing itself.

The growspace it adopts already existed and keeps its name, its ID, its plants
and the Vision evidence seeded against it — see
[`./scripts/seed-vision-history`](../AGENTS.md). Setup matches it by name, so
"Demo Tent" is adopted rather than duplicated.

## 2. Growspaces

`tests/e2e/fixtures/e2e-setup.ts` applies the install-wide global fixtures,
creates the 16 growspaces, places an anchor plant in each, links the sensors
above, and writes the resulting IDs back into
`tests/e2e/.env.test`. It is idempotent — every profile-owned sensor list is set
outright, so a rerun replaces it rather than growing it, while fields outside
that profile's generated service payload remain untouched.

A fresh instance holds one growspace more than that. Growspace Manager's config
flow has asked for a first growspace since v1.3.0, so `provision` submits a 1x1
one named "First Run" that belongs to no profile. It deliberately does not start
with `E2E `: preflight reads an undeclared `E2E ...` growspace as a duplicate.

A growspace's own entities are named after the growspace, its simulated sensors
after the profile slug. Setup matches an existing growspace on the declared
name and preflight reads the `overview_entity_id` the manifest states, so
neither predicts an entity ID from the slug any more — which is what lets the
`demo` profile adopt a growspace that was already called "Demo Tent".

The card's focused specs still address their growspace as a literal
`sensor.e2e_<slug>_overview`, so for every instance that claims the `E2E `
naming convention those specs read, the name and the slug must still agree: an
instance named "E2E Multi Telemetry" would get
`sensor.e2e_multi_telemetry_overview` and its spec would look at
`sensor.e2e_telemetry_multi_overview`. `validate_contract` checks the name
against the slug so this fails at generation time instead. An instance named
outside the convention is nobody's literal and is not checked.

`./scripts/e2e provision` invokes this fixture with the generated manifest and
the selected card checkout. No fixture compilation, entity editing, or manual
ID copying is required.

## 3. Dashboards

Most specs are pure-API, but the ones that assert on what a grower actually
sees navigate to a dashboard and wait for `growspace-manager-card` to become
visible. `TEST_*_DASHBOARD_PATH` in `.env.test` points at these:

The provision workflow invokes `scripts/gen-e2e-dashboards.cjs` after profile
setup has resolved every growspace ID.

It derives one dashboard per growspace from the generated manifest
(`/e2e-veg/0`, `/e2e-vwc-flower/0`, …).
Each dashboard uses a Sections view capped at four columns for a representative
desktop layout, with a single card bound to that growspace and sized to four
grid rows. The command is idempotent: rerunning it updates every existing stage
dashboard to the same layout and creates only the missing dashboards. It uses
the WebSocket API because HA has no REST endpoint for
`lovelace/dashboards/create`.

### A dashboard about an integration, not about a growspace

`custom:growspace-tc-card` is the other host of the tissue-culture view — the
first is the Growspace Manager card's overflow dialog — and it is not a
Growspace Manager card pointed at a growspace. It takes no options, is bound to
nothing, and renders an empty page rather than an error where Growspace Manager
TC is not installed. Nothing about a capability profile describes that, so it
cannot be derived from one: `INTEGRATION_DASHBOARDS` in `e2e/entity_coverage.py`
declares it outright, saying which card it hosts, which integration has to be
present for the card to show anything, and what the dashboard is for. The
declaration travels to the card in the generated manifest as
`integration_dashboards`.

Provision creates one dashboard per declaration at `/e2e-<slug>/0` — today
`/e2e-tc/0` — and writes it into `.env.test` as `TEST_TC_DASHBOARD_PATH`, the
same key shape every profile dashboard's path uses. The view is a **panel**
rather than a sections grid: the card is the whole subject of its dashboard, so
"one card and nothing else" is the view type rather than a tile size. Preflight
holds it to exactly that — the dashboard exists, and carries one card of the
declared type and no other.

Provisioning is unconditional. Whether TC is installed is the spec's business,
not the frame's, and a dashboard that only appeared on instances that happened
to have TC would hide precisely the gap this dashboard exists to expose. It is
therefore not part of the browser bootstrap either, which waits on
`growspace-manager-card`.

## Vision V1 aggregate acceptance

After provisioning, one command proves the simulated Vision V1 aggregate
through the production native App image, public integration boundaries,
durable evidence store and real card bundle:

```bash
./scripts/e2e vision
```

The run replaces only the dedicated **E2E Vision** growspace's evidence
history. It seeds the 30-sample Baseline Bucket through the real App and
integration comparison/fusion implementations, verifies normal and material
scene-change outcomes plus optional explainer reports, and runs one local-only
manual checkup. It then drives Home Assistant's real minute scheduler once with
the reference frames and three times with generated uniformly-dark frames. The
last three runs must be rejected by the Frame Quality Gate and activate one
Capture Continuity Break per camera.

Finally it restores the reference frames and original schedule, restarts Home
Assistant, verifies the evidence and continuity alerts survived, and opens the
card's Vision evidence view in Playwright. Raw JSON evidence and a screenshot
are written to the ignored `artifacts/vision-v1-acceptance/<timestamp>/`
directory. The JSON also records direct native-amd64 analyze latency and the
App container's host-cgroup peak memory before the restart resets that counter.

The acceptance is intentionally bounded to generated scenes and the local
amd64 development host. It does not claim physical-camera image quality or ARM
hardware performance. The first recorded result and exact scope are in
[`acceptance/vision-v1-simulated.md`](acceptance/vision-v1-simulated.md).

## Full rebuild from scratch

```bash
cd ~/dev/growspace_manager_workspace
./scripts/e2e provision
```

`.env.test` holds a long-lived token — it is gitignored and chmod 600. Never
commit it.

## Status

The authoritative status is the live verdict from `./scripts/e2e preflight`.
Run `./scripts/e2e smoke` for focused capability coverage or
`./scripts/e2e full` for every existing Playwright spec. Run
`./scripts/e2e vision` for the destructive, dedicated-profile Vision V1
aggregate acceptance described above.

Full-suite run, 2026-08-22 (37 tests, 41.3 min): **17 passed, 18 failed,
2 flaky.** The dialog cause below is fixed; the remaining failures are the
three unrelated groups in "Full-suite breakdown".

### Two setup traps worth remembering

**The Lovelace resource must be registered over websocket.** A `resources:`
block under `lovelace:` is only honoured in YAML mode. This instance runs
`mode: storage`, where the block is silently ignored — the card JS never loads
and every navigating spec times out against an empty page with no error to
explain it. `gen-e2e-dashboards.cjs` handles this.

**The card config key is `default_growspace`, not `growspace_id`.** An
unrecognised key is ignored and the card auto-selects an arbitrary growspace, so
the dashboard renders fine while showing the *wrong* space — the "E2E VWC Veg"
dashboard displayed the Dry growspace. Silent and easy to miss.

With both fixed, the card renders the right growspace and displays the simulated
readings (temperature 24 °C, humidity 57.5 %, VPD 1.1 kPa, CO2 800 ppm — the
generated midpoints).

### Solved: no dialog could open — HA's service worker reloaded the page

Every dialog spec failed the same way:

```
expect(locator('config-dialog ha-dialog')).toHaveAttribute('open', '')
  element(s) not found, timeout 5000ms
```

That reads like the dialog never opened. It did. Polling the card's store every
200 ms after the click shows it open and then destroyed:

```
[poll  400ms] {"type":"CONFIG","portal":true,  "hostDefined":true}
[poll 2600ms] {"type":"CONFIG","portal":true,  "hostDefined":true}
[poll 2800ms] {"n":0}                       ← document gone
[poll 3000ms] {"type":"NONE", "portal":false, "hostDefined":false}
```

The HA frontend registers a **service worker** and calls `location.reload()` the
moment it takes control (`controllerchange`). Every Playwright context starts
with an empty SW registry, so the reload fires ~2 s into each test. Because
`growspace-manager-card` portals dialogs into `document.body`, the reload
destroys the portal *and* resets the global `activeDialog$` atom to `NONE`.

Fix: `serviceWorkers: 'block'` in `tests/e2e/playwright.config.ts`. Nothing under
test depends on the SW. `vwc-strategy` went 3 failed → **3 passed in 22 s, no
retries**.

Two earlier hypotheses were both wrong and worth not re-running: it is not a
lazy-load 404 (all 17 chunks serve 200), and it is not the 5 s expect timeout
being too short for the 351 KB code-split chunk (the dialog mounts in ~400 ms).

> **A stale `dist/` will masquerade as this.** The bundle being served was
> v1.0.31-alpha.1 while `package.json` said 1.1.6, and it shipped an unbundled
> bare specifier — `Failed to resolve module specifier "qrcode-generator"` —
> which broke the dialog-host chunk outright. Rollup emitted **no warning**. A
> fresh `rollup -c` bundles it correctly. Since `clean-dist` does
> `rmSync('dist')`, rebuilding also recreates the directory, so it needs
> `./scripts/ha dev restart` or Docker keeps serving the deleted inode.

All root-level e2e commands now run a bundle preflight before Playwright. The build
contains a hash of runtime source/build inputs plus a unique build ID; the preflight
compares both with the bundle served by HA. `npm run test:e2e` rebuilds, recreates HA
with the calling checkout's `dist/` mounted, waits for the exact build to be served,
then starts the suite. Direct `test:ha`, headed, and debug runs fail fast with the
required build/restart action when either side is stale.

### Full-suite breakdown

The 18 remaining failures are three groups, none of them the dialog layer:

**14 — the legacy dashboard path does not exist.** `TEST_DASHBOARD_PATH` is
`/dashboard-tesat/0`, but `gen-e2e-dashboards.cjs` only creates the eight
`e2e-*` dashboards. Every spec still on `testContext.dashboardPath` navigates to
a 404 and times out waiting for the card: `smoke` (4), `setup-dialogs` (4),
`plant-actions` (3), `insights-dialogs` (3). Either point that variable at
`e2e-veg`, or migrate those specs to a stage-specific path.

**2 — the tank sits under the irrigation cutoff.** `vwc-day-cycle` veg P1/P2
waited 90 s for a pump that never fired, because the coordinator was refusing to
run it:

```
Irrigation skipped — tank 'Tank' is low (29.0% < 30.0%)
```

A VWC growspace's tank is an `input_number`, not one of the generated sine
waves, so it holds whatever was last written to it. The regression had two
causes:

- The generated helpers used to start at 29 %, one point below the default
  30 % warning threshold. They now use realistic 0–100 % limits and start at
  80 %, so a clean HA restart is immediately safe for Crop Steering.
- The suite's own tank guard test drains it to 15 % and nothing ever put it
  back, so every pump test that ran after it was skipped too.

The generated default and the spec now reinforce each other: `beforeEach` fills
the tank and asserts the fill landed, and the pump waits re-check the level on
every poll, so a low tank fails immediately naming the cause instead of after
90 s of nothing.

**2 — genuine test timeouts.** `add-plant-dialog` (30 s) and
`plant-watering-round-trip` (45 s) both get *past* dialog-open and die while
filling a field or clicking a button, so they are slow rather than blocked.

`vwc-day-cycle` is pure-API — it never navigates a browser — so none of its
results are affected by the service-worker change.

### The two "flaky" tests

`P2 — maintenance shot fires after target reached` (veg and flower) failed on
the first attempt and passed on retry:

```
Entity switch.sim_e2e_vwc_flower_irrigation_pump expected "on" but got "off" after 90000ms
```

This was first written up as a marginal timeout — the 90 s window being tight
against the coordinator's polling interval — with "raise the timeout" as the
fix. That diagnosis was wrong. The pump is not late; the coordinator is
declining to run it, for the low-tank reason above. No timeout is long enough
for a shot that is being skipped. It is not the simulation either: VWC
growspaces read `input_number` helpers the spec sets directly, so none of their
values come from the generated sine waves.

A test that depends on tank state it never establishes passes or fails on
whatever the instance happens to be holding, which is what made these read as
flaky rather than broken. `vwc-day-cycle` now sets the tank in `beforeEach` and
fails fast with the cause when it is low — see the group above.

**The second cause: the shot window was too short.** With the tank fix alone,
veg `P2 — maintenance shot` still failed in a full run and still passed on its
own. Not the tank — the failure said `tank at 80%, cutoff 30%`. A P2 maintenance
shot is **three ticks** away from "VWC is at target", and 90 s covers two:

```
10:20:42  reached target VWC 65.0%. Switching to P2      no shot — by design
10:21:42  VWC (61.0%) dropped below maintenance trigger  shot withheld
          transitioned from P1 to P2
10:22:42  same decision                                  shot fires
```

The middle tick is withheld by the [[Infiltration Gate]] —
`sensor.e2e_<slug>_crop_steering_score` reports `suppressed_by: "infiltrating"`.
The spec manufactures that signal itself: it raises VWC ~20 points within
seconds of the preceding P1 test's shot, which is indistinguishable from the
substrate still absorbing it. The gate is behaving correctly. It also explains
the isolation pass — the coordinator skips both the cooldown and the gate when
there is no previous shot to measure against.

Fixed in Venosta-web/lovelace-growspace-manager-card#714: the window is now four
ticks (the ceiling implied by `INFILTRATION_BACKSTOP_INTERVALS = 3`) and pump
failures carry the coordinator's own account of itself — phase, `suppressed_by`,
infiltration state, last shot.

### Runtime

The suite is slow — ~22 min for one spec — because it waits on real coordinator
cycles. Run individual specs while iterating:

```bash
npm run test:ha -- vwc-day-cycle
```
