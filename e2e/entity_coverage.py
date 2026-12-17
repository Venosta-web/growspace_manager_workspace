"""Single source of truth for Growspace Manager E2E entity coverage.

The declarations in this module are the seam shared by four consumers:

* the Home Assistant package generator;
* the card's growspace setup fixture;
* drift validation; and
* the coverage table in ``docs/E2E.md``.

Later simulator tickets should activate their pre-declared assignments here and
add their renderer, rather than introducing another entity inventory.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

DOCS_BEGIN = "<!-- BEGIN GENERATED E2E ENTITY COVERAGE -->"
DOCS_END = "<!-- END GENERATED E2E ENTITY COVERAGE -->"
CARD_MANIFEST = Path("tests/e2e/fixtures/e2e-entity-coverage.generated.json")
HA_PACKAGE = Path("ha-dev/packages/e2e_simulated_sensors.yaml")
DOCS_FILE = Path("docs/E2E.md")
# The naming convention the card's focused specs address their growspace by.
E2E_NAME_PREFIX = "E2E "
LOCAL_FILE_CAMERA = "local_file_camera"
TEMPLATE_WEATHER = "template_weather"

SOURCE_AIR_NEUTRAL_TEMPERATURE = 24
SOURCE_AIR_NEUTRAL_HUMIDITY = 60
OUTDOOR_NEUTRAL_TEMPERATURE = 12
OUTDOOR_NEUTRAL_HUMIDITY = 85


class Status(StrEnum):
    """Delivery state of a profile assignment."""

    COVERED = "covered"
    PLANNED = "planned"


class Behavior(StrEnum):
    """Whether a test may directly change the exposed entity's state."""

    READ_ONLY = "read-only"
    CONTROLLABLE = "controllable"


@dataclass(frozen=True)
class ProfileInstance:
    """One growspace (or global fixture) owned by a capability profile."""

    slug: str
    name: str
    plant_stage_field: str | None = None
    stage_days_ago: int = 0
    vwc_strategy: dict[str, int | float] | None = None
    service_defaults: dict[str, dict[str, Any]] | None = None


@dataclass(frozen=True)
class CapabilityProfile:
    """A coherent E2E capability shape and the instances that exercise it."""

    id: str
    description: str
    instances: tuple[ProfileInstance, ...]
    delivery_ticket: int | None = None


@dataclass(frozen=True)
class IntegrationDashboard:
    """A dashboard about an integration being installed, not about a growspace.

    Every capability profile owns a growspace, and its dashboard is that
    growspace: the Growspace Manager card pinned to one ``default_growspace``,
    named after the capabilities the profile carries. A card that takes no
    options at all has none of that to be derived from — nothing points it at a
    growspace, and it renders an empty page rather than an error where its
    integration is absent. So what such a dashboard is *for* has to be stated
    here rather than read back out of a profile.
    """

    slug: str
    title: str
    card: str
    integration: str
    purpose: str


@dataclass(frozen=True)
class Cardinality:
    """Allowed number of entities for a role in one profile instance."""

    minimum: int
    maximum: int | None
    label: str


EXACTLY_ONE = Cardinality(1, 1, "exactly one")
ONE_OR_MORE = Cardinality(1, None, "one or more")


@dataclass(frozen=True)
class SetupReference:
    """Where setup sends an entity ID and what payload shape it uses."""

    service: str
    field: str
    shape: str = "scalar"
    member: str | None = None
    volume_liters: int | None = None


@dataclass(frozen=True)
class RegistryMetadata:
    """Frontend entity/device-registry identity required by a simulated role."""

    platform: str
    translation_key: str
    device_key_rule: str
    device_name: str


@dataclass(frozen=True)
class Assignment:
    """A role's concrete simulated entity family in one capability profile."""

    profile: str
    entity_id_rule: str
    domain: str
    behavior: Behavior
    status: Status
    count: int = 1
    delivery_ticket: int | None = None
    generator: str | None = None
    setup: SetupReference | None = None
    registry: RegistryMetadata | None = None


@dataclass(frozen=True)
class Simulation:
    """Numeric metadata used by current telemetry renderers."""

    suffix: str
    unit: str
    device_class: str | None
    state_class: str
    low: int | float
    high: int | float
    period_seconds: int
    control_minimum: int | float | None = None
    control_maximum: int | float | None = None
    control_step: int | float | None = None
    control_initial: int | float | None = None


@dataclass(frozen=True)
class CoverageRole:
    """One supported integration/card entity role."""

    id: str
    category: str
    description: str
    cardinality: Cardinality
    assignments: tuple[Assignment, ...]
    simulation: Simulation | None = None


VWC_STRATEGY = {
    "target_vwc_percent": 65,
    "maintenance_dryback_percent": 3,
    "p0_duration_minutes": 60,
    "p2_stop_before_lights_off_minutes": 120,
    "shot_duration_seconds": 10,
    "shot_interval_minutes": 15,
}

LIGHTING_SERVICE_DEFAULTS: dict[str, dict[str, Any]] = {
    "configure_environment": {
        "growlight_config": {
            "enabled": True,
            "power": 65,
            "sunrise_enabled": False,
            "sunrise_minutes": 0,
        }
    },
    "set_irrigation_strategy": {
        "enabled": True,
        "auto_light_tracking": True,
        # A local wall-clock anchor is stable across restarts and does not bake
        # the generator host's UTC offset into the fixture.
        "lights_on_time": "06:00:00",
    },
}

CLIMATE_SERVICE_DEFAULTS: dict[str, dict[str, Any]] = {
    "configure_environment": {
        "control_humidifier": True,
        "humidifier_thresholds": {
            "flower_early": {
                "day": {"on": 1.3, "off": 1.1},
                "night": {"on": 1.3, "off": 1.1},
            }
        },
        "control_dehumidifier": True,
        "dehumidifier_thresholds": {
            "flower_early": {
                "day": {"on": 0.8, "off": 1.0},
                "night": {"on": 0.8, "off": 1.0},
            }
        },
    },
    "configure_circulation_fan": {
        "enabled": True,
        "regulation_mode": "vpd",
        "min_speed": 20,
        "max_speed": 80,
        "vpd_target": 1.1,
        "vpd_tolerance": 0.1,
        "humidity_target": 60,
        "humidity_tolerance": 5,
        "temperature_target": 25,
        "temperature_tolerance": 2,
        "critical_temp_low": None,
        "critical_temp_high": None,
        "critical_temp_hysteresis": 1,
        "wind_enabled": False,
        "wind_period_seconds": 60,
        "wind_amplitude_pct": 10,
    },
    "configure_exhaust_fan": {
        "enabled": True,
        "min_speed": 20,
        "max_speed": 80,
        "temperature_target": 25,
        "temperature_tolerance": 2,
        "humidity_target": 60,
        "humidity_tolerance": 5,
        "vpd_target": 1.1,
        "vpd_tolerance": 0.1,
        "critical_temp_low": None,
        # Gives the E2E source-air scenarios a real safety override to exercise.
        "critical_temp_high": 32,
        "critical_temp_hysteresis": 1,
    },
    "set_humidifier_control": {"enabled": True},
    "set_dehumidifier_control": {"enabled": True},
}

VISION_SERVICE_DEFAULTS: dict[str, dict[str, Any]] = {
    "configure_environment": {"snapshot_interval_hours": 6},
    "update_vision_checkup_config": {
        "enabled": True,
        "early_check_offset_minutes": 45,
        "mid_check_hours": 6,
        "late_check_offset_minutes": 45,
    },
}

# Every controller a growspace can run, at the tuning the focused climate and
# lighting profiles are already tested against. A profile that owns the whole
# device set takes this rather than restating either half.
CLIMATE_AND_LIGHTING_SERVICE_DEFAULTS: dict[str, dict[str, Any]] = {
    **CLIMATE_SERVICE_DEFAULTS,
    **LIGHTING_SERVICE_DEFAULTS,
    "configure_environment": {
        **CLIMATE_SERVICE_DEFAULTS["configure_environment"],
        **LIGHTING_SERVICE_DEFAULTS["configure_environment"],
    },
}

# The demo tent is the one growspace with two irrigation zones, once
# `scripts/seed-calibration` has split it. From then on GSM refuses a write to
# anything a zone owns — its probes, its steering — that does not name the zone,
# so these do, and a setup rerun still lands. `default` is the implicit zone's
# fixed ID, which a growspace with a single zone answers to as well.
DEMO_SERVICE_DEFAULTS: dict[str, dict[str, Any]] = {
    **CLIMATE_AND_LIGHTING_SERVICE_DEFAULTS,
    "configure_environment": {
        **CLIMATE_AND_LIGHTING_SERVICE_DEFAULTS["configure_environment"],
        "zone_id": "default",
    },
    "set_irrigation_strategy": {
        **CLIMATE_AND_LIGHTING_SERVICE_DEFAULTS["set_irrigation_strategy"],
        "zone_id": "default",
    },
}

PROFILES: tuple[CapabilityProfile, ...] = (
    CapabilityProfile(
        "stage",
        "Existing continuously simulated stage growspaces",
        (
            ProfileInstance("veg", "E2E Veg", "veg_start"),
            ProfileInstance("clone", "E2E Clone", "clone_start"),
            ProfileInstance("mother", "E2E Mother", "mother_start"),
            ProfileInstance("flower", "E2E Flower", "flower_start"),
            ProfileInstance("dry", "E2E Dry", "dry_start"),
            ProfileInstance("cure", "E2E Cure", "cure_start"),
        ),
    ),
    CapabilityProfile(
        "vwc",
        "Existing writable VWC Crop Steering growspaces",
        (
            ProfileInstance(
                "vwc_veg", "E2E VWC Veg", "veg_start", 15, dict(VWC_STRATEGY)
            ),
            ProfileInstance(
                "vwc_flower",
                "E2E VWC Flower",
                "flower_start",
                40,
                {
                    **VWC_STRATEGY,
                    "target_vwc_percent": 55,
                    "maintenance_dryback_percent": 5,
                },
            ),
        ),
    ),
    CapabilityProfile(
        "telemetry_multi",
        "Multi-sensor environmental aggregation",
        (ProfileInstance("telemetry_multi", "E2E Telemetry Multi", "veg_start"),),
        18,
    ),
    CapabilityProfile(
        "irrigation_monitored",
        "Pump-measured irrigation with flow and drain monitoring",
        (
            ProfileInstance(
                "irrigation_monitored", "E2E Irrigation Monitored", "veg_start"
            ),
        ),
    ),
    CapabilityProfile(
        "irrigation_tanks",
        "Tank-derived water tracking with multiple tanks",
        (ProfileInstance("irrigation_tanks", "E2E Irrigation Tanks", "veg_start"),),
    ),
    CapabilityProfile(
        "lighting",
        "Light-cycle sensing and plain grow-light control",
        (
            ProfileInstance(
                "lighting",
                "E2E Lighting",
                "flower_start",
                service_defaults=LIGHTING_SERVICE_DEFAULTS,
            ),
        ),
    ),
    CapabilityProfile(
        "climate_plain",
        "Plain Home Assistant climate actuator forms",
        (
            ProfileInstance(
                "climate_plain",
                "E2E Climate Plain",
                "flower_start",
                service_defaults=CLIMATE_SERVICE_DEFAULTS,
            ),
        ),
        21,
    ),
    CapabilityProfile(
        "ac_infinity",
        "Faithful AC Infinity actuator and grow-light port bundles",
        (
            ProfileInstance(
                "ac_infinity",
                "E2E AC Infinity",
                "flower_start",
                service_defaults=CLIMATE_AND_LIGHTING_SERVICE_DEFAULTS,
            ),
        ),
        20,
    ),
    CapabilityProfile(
        "vision",
        "Multi-camera snapshots and Vision Checkup scheduling",
        (
            ProfileInstance(
                "vision",
                "E2E Vision",
                "flower_start",
                service_defaults=VISION_SERVICE_DEFAULTS,
            ),
        ),
        22,
    ),
    CapabilityProfile(
        "source_air",
        "Install-wide source-air and outdoor-condition fixtures",
        (ProfileInstance("source_air", "E2E Source Air"),),
        23,
    ),
    CapabilityProfile(
        "demo",
        "The hand-made demo growspace, on equipment of its own",
        (
            ProfileInstance(
                "demo",
                # The growspace this profile adopts already exists and keeps its
                # name; nothing derives an entity ID from it any more.
                "Demo Tent",
                "flower_start",
                # Far enough into flower that the stage reads as established
                # rather than as something a demo just started.
                40,
                service_defaults=DEMO_SERVICE_DEFAULTS,
            ),
        ),
        169,
    ),
)

# Dashboards that exist because an integration is installed, not because a
# growspace has capabilities. The tissue-culture view has two hosts — the
# Growspace Manager card's overflow dialog and the standalone TC card — and only
# the first was ever provisioned, so every spec exercised the host that happened
# to work and a gap in the other one went unseen. This is the frame the second
# host was missing.
INTEGRATION_DASHBOARDS: tuple[IntegrationDashboard, ...] = (
    IntegrationDashboard(
        "tc",
        "E2E Tissue Culture",
        "custom:growspace-tc-card",
        "growspace_manager_tc",
        "The standalone host of the tissue-culture view. The card takes no "
        "options, is pinned to no growspace, and reads the whole bench from "
        "Growspace Manager TC — so this dashboard exists to prove that host "
        "renders, and renders nothing at all when TC is not installed.",
    ),
)


