"""Service calls on a set-up entry reach the device and trigger a fresh poll."""

from __future__ import annotations

import datetime
from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.helios_easycontrols3.const import DOMAIN
from custom_components.helios_easycontrols3.easycontrols3_instance import (
    EasyControls3Instance,
)
from custom_components.helios_easycontrols3.kwl_states import KWLState

from .conftest import HOST, SERIAL, set_state


@pytest.fixture
def polls() -> Generator[list[None]]:
    """Answer every poll like mock_unit does, and record that it happened."""
    polls: list[None] = []

    async def read(self: EasyControls3Instance) -> None:
        set_state(
            self,
            serial_nr=SERIAL,
            device_model="KWL 360 W ET",
            device_type="KWL",
            # The timed function entities are only available with the extended block
            extended_supported=True,
        )
        polls.append(None)

    with patch.object(EasyControls3Instance, "read_current_data", read):
        yield polls


@pytest.mark.parametrize(
    ("platform", "key", "service", "data", "method", "args", "kwargs"),
    [
        (
            "number",
            "atHomeFanSpeed",
            "set_value",
            {"value": 55},
            "set_fan_speed",
            (55, KWLState.AtHome),
            {},
        ),
        (
            "number",
            "homeAirTempTarget",
            "set_value",
            {"value": 21},
            "set_home_air_temp_target",
            (21.0,),
            {},
        ),
        (
            "switch",
            "OnOffSwitch",
            "turn_off",
            {},
            "turn_off_on",
            (),
            {"request_turn_off": True},
        ),
        (
            "switch",
            "weeklyTimerSwitch",
            "turn_on",
            {},
            "set_weekly_timer_enabled",
            (True,),
            {},
        ),
        (
            "select",
            "State",
            "select_option",
            {"option": "Away"},
            "switch_mode",
            (KWLState.Away,),
            {},
        ),
        (
            "select",
            "TempControlMode",
            "select_option",
            {"option": "Extract"},
            "set_supply_heating_adjust_mode",
            (1,),
            {},
        ),
        (
            "time",
            "intensiveDuration",
            "set_value",
            {"time": "01:30:00"},
            "set_intensive_duration",
            (datetime.time(1, 30),),
            {},
        ),
        (
            "date",
            "timedFunctionStart",
            "set_value",
            {"date": "2027-01-02"},
            "set_timed_function_start",
            (datetime.date(2027, 1, 2),),
            {},
        ),
    ],
)
async def test_service_call_writes_to_the_device_and_refreshes(
    hass: HomeAssistant,
    polls: list[None],
    platform: str,
    key: str,
    service: str,
    data: dict[str, Any],
    method: str,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, title=HOST, unique_id=HOST, data={"host": HOST}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    entity_id = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{SERIAL}_{key}"
    )
    assert entity_id is not None
    polled = len(polls)

    with patch.object(EasyControls3Instance, method, AsyncMock()) as write:
        await hass.services.async_call(
            platform, service, {"entity_id": entity_id, **data}, blocking=True
        )

    write.assert_awaited_once_with(*args, **kwargs)
    assert len(polls) == polled + 1

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
