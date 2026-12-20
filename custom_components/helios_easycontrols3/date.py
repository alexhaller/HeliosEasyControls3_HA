from __future__ import annotations

import datetime
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.date import DateEntity, DateEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import (
    EasyControls3BaseEntity,
    EasyControls3ConfigEntry,
    EasyControls3Coordinator,
)
from .const import DOMAIN
from .easycontrols3_instance import EasyControls3Instance

PARALLEL_UPDATES = 1

# The unit keeps the year in one byte, counted from 2000
_MIN_DATE = datetime.date(2000, 1, 1)
_MAX_DATE = datetime.date(2255, 12, 31)


@dataclass(frozen=True, kw_only=True)
class EasyControls3DateDescription(DateEntityDescription):
    entity_category: EntityCategory | None = EntityCategory.CONFIG
    icon: str | None = "mdi:calendar-range"
    value_fn: Callable[[EasyControls3Instance], datetime.date | None]
    set_fn: Callable[[EasyControls3Instance, datetime.date], Awaitable[None]]
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True


DATES: tuple[EasyControls3DateDescription, ...] = (
    EasyControls3DateDescription(
        key="timedFunctionStart",
        translation_key="timed_function_start",
        value_fn=lambda d: d.state.timed_function_start,
        set_fn=lambda d, v: d.set_timed_function_start(v),
        available_fn=lambda d: d.state.extended_supported,
    ),
    EasyControls3DateDescription(
        key="timedFunctionEnd",
        translation_key="timed_function_end",
        value_fn=lambda d: d.state.timed_function_end,
        set_fn=lambda d, v: d.set_timed_function_end(v),
        available_fn=lambda d: d.state.extended_supported,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: EasyControls3ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = config_entry.runtime_data
    async_add_entities(
        [EasyControls3Date(coordinator, description) for description in DATES]
    )


class EasyControls3Date(EasyControls3BaseEntity, DateEntity):
    entity_description: EasyControls3DateDescription

    def __init__(
        self,
        coordinator: EasyControls3Coordinator,
        description: EasyControls3DateDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._device.state.serial_nr}_{description.key}"

    @property
    def native_value(self) -> datetime.date | None:
        return self.entity_description.value_fn(self._device)

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self._device)

    async def async_set_value(self, value: datetime.date) -> None:
        if not _MIN_DATE <= value <= _MAX_DATE:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="date_out_of_range",
                translation_placeholders={
                    "minimum": _MIN_DATE.isoformat(),
                    "maximum": _MAX_DATE.isoformat(),
                },
            )
        await self.entity_description.set_fn(self._device, value)
        await self.coordinator.async_request_refresh()
