from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import (
    SwitchDeviceClass,
    SwitchEntity,
    SwitchEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import (
    EasyControls3BaseEntity,
    EasyControls3ConfigEntry,
    EasyControls3Coordinator,
)
from .easycontrols3_instance import EasyControls3Instance

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class EasyControls3SwitchDescription(SwitchEntityDescription):
    device_class: SwitchDeviceClass | None = SwitchDeviceClass.SWITCH
    entity_category: EntityCategory | None = EntityCategory.CONFIG
    value_fn: Callable[[EasyControls3Instance], bool | None]
    set_fn: Callable[[EasyControls3Instance, bool], Awaitable[None]]
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True


def _has_co2_sensor(device: EasyControls3Instance) -> bool:
    return device.state.co2_sensor_count > 0


SWITCHES: tuple[EasyControls3SwitchDescription, ...] = (
    EasyControls3SwitchDescription(
        key="OnOffSwitch",
        translation_key="on_off_switch",
        entity_category=None,
        value_fn=lambda d: d.state.is_on,
        set_fn=lambda d, v: d.turn_off_on(request_turn_off=not v),
    ),
    EasyControls3SwitchDescription(
        key="weeklyTimerSwitch",
        translation_key="weekly_timer_switch",
        icon="mdi:calendar-clock",
        value_fn=lambda d: d.state.weekly_timer_enabled,
        set_fn=lambda d, v: d.set_weekly_timer_enabled(v),
    ),
    EasyControls3SwitchDescription(
        key="FilterReminderEnabled",
        translation_key="filter_reminder_enabled",
        icon="mdi:bell-outline",
        value_fn=lambda d: d.state.filter_reminder_enabled,
        set_fn=lambda d, v: d.set_filter_reminder_enabled(v),
    ),
    EasyControls3SwitchDescription(
        key="rhControlHome",
        translation_key="rh_control_home",
        value_fn=lambda d: d.state.rh_control_home,
        set_fn=lambda d, v: d.set_rh_control_home(v),
    ),
    EasyControls3SwitchDescription(
        key="rhControlAway",
        translation_key="rh_control_away",
        value_fn=lambda d: d.state.rh_control_away,
        set_fn=lambda d, v: d.set_rh_control_away(v),
    ),
    EasyControls3SwitchDescription(
        key="rhControlBoost",
        translation_key="rh_control_boost",
        value_fn=lambda d: d.state.rh_control_boost,
        set_fn=lambda d, v: d.set_rh_control_boost(v),
    ),
    EasyControls3SwitchDescription(
        key="bypassSetting",
        translation_key="bypass_setting",
        value_fn=lambda d: d.state.bypass_setting,
        set_fn=lambda d, v: d.set_bypass_setting(v),
    ),
    EasyControls3SwitchDescription(
        key="steplessBypass",
        translation_key="stepless_bypass",
        value_fn=lambda d: d.state.stepless_bypass,
        set_fn=lambda d, v: d.set_stepless_bypass(v),
    ),
    EasyControls3SwitchDescription(
        key="coolHeatRecovery",
        translation_key="cool_heat_recovery",
        value_fn=lambda d: d.state.cool_heat_recovery,
        set_fn=lambda d, v: d.set_cool_heat_recovery(v),
    ),
    EasyControls3SwitchDescription(
        key="extraEnabled",
        translation_key="extra_enabled",
        value_fn=lambda d: d.state.extra_enabled,
        set_fn=lambda d, v: d.set_extra_enabled(v),
    ),
    EasyControls3SwitchDescription(
        key="timedFunctionEnabled",
        translation_key="timed_function_enabled",
        icon="mdi:airplane-clock",
        value_fn=lambda d: d.state.timed_function_enabled,
        set_fn=lambda d, v: d.set_timed_function_enabled(v),
        available_fn=lambda d: d.state.extended_supported,
    ),
    EasyControls3SwitchDescription(
        key="co2ControlHome",
        translation_key="co2_control_home",
        value_fn=lambda d: d.state.co2_control_home,
        set_fn=lambda d, v: d.set_co2_control_home(v),
        exists_fn=_has_co2_sensor,
    ),
    EasyControls3SwitchDescription(
        key="co2ControlAway",
        translation_key="co2_control_away",
        value_fn=lambda d: d.state.co2_control_away,
        set_fn=lambda d, v: d.set_co2_control_away(v),
        exists_fn=_has_co2_sensor,
    ),
    EasyControls3SwitchDescription(
        key="co2ControlBoost",
        translation_key="co2_control_boost",
        value_fn=lambda d: d.state.co2_control_boost,
        set_fn=lambda d, v: d.set_co2_control_boost(v),
        exists_fn=_has_co2_sensor,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: EasyControls3ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = config_entry.runtime_data
    async_add_entities(
        [
            EasyControls3Switch(coordinator, description)
            for description in SWITCHES
            if description.exists_fn(coordinator.data)
        ]
    )


class EasyControls3Switch(EasyControls3BaseEntity, SwitchEntity):
    entity_description: EasyControls3SwitchDescription

    def __init__(
        self,
        coordinator: EasyControls3Coordinator,
        description: EasyControls3SwitchDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._device.state.serial_nr}_{description.key}"

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self._device)

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self._device)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.entity_description.set_fn(self._device, True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.entity_description.set_fn(self._device, False)
        await self.coordinator.async_request_refresh()
