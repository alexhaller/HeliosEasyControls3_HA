"""The fan entity bundles power, operating mode and fan speed."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.helios_easycontrols3 import EasyControls3Coordinator
from custom_components.helios_easycontrols3.easycontrols3_instance import WriteRejected
from custom_components.helios_easycontrols3.fan import (
    VentilationFan,
    async_setup_entry,
)
from custom_components.helios_easycontrols3.kwl_states import KWLState

from .conftest import set_state
from .test_device import _frame, _parsed


async def _fan(
    state: KWLState = KWLState.AtHome, on: bool = True, speed: int = 40
) -> tuple[EasyControls3Coordinator, VentilationFan]:
    coordinator = MagicMock(spec=EasyControls3Coordinator)
    device = _parsed(_frame())
    set_state(device, kwl_state=state, is_on=on, current_fan_speed=speed)
    device.turn_off_on = AsyncMock()
    device.switch_mode = AsyncMock()
    device.set_fan_speed = AsyncMock()
    coordinator.data = device
    coordinator.async_request_refresh = AsyncMock()
    hass = MagicMock()
    entry = MagicMock()
    entry.runtime_data = coordinator
    add_entities = MagicMock()
    await async_setup_entry(hass, entry, add_entities)
    (fan,) = add_entities.call_args.args[0]
    return coordinator, fan


async def test_state_follows_the_device() -> None:
    _, fan = await _fan(KWLState.Away, speed=35)

    assert fan.is_on is True
    assert fan.percentage == 35
    assert fan.preset_mode == "Away"
    assert fan.preset_modes == ["AtHome", "Away", "Intensive", "Individual"]
    assert fan.name is None


async def test_switched_off_unit_has_no_speed() -> None:
    _, fan = await _fan(on=False, speed=20)

    assert fan.is_on is False
    assert fan.percentage == 0


async def test_percentage_sets_the_speed_of_the_active_mode() -> None:
    coordinator, fan = await _fan(KWLState.Away)

    await fan.async_set_percentage(55)

    coordinator.data.set_fan_speed.assert_awaited_once_with(55, KWLState.Away)
    coordinator.async_request_refresh.assert_awaited()


async def test_zero_percent_switches_the_unit_off() -> None:
    coordinator, fan = await _fan()

    await fan.async_set_percentage(0)

    coordinator.data.turn_off_on.assert_awaited_once_with(request_turn_off=True)
    coordinator.data.set_fan_speed.assert_not_awaited()


async def test_individual_mode_speed_is_not_a_single_value() -> None:
    _, fan = await _fan(KWLState.Individual)

    with pytest.raises(ServiceValidationError) as excinfo:
        await fan.async_set_percentage(50)
    assert excinfo.value.translation_key == "individual_fan_speed"


async def test_preset_mode_switches_the_mode() -> None:
    coordinator, fan = await _fan()

    await fan.async_set_preset_mode("Intensive")

    coordinator.data.switch_mode.assert_awaited_once_with(KWLState.Intensive)


async def test_turn_on_powers_up_then_applies_mode_and_speed() -> None:
    coordinator, fan = await _fan(on=False)
    device = coordinator.data

    await fan.async_turn_on(percentage=60, preset_mode="Away")

    device.turn_off_on.assert_awaited_once_with(request_turn_off=False)
    device.switch_mode.assert_awaited_once_with(KWLState.Away)
    device.set_fan_speed.assert_awaited_once_with(60, KWLState.Away)


async def test_turn_on_a_running_unit_changes_nothing_else() -> None:
    coordinator, fan = await _fan()

    await fan.async_turn_on()

    coordinator.data.turn_off_on.assert_not_awaited()
    coordinator.data.switch_mode.assert_not_awaited()
    coordinator.data.set_fan_speed.assert_not_awaited()


@pytest.mark.parametrize(
    ("state", "preset_mode"),
    [(KWLState.AtHome, "Individual"), (KWLState.Individual, None)],
)
async def test_turn_on_rejects_an_individual_speed_before_writing(
    state: KWLState, preset_mode: str | None
) -> None:
    coordinator, fan = await _fan(state, on=False)
    device = coordinator.data

    with pytest.raises(ServiceValidationError) as excinfo:
        await fan.async_turn_on(percentage=60, preset_mode=preset_mode)

    assert excinfo.value.translation_key == "individual_fan_speed"
    device.turn_off_on.assert_not_awaited()
    device.switch_mode.assert_not_awaited()
    device.set_fan_speed.assert_not_awaited()
    coordinator.async_request_refresh.assert_not_awaited()


async def test_turn_on_to_individual_mode_without_a_speed() -> None:
    coordinator, fan = await _fan(on=False)

    await fan.async_turn_on(preset_mode="Individual")

    coordinator.data.turn_off_on.assert_awaited_once_with(request_turn_off=False)
    coordinator.data.switch_mode.assert_awaited_once_with(KWLState.Individual)
    coordinator.data.set_fan_speed.assert_not_awaited()


async def test_turn_on_refreshes_after_a_failed_write() -> None:
    """The unit was powered up before the mode switch failed: show that."""
    coordinator, fan = await _fan(on=False)
    device = coordinator.data
    device.switch_mode.side_effect = WriteRejected("rejected")

    with pytest.raises(WriteRejected):
        await fan.async_turn_on(percentage=60, preset_mode="Away")

    device.turn_off_on.assert_awaited_once_with(request_turn_off=False)
    device.set_fan_speed.assert_not_awaited()
    coordinator.async_request_refresh.assert_awaited_once_with()
