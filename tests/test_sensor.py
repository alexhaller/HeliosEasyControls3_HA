"""Every sensor reads its own device value; optional ones follow the hardware."""

from __future__ import annotations

from typing import Any

import pytest

from custom_components.helios_easycontrols3 import sensor
from custom_components.helios_easycontrols3.KWLStates import CellState
from custom_components.helios_easycontrols3.sensor import SENSORS, EasyControls3Sensor

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    set_slot,
    set_state,
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in SENSORS}

# Description key -> device property the sensor passes through
PROPERTIES = {
    "OutsideTemperature": "OutsideTemperature",
    "SupplyTemperature": "SupplyTemperature",
    "IndoorTemperature": "IndoorTemperature",
    "ExhaustTemperature": "ExhaustTemperature",
    "AirRH": "AirRH",
    "CurrentFanSpeed": "CurrentFanSpeed",
    "ExtractFanRPM": "ExtractFanRPM",
    "SupplyFanRPM": "SupplyFanRPM",
    "filterChanged": "filterChanged",
    "filterDue": "filterDue",
    "FilterRemainingDays": "FilterRemainingDays",
    "TotalUptimeYears": "TotalUptimeYears",
    "TotalUptimeHours": "TotalUptimeHours",
    "CurrentUptimeHours": "CurrentUptimeHours",
    "RHSensorCount": "rhSensorCount",
    "CO2SensorCount": "co2SensorCount",
    "VOCSensorCount": "vocSensorCount",
    "ExtraTimerRemaining": "ExtraTimerRemaining",
    "BoostTimerRemaining": "BoostTimerRemaining",
    "IndividualTimerRemaining": "IndividualTimerRemaining",
    "multisensorTemp": "multisensorTemp",
    "multisensorRH": "multisensorRH",
    "co2Value": "co2Value",
    "ioExtractFan": "IoExtractFan",
    "ioSupplyFan": "IoSupplyFan",
    "rhLevel": "rhLevel",
    "co2Level": "co2Level",
    "mlvState": "MlvState",
    "cloudStatus": "CloudStatus",
    "supplyAirflow": "SupplyAirflow",
    "extractAirflow": "ExtractAirflow",
    "condensationPrevention": "condensationPrevention",
    "constantFanMax": "constantFanMax",
    "constantFanMin": "constantFanMin",
    "constantFanBalance": "constantFanBalance",
    "timedFunctionReturnMode": "timedFunctionReturnMode",
    "measuredSupply": "MeasuredSupply",
    "measuredExtract": "MeasuredExtract",
    "cfSupplyFanLoad": "cfSupplyFanLoad",
    "cfExtractFanLoad": "cfExtractFanLoad",
}

# Sensor tuple of the device state -> key prefix and number of slots
INDEXED = {
    "rh_sensors": ("rhSensor", 6),
    "co2_sensors": ("co2Sensor", 6),
    "voc_sensors": ("vocSensor", 4),
}
INDEXED_KEYS = {
    f"{prefix}_{index}" for prefix, count in INDEXED.values() for index in range(count)
}
CONSTANT_FLOW_KEYS = {
    "measuredSupply",
    "measuredExtract",
    "cfSupplyFanLoad",
    "cfExtractFanLoad",
}
EXTENDED_KEYS = {
    "supplyAirflow",
    "extractAirflow",
    "condensationPrevention",
    "constantFanMax",
    "constantFanMin",
    "constantFanBalance",
    "timedFunctionReturnMode",
}
OPTIONAL_KEYS = (
    {"multisensorTemp", "multisensorRH", "co2Value"} | INDEXED_KEYS | CONSTANT_FLOW_KEYS
)


def test_every_sensor_is_covered() -> None:
    assert len(DESCRIPTIONS) == len(SENSORS)
    assert set(DESCRIPTIONS) == (
        set(PROPERTIES) | INDEXED_KEYS | {"CellState", "HeatRecoveryEfficiency"}
    )


@pytest.mark.parametrize(("key", "prop"), PROPERTIES.items())
def test_state_follows_the_device_property(key: str, prop: str) -> None:
    device = mock_device()
    setattr(device, prop, 42)
    entity = EasyControls3Sensor(mock_coordinator(device), DESCRIPTIONS[key])

    assert entity.unique_id == f"{SERIAL}_{key}"
    assert entity.native_value == 42
    setattr(device, prop, None)
    assert entity.native_value is None


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        (CellState.HeatRecovery, "HeatRecovery"),
        (CellState.Bypass, "Bypass"),
        (None, None),
    ],
)
def test_cell_state_is_reported_by_name(
    state: CellState | None, expected: str | None
) -> None:
    device = mock_device()
    device.CellState = state
    entity = EasyControls3Sensor(mock_coordinator(device), DESCRIPTIONS["CellState"])

    assert entity.native_value == expected


