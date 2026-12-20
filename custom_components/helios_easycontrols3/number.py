from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfRatio,
    UnitOfTemperature,
    UnitOfVolumeFlowRate,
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
from .kwl_states import KWLState

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class EasyControls3NumberDescription(NumberEntityDescription):
    entity_category: EntityCategory | None = EntityCategory.CONFIG
    native_step: float | None = 1.0
    value_fn: Callable[[EasyControls3Instance], float | None]
    set_fn: Callable[[EasyControls3Instance, float], Awaitable[None]]


def _fan_speed(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
    set_fn: Callable[[EasyControls3Instance, int], Awaitable[None]],
) -> EasyControls3NumberDescription:
    return EasyControls3NumberDescription(
        key=key,
        translation_key=translation_key,
        icon="mdi:fan",
        native_min_value=1.0,
        native_max_value=100.0,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=value_fn,
        set_fn=lambda d, v: set_fn(d, int(v)),
    )


def _air_temp_target(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], float | None],
    set_fn: Callable[[EasyControls3Instance, float], Awaitable[None]],
    # The device's web UI binds the Home, Away, Intensive and Individual targets
    # to min 5 / max 25 (EXT_*_AIR_TEMP_TARGET in bundle.js)
    limits: tuple[float, float] = (5.0, 25.0),
) -> EasyControls3NumberDescription:
    return EasyControls3NumberDescription(
        key=key,
        translation_key=translation_key,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=limits[0],
        native_max_value=limits[1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=value_fn,
        set_fn=set_fn,
    )


def _temperature_setting(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], float | None],
    set_fn: Callable[[EasyControls3Instance, float], Awaitable[None]],
    limits: tuple[float, float],
    enabled_default: bool = False,
) -> EasyControls3NumberDescription:
    return EasyControls3NumberDescription(
        key=key,
        translation_key=translation_key,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_min_value=limits[0],
        native_max_value=limits[1],
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_registry_enabled_default=enabled_default,
        value_fn=value_fn,
        set_fn=set_fn,
    )


def _cf_airflow_getter(key: str) -> Callable[[EasyControls3Instance], float | None]:
    def getter(device: EasyControls3Instance) -> float | None:
        return device.state.cf_base_airflow.get(key)

    return getter


def _cf_airflow_setter(
    key: str,
) -> Callable[[EasyControls3Instance, float], Awaitable[None]]:
    def setter(device: EasyControls3Instance, value: float) -> Awaitable[None]:
        return device.set_cf_base_airflow(key, int(value))

    return setter


