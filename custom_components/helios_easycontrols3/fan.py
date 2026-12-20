from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import (
    EasyControls3BaseEntity,
    EasyControls3ConfigEntry,
    EasyControls3Coordinator,
)
from .const import DOMAIN
from .kwl_states import KWLState

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: EasyControls3ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = config_entry.runtime_data
    async_add_entities([VentilationFan(coordinator)])


class VentilationFan(EasyControls3BaseEntity, FanEntity):
    """The ventilation unit as one fan: power, operating mode and fan speed.

    It bundles what the On/Off switch, the KWL State select and the per-mode
    fan speed numbers do, so voice assistants and fan cards can drive the unit.
    """

    # Only for the icon in icons.json; the entity itself takes the device name
    _attr_translation_key = "ventilation"
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )

    def __init__(self, coordinator: EasyControls3Coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._device.state.serial_nr}_Fan"
        # The main feature of the device: the entity takes the device name
        self._attr_name = None
        self._attr_preset_modes = [state.name for state in KWLState]

    @property
    def is_on(self) -> bool | None:
        return self._device.state.is_on

    @property
    def percentage(self) -> int | None:
        if self._device.state.is_on is False:
            return 0
        return self._device.state.current_fan_speed

    @property
    def preset_mode(self) -> str | None:
        state = self._device.state.kwl_state
        return state.name if state is not None else None

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        # Checked before the first write: a rejected speed must not leave the
        # unit switched on or in another mode.
        speed_mode = (
            self._speed_mode(KWLState[preset_mode] if preset_mode else None)
            if percentage
            else None
        )
        try:
            if not self._device.state.is_on:
                await self._device.turn_off_on(request_turn_off=False)
            if preset_mode is not None:
                await self._device.switch_mode(KWLState[preset_mode])
            if percentage and speed_mode is not None:
                await self._device.set_fan_speed(percentage, speed_mode)
        finally:
            # Also after a failed write: the ones before it did change the unit
            await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._device.turn_off_on(request_turn_off=True)
        await self.coordinator.async_request_refresh()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self._device.switch_mode(KWLState[preset_mode])
        await self.coordinator.async_request_refresh()

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        await self._set_speed(percentage, None)
        await self.coordinator.async_request_refresh()

    def _speed_mode(self, mode: KWLState | None) -> KWLState:
        """Return the given mode, or the active one, if it has a single fan speed."""
        mode = mode or self._device.state.kwl_state
        if mode is None or mode is KWLState.Individual:
            # Individual mode has separate supply and extract speeds
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="individual_fan_speed",
            )
        return mode

    async def _set_speed(self, percentage: int, mode: KWLState | None) -> None:
        """Set the fan speed of the given mode, or of the active one."""
        await self._device.set_fan_speed(percentage, self._speed_mode(mode))