# The install-wide fixture profile owns no growspace and therefore no dashboard.
GLOBAL_FIXTURE_PROFILE = "source_air"

# Every profile that owns a growspace, and so a dashboard a demo walks through.
# A telemetry category reaches all of them unless a profile owns a faithful
# variant of that reading or the category would misrepresent its hardware.
DASHBOARD_PROFILES: tuple[str, ...] = tuple(
    profile.id for profile in PROFILES if profile.id != GLOBAL_FIXTURE_PROFILE
)

# ``telemetry_multi`` is excluded from every generic telemetry family: its
# readings are mirrored sensors declared by ``include_multi``, and a second
# generic family would give it two entities for one category.
MIRROR_PROFILE = "telemetry_multi"

# Profiles that own irrigation hardware. An EC probe, a pH meter, a flow meter
# or a tank belongs to a growspace that actually waters; a climate, lighting or
# vision profile gets the environmental readings and no plumbing it does not
# have.
IRRIGATING_PROFILES: tuple[str, ...] = (
    "stage",
    "vwc",
    "irrigation_monitored",
    "irrigation_tanks",
)


def _setup(
    field: str, shape: str = "scalar", *, volume_liters: int | None = None
) -> SetupReference:
    return SetupReference(
        "configure_environment", field, shape, volume_liters=volume_liters
    )


# A mirrored sensor is a real ``sensor.*`` entity — so it carries a unit, a
# device class and a state class, and is therefore selectable, recordable and
# formattable like production hardware — whose value a test can still drive,
# because it reads a writable ``input_number``. The gate below decides which of
# the two it shows.
MIRROR_SENSOR = "mirror_sensor"
MANUAL_GATE_ROLE = "simulation.manual_telemetry"

# A simulated device makes the same bargain one step further out: the entity a
# growspace is actually configured with free-runs on a waveform, and writing it
# — through its own ``set_value`` / ``turn_on`` — pins it to what was written.
#
# The gate is per *device* rather than per growspace, unlike the telemetry gate.
# A test pins a growspace's readings together, but devices are written one at a
# time: a shared gate would freeze the other four at whatever their unwritten
# backing held the moment one of them was touched.
SIMULATED_NUMBER = "simulated_number"
SIMULATED_SWITCH = "simulated_switch"
EQUIPMENT_LEVEL_INPUT = "equipment_level_input"
# A cumulative water meter shows its backing input and nothing else. It has no
# waveform to fall back to, unlike a mirrored sensor: whatever a meter reads
# outside a shot is Unattributed Flow (GSM ADR-0064), so one that moved on its
# own would report a leak nobody seeded.
INPUT_METER = "input_meter"
EQUIPMENT_GATE_ROLE = "simulation.manual_equipment"

# The Fan Entity Mode range: the backend's ``NumberDriver`` maps a controller's
# 0-100 demand onto it, and the card fixes its device axis to it.
EQUIPMENT_SPEED_MINIMUM = 0
EQUIPMENT_SPEED_MAXIMUM = 10


def equipment_gate_entity_id(device_entity_id: str) -> str:
    """Return the gate that pins one simulated device to what last wrote it.

    One rule, used both to declare the gate and to render the templates that
    read and set it, so the two can never name different entities. It takes a
    naming *rule* as readily as a concrete ID.
    """

    return f"input_boolean.{device_entity_id.split('.', 1)[1]}_manual"


def equipment_level_entity_id(device_entity_id: str) -> str:
    """Return the written speed behind one simulated 0-10 device."""

    return f"input_number.{device_entity_id.split('.', 1)[1]}_level"


def equipment_state_entity_id(device_entity_id: str) -> str:
    """Return the written on/off state behind one simulated binary device."""

    return f"input_boolean.{device_entity_id.split('.', 1)[1]}"


def mirror_backing_entity_id(sensor_entity_id: str) -> str:
    """Return the writable input backing a mirrored telemetry sensor.

    One rule, applied both to declare the backing role and to render the
    template that reads it, so the two can never name different entities. It
    takes a naming *rule* as readily as a concrete ID.
    """

    return f"input_number.sim_{sensor_entity_id.split('.', 1)[1]}"


def _covered_telemetry_assignments(
    suffix: str,
    field_name: str,
    shape: str,
    *,
    profiles: tuple[str, ...],
    writable_profiles: tuple[str, ...] = (),
) -> tuple[Assignment, ...]:
    """Give each listed profile this category's simulated entity family.

    A reading is a free-running ``waveform`` sensor unless the profile is listed
    in ``writable_profiles`` — the profiles whose *tests* drive that category and
    therefore need a writable ``input_number`` instead. A demo dashboard reads
    the difference directly: a waveform draws a moving graph on its own, and a
    writable input holds whatever last wrote it.
    """

    assignments: tuple[Assignment, ...] = ()
    for profile in profiles:
        if profile in writable_profiles:
            assignments += (
                Assignment(
                    profile,
                    f"input_number.e2e_{{slug}}_{suffix}",
                    "input_number",
                    Behavior.CONTROLLABLE,
                    Status.COVERED,
                    generator="input_number",
                    setup=_setup(field_name, shape),
                ),
            )
            continue
        assignments += (
            Assignment(
                profile,
                f"sensor.e2e_{{slug}}_{suffix}",
                "sensor",
                Behavior.READ_ONLY,
                Status.COVERED,
                generator="waveform",
                setup=_setup(field_name, shape),
            ),
        )
    return assignments


def _telemetry_role(
    *,
    role_id: str,
    suffix: str,
    description: str,
    field_name: str,
    shape: str,
    unit: str,
    device_class: str | None,
    low: int | float,
    high: int | float,
    period_seconds: int,
    state_class: str = "measurement",
    multi_count: int = 1,
    category: str = "environment",
    extra_assignments: tuple[Assignment, ...] = (),
    cardinality: Cardinality | None = None,
    control_minimum: int | float | None = None,
    control_maximum: int | float | None = None,
    control_step: int | float | None = None,
    control_initial: int | float | None = None,
    writable_profiles: tuple[str, ...] = (),
    exclude_profiles: tuple[str, ...] = (),
    include_multi: bool = True,
) -> CoverageRole:
    multi_assignments: tuple[Assignment, ...] = ()
    if include_multi:
        multi_assignments = (
            Assignment(
                "telemetry_multi",
                f"sensor.e2e_{{slug}}_{suffix}{{ordinal_suffix}}",
                "sensor",
                Behavior.READ_ONLY,
                Status.COVERED,
                count=multi_count,
                generator=MIRROR_SENSOR,
                setup=_setup(
                    # A category with several sensors is addressed through its
                    # canonical plural field; a genuinely singular one keeps its
                    # scalar spelling, because the backend has no plural for it.
                    field_name
                    if shape != "scalar" or multi_count == 1
                    else f"{field_name}s",
                    "list" if multi_count > 1 else shape,
                ),
            ),
        )
    # A profile that already declares a faithful entity for this category keeps
    # it; the generic family fills every remaining dashboard, so no growspace is
    # left without the reading and none ends up with two of them.
    claimed = {assignment.profile for assignment in extra_assignments}
    reachable = IRRIGATING_PROFILES if category == "irrigation" else DASHBOARD_PROFILES
    generic_profiles = tuple(
        profile
        for profile in reachable
        if profile != MIRROR_PROFILE
        and profile not in claimed
        and profile not in exclude_profiles
    )
    assignments = (
        _covered_telemetry_assignments(
            suffix,
            field_name,
            shape,
            profiles=generic_profiles,
            writable_profiles=writable_profiles,
        )
        + multi_assignments
        + extra_assignments
    )
    return CoverageRole(
        role_id,
        category,
        description,
        cardinality
        or (ONE_OR_MORE if multi_count > 1 or shape == "list" else EXACTLY_ONE),
        assignments,
        Simulation(
            suffix,
            unit,
            device_class,
            state_class,
            low,
            high,
            period_seconds,
            control_minimum,
            control_maximum,
            control_step,
            control_initial,
        ),
    )


def _planned(
    profile: str,
    rule: str,
    domain: str,
    ticket: int,
    setup: SetupReference | None,
    *,
    count: int = 1,
    behavior: Behavior = Behavior.CONTROLLABLE,
) -> Assignment:
    return Assignment(
        profile,
        rule,
        domain,
        behavior,
        Status.PLANNED,
        count=count,
        delivery_ticket=ticket,
        setup=setup,
    )


# What the demo tent's supply meter says it is. Shared by the sensor and the
# input behind it, so the two cannot disagree about a unit.
WATER_METER = Simulation("water_meter", "L", "water", "total_increasing", 0, 12, 86400)

