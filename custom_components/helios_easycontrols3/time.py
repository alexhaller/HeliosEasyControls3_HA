from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import time

from homeassistant.components.time import TimeEntity, TimeEntityDescription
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
class EasyControls3TimeDescription(TimeEntityDescription):
    entity_category: EntityCategory | None = EntityCategory.CONFIG
    value_fn: Callable[[EasyControls3Instance], time | None]
    set_fn: Callable[[EasyControls3Instance, time], Awaitable[None]]


TIMES: tuple[EasyControls3TimeDescription, ...] = (
    EasyControls3TimeDescription(
        key="intensiveDuration",
        translation_key="intensive_duration",
        value_fn=lambda d: d.state.intensive_duration,
        set_fn=lambda d, v: d.set_intensive_duration(v),
    ),
    EasyControls3TimeDescription(
        key="extraModeDuration",
        translation_key="extra_mode_duration",
        value_fn=lambda d: d.state.extra_mode_duration,
        set_fn=lambda d, v: d.set_extra_mode_duration(v),
    ),
    EasyControls3TimeDescription(
        key="individualModeDuration",
        translation_key="individual_mode_duration",
        value_fn=lambda d: d.state.individual_mode_duration,
        set_fn=lambda d, v: d.set_individual_mode_duration(v),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: EasyControls3ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = config_entry.runtime_data
    async_add_entities(
        [EasyControls3Time(coordinator, description) for description in TIMES]
    )


class EasyControls3Time(EasyControls3BaseEntity, TimeEntity):
    entity_description: EasyControls3TimeDescription

    def __init__(
        self,
        coordinator: EasyControls3Coordinator,
        description: EasyControls3TimeDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._device.state.serial_nr}_{description.key}"

    @property
    def native_value(self) -> time | None:
        return self.entity_description.value_fn(self._device)

    async def async_set_value(self, value: time) -> None:
        await self.entity_description.set_fn(self._device, value)
        await self.coordinator.async_request_refresh()
