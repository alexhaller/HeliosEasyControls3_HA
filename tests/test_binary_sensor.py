"""Every binary sensor reads its own device flag."""

from __future__ import annotations

import pytest

from custom_components.helios_easycontrols3 import binary_sensor
from custom_components.helios_easycontrols3.binary_sensor import (
    BINARY_SENSORS,
    EasyControls3BinarySensor,
)

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    set_state,
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in BINARY_SENSORS}

# Description key -> device property the binary sensor passes through
PROPERTIES = {
    "Defrosting": "defrosting",
    "EmergencyStop": "emergency_stop_activated",
    "BypassOpen": "bypass_open",
    "ioError": "io_error",
    "ioHeater": "io_heater",
    "ioExtraHeater": "io_extra_heater",
    "limpMode": "limp_mode",
    "constantAirflowAlert": "constant_airflow_alert",
    "deviceEnabled": "device_enabled",
    "torConnected": "tor_connected",
    "cfLimiterActive": "cf_limiter_active",
}


def test_every_binary_sensor_is_covered() -> None:
    assert len(DESCRIPTIONS) == len(BINARY_SENSORS)
    assert set(DESCRIPTIONS) == set(PROPERTIES)


@pytest.mark.parametrize(("key", "prop"), PROPERTIES.items())
def test_state_follows_the_device_property(key: str, prop: str) -> None:
    device = mock_device()
    entity = EasyControls3BinarySensor(mock_coordinator(device), DESCRIPTIONS[key])

    assert entity.unique_id == f"{SERIAL}_{key}"
    for value in (True, False, None):
        setattr(device.state, prop, value)
        assert entity.is_on is value


async def test_constant_flow_limiter_only_with_constant_flow() -> None:
    device = blank_device()

    _, entities = await setup_platform(binary_sensor, device)
    assert set(entities) == set(DESCRIPTIONS) - {"cfLimiterActive"}

    set_state(device, cf_supported=True)
    _, entities = await setup_platform(binary_sensor, device)
    assert set(entities) == set(DESCRIPTIONS)


@pytest.mark.parametrize(
    ("key", "attribute"),
    [
        ("constantAirflowAlert", "extended_supported"),
        ("torConnected", "extended_supported"),
        ("cfLimiterActive", "cf_supported"),
    ],
)
async def test_optional_range_binary_sensor_follows_its_range(
    key: str, attribute: str
) -> None:
    device = blank_device()
    set_state(device, cf_supported=True, extended_supported=True)
    coordinator, entities = await setup_platform(binary_sensor, device)
    entity = entities[key]

    assert entity.available is True
    set_state(device, **{attribute: False})
    assert entity.available is False
    assert entities["Defrosting"].available is True
    set_state(device, **{attribute: True})
    coordinator.last_update_success = False
    assert entity.available is False