ROLES: tuple[CoverageRole, ...] = (
    _telemetry_role(
        role_id="environment.temperature",
        suffix="temperature",
        description="Canopy air temperature",
        field_name="temperature_sensor",
        shape="scalar",
        unit="°C",
        device_class="temperature",
        low=20.0,
        high=28.0,
        period_seconds=3600,
        multi_count=2,
        extra_assignments=(
            Assignment(
                "climate_plain",
                "input_number.e2e_{slug}_temperature",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("temperature_sensors", "list"),
            ),
            Assignment(
                "ac_infinity",
                "input_number.e2e_{slug}_temperature",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("temperature_sensors", "list"),
            ),
        ),
    ),
    _telemetry_role(
        role_id="environment.humidity",
        suffix="humidity",
        description="Canopy relative humidity",
        field_name="humidity_sensor",
        shape="scalar",
        unit="%",
        device_class="humidity",
        low=45.0,
        high=70.0,
        period_seconds=5400,
        multi_count=2,
        extra_assignments=(
            Assignment(
                "climate_plain",
                "input_number.e2e_{slug}_humidity",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("humidity_sensors", "list"),
            ),
            Assignment(
                "ac_infinity",
                "input_number.e2e_{slug}_humidity",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("humidity_sensors", "list"),
            ),
        ),
    ),
    _telemetry_role(
        role_id="environment.vpd",
        suffix="vpd",
        description="Canopy vapor pressure deficit",
        field_name="vpd_sensor",
        shape="scalar",
        unit="kPa",
        device_class=None,
        low=0.8,
        high=1.4,
        period_seconds=3600,
        multi_count=2,
        extra_assignments=(
            Assignment(
                "climate_plain",
                "input_number.e2e_{slug}_vpd",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("vpd_sensors", "list"),
            ),
            Assignment(
                "ac_infinity",
                "input_number.e2e_{slug}_vpd",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("vpd_sensors", "list"),
            ),
        ),
    ),
    _telemetry_role(
        role_id="environment.co2",
        suffix="co2",
        description="Carbon dioxide concentration",
        field_name="co2_sensor",
        shape="scalar",
        unit="ppm",
        device_class="carbon_dioxide",
        low=400,
        high=1200,
        period_seconds=1800,
    ),
    _telemetry_role(
        role_id="irrigation.feed_ec",
        suffix="feed_ec",
        description="Feed electrical conductivity",
        field_name="feed_ec_sensors",
        shape="list",
        unit="mS/cm",
        device_class=None,
        low=1.6,
        high=2.4,
        period_seconds=7200,
        category="irrigation",
    ),
    _telemetry_role(
        role_id="irrigation.bulk_ec",
        suffix="bulk_ec",
        description="Bulk substrate electrical conductivity",
        field_name="bulk_ec_sensors",
        shape="list",
        unit="mS/cm",
        device_class=None,
        low=1.0,
        high=3.0,
        period_seconds=7200,
        category="irrigation",
    ),
    _telemetry_role(
        role_id="irrigation.pore_ec",
        suffix="pore_ec",
        description="Pore water electrical conductivity",
        field_name="pore_ec_sensors",
        shape="list",
        unit="mS/cm",
        device_class=None,
        low=1.2,
        high=3.4,
        period_seconds=7200,
        category="irrigation",
    ),
    _telemetry_role(
        role_id="irrigation.runoff_ec",
        suffix="runoff_ec",
        description="Runoff electrical conductivity",
        field_name="runoff_ec_sensors",
        shape="list",
        unit="mS/cm",
        device_class=None,
        low=1.4,
        high=3.0,
        period_seconds=7200,
        category="irrigation",
    ),
    _telemetry_role(
        role_id="irrigation.ph",
        suffix="ph",
        description="Nutrient solution pH",
        field_name="ph_sensors",
        shape="list",
        unit="pH",
        device_class=None,
        low=5.6,
        high=6.4,
        period_seconds=9000,
        category="irrigation",
    ),
    _telemetry_role(
        role_id="environment.substrate_temperature",
        suffix="substrate_temperature",
        description="Substrate temperature",
        field_name="substrate_temperature_sensors",
        shape="list",
        unit="°C",
        device_class="temperature",
        low=18.0,
        high=24.0,
        period_seconds=5400,
        # A second probe here is what gives the card's own aggregation core a
        # plural category to average on live data — the hero metrics take a
        # different path and expose no per-sensor readings.
        multi_count=2,
    ),
    _telemetry_role(
        role_id="environment.substrate_moisture",
        suffix="substrate_moisture",
        description="Soil moisture / VWC",
        field_name="soil_moisture_sensor",
        shape="scalar",
        unit="%",
        device_class="moisture",
        low=35.0,
        high=70.0,
        period_seconds=2700,
        # Crop Steering is driven by writing this reading, so a VWC growspace
        # keeps a writable input where every other dashboard gets a waveform.
        writable_profiles=("vwc",),
        # Commissioning needs a real sensor whose reports can be paused while
        # its last reading stays pinned. The monitored irrigation profile owns
        # both that sensor and a separate pump/drain pair.
        extra_assignments=(
            Assignment(
                "irrigation_monitored",
                "sensor.e2e_{slug}_substrate_moisture",
                "sensor",
                Behavior.READ_ONLY,
                Status.COVERED,
                generator=MIRROR_SENSOR,
                setup=_setup("soil_moisture_sensor"),
            ),
        ),
    ),
    _telemetry_role(
        role_id="environment.power",
        suffix="power",
        description="Equipment power",
        field_name="power_sensors",
        shape="list",
        unit="W",
        device_class="power",
        low=40.0,
        high=600.0,
        period_seconds=3600,
    ),
    _telemetry_role(
        role_id="environment.energy",
        suffix="energy",
        description="Cumulative energy",
        field_name="energy_sensors",
        shape="list",
        unit="kWh",
        device_class="energy",
        low=0.0,
        high=12.0,
        period_seconds=86400,
        state_class="total_increasing",
    ),
    _telemetry_role(
        role_id="irrigation.drain_volume",
        suffix="drain_volume",
        description="Collected drain volume",
        field_name="drain_volume_sensors",
        shape="list",
        unit="L",
        device_class="volume",
        low=0.0,
        high=5.0,
        period_seconds=1800,
        category="irrigation",
        extra_assignments=(
            Assignment(
                "irrigation_monitored",
                "input_number.e2e_{slug}_drain_volume",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("drain_volume_sensors", "list"),
            ),
        ),
        control_minimum=0,
        control_maximum=100,
        control_step=0.1,
        control_initial=0,
        # A VWC growspace steers on substrate moisture and a tank guard, and the
        # tank profile is deliberately pump-only: neither may claim a direct
        # water measurement it does not have.
        exclude_profiles=("vwc", "irrigation_tanks"),
        include_multi=False,
    ),
    _telemetry_role(
        role_id="irrigation.flow",
        suffix="irrigation_flow",
        description="Irrigation flow rate",
        # A placed Flow Meter on the supply (GSM ADR-0064). The backend
        # classifies it from Home Assistant metadata when it is configured, so
        # it must be a sensor whose device class is volume_flow_rate: a bare
        # input_number is refused, and irrigation_flow_sensors is retired.
        field_name="flow_meters",
        shape="flow_meter",
        unit="L/min",
        device_class="volume_flow_rate",
        low=0.0,
        high=2.0,
        period_seconds=900,
        category="irrigation",
        # The monitored profile drives its meter, so it gets a mirrored sensor:
        # classifiable like real hardware, written through its backing input.
        extra_assignments=(
            Assignment(
                "irrigation_monitored",
                "sensor.e2e_{slug}_irrigation_flow",
                "sensor",
                Behavior.READ_ONLY,
                Status.COVERED,
                generator=MIRROR_SENSOR,
                setup=_setup("flow_meters", "flow_meter"),
            ),
        ),
        control_minimum=0,
        control_maximum=10,
        control_step=0.01,
        control_initial=0,
        exclude_profiles=("vwc", "irrigation_tanks"),
        include_multi=False,
    ),
    _telemetry_role(
        role_id="irrigation.tank_level",
        suffix="irrigation_tank",
        description="Irrigation tank level",
        field_name="irrigation_tanks",
        shape="tank_list",
        unit="%",
        device_class=None,
        low=10.0,
        high=100.0,
        period_seconds=10800,
        category="irrigation",
        cardinality=ONE_OR_MORE,
        extra_assignments=(
            Assignment(
                "irrigation_tanks",
                "input_number.e2e_{slug}_irrigation_tank{ordinal_suffix}",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                count=2,
                generator="input_number",
                setup=_setup("irrigation_tanks", "tank_list", volume_liters=50),
            ),
            # Written rather than free-running, so the demo's tank never shows
            # a drop that no seeded day accounts for.
            Assignment(
                "demo",
                "input_number.e2e_{slug}_irrigation_tank",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=_setup("irrigation_tanks", "tank_list", volume_liters=100),
            ),
        ),
        control_minimum=0,
        control_maximum=100,
        control_step=1,
        control_initial=80,
        # The monitored profile measures its water at the pump and owns no tank.
        exclude_profiles=("irrigation_monitored",),
        # A VWC growspace's tank guard is the level its own spec drives.
        writable_profiles=("vwc",),
        include_multi=False,
    ),
    _telemetry_role(
        role_id="environment.light",
        suffix="light",
        description="Environmental light level",
        field_name="light_sensors",
        shape="list",
        # The 0-10 intensity index every Growspace light surface speaks, rather
        # than lux: it is the scale the card fixes its light axis to and the
        # scale an AC Infinity port reports, so one dial reads the same wherever
        # a demo meets it.
        unit="",
        device_class=None,
        low=0,
        high=10,
        # A full day per cycle, so the pair reads as a sunrise/sunset curve and
        # the backend's "numeric light sensor above zero means lights on" rule
        # sees a plausible photoperiod.
        period_seconds=86400,
        multi_count=2,
        category="lighting",
        control_minimum=0,
        control_maximum=10,
        control_step=1,
        # The lighting and demo profiles sense their cycle through a binary
        # light-state sensor; a second, numeric light source would give either
        # of them two answers.
        exclude_profiles=("lighting", "demo"),
    ),
    CoverageRole(
        "irrigation.water_meter",
        "irrigation",
        "Cumulative water meter on the supply",
        EXACTLY_ONE,
        (
            Assignment(
                "demo",
                "sensor.e2e_{slug}_water_meter",
                "sensor",
                Behavior.READ_ONLY,
                Status.COVERED,
                generator=INPUT_METER,
                setup=_setup("flow_meters", "flow_meter"),
            ),
        ),
        WATER_METER,
    ),
    CoverageRole(
        "simulation.water_meter_input",
        "internal",
        "Writable total behind the cumulative water meter",
        EXACTLY_ONE,
        (
            Assignment(
                "demo",
                mirror_backing_entity_id("sensor.e2e_{slug}_water_meter"),
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
            ),
        ),
        WATER_METER,
    ),
    CoverageRole(
        "irrigation.zone_valve",
        "irrigation",
        "Valve opened to water one irrigation zone",
        ONE_OR_MORE,
        (
            # No setup reference: a zone is layout, created by a revision-guarded
            # service no profile payload can carry. `scripts/seed-calibration`
            # splits the tent and gives each zone one of these.
            Assignment(
                "demo",
                "switch.sim_e2e_{slug}_zone_valve{ordinal_suffix}",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                count=2,
                generator="template_switch",
            ),
        ),
    ),
    CoverageRole(
        "simulation.zone_valve_state",
        "internal",
        "Persistent backing state for a zone valve",
        ONE_OR_MORE,
        (
            Assignment(
                "demo",
                "input_boolean.sim_e2e_{slug}_zone_valve{ordinal_suffix}",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                count=2,
                generator="input_boolean",
            ),
        ),
    ),
    CoverageRole(
        "irrigation.irrigation_pump",
        "irrigation",
        "Irrigation pump actuator",
        EXACTLY_ONE,
        (
            Assignment(
                "stage",
                "switch.sim_e2e_{slug}_irrigation_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference(
                    "set_irrigation_settings", "irrigation_pump_entity"
                ),
            ),
            Assignment(
                "vwc",
                "switch.sim_e2e_{slug}_irrigation_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference(
                    "set_irrigation_settings", "irrigation_pump_entity"
                ),
            ),
            Assignment(
                "irrigation_monitored",
                "switch.sim_e2e_{slug}_irrigation_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference(
                    "set_irrigation_settings", "irrigation_pump_entity"
                ),
            ),
            Assignment(
                "irrigation_tanks",
                "switch.sim_e2e_{slug}_irrigation_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference(
                    "set_irrigation_settings", "irrigation_pump_entity"
                ),
            ),
            Assignment(
                "demo",
                "switch.sim_e2e_{slug}_irrigation_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference(
                    "set_irrigation_settings", "irrigation_pump_entity"
                ),
            ),
        ),
    ),
    CoverageRole(
        "irrigation.drain_pump",
        "irrigation",
        "Drain pump actuator",
        EXACTLY_ONE,
        (
            Assignment(
                "stage",
                "switch.sim_e2e_{slug}_drain_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference("set_irrigation_settings", "drain_pump_entity"),
            ),
            Assignment(
                "vwc",
                "switch.sim_e2e_{slug}_drain_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference("set_irrigation_settings", "drain_pump_entity"),
            ),
            Assignment(
                "irrigation_monitored",
                "switch.sim_e2e_{slug}_drain_pump",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=SetupReference("set_irrigation_settings", "drain_pump_entity"),
            ),
        ),
    ),
    CoverageRole(
        "simulation.irrigation_pump_stuck",
        "internal",
        "Commissioning switch that accepts ON but ignores OFF",
        EXACTLY_ONE,
        (
            Assignment(
                "vwc",
                "switch.sim_e2e_{slug}_irrigation_pump_stuck",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch_stuck",
            ),
        ),
    ),
    CoverageRole(
        "simulation.irrigation_pump_error",
        "internal",
        "Commissioning switch whose ON service raises an error",
        EXACTLY_ONE,
        (
            Assignment(
                "vwc",
                "switch.sim_e2e_{slug}_irrigation_pump_error",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch_error",
            ),
        ),
    ),
    CoverageRole(
        "simulation.irrigation_pump_stuck_state",
        "internal",
        "Backing state for the commissioning stuck switch",
        EXACTLY_ONE,
        (
            Assignment(
                "vwc",
                "input_boolean.sim_e2e_{slug}_irrigation_pump_stuck",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
        ),
    ),
    CoverageRole(
        "simulation.irrigation_pump_state",
        "internal",
        "Persistent backing state for an irrigation pump template switch",
        EXACTLY_ONE,
        (
            Assignment(
                "stage",
                "input_boolean.sim_e2e_{slug}_irrigation_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
            Assignment(
                "vwc",
                "input_boolean.sim_e2e_{slug}_irrigation_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
            Assignment(
                "irrigation_monitored",
                "input_boolean.sim_e2e_{slug}_irrigation_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
            Assignment(
                "irrigation_tanks",
                "input_boolean.sim_e2e_{slug}_irrigation_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
            Assignment(
                "demo",
                "input_boolean.sim_e2e_{slug}_irrigation_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
        ),
    ),
    CoverageRole(
        "simulation.drain_pump_state",
        "internal",
        "Persistent backing state for a drain pump template switch",
        EXACTLY_ONE,
        (
            Assignment(
                "stage",
                "input_boolean.sim_e2e_{slug}_drain_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
            Assignment(
                "vwc",
                "input_boolean.sim_e2e_{slug}_drain_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
            Assignment(
                "irrigation_monitored",
                "input_boolean.sim_e2e_{slug}_drain_pump",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
        ),
    ),
    CoverageRole(
        "lighting.state",
        "lighting",
        "Binary light-state input used by automatic cycle tracking",
        ONE_OR_MORE,
        (
            Assignment(
                "lighting",
                "binary_sensor.e2e_{slug}_light_state",
                "binary_sensor",
                Behavior.READ_ONLY,
                Status.COVERED,
                generator="aggregate_light_sensor",
                setup=_setup("light_sensors", "list"),
            ),
            # The demo has no plain or dimmable actuator to read: its grow light
            # is the simulated 0-10 number, so the aggregate senses that instead.
            Assignment(
                "demo",
                "binary_sensor.e2e_{slug}_light_state",
                "binary_sensor",
                Behavior.READ_ONLY,
                Status.COVERED,
                generator="aggregate_light_sensor",
                setup=_setup("light_sensors", "list"),
            ),
        ),
    ),
    CoverageRole(
        "lighting.growlight_switch",
        "lighting",
        "Plain switched grow light",
        ONE_OR_MORE,
        (
            Assignment(
                "lighting",
                "switch.e2e_{slug}_growlight_switch",
                "switch",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_switch",
                setup=_setup("growlight_entities", "list"),
            ),
        ),
    ),
    CoverageRole(
        "lighting.growlight_dimmable",
        "lighting",
        "Dimmable grow light",
        ONE_OR_MORE,
        (
            Assignment(
                "lighting",
                "light.e2e_{slug}_growlight_dimmable",
                "light",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="template_light",
                setup=_setup("growlight_entities", "list"),
            ),
        ),
    ),
    CoverageRole(
        "simulation.growlight_switch_state",
        "internal",
        "Persistent backing state for the plain grow light",
        EXACTLY_ONE,
        (
            Assignment(
                "lighting",
                "input_boolean.e2e_{slug}_growlight_switch",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
        ),
    ),
    CoverageRole(
        "simulation.growlight_dimmable_state",
        "internal",
        "Persistent on/off backing state for the dimmable grow light",
        EXACTLY_ONE,
        (
            Assignment(
                "lighting",
                "input_boolean.e2e_{slug}_growlight_dimmable",
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            ),
        ),
    ),
    CoverageRole(
        "simulation.growlight_dimmable_brightness",
        "internal",
        "Persistent brightness backing value for the dimmable grow light",
        EXACTLY_ONE,
        (
            Assignment(
                "lighting",
                "input_number.e2e_{slug}_growlight_dimmable_brightness",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="brightness_input",
            ),
        ),
    ),
)


def _mirror_support_roles(roles: Sequence[CoverageRole]) -> tuple[CoverageRole, ...]:
    """Derive the internal entities every mirrored telemetry sensor needs.

    Declaring these by hand beside each telemetry role would be a second
    inventory of the first: a category added above would silently render a
    sensor that reads an ``input_number`` nobody generated. They are derived
    instead, from the same assignment that declares the mirror.
    """

    backing: dict[str, CoverageRole] = {}
    gated_profiles: list[str] = []
    for role in roles:
        for assignment in role.assignments:
            if assignment.generator != MIRROR_SENSOR or role.simulation is None:
                continue
            if assignment.profile not in gated_profiles:
                gated_profiles.append(assignment.profile)
            backing_id = f"simulation.{role.simulation.suffix}_input"
            backing_assignment = Assignment(
                assignment.profile,
                mirror_backing_entity_id(assignment.entity_id_rule),
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                count=assignment.count,
                generator="input_number",
            )
            previous = backing.get(backing_id)
            backing[backing_id] = CoverageRole(
                backing_id,
                "internal",
                f"Writable backing value for "
                f"{role.description[:1].lower()}{role.description[1:]}",
                role.cardinality,
                (previous.assignments if previous else ()) + (backing_assignment,),
                role.simulation,
            )

    gates = (
        CoverageRole(
            MANUAL_GATE_ROLE,
            "internal",
            "Pins this profile's mirrored sensors to their backing values",
            EXACTLY_ONE,
            tuple(
                Assignment(
                    profile,
                    "input_boolean.sim_e2e_{slug}_manual_telemetry",
                    "input_boolean",
                    Behavior.CONTROLLABLE,
                    Status.COVERED,
                    generator="input_boolean",
                )
                for profile in gated_profiles
            ),
        ),
    )
    return tuple(backing.values()) + (gates if gated_profiles else ())


def _plain_climate_roles() -> tuple[CoverageRole, ...]:
    specs = (
        (
            "climate.circulation_percentage",
            "fan",
            "circulation_fan_entities",
            "circulation_fan_percentage",
            "template_fan",
        ),
        (
            "climate.circulation_numeric",
            "input_number",
            "circulation_fan_entities",
            "circulation_fan_speed",
            "fan_speed_input",
        ),
        (
            "climate.circulation_binary",
            "switch",
            "circulation_fan_entities",
            "circulation_fan_switch",
            "template_switch",
        ),
        (
            "climate.exhaust_percentage",
            "fan",
            "exhaust_fan_entities",
            "exhaust_fan_percentage",
            "template_fan",
        ),
        (
            "climate.exhaust_numeric",
            "input_number",
            "exhaust_fan_entities",
            "exhaust_fan_speed",
            "fan_speed_input",
        ),
        (
            "climate.exhaust_binary",
            "switch",
            "exhaust_fan_entities",
            "exhaust_fan_switch",
            "template_switch",
        ),
        (
            "climate.humidifier_native",
            "humidifier",
            "humidifier_entities",
            "humidifier_native",
            "generic_hygrostat",
        ),
        (
            "climate.humidifier_switch",
            "switch",
            "humidifier_entities",
            "humidifier_switch",
            "template_switch",
        ),
        (
            "climate.dehumidifier_native",
            "humidifier",
            "dehumidifier_entities",
            "dehumidifier_native",
            "generic_hygrostat",
        ),
        (
            "climate.dehumidifier_switch",
            "switch",
            "dehumidifier_entities",
            "dehumidifier_switch",
            "template_switch",
        ),
    )
    return tuple(
        CoverageRole(
            role_id,
            "climate",
            f"Plain Home Assistant {suffix.replace('_', ' ')} form",
            ONE_OR_MORE,
            (
                Assignment(
                    "climate_plain",
                    f"{domain}.e2e_{{slug}}_{suffix}",
                    domain,
                    Behavior.CONTROLLABLE,
                    Status.COVERED,
                    generator=generator,
                    setup=_setup(field_name, "list"),
                ),
            ),
        )
        for role_id, domain, field_name, suffix, generator in specs
    )


def _plain_climate_support_roles() -> tuple[CoverageRole, ...]:
    """Declare every helper that gives a climate actuator persistent state."""

    boolean_specs = (
        ("circulation_percentage_state", "circulation_fan_percentage"),
        ("circulation_binary_state", "circulation_fan_switch"),
        ("exhaust_percentage_state", "exhaust_fan_percentage"),
        ("exhaust_binary_state", "exhaust_fan_switch"),
        ("humidifier_native_state", "humidifier_native"),
        ("humidifier_switch_state", "humidifier_switch"),
        ("dehumidifier_native_state", "dehumidifier_native"),
        ("dehumidifier_switch_state", "dehumidifier_switch"),
    )
    roles = tuple(
        CoverageRole(
            f"simulation.{role_suffix}",
            "internal",
            f"Persistent state for {entity_suffix.replace('_', ' ')}",
            EXACTLY_ONE,
            (
                Assignment(
                    "climate_plain",
                    f"input_boolean.e2e_{{slug}}_{entity_suffix}",
                    "input_boolean",
                    Behavior.CONTROLLABLE,
                    Status.COVERED,
                    generator="input_boolean",
                ),
            ),
        )
        for role_suffix, entity_suffix in boolean_specs
    )
    percentage_specs = (
        ("circulation_percentage_value", "circulation_fan_percentage"),
        ("exhaust_percentage_value", "exhaust_fan_percentage"),
    )
    return roles + tuple(
        CoverageRole(
            f"simulation.{role_suffix}",
            "internal",
            f"Persistent percentage for {entity_suffix.replace('_', ' ')}",
            EXACTLY_ONE,
            (
                Assignment(
                    "climate_plain",
                    f"input_number.e2e_{{slug}}_{entity_suffix}_value",
                    "input_number",
                    Behavior.CONTROLLABLE,
                    Status.COVERED,
                    generator="fan_percentage_input",
                ),
            ),
        )
        for role_suffix, entity_suffix in percentage_specs
    )


def _dashboard_equipment_roles() -> tuple[CoverageRole, ...]:
    """Give every growspace dashboard a complete, *moving* equipment set.

    Capability-specific profiles keep their faithful actuators. The simulated
    devices fill only the roles that profile does not already own, so focused
    controller specs retain their exact hardware shape while every dashboard
    still renders all five device chips.

    A simulated device is a 0-10 speed ``number`` — the numeric Fan Entity Mode
    the backend's ``NumberDriver`` already speaks and the card already fixes its
    exhaust/circulation/humidifier axis to — rather than the on/off switch it
    used to be, because a switch nobody drives draws a flat line where a demo
    needs a graph. It free-runs on a waveform until something writes it, then
    holds that value: the same pin-on-write bargain a mirrored sensor makes,
    with the device's own ``set_value`` as the gesture that flips the gate.

    A dehumidifier stays binary, because that is the shape the card charts it
    in; it cycles rather than sitting still.
    """

    speed_specs = (
        (
            "exhaust_fan",
            "exhaust_fan_entities",
            "climate",
            {"climate_plain", "ac_infinity"},
            Simulation("exhaust_fan", "", None, "measurement", 1, 10, 3600),
        ),
        (
            "circulation_fan",
            "circulation_fan_entities",
            "climate",
            {"climate_plain", "ac_infinity"},
            Simulation("circulation_fan", "", None, "measurement", 1, 10, 5400),
        ),
        (
            "humidifier",
            "humidifier_entities",
            "climate",
            {"climate_plain", "ac_infinity"},
            Simulation("humidifier", "", None, "measurement", 1, 10, 7200),
        ),
        (
            "growlight",
            "growlight_entities",
            "lighting",
            {"lighting", "ac_infinity"},
            # In step with the light sensor's photoperiod, and reaching zero,
            # so the intensity a dashboard shows agrees with what it senses.
            Simulation("growlight", "", None, "measurement", 0, 10, 86400),
        ),
    )
    binary_specs = (
        (
            "dehumidifier",
            "dehumidifier_entities",
            "climate",
            {"climate_plain", "ac_infinity"},
            Simulation("dehumidifier", "", None, "measurement", 0, 10, 9000),
        ),
    )

    roles: list[CoverageRole] = []
    gate_assignments: list[Assignment] = []

    def _profiles(native_profiles: set[str]) -> tuple[str, ...]:
        return tuple(
            profile for profile in DASHBOARD_PROFILES if profile not in native_profiles
        )

    for suffix, field_name, category, native_profiles, simulation in speed_specs:
        profiles = _profiles(native_profiles)
        roles.append(
            CoverageRole(
                f"dashboard_equipment.{suffix}",
                category,
                f"Simulated dashboard {suffix.replace('_', ' ')}",
                ONE_OR_MORE,
                tuple(
                    Assignment(
                        profile,
                        f"number.sim_e2e_{{slug}}_{suffix}",
                        "number",
                        Behavior.CONTROLLABLE,
                        Status.COVERED,
                        generator=SIMULATED_NUMBER,
                        setup=_setup(field_name, "list"),
                    )
                    for profile in profiles
                ),
                simulation,
            )
        )
        roles.append(
            CoverageRole(
                f"simulation.dashboard_{suffix}_level",
                "internal",
                f"Written speed for the simulated {suffix.replace('_', ' ')}",
                EXACTLY_ONE,
                tuple(
                    Assignment(
                        profile,
                        equipment_level_entity_id(f"number.sim_e2e_{{slug}}_{suffix}"),
                        "input_number",
                        Behavior.CONTROLLABLE,
                        Status.COVERED,
                        generator=EQUIPMENT_LEVEL_INPUT,
                    )
                    for profile in profiles
                ),
                simulation,
            )
        )
        gate_assignments.extend(
            Assignment(
                profile,
                equipment_gate_entity_id(f"number.sim_e2e_{{slug}}_{suffix}"),
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            )
            for profile in profiles
        )

    for suffix, field_name, category, native_profiles, simulation in binary_specs:
        profiles = _profiles(native_profiles)
        roles.append(
            CoverageRole(
                f"dashboard_equipment.{suffix}",
                category,
                f"Simulated dashboard {suffix.replace('_', ' ')}",
                ONE_OR_MORE,
                tuple(
                    Assignment(
                        profile,
                        f"switch.sim_e2e_{{slug}}_{suffix}",
                        "switch",
                        Behavior.CONTROLLABLE,
                        Status.COVERED,
                        generator=SIMULATED_SWITCH,
                        setup=_setup(field_name, "list"),
                    )
                    for profile in profiles
                ),
                simulation,
            )
        )
        roles.append(
            CoverageRole(
                f"simulation.dashboard_{suffix}_state",
                "internal",
                f"Written state for the simulated {suffix.replace('_', ' ')}",
                EXACTLY_ONE,
                tuple(
                    Assignment(
                        profile,
                        equipment_state_entity_id(f"switch.sim_e2e_{{slug}}_{suffix}"),
                        "input_boolean",
                        Behavior.CONTROLLABLE,
                        Status.COVERED,
                        generator="input_boolean",
                    )
                    for profile in profiles
                ),
            )
        )
        gate_assignments.extend(
            Assignment(
                profile,
                equipment_gate_entity_id(f"switch.sim_e2e_{{slug}}_{suffix}"),
                "input_boolean",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_boolean",
            )
            for profile in profiles
        )

    roles.append(
        CoverageRole(
            EQUIPMENT_GATE_ROLE,
            "internal",
            "Pins one simulated device to what last wrote it",
            ONE_OR_MORE,
            tuple(gate_assignments),
        )
    )
    return tuple(roles)


def _ac_infinity_roles() -> tuple[CoverageRole, ...]:
    roles: list[CoverageRole] = []

    def registry(device_role: str, translation_key: str) -> RegistryMetadata:
        label = "Grow Light" if device_role == "growlight" else device_role.title()
        return RegistryMetadata(
            platform="ac_infinity",
            translation_key=translation_key,
            device_key_rule=f"e2e_{{slug}}_{device_role}",
            device_name=f"E2E AC Infinity {label} Port",
        )

    for device_role, field_name in (
        ("circulation", "circulation_fan_ac_infinity_devices"),
        ("exhaust", "exhaust_fan_ac_infinity_devices"),
        ("humidifier", "humidifier_ac_infinity_devices"),
        ("dehumidifier", "dehumidifier_ac_infinity_devices"),
    ):
        for member, domain, suffix, translation_key in (
            ("mode_entity", "select", "active_mode", "active_mode"),
            ("speed_entity", "number", "speed", "on_power"),
        ):
            roles.append(
                CoverageRole(
                    f"ac_infinity.{device_role}.{member}",
                    "ac_infinity",
                    f"AC Infinity {device_role} port {member.replace('_', ' ')}",
                    EXACTLY_ONE,
                    (
                        Assignment(
                            "ac_infinity",
                            f"{domain}.e2e_{{slug}}_{device_role}_{suffix}",
                            domain,
                            Behavior.CONTROLLABLE,
                            Status.COVERED,
                            generator="ac_infinity",
                            setup=SetupReference(
                                "configure_environment", field_name, "bundle", member
                            ),
                            registry=registry(device_role, translation_key),
                        ),
                    ),
                )
            )

    for member, domain, suffix, translation_key in (
        ("mode_entity", "select", "growlight_active_mode", "active_mode"),
        (
            "on_time_entity",
            "time",
            "growlight_on_time",
            "schedule_mode_on_time",
        ),
        (
            "off_time_entity",
            "time",
            "growlight_off_time",
            "schedule_mode_off_time",
        ),
        ("power_entity", "number", "growlight_on_power", "on_power"),
        (
            "sunrise_switch_entity",
            "switch",
            "growlight_sunrise_enabled",
            "sunrise_timer_enabled",
        ),
        (
            "sunrise_duration_entity",
            "number",
            "growlight_sunrise_duration",
            "sunrise_timer_minutes",
        ),
    ):
        roles.append(
            CoverageRole(
                f"ac_infinity.growlight.{member}",
                "ac_infinity",
                f"AC Infinity grow-light {member.replace('_', ' ')}",
                EXACTLY_ONE,
                (
                    Assignment(
                        "ac_infinity",
                        f"{domain}.e2e_{{slug}}_{suffix}",
                        domain,
                        Behavior.CONTROLLABLE,
                        Status.COVERED,
                        generator="ac_infinity",
                        setup=SetupReference(
                            "configure_environment",
                            "growlight_ac_infinity_devices",
                            "bundle",
                            member,
                        ),
                        registry=registry("growlight", translation_key),
                    ),
                ),
            )
        )
    return tuple(roles)


ROLES += _mirror_support_roles(ROLES)
ROLES += _plain_climate_roles()
ROLES += _plain_climate_support_roles()
ROLES += _dashboard_equipment_roles()
ROLES += _ac_infinity_roles()
ROLES += (
    CoverageRole(
        "source_air.temperature",
        "source_air",
        "Install-wide lung-room temperature",
        EXACTLY_ONE,
        (
            Assignment(
                "source_air",
                "input_number.e2e_{slug}_temperature",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=SetupReference("global_settings", "lung_room_temp_sensor"),
            ),
        ),
        Simulation(
            "temperature",
            "°C",
            "temperature",
            "measurement",
            10,
            35,
            3600,
            control_minimum=5,
            control_maximum=45,
            control_step=0.5,
            control_initial=SOURCE_AIR_NEUTRAL_TEMPERATURE,
        ),
    ),
    CoverageRole(
        "source_air.humidity",
        "source_air",
        "Install-wide lung-room humidity",
        EXACTLY_ONE,
        (
            Assignment(
                "source_air",
                "input_number.e2e_{slug}_humidity",
                "input_number",
                Behavior.CONTROLLABLE,
                Status.COVERED,
                generator="input_number",
                setup=SetupReference("global_settings", "lung_room_humidity_sensor"),
            ),
        ),
        Simulation(
            "humidity",
            "%",
            "humidity",
            "measurement",
            20,
            100,
            3600,
            control_minimum=0,
            control_maximum=100,
            control_step=1,
            control_initial=SOURCE_AIR_NEUTRAL_HUMIDITY,
        ),
    ),
    CoverageRole(
        "source_air.weather",
        "source_air",
        "Deterministic outdoor weather conditions",
        EXACTLY_ONE,
        (
            Assignment(
                "source_air",
                "weather.e2e_outdoor_conditions",
                "weather",
                Behavior.READ_ONLY,
                Status.COVERED,
                generator=TEMPLATE_WEATHER,
                setup=SetupReference("global_settings", "weather_entity"),
            ),
        ),
    ),
    CoverageRole(
        "vision.camera",
        "vision",
        "Stable camera image source",
        ONE_OR_MORE,
        (
            Assignment(
                "vision",
                "camera.e2e_{slug}_{ordinal}",
                "camera",
                Behavior.READ_ONLY,
                Status.COVERED,
                count=2,
                generator=LOCAL_FILE_CAMERA,
                setup=_setup("camera_entities", "list"),
            ),
        ),
    ),
)


@dataclass(frozen=True)
class EntityRecord:
    """One expanded entity from one role/profile assignment."""

    entity_id: str
    role_id: str
    category: str
    profile: str
    slug: str
    domain: str
    behavior: Behavior
    status: Status
    delivery_ticket: int | None
    generator: str | None
    setup: SetupReference | None
    ordinal: int
    role: CoverageRole = field(repr=False, compare=False)
    assignment: Assignment = field(repr=False, compare=False)


def _ha_object_id(name: str) -> str:
    """The object ID Home Assistant derives from an entity's friendly name."""

    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _profile_map(profiles: Sequence[CapabilityProfile]) -> dict[str, CapabilityProfile]:
    return {profile.id: profile for profile in profiles}


def expand_entities(
    profiles: Sequence[CapabilityProfile] = PROFILES,
    roles: Sequence[CoverageRole] = ROLES,
) -> list[EntityRecord]:
    """Expand naming rules into concrete entity records."""

    profile_by_id = _profile_map(profiles)
    records: list[EntityRecord] = []
    for role in roles:
        for assignment in role.assignments:
            profile = profile_by_id.get(assignment.profile)
            if profile is None:
                continue
            for instance in profile.instances:
                for ordinal in range(1, assignment.count + 1):
                    ordinal_suffix = f"_{ordinal}" if assignment.count > 1 else ""
                    entity_id = assignment.entity_id_rule.format(
                        slug=instance.slug,
                        ordinal=ordinal,
                        ordinal_suffix=ordinal_suffix,
                    )
                    records.append(
                        EntityRecord(
                            entity_id,
                            role.id,
                            role.category,
                            profile.id,
                            instance.slug,
                            assignment.domain,
                            assignment.behavior,
                            assignment.status,
                            assignment.delivery_ticket,
                            assignment.generator,
                            assignment.setup,
                            ordinal,
                            role,
                            assignment,
                        )
                    )
    return records


def _validate_integration_dashboards(
    profiles: Sequence[CapabilityProfile],
    dashboards: Sequence[IntegrationDashboard],
) -> list[str]:
    """Validate the dashboards that name an integration instead of a growspace.

    A dashboard's URL path and its ``TEST_<SLUG>_DASHBOARD_PATH`` key are both
    derived from the slug, so a slug shared with a profile instance would give
    two dashboards one address and let whichever generator ran last win.
    """

    errors: list[str] = []
    slugs = [dashboard.slug for dashboard in dashboards]
    for slug in sorted({slug for slug in slugs if slugs.count(slug) > 1}):
        errors.append(f"duplicate integration dashboard slug: {slug}")
    instance_slugs = {
        instance.slug for profile in profiles for instance in profile.instances
    }
    for dashboard in dashboards:
        if dashboard.slug in instance_slugs:
            errors.append(
                f"integration dashboard {dashboard.slug} collides with the "
                f"capability-profile instance of the same slug"
            )
        if not re.fullmatch(r"[a-z][a-z0-9_]*", dashboard.slug):
            errors.append(
                f"integration dashboard slug {dashboard.slug!r} is not a "
                "lowercase identifier"
            )
        if not dashboard.card.startswith("custom:"):
            errors.append(
                f"integration dashboard {dashboard.slug} declares "
                f"{dashboard.card!r}, which is not a custom card"
            )
        if not re.fullmatch(r"[a-z][a-z0-9_]*", dashboard.integration):
            errors.append(
                f"integration dashboard {dashboard.slug} declares "
                f"{dashboard.integration!r}, which is not a Home Assistant domain"
            )
        # The whole reason this shape is declared rather than derived: nothing
        # else says what a dashboard with no growspace is for.
        if not dashboard.title.strip() or not dashboard.purpose.strip():
            errors.append(
                f"integration dashboard {dashboard.slug} has no title or no "
                "stated purpose"
            )
    return errors


def validate_contract(
    profiles: Sequence[CapabilityProfile] = PROFILES,
    roles: Sequence[CoverageRole] = ROLES,
    integration_dashboards: Sequence[IntegrationDashboard] = INTEGRATION_DASHBOARDS,
) -> list[str]:
    """Return every declarative contract error without touching generated files."""

    errors: list[str] = []
    errors.extend(_validate_integration_dashboards(profiles, integration_dashboards))
    profile_ids = [profile.id for profile in profiles]
    duplicate_profiles = sorted({x for x in profile_ids if profile_ids.count(x) > 1})
    for profile_id in duplicate_profiles:
        errors.append(f"duplicate profile id: {profile_id}")

    role_ids = [role.id for role in roles]
    duplicate_roles = sorted({x for x in role_ids if role_ids.count(x) > 1})
    for role_id in duplicate_roles:
        errors.append(f"duplicate role id: {role_id}")

    for profile in profiles:
        for instance in profile.instances:
            # A growspace's own entities are named after the growspace, its
            # simulated sensors after this slug. Setup and preflight now read
            # the overview sensor this module states rather than predicting one
            # from the slug, but the card's focused specs still address theirs
            # as a literal `sensor.e2e_<slug>_overview`. So the two must agree
            # for every instance that claims the `E2E ` convention those specs
            # read; an instance named outside it — the demo growspace, which
            # keeps the name it already had — is nobody's literal.
            if instance.plant_stage_field is None:
                continue
            if not instance.name.startswith(E2E_NAME_PREFIX):
                continue
            expected = f"e2e_{instance.slug}"
            actual = _ha_object_id(instance.name)
            if actual != expected:
                errors.append(
                    f"profile {profile.id} instance {instance.slug} is named "
                    f"{instance.name!r}; Home Assistant would name its overview "
                    f"sensor sensor.{actual}_overview, not sensor.{expected}_overview"
                )

    known_profiles = set(profile_ids)
    for role in roles:
        if not role.assignments:
            errors.append(f"role {role.id} has no profile assignments")
        for assignment in role.assignments:
            if assignment.profile not in known_profiles:
                errors.append(
                    f"role {role.id} references unknown profile {assignment.profile}"
                )
            if assignment.count < role.cardinality.minimum or (
                role.cardinality.maximum is not None
                and assignment.count > role.cardinality.maximum
            ):
                errors.append(
                    f"role {role.id} assignment {assignment.profile} has count "
                    f"{assignment.count}, expected {role.cardinality.label}"
                )
            if assignment.count > 1 and not (
                "{ordinal}" in assignment.entity_id_rule
                or "{ordinal_suffix}" in assignment.entity_id_rule
            ):
                errors.append(
                    f"role {role.id} assignment {assignment.profile} count > 1 "
                    "but its naming rule has no ordinal"
                )
            if (
                assignment.status is Status.PLANNED
                and assignment.delivery_ticket is None
            ):
                errors.append(
                    f"planned role {role.id} assignment {assignment.profile} has no delivery ticket"
                )

    records = expand_entities(profiles, roles)
    seen: dict[str, EntityRecord] = {}
    for record in records:
        actual_domain = record.entity_id.partition(".")[0]
        if not record.entity_id.partition(".")[1]:
            errors.append(
                f"invalid entity id for role {record.role_id}: {record.entity_id}"
            )
        elif actual_domain != record.domain:
            errors.append(
                f"domain mismatch for {record.entity_id}: role {record.role_id} "
                f"expects {record.domain}, naming rule emits {actual_domain}"
            )
        previous = seen.get(record.entity_id)
        if previous is not None:
            errors.append(
                f"duplicate entity id {record.entity_id}: "
                f"{previous.role_id}/{previous.profile} and {record.role_id}/{record.profile}"
            )
        else:
            seen[record.entity_id] = record

    gated_slugs = {
        record.slug for record in records if record.role_id == MANUAL_GATE_ROLE
    }
    for record in records:
        if record.generator != MIRROR_SENSOR:
            continue
        backing = mirror_backing_entity_id(record.entity_id)
        if backing not in seen:
            errors.append(
                f"mirrored sensor {record.entity_id} reads {backing}, "
                "which no role generates"
            )
        if record.role.simulation is None:
            errors.append(
                f"mirrored sensor {record.entity_id} has no simulation metadata "
                "to render a unit, device class or waveform from"
            )
        if record.slug not in gated_slugs:
            errors.append(
                f"mirrored sensor {record.entity_id} has no manual-telemetry "
                f"gate for {record.slug}"
            )
    for record in records:
        if record.generator != LOCAL_FILE_CAMERA:
            continue
        fixture_name = record.entity_id.split(".", 1)[1].replace("_", " ").title()
        if _ha_object_id(fixture_name) != record.entity_id.split(".", 1)[1]:
            errors.append(
                f"local-file camera name {fixture_name!r} does not generate "
                f"{record.entity_id}"
            )
    return errors


# The regulation sensors the Climate Fail-Safe watches for freshness.
_CLIMATE_INPUT_FIELDS = frozenset(
    {"vpd_sensors", "temperature_sensors", "humidity_sensors"}
)


def _assign_setup_value(target: dict[str, Any], record: EntityRecord) -> None:
    setup = record.setup
    if setup is None:
        return
    service = target.setdefault(setup.service, {})
    if setup.shape == "scalar":
        if setup.field in service and service[setup.field] != record.entity_id:
            raise ValueError(
                f"multiple scalar setup entities for {record.profile}/{record.slug}/{setup.field}"
            )
        service[setup.field] = record.entity_id
        if setup.field == "soil_moisture_sensor" and record.entity_id.startswith(
            "input_number."
        ):
            # Crop steering is driven by writing this input, which reports only
            # when written: a steady reading would go stale 30 minutes after
            # every start and withhold every shot (GSM ADR-0051). 0 switches
            # that check off, as stale_after_minutes: 0 does for tanks below.
            target.setdefault("set_irrigation_settings", {})[
                "sensor_stale_after_minutes"
            ] = 0
    elif setup.shape == "list":
        service.setdefault(setup.field, []).append(record.entity_id)
        if setup.field in _CLIMATE_INPUT_FIELDS and record.entity_id.startswith(
            "input_number."
        ):
            # The humidifier, dehumidifier and exhaust are driven by writing
            # these inputs, which report only when written: a steady reading
            # would go stale 30 minutes after every start and put the climate
            # controllers in their fail-safe ten minutes later (GSM ADR-0052).
            # 0 switches that check off, as it does for the moisture input.
            service.setdefault("climate_fail_safe_config", {})[
                "sensor_stale_after_minutes"
            ] = 0
    elif setup.shape == "tank_list":
        tank: dict[str, Any] = {
            "name": f"Tank {record.ordinal}",
            "sensor_entity": record.entity_id,
            "volume_liters": setup.volume_liters or 50,
        }
        if record.entity_id.startswith("input_number."):
            # A writable input_number reports only when it is written, so a
            # steady level would read as stale two hours after every start and
            # hold the tank's irrigation (GSM ADR-0050). 0 switches that check
            # off; the template sims re-render every minute and keep it.
            tank["stale_after_minutes"] = 0
        service.setdefault(setup.field, []).append(tank)
    elif setup.shape == "flow_meter":
        # The backend allows one meter per placement; every profile has one,
        # on the supply.
        meters = service.setdefault(setup.field, [])
        if any(meter["placement"] == "supply" for meter in meters):
            raise ValueError(
                f"multiple supply flow meters for {record.profile}/{record.slug}"
            )
        meters.append({"entity_id": record.entity_id, "placement": "supply"})
    elif setup.shape == "bundle":
        if setup.member is None:
            raise ValueError(f"bundle setup for {record.role_id} has no member")
        bundles = service.setdefault(setup.field, [{}])
        bundles[0][setup.member] = record.entity_id
    else:
        raise ValueError(f"unknown setup shape {setup.shape} for {record.role_id}")


def build_card_manifest(
    records: Sequence[EntityRecord] | None = None,
) -> dict[str, Any]:
    """Build the checked-in card setup adapter from covered assignments."""

    active = [
        record
        for record in (records or expand_entities())
        if record.status is Status.COVERED
    ]
    setup_by_instance: dict[tuple[str, str], dict[str, Any]] = {}
    for record in active:
        if record.setup is None:
            continue
        target = setup_by_instance.setdefault((record.profile, record.slug), {})
        _assign_setup_value(target, record)

    profiles: list[dict[str, Any]] = []
    global_settings: dict[str, Any] = {}
    for profile in PROFILES:
        for instance in profile.instances:
            services = {
                service: dict(payload)
                for service, payload in (instance.service_defaults or {}).items()
            }
            generated_services = setup_by_instance.get((profile.id, instance.slug), {})
            global_settings.update(generated_services.pop("global_settings", {}))
            for service, payload in generated_services.items():
                services.setdefault(service, {}).update(payload)
            if not services:
                continue
            item: dict[str, Any] = {
                "profile": profile.id,
                "slug": instance.slug,
                "name": instance.name,
                # Home Assistant derives an overview sensor's entity ID from the
                # growspace name, so state it here rather than leaving every
                # consumer to guess it back out of the slug.
                "overview_entity_id": (
                    f"sensor.{_ha_object_id(instance.name)}_overview"
                ),
                "plant_stage_field": instance.plant_stage_field,
                "stage_days_ago": instance.stage_days_ago,
                "services": services,
            }
            if instance.vwc_strategy is not None:
                item["vwc_strategy"] = instance.vwc_strategy
            profiles.append(item)

    return {
        "generated_by": "e2e/entity_coverage.py",
        "version": 2,
        "global_settings": global_settings,
        "profiles": profiles,
        # Not a profile row: these carry no growspace, no services and no
        # entities, so they are declared beside the profiles rather than
        # squeezed into one as a profile with everything blanked out.
        "integration_dashboards": [
            {
                "slug": dashboard.slug,
                "title": dashboard.title,
                "card": dashboard.card,
                "integration": dashboard.integration,
                "purpose": dashboard.purpose,
            }
            for dashboard in INTEGRATION_DASHBOARDS
        ],
        "entities": [_manifest_entity(record) for record in active],
    }


def _manifest_entity(record: EntityRecord) -> dict[str, Any]:
    """One entity row for the card, carrying what a spec must assert about it.

    The unit, device class and state class travel with the entity so a card
    test can check Home Assistant's live metadata against the contract instead
    of restating it as a third inventory.
    """

    entity: dict[str, Any] = {
        "entity_id": record.entity_id,
        "role": record.role_id,
        "profile": record.profile,
        "slug": record.slug,
        "domain": record.domain,
        "behavior": record.behavior.value,
    }
    simulation = record.role.simulation
    if simulation is not None and record.generator in {
        MIRROR_SENSOR,
        INPUT_METER,
        "waveform",
    }:
        # A unitless index declares no unit at all rather than an empty one:
        # null is how both the package and the preflight say "not required".
        entity["unit_of_measurement"] = simulation.unit or None
        entity["device_class"] = simulation.device_class
        entity["state_class"] = simulation.state_class
    if record.generator == MIRROR_SENSOR:
        entity["backing_entity_id"] = mirror_backing_entity_id(record.entity_id)
    if record.generator == LOCAL_FILE_CAMERA:
        object_id = record.entity_id.split(".", 1)[1]
        entity["fixture"] = {
            "handler": "local_file",
            "name": object_id.replace("_", " ").title(),
            "file_path": f"/config/www/e2e-camera-assets/{object_id}.jpg",
        }
    if record.assignment.registry is not None:
        registry = record.assignment.registry
        entity.update(
            {
                "platform": registry.platform,
                "translation_key": registry.translation_key,
                "device_key": registry.device_key_rule.format(slug=record.slug),
                "device_name": registry.device_name,
            }
        )
    if record.generator == TEMPLATE_WEATHER:
        entity["attributes"] = {
            "condition": "cloudy",
            "temperature": OUTDOOR_NEUTRAL_TEMPERATURE,
            "humidity": OUTDOOR_NEUTRAL_HUMIDITY,
        }
    return entity


def render_card_manifest(records: Sequence[EntityRecord] | None = None) -> str:
    """Serialize the generated card setup adapter deterministically."""

    return json.dumps(build_card_manifest(records), indent=2, ensure_ascii=False) + "\n"


def validate_setup_manifest(
    manifest: dict[str, Any], generated_entity_ids: Iterable[str]
) -> list[str]:
    """Validate that every setup reference resolves to a generated entity."""

    generated = set(generated_entity_ids)
    errors: list[str] = []

    def visit(value: Any, path: str) -> None:
        if (
            isinstance(value, str)
            and "." in value
            and value.partition(".")[0]
            in {
                "sensor",
                "input_number",
                "input_boolean",
                "switch",
                "light",
                "fan",
                "humidifier",
                "binary_sensor",
                "select",
                "number",
                "time",
                "camera",
                "weather",
            }
        ):
            if value not in generated:
                errors.append(
                    f"setup reference has no generated entity at {path}: {value}"
                )
        elif isinstance(value, dict):
            for key, child in value.items():
                visit(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                visit(child, f"{path}[{index}]")

    for index, profile in enumerate(manifest.get("profiles", [])):
        visit(profile.get("services", {}), f"profiles[{index}].services")
    return errors


def validate_fixture_assets(manifest: dict[str, Any], config_root: Path) -> list[str]:
    """Validate config-entry fixture files against the host-mounted HA config."""

    errors: list[str] = []
    asset_contents: dict[str, bytes] = {}
    for entity in manifest.get("entities", []):
        fixture = entity.get("fixture")
        if fixture is None:
            continue
        entity_id = entity.get("entity_id", "<unknown>")
        if fixture.get("handler") != "local_file":
            errors.append(f"unsupported fixture handler for {entity_id}")
            continue
        file_path = fixture.get("file_path")
        if not isinstance(file_path, str) or not file_path.startswith("/config/"):
            errors.append(f"fixture path for {entity_id} is not under /config")
            continue
        host_path = config_root / file_path.removeprefix("/config/")
        if not host_path.is_file():
            errors.append(f"fixture asset for {entity_id} is missing: {host_path}")
            continue
        contents = host_path.read_bytes()
        if not contents:
            errors.append(f"fixture asset for {entity_id} is empty: {host_path}")
            continue
        asset_contents[entity_id] = contents

    if len(asset_contents) != len(set(asset_contents.values())):
        errors.append("local-file camera fixture assets must be distinguishable")
    return errors


def _decimals(sim: Simulation) -> int:
    """Rounding a waveform and its writable twin must agree, or a pinned value
    would read back different from what the test wrote."""

    if sim.state_class == "total_increasing":
        return 3
    return 0 if isinstance(sim.low, int) and isinstance(sim.high, int) else 2


def _sine_expression(
    low: int | float, high: int | float, period: int, phase: int
) -> str:
    mid, amplitude = (high + low) / 2, (high - low) / 2
    decimals = 0 if isinstance(low, int) and isinstance(high, int) else 2
    return (
        "(%s + %s * sin( ((as_timestamp(now()) + %d) %% %d) / %d * 2 * pi )) "
        "| round(%d)" % (mid, amplitude, phase, period, period, decimals)
    )


def _ramp_expression(phase: int) -> str:
    return "(((as_timestamp(now()) + %d) %% 86400) / 86400 * 12.0) | round(3)" % phase


def _sine_state(low: int | float, high: int | float, period: int, phase: int) -> str:
    return "{{ %s }}" % _sine_expression(low, high, period, phase)


def _free_running_expression(sim: Simulation, phase: int) -> str:
    """The value a simulated sensor shows when nothing is pinning it."""

    if sim.state_class == "total_increasing":
        return _ramp_expression(phase)
    return _sine_expression(sim.low, sim.high, sim.period_seconds, phase)


def _mirror_state(sim: Simulation, backing: str, gate: str, phase: int) -> str:
    """Render a mirrored sensor's state: the pinned input, or the waveform."""

    return "{{ %s if is_state('%s', 'on') else %s }}" % (
        "states('%s') | float(0) | round(%d)" % (backing, _decimals(sim)),
        gate,
        _free_running_expression(sim, phase),
    )


def _mirror_phase(sim: Simulation, ordinal: int) -> int:
    """Offset each sensor in a category by a quarter cycle from the previous one.

    Two sensors sharing a waveform would read identically, and an aggregate of
    identical readings proves nothing about aggregation.
    """

    return (ordinal - 1) * (sim.period_seconds // 4)


def _equipment_phase(instance_order: dict[str, int], record: EntityRecord) -> int:
    """Offset each growspace's simulated devices from the next growspace's.

    The same offset the stage telemetry uses, so a wall of dashboards never
    animates in lockstep. Device kinds inside one growspace are told apart by
    their periods rather than by a second offset.
    """

    return instance_order[record.slug] * 600


def _telemetry_label(record: EntityRecord) -> str:
    """Friendly name for one simulated telemetry entity.

    Categories with more than one sensor carry the ordinal, so two readings of
    the same thing stay distinguishable wherever Home Assistant shows names
    rather than entity IDs.
    """

    simulation = record.role.simulation
    assert simulation is not None
    ordinal = f" {record.ordinal}" if record.assignment.count > 1 else ""
    return f"e2e {record.slug} {simulation.suffix}{ordinal}"


def _template_sensor_lines(record: EntityRecord, name: str) -> list[str]:
    """Render everything a template sensor declares above its state."""

    sim = record.role.simulation
    assert sim is not None
    lines = [
        f"      - name: {name}",
        f"        unique_id: {record.entity_id.split('.', 1)[1]}",
    ]
    # An index reading carries no unit; declaring an empty one would make Home
    # Assistant treat "" as the unit and refuse to convert or group it.
    if sim.unit:
        lines.append(f'        unit_of_measurement: "{sim.unit}"')
    if sim.device_class:
        lines.append(f"        device_class: {sim.device_class}")
    lines += [f"        state_class: {sim.state_class}", "        state: >-"]
    return lines


def _mirror_template_lines(
    active: Sequence[EntityRecord], by_slug: dict[str, list[EntityRecord]]
) -> list[str]:
    """Render one trigger-template block per profile that mirrors its inputs.

    The block re-renders every half minute so an unpinned dashboard keeps
    moving, and on any write to a backing input or to the gate so a pinned
    value lands immediately instead of up to 30 s later.
    """

    gate_by_slug = {
        record.slug: record.entity_id
        for record in active
        if record.role_id == MANUAL_GATE_ROLE
    }
    lines: list[str] = []
    for profile in PROFILES:
        for instance in profile.instances:
            mirrors = [
                record
                for record in by_slug.get(instance.slug, [])
                if record.generator == MIRROR_SENSOR
            ]
            if not mirrors:
                continue
            gate = gate_by_slug[instance.slug]
            backings = [mirror_backing_entity_id(m.entity_id) for m in mirrors]
            lines += [
                "  # ---------------------------------------------------------------",
                f"  # e2e_{instance.slug} — every reading mirrors a writable input",
                "  # ---------------------------------------------------------------",
                "  - trigger:",
                "      - platform: time_pattern",
                "        id: periodic",
                '        seconds: "/30"',
                "      - platform: state",
                "        id: manual",
                "        entity_id:",
                f"          - {gate}",
            ]
            lines += [f"          - {backing}" for backing in backings]
            if profile.id == "irrigation_monitored":
                lines += [
                    "    conditions:",
                    "      - condition: template",
                    "        value_template: >-",
                    f"          {{{{ trigger.id != 'periodic' or not is_state('{gate}', 'on') }}}}",
                ]
            lines.append("    sensor:")
            for record, backing in zip(mirrors, backings, strict=True):
                sim = record.role.simulation
                assert sim is not None
                lines += _template_sensor_lines(record, _telemetry_label(record))
                lines.append(
                    "          "
                    + _mirror_state(
                        sim, backing, gate, _mirror_phase(sim, record.ordinal)
                    )
                )
    return lines


def render_ha_package(records: Sequence[EntityRecord] | None = None) -> str:
    """Render the existing HA package from covered contract assignments."""

    active = [
        record
        for record in (records or expand_entities())
        if record.status is Status.COVERED
    ]
    by_slug: dict[str, list[EntityRecord]] = {}
    for record in active:
        by_slug.setdefault(record.slug, []).append(record)

    lines = [
        "# GENERATED by e2e/entity_coverage.py — do not edit by hand.",
        "# Simulated entities backing the e2e capability profiles.",
        "",
        "template:",
    ]
    instances = [instance for profile in PROFILES for instance in profile.instances]
    for index, instance in enumerate(instances):
        phase = index * 600
        telemetry = [
            record
            for record in by_slug.get(instance.slug, [])
            if record.generator == "waveform" and record.role.simulation is not None
        ]
        if not telemetry:
            continue
        lines += [
            "  # ---------------------------------------------------------------",
            f"  # e2e_{instance.slug}",
            "  # ---------------------------------------------------------------",
            "  - trigger:",
            "      - platform: time_pattern",
            '        seconds: "/30"',
            "    sensor:",
        ]
        telemetry.sort(
            key=lambda record: record.role.simulation.state_class == "total_increasing"
        )
        for record in telemetry:
            sim = record.role.simulation
            lines += _template_sensor_lines(record, _telemetry_label(record))
            lines.append(f"          {{{{ {_free_running_expression(sim, phase)} }}}}")

    lines += _mirror_template_lines(active, by_slug)

    meters = [record for record in active if record.generator == INPUT_METER]
    if meters:
        lines += [
            "  # ---------------------------------------------------------------",
            "  # cumulative water meters (they read what was last written)",
            "  # ---------------------------------------------------------------",
            "  - sensor:",
        ]
    for record in meters:
        lines += _template_sensor_lines(record, _telemetry_label(record))
        backing = mirror_backing_entity_id(record.entity_id)
        lines += [
            "          {{ states('%s') }}" % backing,
            "        availability: \"{{ has_value('%s') }}\"" % backing,
        ]

    weather_entities = [
        record for record in active if record.generator == TEMPLATE_WEATHER
    ]
    if weather_entities:
        lines += [
            "  # ---------------------------------------------------------------",
            "  # fixed outdoor conditions (modern template-weather schema)",
            "  # ---------------------------------------------------------------",
            "  - weather:",
        ]
    for record in weather_entities:
        unique_id = record.entity_id.split(".", 1)[1]
        lines += [
            f"      - name: {unique_id.replace('_', ' ')}",
            f"        unique_id: {unique_id}",
            '        condition: "cloudy"',
            f'        temperature: "{{{{ {OUTDOOR_NEUTRAL_TEMPERATURE} }}}}"',
            '        temperature_unit: "°C"',
            f'        humidity: "{{{{ {OUTDOOR_NEUTRAL_HUMIDITY} }}}}"',
        ]

    instance_order = {
        instance.slug: index
        for index, instance in enumerate(
            instance for profile in PROFILES for instance in profile.instances
        )
    }
    switches = [
        record
        for record in active
        if record.generator
        in {"template_switch", "template_switch_stuck", "template_switch_error"}
    ]
    switches.sort(
        key=lambda record: (
            instance_order[record.slug],
            record.role_id == "irrigation.drain_pump",
        )
    )
    lines += [
        "  # ---------------------------------------------------------------",
        "  # plain switches (toggleable, state backed by input_boolean)",
        "  # ---------------------------------------------------------------",
        "  - switch:",
    ]
    for record in switches:
        unique_id = record.entity_id.split(".", 1)[1]
        backing = f"input_boolean.{unique_id}"
        if record.generator == "template_switch_error":
            lines += [
                f"      - name: {unique_id.replace('_', ' ')}",
                f"        unique_id: {unique_id}",
                '        state: "{{ false }}"',
                "        turn_on:",
                "          - stop: Simulated pump service failure",
                "            error: true",
                "        turn_off: []",
            ]
            continue
        if record.role_id in {"irrigation.irrigation_pump", "irrigation.drain_pump"}:
            kind = unique_id.rsplit("_", 2)[-2] + "_pump"
            name = f"sim e2e {record.slug} {kind}"
        else:
            name = unique_id.replace("_", " ")
        lines += [
            f"      - name: {name}",
            f"        unique_id: {unique_id}",
            f"        state: \"{{{{ is_state('{backing}', 'on') }}}}\"",
            "        turn_on:",
            "          action: input_boolean.turn_on",
            "          target:",
            f"            entity_id: {backing}",
            "        turn_off:",
            *(
                ["          stop: Simulated relay ignored OFF"]
                if record.generator == "template_switch_stuck"
                else [
                    "          action: input_boolean.turn_off",
                    "          target:",
                    f"            entity_id: {backing}",
                ]
            ),
        ]

    simulated_switches = [
        record for record in active if record.generator == SIMULATED_SWITCH
    ]
    simulated_switches.sort(key=lambda record: instance_order[record.slug])
    for record in simulated_switches:
        sim = record.role.simulation
        assert sim is not None
        unique_id = record.entity_id.split(".", 1)[1]
        backing = equipment_state_entity_id(record.entity_id)
        gate = equipment_gate_entity_id(record.entity_id)
        phase = _equipment_phase(instance_order, record)
        duty = "%s > %s" % (
            _sine_expression(sim.low, sim.high, sim.period_seconds, phase),
            (sim.high + sim.low) / 2,
        )
        lines += [
            f"      - name: {unique_id.replace('_', ' ')}",
            f"        unique_id: {unique_id}",
            "        state: >-",
            f"          {{{{ is_state('{backing}', 'on') if is_state('{gate}', 'on')",
            f"             else {duty} }}}}",
            "        turn_on:",
            "          - action: input_boolean.turn_on",
            "            target:",
            f"              entity_id: {backing}",
            "          - action: input_boolean.turn_on",
            "            target:",
            f"              entity_id: {gate}",
            "        turn_off:",
            "          - action: input_boolean.turn_off",
            "            target:",
            f"              entity_id: {backing}",
            "          - action: input_boolean.turn_on",
            "            target:",
            f"              entity_id: {gate}",
        ]

    simulated_numbers = [
        record for record in active if record.generator == SIMULATED_NUMBER
    ]
    simulated_numbers.sort(key=lambda record: instance_order[record.slug])
    if simulated_numbers:
        lines += [
            "  # ---------------------------------------------------------------",
            "  # simulated 0-10 devices (free-running until written, then pinned)",
            "  # ---------------------------------------------------------------",
            "  - number:",
        ]
    for record in simulated_numbers:
        sim = record.role.simulation
        assert sim is not None
        unique_id = record.entity_id.split(".", 1)[1]
        backing = equipment_level_entity_id(record.entity_id)
        gate = equipment_gate_entity_id(record.entity_id)
        lines += [
            f"      - name: {unique_id.replace('_', ' ')}",
            f"        unique_id: {unique_id}",
            f"        min: {EQUIPMENT_SPEED_MINIMUM}",
            f"        max: {EQUIPMENT_SPEED_MAXIMUM}",
            "        step: 1",
            "        state: >-",
            "          "
            + _mirror_state(
                sim, backing, gate, _equipment_phase(instance_order, record)
            ),
            "        set_value:",
            "          - action: input_number.set_value",
            "            target:",
            f"              entity_id: {backing}",
            "            data:",
            '              value: "{{ value }}"',
            "          - action: input_boolean.turn_on",
            "            target:",
            f"              entity_id: {gate}",
        ]

    percentage_fans = [
        record for record in active if record.generator == "template_fan"
    ]
    if percentage_fans:
        lines += [
            "  # ---------------------------------------------------------------",
            "  # percentage fans (state and percentage backed by helpers)",
            "  # ---------------------------------------------------------------",
            "  - fan:",
        ]
    for record in percentage_fans:
        unique_id = record.entity_id.split(".", 1)[1]
        state_backing = f"input_boolean.{unique_id}"
        percentage_backing = f"input_number.{unique_id}_value"
        lines += [
            f"      - name: {unique_id.replace('_', ' ')}",
            f"        unique_id: {unique_id}",
            f"        state: \"{{{{ is_state('{state_backing}', 'on') }}}}\"",
            f"        percentage: \"{{{{ states('{percentage_backing}') | int(0) }}}}\"",
            "        turn_on:",
            "          action: input_boolean.turn_on",
            "          target:",
            f"            entity_id: {state_backing}",
            "        turn_off:",
            "          - action: input_boolean.turn_off",
            "            target:",
            f"              entity_id: {state_backing}",
            "          - action: input_number.set_value",
            "            target:",
            f"              entity_id: {percentage_backing}",
            "            data:",
            "              value: 0",
            "        set_percentage:",
            "          - action: input_number.set_value",
            "            target:",
            f"              entity_id: {percentage_backing}",
            "            data:",
            '              value: "{{ percentage }}"',
            "          - choose:",
            '              - conditions: "{{ percentage | int(0) > 0 }}"',
            "                sequence:",
            "                  - action: input_boolean.turn_on",
            "                    target:",
            f"                      entity_id: {state_backing}",
            "            default:",
            "              - action: input_boolean.turn_off",
            "                target:",
            f"                  entity_id: {state_backing}",
        ]

    binary_light_sensors = [
        record for record in active if record.generator == "aggregate_light_sensor"
    ]
    if binary_light_sensors:
        lines += [
            "  # ---------------------------------------------------------------",
            "  # aggregate light-state sensors used by automatic cycle tracking",
            "  # ---------------------------------------------------------------",
            "  - binary_sensor:",
        ]
    for record in binary_light_sensors:
        unique_id = record.entity_id.split(".", 1)[1]
        terms: list[str] = []
        for candidate in by_slug[record.slug]:
            if candidate.role_id in {
                "lighting.growlight_switch",
                "lighting.growlight_dimmable",
            }:
                terms.append(f"is_state('{candidate.entity_id}', 'on')")
            elif candidate.role_id == "dashboard_equipment.growlight":
                # A simulated grow light has no on/off state of its own: its
                # 0-10 intensity reaching zero *is* lights-off, which is why the
                # waveform is declared to reach zero.
                terms.append(f"states('{candidate.entity_id}') | float(0) > 0")
        state = " or ".join(terms)
        lines += [
            f"      - name: {unique_id.replace('_', ' ')}",
            f"        unique_id: {unique_id}",
            "        device_class: light",
            f'        state: "{{{{ {state} }}}}"',
        ]

    dimmable_lights = [
        record for record in active if record.generator == "template_light"
    ]
    if dimmable_lights:
        lines += [
            "  # ---------------------------------------------------------------",
            "  # dimmable lights (state and level backed by helpers)",
            "  # ---------------------------------------------------------------",
            "  - light:",
        ]
    for record in dimmable_lights:
        unique_id = record.entity_id.split(".", 1)[1]
        state_backing = f"input_boolean.{unique_id}"
        level_backing = f"input_number.{unique_id}_brightness"
        lines += [
            f"      - name: {unique_id.replace('_', ' ')}",
            f"        unique_id: {unique_id}",
            f"        state: \"{{{{ is_state('{state_backing}', 'on') }}}}\"",
            f"        level: \"{{{{ states('{level_backing}') | int(128) }}}}\"",
            "        turn_on:",
            "          action: input_boolean.turn_on",
            "          target:",
            f"            entity_id: {state_backing}",
            "        turn_off:",
            "          action: input_boolean.turn_off",
            "          target:",
            f"            entity_id: {state_backing}",
            "        set_level:",
            "          - action: input_number.set_value",
            "            target:",
            f"              entity_id: {level_backing}",
            "            data:",
            '              value: "{{ brightness }}"',
            "          - action: input_boolean.turn_on",
            "            target:",
            f"              entity_id: {state_backing}",
        ]

    lines += ["", "input_boolean:"]
    boolean_backings = [
        record for record in active if record.generator == "input_boolean"
    ]
    for record in boolean_backings:
        object_id = record.entity_id.split(".", 1)[1]
        if record.role_id == "simulation.irrigation_pump_stuck_state":
            name = f"sim e2e {record.slug} irrigation_pump_stuck"
        elif record.role_id.startswith(
            "simulation.irrigation"
        ) or record.role_id.startswith("simulation.drain"):
            kind = object_id.rsplit("_", 2)[-2] + "_pump"
            name = f"sim e2e {record.slug} {kind}"
        else:
            name = object_id.replace("_", " ")
        lines += [
            f"  {object_id}:",
            f"    name: {name}",
            *(
                []
                if record.role_id == "simulation.irrigation_pump_state"
                and record.slug == "vwc_veg"
                else ["    initial: false"]
            ),
        ]
    lines += ["", "input_number:"]
    for instance in (
        instance for profile in PROFILES for instance in profile.instances
    ):
        telemetry = [
            record
            for record in by_slug.get(instance.slug, [])
            if record.generator == "input_number" and record.role.simulation is not None
        ]
        telemetry.sort(
            key=lambda record: record.role.simulation.state_class == "total_increasing"
        )
        for record in telemetry:
            sim = record.role.simulation
            object_id = record.entity_id.split(".", 1)[1]
            if sim.state_class == "total_increasing":
                minimum, maximum, step, initial = 0, 100000, 0.001, 5.0
            else:
                minimum = (
                    sim.control_minimum
                    if sim.control_minimum is not None
                    else min(0, sim.low)
                )
                maximum = (
                    sim.control_maximum
                    if sim.control_maximum is not None
                    else sim.high * 2
                )
                step = sim.control_step if sim.control_step is not None else 0.01
                initial = (
                    sim.control_initial
                    if sim.control_initial is not None
                    # Spread the starting values across the range so a category's
                    # sensors differ before a test writes anything. With one
                    # sensor this is the midpoint.
                    else round(
                        sim.low
                        + (sim.high - sim.low)
                        * record.ordinal
                        / (record.assignment.count + 1),
                        2,
                    )
                )
            label = _telemetry_label(record)
            if object_id.startswith("sim_"):
                label = f"sim {label}"
            lines += [
                f"  {object_id}:",
                f"    name: {label}",
                f"    min: {minimum}",
                f"    max: {maximum}",
                f"    step: {step}",
                f"    initial: {initial}",
                *([f'    unit_of_measurement: "{sim.unit}"'] if sim.unit else []),
                "    mode: box",
            ]
    for record in active:
        if record.generator != "brightness_input":
            continue
        object_id = record.entity_id.split(".", 1)[1]
        lines += [
            f"  {object_id}:",
            f"    name: {object_id.replace('_', ' ')}",
            "    min: 0",
            "    max: 255",
            "    step: 1",
            "    initial: 128",
            "    mode: slider",
        ]
    for record in active:
        if record.generator not in {
            "fan_speed_input",
            "fan_percentage_input",
            EQUIPMENT_LEVEL_INPUT,
        }:
            continue
        object_id = record.entity_id.split(".", 1)[1]
        maximum = 100 if record.generator == "fan_percentage_input" else 10
        lines += [
            f"  {object_id}:",
            f"    name: {object_id.replace('_', ' ')}",
            "    min: 0",
            f"    max: {maximum}",
            "    step: 1",
            "    initial: 0",
            "    mode: slider",
        ]
    hygrostats = [
        record for record in active if record.generator == "generic_hygrostat"
    ]
    if hygrostats:
        lines += ["", "generic_hygrostat:"]
    for record in hygrostats:
        object_id = record.entity_id.split(".", 1)[1]
        device_class = (
            "dehumidifier" if "dehumidifier" in record.role_id else "humidifier"
        )
        target = 60 if device_class == "dehumidifier" else 50
        lines += [
            f"  - name: {object_id.replace('_', ' ')}",
            f"    unique_id: {object_id}",
            f"    humidifier: input_boolean.{object_id}",
            f"    target_sensor: input_number.e2e_{record.slug}_humidity",
            f"    device_class: {device_class}",
            f"    target_humidity: {target}",
            "    dry_tolerance: 0.5",
            "    wet_tolerance: 0.5",
            "    initial_state: false",
        ]
    ac_infinity_entities = [
        record for record in active if record.generator == "ac_infinity"
    ]
    if ac_infinity_entities:
        lines += ["", "ac_infinity:", "  entities:"]
    for record in ac_infinity_entities:
        registry = record.assignment.registry
        assert registry is not None
        lines += [
            f"    - entity_id: {record.entity_id}",
            f"      translation_key: {registry.translation_key}",
            f"      device_key: {registry.device_key_rule.format(slug=record.slug)}",
            f"      device_name: {registry.device_name}",
        ]
    source_air = {
        record.role_id: record.entity_id
        for record in active
        if record.profile == "source_air"
    }
    if {
        "source_air.temperature",
        "source_air.humidity",
    } <= source_air.keys():
        lines += [
            "",
            "script:",
            "  e2e_reset_source_air:",
            "    alias: E2E Reset Source Air",
            "    description: Restore the documented neutral lung-room baseline",
            "    sequence:",
            "      - action: input_number.set_value",
            "        target:",
            f"          entity_id: {source_air['source_air.temperature']}",
            "        data:",
            f"          value: {SOURCE_AIR_NEUTRAL_TEMPERATURE}",
            "      - action: input_number.set_value",
            "        target:",
            f"          entity_id: {source_air['source_air.humidity']}",
            "        data:",
            f"          value: {SOURCE_AIR_NEUTRAL_HUMIDITY}",
            "    mode: restart",
        ]
    fixture_entities = [
        record.entity_id for record in active if record.generator == LOCAL_FILE_CAMERA
    ]
    if fixture_entities:
        lines += [
            "",
            "# Config-entry fixtures provisioned by the card's e2e-setup.ts:",
        ]
        lines += [
            f"# e2e_fixture_entity: {entity_id}" for entity_id in fixture_entities
        ]
    return "\n".join(lines) + "\n"


def extract_generated_entity_ids(package_text: str) -> list[str]:
    """Extract entity IDs from the deterministic package format."""

    ids: list[str] = []
    section: str | None = None
    template_domain: str | None = None
    for line in package_text.splitlines():
        if line and not line.startswith(" ") and line.endswith(":"):
            section = line[:-1]
            template_domain = None
            continue
        stripped = line.strip()
        if stripped.startswith("# e2e_fixture_entity:"):
            ids.append(stripped.split(":", 1)[1].strip())
            continue
        if section == "template":
            if stripped == "sensor:":
                template_domain = "sensor"
            elif stripped in {
                "- sensor:",
                "- switch:",
                "- binary_sensor:",
                "- light:",
                "- fan:",
                "- number:",
                "- weather:",
            }:
                template_domain = stripped.removeprefix("- ").removesuffix(":")
            elif stripped.startswith("unique_id:") and template_domain:
                ids.append(f"{template_domain}.{stripped.split(':', 1)[1].strip()}")
        elif section in {"input_boolean", "input_number"}:
            match = re.fullmatch(r"  ([a-z0-9_]+):", line)
            if match:
                ids.append(f"{section}.{match.group(1)}")
        elif section == "generic_hygrostat" and stripped.startswith("- name:"):
            name = stripped.split(":", 1)[1].strip()
            ids.append(f"humidifier.{_ha_object_id(name)}")
        elif section == "ac_infinity" and stripped.startswith("- entity_id:"):
            ids.append(stripped.split(":", 1)[1].strip())
    return ids


def validate_generated_entities(
    generated_entity_ids: Sequence[str], records: Sequence[EntityRecord] | None = None
) -> list[str]:
    """Compare actual generated IDs with covered declarations."""

    expected_records = [
        record
        for record in (records or expand_entities())
        if record.status is Status.COVERED
    ]
    expected = {record.entity_id: record for record in expected_records}
    errors: list[str] = []
    seen: set[str] = set()
    for entity_id in generated_entity_ids:
        if entity_id in seen:
            errors.append(f"generated duplicate entity id: {entity_id}")
        seen.add(entity_id)
        record = expected.get(entity_id)
        if record is None:
            errors.append(f"generated entity has no declared covered role: {entity_id}")
            continue
        actual_domain = entity_id.partition(".")[0]
        if actual_domain != record.domain:
            errors.append(
                f"generated domain mismatch for {entity_id}: role {record.role_id} expects {record.domain}"
            )
    for entity_id, record in expected.items():
        if entity_id not in seen:
            errors.append(
                f"covered role {record.role_id}/{record.profile} has no generated entity: {entity_id}"
            )
    return errors


def render_docs_section() -> str:
    """Render the contract-derived E2E coverage matrix."""

    lines = [
        DOCS_BEGIN,
        "<!-- Regenerate with ./scripts/gen-e2e-sensors; do not edit this table. -->",
        "",
        "| Role | Category | Capability profile | Entity naming rule | Domain | Cardinality | Behavior | Delivery |",
        "|---|---|---|---|---|---|---|---|",
    ]
    profiles = _profile_map(PROFILES)
    for role in ROLES:
        for assignment in role.assignments:
            profile = profiles[assignment.profile]
            slugs = ", ".join(instance.slug for instance in profile.instances)
            profile_label = f"`{profile.id}` ({slugs})"
            delivery = (
                "covered"
                if assignment.status is Status.COVERED
                else f"planned in [#{assignment.delivery_ticket}](https://github.com/Venosta-web/growspace_manager_workspace/issues/{assignment.delivery_ticket})"
            )
            lines.append(
                f"| `{role.id}` | {role.category} | {profile_label} | `{assignment.entity_id_rule}` | `{assignment.domain}` | {role.cardinality.label} ({assignment.count}) | {assignment.behavior.value} | {delivery} |"
            )
    lines += ["", DOCS_END]
    return "\n".join(lines)


def replace_docs_section(document: str, section: str | None = None) -> str:
    """Replace the marked generated docs section."""

    generated = section or render_docs_section()
    pattern = re.compile(rf"{re.escape(DOCS_BEGIN)}.*?{re.escape(DOCS_END)}", re.DOTALL)
    if not pattern.search(document):
        raise ValueError(f"{DOCS_FILE} is missing generated coverage markers")
    return pattern.sub(generated, document)


def _resolve_card_root(workspace: Path, value: str | None) -> Path:
    if value:
        return Path(value).resolve()
    return (workspace.parent / "lovelace-growspace-manager-card").resolve()


def _output_map(workspace: Path, card_root: Path) -> dict[Path, str]:
    docs_path = workspace / DOCS_FILE
    docs = replace_docs_section(docs_path.read_text())
    return {
        workspace / HA_PACKAGE: render_ha_package(),
        card_root / CARD_MANIFEST: render_card_manifest(),
        docs_path: docs,
    }


def validate_outputs(workspace: Path, card_root: Path) -> list[str]:
    """Validate the contract and every generated adapter in the workspace."""

    errors = validate_contract()
    if errors:
        return errors
    outputs = _output_map(workspace, card_root)
    for path, expected in outputs.items():
        if not path.exists():
            errors.append(f"missing generated output: {path}")
        elif path.read_text() != expected:
            errors.append(f"generated output is stale: {path}")

    package_path = workspace / HA_PACKAGE
    if package_path.exists():
        generated_ids = extract_generated_entity_ids(package_path.read_text())
        errors.extend(validate_generated_entities(generated_ids))
    else:
        generated_ids = []

    manifest_path = card_root / CARD_MANIFEST
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text())
        except json.JSONDecodeError as err:
            errors.append(f"invalid generated setup manifest {manifest_path}: {err}")
        else:
            errors.extend(validate_setup_manifest(manifest, generated_ids))
            errors.extend(validate_fixture_assets(manifest, workspace / "ha-dev"))
    return errors


def generate_outputs(workspace: Path, card_root: Path) -> None:
    """Write every derived adapter after validating the declarations."""

    errors = validate_contract()
    if errors:
        raise ValueError("\n".join(errors))
    for path, content in _output_map(workspace, card_root).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


def remedy(card_root: Path) -> str:
    """Explain how to resolve a `check` failure without losing newer behavior.

    A contract failure is a declaration the generator cannot express, so
    regenerating would only rewrite the adapters around it. Every other failure
    is drift in a generated adapter, and the generator is the only thing allowed
    to write one — including the card manifest, which lives in a different
    repository from both the declarations and this check, so a reader staring at
    sixty entity errors has no reason to guess that one hub command fixes them.
    """

    if validate_contract():
        return (
            "\nThe declarations in e2e/entity_coverage.py are themselves "
            "inconsistent;\nregenerating cannot help. Fix the contract above "
            "first."
        )
    return (
        "\nThe declarations are consistent — every error above is a generated "
        "adapter\nthat no longer matches them. First confirm this hub checkout "
        "and the selected\ncard checkout are the intended revision pair; "
        "regenerating from a stale hub can\nremove newer profile behavior. Then "
        "regenerate all adapters from the hub:\n"
        f"\n  ./scripts/gen-e2e-sensors --card-root {card_root}\n"
    )


def _summary() -> str:
    records = expand_entities()
    covered = [record for record in records if record.status is Status.COVERED]
    return (
        f"{len(ROLES)} roles declared; {len(covered)} covered entities; "
        f"{len(records) - len(covered)} planned entities"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("generate", "check"))
    parser.add_argument(
        "--workspace", default=str(Path(__file__).resolve().parent.parent)
    )
    parser.add_argument("--card-root")
    args = parser.parse_args(argv)
    workspace = Path(args.workspace).resolve()
    card_root = _resolve_card_root(workspace, args.card_root)

    if args.mode == "generate":
        generate_outputs(workspace, card_root)
        print(f"  wrote {HA_PACKAGE}")
        print(f"  wrote {card_root / CARD_MANIFEST}")
        print(f"  updated {DOCS_FILE}")
        print(f"  {_summary()}")
        return 0

    errors = validate_outputs(workspace, card_root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(remedy(card_root))
        return 1
    print(f"E2E entity coverage contract is consistent ({_summary()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