@pytest.mark.parametrize(
    ("supply", "outside", "indoor", "expected"),
    [
        (18.0, 0.0, 20.0, 90.0),
        (17.5, -5.0, 21.0, 86.5),
        (None, 0.0, 20.0, None),
        (18.0, None, 20.0, None),
        (18.0, 0.0, None, None),
        (18.0, 20.0, 20.0, None),
    ],
)
def test_heat_recovery_efficiency(
    supply: float | None,
    outside: float | None,
    indoor: float | None,
    expected: float | None,
) -> None:
    device = mock_device()
    device.SupplyTemperature = supply
    device.OutsideTemperature = outside
    device.IndoorTemperature = indoor
    entity = EasyControls3Sensor(
        mock_coordinator(device), DESCRIPTIONS["HeatRecoveryEfficiency"]
    )

    assert entity.native_value == expected


async def test_without_optional_hardware() -> None:
    _, entities = await setup_platform(sensor, blank_device())

    assert set(entities) == set(DESCRIPTIONS) - OPTIONAL_KEYS
    assert len(entities) == 35


@pytest.mark.parametrize(
    ("attribute", "value", "added"),
    [
        ("multisensor_temp", 21.5, {"multisensorTemp"}),
        ("multisensor_rh", 44, {"multisensorRH"}),
        ("co2_value", 600, {"co2Value"}),
        ("cf_supported", True, CONSTANT_FLOW_KEYS),
    ],
)
async def test_optional_sensor_is_created_with_its_hardware(
    attribute: str, value: Any, added: set[str]
) -> None:
    device = blank_device()
    set_state(device, **{attribute: value})

    _, entities = await setup_platform(sensor, device)

    assert set(entities) == (set(DESCRIPTIONS) - OPTIONAL_KEYS) | added


@pytest.mark.parametrize(
    ("attribute", "index"),
    [
        (attribute, index)
        for attribute, (_, count) in INDEXED.items()
        for index in range(count)
    ],
)
async def test_indexed_sensor_follows_its_slot(attribute: str, index: int) -> None:
    key = f"{INDEXED[attribute][0]}_{index}"
    device = blank_device()
    set_slot(device, attribute, index, 40 + index)

    _, entities = await setup_platform(sensor, device)

    assert set(entities) == (set(DESCRIPTIONS) - OPTIONAL_KEYS) | {key}
    entity = entities[key]
    assert entity.unique_id == f"{SERIAL}_{key}"
    assert entity.native_value == 40 + index
    assert entity.available is True
    # A sensor that stops reporting goes unavailable instead of showing a stale value
    set_slot(device, attribute, index, None)
    assert entity.native_value is None
    assert entity.available is False


async def test_co2_value_unavailable_once_it_stops_reporting() -> None:
    device = blank_device()
    set_state(device, co2_value=600)
    coordinator, entities = await setup_platform(sensor, device)
    entity = entities["co2Value"]

    assert entity.available is True
    set_state(device, co2_value=None)
    assert entity.available is False
    set_state(device, co2_value=600)
    coordinator.last_update_success = False
    assert entity.available is False


async def test_sensor_without_availability_rule_follows_the_coordinator() -> None:
    coordinator, entities = await setup_platform(sensor, blank_device())
    entity = entities["OutsideTemperature"]

    assert entity.native_value is None
    assert entity.available is True
    coordinator.last_update_success = False
    assert entity.available is False


async def test_extended_block_sensors_follow_the_extended_block() -> None:
    """Created either way, so no entity disappears; unavailable without the block."""
    device = blank_device()
    coordinator, entities = await setup_platform(sensor, device)

    assert EXTENDED_KEYS <= set(entities)
    assert {key for key, entity in entities.items() if not entity.available} == (
        EXTENDED_KEYS
    )
    set_state(device, extended_supported=True)
    assert all(entity.available for entity in entities.values())
    coordinator.last_update_success = False
    assert not any(entity.available for entity in entities.values())


async def test_constant_flow_sensors_unavailable_once_unsupported() -> None:
    device = blank_device()
    set_state(device, cf_supported=True)
    _, entities = await setup_platform(sensor, device)

    assert all(entities[key].available for key in CONSTANT_FLOW_KEYS)
    set_state(device, cf_supported=False)
    assert not any(entities[key].available for key in CONSTANT_FLOW_KEYS)
    assert entities["OutsideTemperature"].available is True
