"""Every switch reads its own device flag and writes it back through its setter."""

from __future__ import annotations

import pytest

from custom_components.helios_easycontrols3 import switch
from custom_components.helios_easycontrols3.switch import SWITCHES, EasyControls3Switch

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    set_slot,
    set_state,
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in SWITCHES}

# Description key -> (device property read, device method called with the new state)
SETTINGS = {
    "weeklyTimerSwitch": ("weekly_timer_enabled", "set_weekly_timer_enabled"),
    "FilterReminderEnabled": ("filter_reminder_enabled", "set_filter_reminder_enabled"),
    "rhControlHome": ("rh_control_home", "set_rh_control_home"),
    "rhControlAway": ("rh_control_away", "set_rh_control_away"),
    "rhControlBoost": ("rh_control_boost", "set_rh_control_boost"),
    "bypassSetting": ("bypass_setting", "set_bypass_setting"),
    "steplessBypass": ("stepless_bypass", "set_stepless_bypass"),
    "coolHeatRecovery": ("cool_heat_recovery", "set_cool_heat_recovery"),
    "extraEnabled": ("extra_enabled", "set_extra_enabled"),
    "timedFunctionEnabled": ("timed_function_enabled", "set_timed_function_enabled"),
    "co2ControlHome": ("co2_control_home", "set_co2_control_home"),
    "co2ControlAway": ("co2_control_away", "set_co2_control_away"),
    "co2ControlBoost": ("co2_control_boost", "set_co2_control_boost"),
}
CO2_KEYS = {"co2ControlHome", "co2ControlAway", "co2ControlBoost"}


def test_every_switch_is_covered() -> None:
    assert len(DESCRIPTIONS) == len(SWITCHES)
    assert set(DESCRIPTIONS) == set(SETTINGS) | {"OnOffSwitch"}


@pytest.mark.parametrize(
    ("key", "prop"),
    [("OnOffSwitch", "is_on")] + [(key, prop) for key, (prop, _) in SETTINGS.items()],
)
def test_state_follows_the_device_property(key: str, prop: str) -> None:
    device = mock_device()
    entity = EasyControls3Switch(mock_coordinator(device), DESCRIPTIONS[key])

    assert entity.unique_id == f"{SERIAL}_{key}"
    for value in (True, False, None):
        setattr(device.state, prop, value)
        assert entity.is_on is value


@pytest.mark.parametrize(
    ("key", "method"), [(key, method) for key, (_, method) in SETTINGS.items()]
)
@pytest.mark.parametrize("state", [True, False])
async def test_switching_writes_the_setting(key: str, method: str, state: bool) -> None:
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Switch(coordinator, DESCRIPTIONS[key])

    if state:
        await entity.async_turn_on()
    else:
        await entity.async_turn_off()

    getattr(device, method).assert_awaited_once_with(state)
    coordinator.async_request_refresh.assert_awaited_once_with()


@pytest.mark.parametrize("state", [True, False])
async def test_on_off_switch_powers_the_unit(state: bool) -> None:
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Switch(coordinator, DESCRIPTIONS["OnOffSwitch"])

    if state:
        await entity.async_turn_on()
    else:
        await entity.async_turn_off()

    device.turn_off_on.assert_awaited_once_with(request_turn_off=not state)
    coordinator.async_request_refresh.assert_awaited_once_with()


async def test_co2_control_only_with_a_co2_sensor() -> None:
    device = blank_device()

    _, entities = await setup_platform(switch, device)
    assert set(entities) == set(DESCRIPTIONS) - CO2_KEYS

    set_slot(device, "co2_sensors", 0, 500)
    _, entities = await setup_platform(switch, device)
    assert set(entities) == set(DESCRIPTIONS)


async def test_timed_function_is_unavailable_without_the_extended_block() -> None:
    device = blank_device()
    coordinator, entities = await setup_platform(switch, device)
    entity = entities["timedFunctionEnabled"]

    assert entity.available is False
    assert all(
        other.available
        for key, other in entities.items()
        if key != "timedFunctionEnabled"
    )
    set_state(device, extended_supported=True)
    assert entity.available is True
    coordinator.last_update_success = False
    assert entity.available is False
