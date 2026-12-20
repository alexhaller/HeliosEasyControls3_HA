from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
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

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class EasyControls3BinarySensorDescription(BinarySensorEntityDescription):
    value_fn: Callable[[EasyControls3Instance], bool | None]
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True


def _diagnostic(
    key: str,
    name: str,
    value_fn: Callable[[EasyControls3Instance], bool | None],
    device_class: BinarySensorDeviceClass | None = None,
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
) -> EasyControls3BinarySensorDescription:
    return EasyControls3BinarySensorDescription(
        key=key,
        name=name,
        value_fn=value_fn,
        device_class=device_class,
        exists_fn=exists_fn,
        available_fn=available_fn,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    )


BINARY_SENSORS: tuple[EasyControls3BinarySensorDescription, ...] = (
    EasyControls3BinarySensorDescription(
        key="Defrosting",
        name="Defrosting",
        device_class=BinarySensorDeviceClass.COLD,
        icon="mdi:snowflake",
        value_fn=lambda d: d.state.defrosting,
    ),
    EasyControls3BinarySensorDescription(
        key="EmergencyStop",
        name="Emergency Stop",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: d.state.emergency_stop_activated,
    ),
    EasyControls3BinarySensorDescription(
        key="BypassOpen",
        name="Bypass Status",
        device_class=BinarySensorDeviceClass.OPENING,
        icon="mdi:valve-open",
        value_fn=lambda d: d.state.bypass_open,
    ),
    EasyControls3BinarySensorDescription(
        key="ioError",
        name="Error Output",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: d.state.io_error,
    ),
    EasyControls3BinarySensorDescription(
        key="ioHeater",
        name="Heater Active",
        icon="mdi:radiator",
        value_fn=lambda d: d.state.io_heater,
    ),
    EasyControls3BinarySensorDescription(
        key="ioExtraHeater",
        name="Extra Heater Active",
        icon="mdi:radiator",
        value_fn=lambda d: d.state.io_extra_heater,
    ),
    _diagnostic(
        "limpMode",
        "Limp Mode",
        lambda d: d.state.limp_mode,
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    _diagnostic(
        "constantAirflowAlert",
        "Constant Airflow Alert",
        lambda d: d.state.constant_airflow_alert,
        device_class=BinarySensorDeviceClass.PROBLEM,
        available_fn=lambda d: d.state.extended_supported,
    ),
    _diagnostic("deviceEnabled", "Device Enabled", lambda d: d.state.device_enabled),
    _diagnostic(
        "torConnected",
        "Post Heater Module Connected",
        lambda d: d.state.tor_connected,
        available_fn=lambda d: d.state.extended_supported,
    ),
    _diagnostic(
        "cfLimiterActive",
        "Constant Flow Limiter Active",
        lambda d: d.state.cf_limiter_active,
        exists_fn=lambda d: d.state.cf_supported,
        available_fn=lambda d: d.state.cf_supported,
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
            EasyControls3BinarySensor(coordinator, description)
            for description in BINARY_SENSORS
            if description.exists_fn(coordinator.data)
        ]
    )


class EasyControls3BinarySensor(EasyControls3BaseEntity, BinarySensorEntity):
    entity_description: EasyControls3BinarySensorDescription

    def __init__(
        self,
        coordinator: EasyControls3Coordinator,
        description: EasyControls3BinarySensorDescription,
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
