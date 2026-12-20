"""Both timed function dates read their own device value and write it back."""

from __future__ import annotations

import datetime

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.helios_easycontrols3 import date
from custom_components.helios_easycontrols3.date import DATES, EasyControls3Date

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    set_state,
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in DATES}

# Description key -> (device property read, device method written)
TIMED_FUNCTION = {
    "timedFunctionStart": ("timed_function_start", "set_timed_function_start"),
    "timedFunctionEnd": ("timed_function_end", "set_timed_function_end"),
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
        setattr(device.state, TIMED_FUNCTION[key][0], value)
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


@pytest.mark.parametrize("key", TIMED_FUNCTION)
@pytest.mark.parametrize(
    "value", [datetime.date(2000, 1, 1), datetime.date(2255, 12, 31)]
)
async def test_first_and_last_storable_date_are_written(
    key: str, value: datetime.date
) -> None:
    device = mock_device()
    entity = EasyControls3Date(mock_coordinator(device), DESCRIPTIONS[key])

    await entity.async_set_value(value)

    getattr(device, TIMED_FUNCTION[key][1]).assert_awaited_once_with(value)


@pytest.mark.parametrize("key", TIMED_FUNCTION)
@pytest.mark.parametrize(
    "value", [datetime.date(1999, 12, 31), datetime.date(2256, 1, 1)]
)
async def test_date_the_unit_cannot_store_is_rejected(
    key: str, value: datetime.date
) -> None:
    """The year goes into one byte counted from 2000."""
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Date(coordinator, DESCRIPTIONS[key])

    with pytest.raises(ServiceValidationError) as excinfo:
        await entity.async_set_value(value)

    assert excinfo.value.translation_key == "date_out_of_range"
    assert excinfo.value.translation_placeholders == {
        "minimum": "2000-01-01",
        "maximum": "2255-12-31",
    }
    getattr(device, TIMED_FUNCTION[key][1]).assert_not_awaited()
    coordinator.async_request_refresh.assert_not_awaited()


@pytest.mark.parametrize("key", TIMED_FUNCTION)
async def test_dates_are_unavailable_without_the_extended_block(key: str) -> None:
    device = blank_device()
    coordinator, entities = await setup_platform(date, device)
    entity = entities[key]

    assert entity.available is False
    set_state(device, extended_supported=True)
    assert entity.available is True
    coordinator.last_update_success = False
    assert entity.available is False
