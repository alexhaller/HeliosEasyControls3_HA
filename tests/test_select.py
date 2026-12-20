"""Every select maps its register value to an option and writes the value back."""

from __future__ import annotations

import pytest

from custom_components.helios_easycontrols3 import select
from custom_components.helios_easycontrols3.kwl_states import KWLState
from custom_components.helios_easycontrols3.select import SELECTS, EasyControls3Select

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    set_state,
    setup_platform,
)

DESCRIPTIONS = {description.key: description for description in SELECTS}

# Description key -> (device property read, device method written, value -> option)
REGISTERS: dict[str, tuple[str, str, dict[int, str]]] = {
    "TempControlMode": (
        "supply_heating_adjust_mode",
        "set_supply_heating_adjust_mode",
        {0: "Supply", 1: "Extract", 2: "Extract+"},
    ),
    "heatExchanger": (
        "heat_exchanger",
        "set_heat_exchanger",
        {1: "Plastic", 2: "Enthalpy"},
    ),
    "rhLevelMode": (
        "rh_level_mode",
        "set_rh_level_mode",
        {0: "Automatic", 1: "Manual"},
    ),
    "timedFunctionMode": (
        "timed_function_mode",
        "set_timed_function_mode",
        {0: "At Home", 1: "Away", 2: "Standby"},
    ),
}
STATES = ["AtHome", "Away", "Intensive", "Individual"]


def test_every_select_is_covered() -> None:
    assert len(DESCRIPTIONS) == len(SELECTS)
    assert set(DESCRIPTIONS) == set(REGISTERS) | {"State"}


async def test_all_selects_are_always_created() -> None:
    _, entities = await setup_platform(select, blank_device())

    assert set(entities) == set(DESCRIPTIONS)
    assert all(entity.current_option is None for entity in entities.values())


@pytest.mark.parametrize("key", REGISTERS)
def test_option_follows_the_register_value(key: str) -> None:
    prop, _, options = REGISTERS[key]
    device = mock_device()
    entity = EasyControls3Select(mock_coordinator(device), DESCRIPTIONS[key])

    assert entity.unique_id == f"{SERIAL}_{key}"
    assert entity.options == list(options.values())
    for value, option in options.items():
        setattr(device.state, prop, value)
        assert entity.current_option == option
    # A value the web UI does not offer, and a register not read yet
    for value in (99, None):
        setattr(device.state, prop, value)
        assert entity.current_option is None


@pytest.mark.parametrize(
    ("key", "value", "option"),
    [
        (key, value, option)
        for key, (_, _, options) in REGISTERS.items()
        for value, option in options.items()
    ],
)
async def test_selecting_writes_the_register_value(
    key: str, value: int, option: str
) -> None:
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Select(coordinator, DESCRIPTIONS[key])

    await entity.async_select_option(option)

    getattr(device, REGISTERS[key][1]).assert_awaited_once_with(value)
    coordinator.async_request_refresh.assert_awaited_once_with()


@pytest.mark.parametrize("state", [*KWLState, None])
def test_state_select_follows_the_operating_mode(state: KWLState | None) -> None:
    device = mock_device()
    device.state.kwl_state = state
    entity = EasyControls3Select(mock_coordinator(device), DESCRIPTIONS["State"])

    assert entity.unique_id == f"{SERIAL}_State"
    assert entity.options == STATES
    assert entity.current_option == (state.name if state is not None else None)


@pytest.mark.parametrize("state", list(KWLState))
async def test_state_select_switches_the_mode(state: KWLState) -> None:
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Select(coordinator, DESCRIPTIONS["State"])

    await entity.async_select_option(state.name)

    device.switch_mode.assert_awaited_once_with(state)
    coordinator.async_request_refresh.assert_awaited_once_with()


async def test_timed_function_mode_is_unavailable_without_the_extended_block() -> None:
    device = blank_device()
    coordinator, entities = await setup_platform(select, device)
    entity = entities["timedFunctionMode"]

    assert entity.available is False
    assert all(
        other.available for key, other in entities.items() if key != "timedFunctionMode"
    )
    set_state(device, extended_supported=True)
    assert entity.available is True
    coordinator.last_update_success = False
    assert entity.available is False
