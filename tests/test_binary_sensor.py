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
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in BINARY_SENSORS}

# Description key -> device property the binary sensor passes through
PROPERTIES = {
    "Defrosting": "Defrosting",
    "EmergencyStop": "EmergencyStopActivated",
    "BypassOpen": "BypassOpen",
    "ioError": "IoError",
    "ioHeater": "IoHeater",
    "ioExtraHeater": "IoExtraHeater",
    "limpMode": "LimpMode",
    "constantAirflowAlert": "ConstantAirflowAlert",
    "deviceEnabled": "DeviceEnabled",
    "torConnected": "TorConnected",
    "cfLimiterActive": "CfLimiterActive",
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
        setattr(device, prop, value)
        assert entity.is_on is value


async def test_constant_flow_limiter_only_with_constant_flow() -> None:
    device = blank_device()

    _, entities = await setup_platform(binary_sensor, device)
    assert set(entities) == set(DESCRIPTIONS) - {"cfLimiterActive"}

    device._cfSupported = True
    _, entities = await setup_platform(binary_sensor, device)
    assert set(entities) == set(DESCRIPTIONS)
