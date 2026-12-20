"""Both timed function dates read their own device value and write it back."""

from __future__ import annotations

import datetime

import pytest

from custom_components.helios_easycontrols3 import date
from custom_components.helios_easycontrols3.date import DATES, EasyControls3Date

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in DATES}

# Description key -> (device property read, device method written)
TIMED_FUNCTION = {
    "timedFunctionStart": ("TimedFunctionStart", "setTimedFunctionStart"),
    "timedFunctionEnd": ("TimedFunctionEnd", "setTimedFunctionEnd"),
}


def test_every_date_is_covered() -> None:
    assert len(DESCRIPTIONS) == len(DATES)
    assert set(DESCRIPTIONS) == set(TIMED_FUNCTION)


async def test_all_dates_are_always_created() -> None:
    _, entities = await setup_platform(date, blank_device())

    assert set(entities) == set(DESCRIPTIONS)
    assert all(entity.native_value is None for entity in entities.values())


@pytest.mark.parametrize("key", TIMED_FUNCTION)
def test_state_follows_the_device_property(key: str) -> None:
    device = mock_device()
    entity = EasyControls3Date(mock_coordinator(device), DESCRIPTIONS[key])

    assert entity.unique_id == f"{SERIAL}_{key}"
    for value in (datetime.date(2027, 1, 2), None):
        setattr(device, TIMED_FUNCTION[key][0], value)
        assert entity.native_value == value


@pytest.mark.parametrize("key", TIMED_FUNCTION)
async def test_setting_writes_the_date(key: str) -> None:
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Date(coordinator, DESCRIPTIONS[key])

    await entity.async_set_value(datetime.date(2027, 1, 2))

    getattr(device, TIMED_FUNCTION[key][1]).assert_awaited_once_with(
        datetime.date(2027, 1, 2)
    )
    coordinator.async_request_refresh.assert_awaited_once_with()
