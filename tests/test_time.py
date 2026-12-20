"""Every duration reads its own device value and writes it back."""

from __future__ import annotations

import datetime

import pytest

from custom_components.helios_easycontrols3 import time
from custom_components.helios_easycontrols3.time import TIMES, EasyControls3Time

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in TIMES}

# Description key -> (device property read, device method written)
DURATIONS = {
    "intensiveDuration": ("intensive_duration", "set_intensive_duration"),
    "extraModeDuration": ("extra_mode_duration", "set_extra_mode_duration"),
    "individualModeDuration": (
        "individual_mode_duration",
        "set_individual_mode_duration",
    ),
}


def test_every_time_is_covered() -> None:
    assert len(DESCRIPTIONS) == len(TIMES)
    assert set(DESCRIPTIONS) == set(DURATIONS)


async def test_all_times_are_always_created() -> None:
    _, entities = await setup_platform(time, blank_device())

    assert set(entities) == set(DESCRIPTIONS)
    assert all(entity.native_value is None for entity in entities.values())


@pytest.mark.parametrize("key", DURATIONS)
def test_state_follows_the_device_property(key: str) -> None:
    device = mock_device()
    entity = EasyControls3Time(mock_coordinator(device), DESCRIPTIONS[key])

    assert entity.unique_id == f"{SERIAL}_{key}"
    for value in (datetime.time(0, 45), None):
        setattr(device.state, DURATIONS[key][0], value)
        assert entity.native_value == value


@pytest.mark.parametrize("key", DURATIONS)
async def test_setting_writes_the_duration(key: str) -> None:
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Time(coordinator, DESCRIPTIONS[key])

    await entity.async_set_value(datetime.time(1, 30))

    getattr(device, DURATIONS[key][1]).assert_awaited_once_with(datetime.time(1, 30))
    coordinator.async_request_refresh.assert_awaited_once_with()