NUMBERS: tuple[EasyControls3NumberDescription, ...] = (
    _fan_speed(
        "atHomeFanSpeed",
        "at_home_fan_speed",
        lambda d: d.state.at_home_fan_speed,
        lambda d, v: d.set_fan_speed(v, KWLState.AtHome),
    ),
    _fan_speed(
        "awayFanSpeed",
        "away_fan_speed",
        lambda d: d.state.away_fan_speed,
        lambda d, v: d.set_fan_speed(v, KWLState.Away),
    ),
    _fan_speed(
        "intensivFanSpeed",
        "intensive_fan_speed",
        lambda d: d.state.intensive_fan_speed,
        lambda d, v: d.set_fan_speed(v, KWLState.Intensive),
    ),
    _fan_speed(
        "individualExtractFanSpeed",
        "individual_extract_fan_speed",
        lambda d: d.state.individual_extract_fan_speed,
        lambda d, v: d.set_individual_extract_fan_speed(v),
    ),
    _fan_speed(
        "individualSupplyFanSpeed",
        "individual_supply_fan_speed",
        lambda d: d.state.individual_supply_fan_speed,
        lambda d, v: d.set_individual_supply_fan_speed(v),
    ),
    _fan_speed(
        "extraExtractFanSpeed",
        "extra_extract_fan_speed",
        lambda d: d.state.extra_extract_fan_speed,
        lambda d, v: d.set_extra_extract_fan_speed(v),
    ),
    _fan_speed(
        "extraSupplyFanSpeed",
        "extra_supply_fan_speed",
        lambda d: d.state.extra_supply_fan_speed,
        lambda d, v: d.set_extra_supply_fan_speed(v),
    ),
    _air_temp_target(
        "homeAirTempTarget",
        "home_air_temp_target",
        lambda d: d.state.home_air_temp_target,
        lambda d, v: d.set_home_air_temp_target(v),
    ),
    _air_temp_target(
        "awayAirTempTarget",
        "away_air_temp_target",
        lambda d: d.state.away_air_temp_target,
        lambda d, v: d.set_away_air_temp_target(v),
    ),
    _air_temp_target(
        "boostAirTempTarget",
        "boost_air_temp_target",
        lambda d: d.state.boost_air_temp_target,
        lambda d, v: d.set_boost_air_temp_target(v),
    ),
    _air_temp_target(
        "extraAirTempTarget",
        "extra_air_temp_target",
        lambda d: d.state.extra_air_temp_target,
        lambda d, v: d.set_extra_air_temp_target(v),
        # The web UI binds no limits for the Extra target; keep the wide range
        limits=(-10.0, 40.0),
    ),
    _air_temp_target(
        "individualAirTempTarget",
        "individual_air_temp_target",
        lambda d: d.state.individual_air_temp_target,
        lambda d, v: d.set_individual_air_temp_target(v),
    ),
    EasyControls3NumberDescription(
        key="maxRH",
        translation_key="max_rh",
        native_min_value=0.0,
        native_max_value=100.0,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: d.state.max_rh,
        set_fn=lambda d, v: d.set_max_rh(int(v)),
    ),
    EasyControls3NumberDescription(
        key="maxCO2",
        translation_key="max_co2",
        native_min_value=400.0,
        native_max_value=2000.0,
        native_step=50.0,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        value_fn=lambda d: d.state.max_co2,
        set_fn=lambda d, v: d.set_max_co2(int(v)),
    ),
    EasyControls3NumberDescription(
        key="extractFanBalance",
        translation_key="extract_fan_balance",
        icon="mdi:scale-balance",
        native_min_value=0.0,
        native_max_value=100.0,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: d.state.extract_fan_balance,
        set_fn=lambda d, v: d.set_extract_fan_balance(int(v)),
    ),
    EasyControls3NumberDescription(
        key="supplyFanBalance",
        translation_key="supply_fan_balance",
        icon="mdi:scale-balance",
        native_min_value=0.0,
        native_max_value=100.0,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: d.state.supply_fan_balance,
        set_fn=lambda d, v: d.set_supply_fan_balance(int(v)),
    ),
    EasyControls3NumberDescription(
        key="maxFanSpeedExtract",
        translation_key="max_fan_speed_extract",
        icon="mdi:fan-speed-3",
        native_min_value=1.0,
        native_max_value=100.0,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: d.state.max_fan_speed_extract,
        set_fn=lambda d, v: d.set_max_fan_speed_extract(int(v)),
    ),
    EasyControls3NumberDescription(
        key="maxFanSpeedSupply",
        translation_key="max_fan_speed_supply",
        icon="mdi:fan-speed-3",
        native_min_value=1.0,
        native_max_value=100.0,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: d.state.max_fan_speed_supply,
        set_fn=lambda d, v: d.set_max_fan_speed_supply(int(v)),
    ),
    _temperature_setting(
        "postHeaterWinterSetpoint",
        "post_heater_winter_setpoint",
        lambda d: d.state.post_heater_winter_setpoint,
        lambda d, v: d.set_post_heater_winter_setpoint(v),
        limits=(0.0, 19.0),
        enabled_default=True,
    ),
    _temperature_setting(
        "mlvSupplyLowerLimit",
        "mlv_supply_lower_limit",
        lambda d: d.state.mlv_supply_lower_limit,
        lambda d, v: d.set_mlv_supply_lower_limit(v),
        limits=(12.0, 25.0),
    ),
    _temperature_setting(
        "supplyAirDefrostTemp",
        "supply_air_defrost_temp",
        lambda d: d.state.supply_air_defrost_temp,
        lambda d, v: d.set_supply_air_defrost_temp(v),
        limits=(12.0, 20.0),
    ),
    _temperature_setting(
        "mlvSummerSetpoint",
        "mlv_summer_setpoint",
        lambda d: d.state.mlv_summer_setpoint,
        lambda d, v: d.set_mlv_summer_setpoint(v),
        limits=(12.0, 25.0),
    ),
    _temperature_setting(
        "mlvWinterSetpoint",
        "mlv_winter_setpoint",
        lambda d: d.state.mlv_winter_setpoint,
        lambda d, v: d.set_mlv_winter_setpoint(v),
        limits=(-10.0, 5.0),
    ),
    EasyControls3NumberDescription(
        key="filterReminderAutoTime",
        translation_key="filter_reminder_auto_time",
        icon="mdi:bell-cog-outline",
        native_min_value=1.0,
        native_max_value=365.0,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.state.filter_reminder_auto_time,
        set_fn=lambda d, v: d.set_filter_reminder_auto_time(int(v)),
    ),
)

CONSTANT_FLOW_NUMBERS: tuple[EasyControls3NumberDescription, ...] = tuple(
    EasyControls3NumberDescription(
        key=f"cfBaseAirflow_{key}",
        translation_key=f"cf_base_airflow_{key}",
        icon="mdi:air-filter",
        native_min_value=0.0,
        native_max_value=300.0,
        entity_registry_enabled_default=False,
        value_fn=_cf_airflow_getter(key),
        set_fn=_cf_airflow_setter(key),
    )
    for key in (
        "away_supply",
        "away_extract",
        "home_supply",
        "home_extract",
        "boost_supply",
        "boost_extract",
    )
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: EasyControls3ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = config_entry.runtime_data

    entities: list[EasyControls3BaseEntity] = [
        EasyControls3Number(coordinator, description) for description in NUMBERS
    ]
    if coordinator.data.state.cf_supported:
        entities += [
            ConstantFlowNumber(coordinator, description)
            for description in CONSTANT_FLOW_NUMBERS
        ]
    async_add_entities(entities)


class EasyControls3Number(EasyControls3BaseEntity, NumberEntity):
    entity_description: EasyControls3NumberDescription

    def __init__(
        self,
        coordinator: EasyControls3Coordinator,
        description: EasyControls3NumberDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._device.state.serial_nr}_{description.key}"

    @property
    def native_value(self) -> float | None:
        return self.entity_description.value_fn(self._device)

    async def async_set_native_value(self, value: float) -> None:
        await self.entity_description.set_fn(self._device, value)
        await self.coordinator.async_request_refresh()


class ConstantFlowNumber(EasyControls3Number):
    @property
    def available(self) -> bool:
        return super().available and self._device.state.cf_supported

    @property
    def native_unit_of_measurement(self) -> str | None:
        # Read on every update: changing the device's unit must not leave a stale
        # label. Raw setpoints and writes are deliberately not converted.
        unit = self._device.state.cf_fan_speed_unit
        if unit is None:
            return None
        return {
            0: UnitOfVolumeFlowRate.LITERS_PER_SECOND,
            1: UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
            2: PERCENTAGE,
        }.get(unit)
