from __future__ import annotations

import datetime
from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfRatio,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import (
    EasyControls3BaseEntity,
    EasyControls3ConfigEntry,
    EasyControls3Coordinator,
)
from .easycontrols3_instance import EasyControls3Instance

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class EasyControls3SensorDescription(SensorEntityDescription):
    value_fn: Callable[[EasyControls3Instance], StateType | datetime.date]
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True


def _temperature(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], float | None],
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=value_fn,
        exists_fn=exists_fn,
    )


def _humidity(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
    translation_placeholders: dict[str, str] | None = None,
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        translation_placeholders=translation_placeholders,
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=value_fn,
        exists_fn=exists_fn,
        available_fn=available_fn,
    )


def _ppm(
    key: str,
    translation_key: str,
    device_class: SensorDeviceClass,
    value_fn: Callable[[EasyControls3Instance], int | None],
    translation_placeholders: dict[str, str] | None = None,
) -> EasyControls3SensorDescription:
    """Describe an optional gas sensor: created and available while it reports."""

    def reports(device: EasyControls3Instance) -> bool:
        return value_fn(device) is not None

    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        translation_placeholders=translation_placeholders,
        device_class=device_class,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=value_fn,
        exists_fn=reports,
        available_fn=reports,
    )


def _fan_rpm(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        icon="mdi:fan",
        native_unit_of_measurement="RPM",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=value_fn,
    )


def _uptime(
    key: str,
    translation_key: str,
    unit: UnitOfTime,
    state_class: SensorStateClass,
    value_fn: Callable[[EasyControls3Instance], int | None],
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        icon="mdi:timer-outline",
        native_unit_of_measurement=unit,
        state_class=state_class,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=value_fn,
    )


def _timer_remaining(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        icon="mdi:timer-outline",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=value_fn,
    )


def _sensor_count(
    key: str, translation_key: str, value_fn: Callable[[EasyControls3Instance], int]
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=value_fn,
    )


def _diagnostic(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
    icon: str | None = None,
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
) -> EasyControls3SensorDescription:
    """Raw register value, off by default: useful for support, not for daily use."""
    return EasyControls3SensorDescription(
        key=key,
        translation_key=translation_key,
        icon=icon,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=value_fn,
        exists_fn=exists_fn,
        available_fn=available_fn,
    )


def _extended(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
) -> EasyControls3SensorDescription:
    """Diagnostic value of the extended block, which not every reply carries."""
    return _diagnostic(
        key,
        translation_key,
        value_fn,
        available_fn=lambda d: d.state.extended_supported,
    )


def _constant_flow(
    key: str,
    translation_key: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
) -> EasyControls3SensorDescription:
    return _diagnostic(
        key,
        translation_key,
        value_fn,
        exists_fn=lambda d: d.state.cf_supported,
        available_fn=lambda d: d.state.cf_supported,
    )


def _rh_sensor(index: int) -> EasyControls3SensorDescription:
    def value(device: EasyControls3Instance) -> int | None:
        return device.state.rh_sensors[index]

    def reports(device: EasyControls3Instance) -> bool:
        return device.state.rh_sensors[index] is not None

    return _humidity(
        f"rhSensor_{index}",
        "rh_sensor",
        value,
        exists_fn=reports,
        available_fn=reports,
        translation_placeholders={"index": str(index)},
    )


def _co2_sensor(index: int) -> EasyControls3SensorDescription:
    return _ppm(
        f"co2Sensor_{index}",
        "co2_sensor",
        SensorDeviceClass.CO2,
        lambda d: d.state.co2_sensors[index],
        translation_placeholders={"index": str(index)},
    )


def _voc_sensor(index: int) -> EasyControls3SensorDescription:
    return _ppm(
        f"vocSensor_{index}",
        "voc_sensor",
        SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS_PARTS,
        lambda d: d.state.voc_sensors[index],
        translation_placeholders={"index": str(index)},
    )


def _cell_state(device: EasyControls3Instance) -> str | None:
    state = device.state.cell_state
    return state.name if state is not None else None


def _heat_recovery_efficiency(device: EasyControls3Instance) -> float | None:
    supply = device.state.supply_temperature
    outside = device.state.outside_temperature
    indoor = device.state.indoor_temperature
    if supply is None or outside is None or indoor is None:
        return None
    denominator = indoor - outside
    if denominator == 0:
        return None
    return round((supply - outside) / denominator * 100, 1)


SENSORS: tuple[EasyControls3SensorDescription, ...] = (
    _temperature(
        "OutsideTemperature",
        "outside_temperature",
        lambda d: d.state.outside_temperature,
    ),
    _temperature(
        "SupplyTemperature", "supply_temperature", lambda d: d.state.supply_temperature
    ),
    _temperature(
        "IndoorTemperature", "indoor_temperature", lambda d: d.state.indoor_temperature
    ),
    _temperature(
        "ExhaustTemperature",
        "exhaust_temperature",
        lambda d: d.state.exhaust_temperature,
    ),
    _humidity("AirRH", "air_rh", lambda d: d.state.air_rh),
    EasyControls3SensorDescription(
        key="CurrentFanSpeed",
        translation_key="current_fan_speed",
        icon="mdi:fan",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.state.current_fan_speed,
    ),
    _fan_rpm("ExtractFanRPM", "extract_fan_rpm", lambda d: d.state.extract_fan_rpm),
    _fan_rpm("SupplyFanRPM", "supply_fan_rpm", lambda d: d.state.supply_fan_rpm),
    EasyControls3SensorDescription(
        key="CellState",
        translation_key="cell_state",
        icon="mdi:heat-wave",
        value_fn=_cell_state,
    ),
    EasyControls3SensorDescription(
        key="filterChanged",
        translation_key="filter_changed",
        icon="mdi:calendar-sync-outline",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.state.filter_changed,
    ),
    EasyControls3SensorDescription(
        key="filterDue",
        translation_key="filter_due",
        icon="mdi:calendar-alert-outline",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.state.filter_due,
    ),
    EasyControls3SensorDescription(
        key="FilterRemainingDays",
        translation_key="filter_remaining_days",
        icon="mdi:calendar-clock",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.state.filter_remaining_days,
    ),
    _uptime(
        "TotalUptimeYears",
        "total_uptime_years",
        UnitOfTime.YEARS,
        SensorStateClass.TOTAL_INCREASING,
        lambda d: d.state.total_uptime_years,
    ),
    _uptime(
        "TotalUptimeHours",
        "total_uptime_hours",
        UnitOfTime.HOURS,
        SensorStateClass.TOTAL_INCREASING,
        lambda d: d.state.total_uptime_hours,
    ),
    _uptime(
        "CurrentUptimeHours",
        "current_uptime_hours",
        UnitOfTime.HOURS,
        SensorStateClass.MEASUREMENT,
        lambda d: d.state.current_uptime_hours,
    ),
    _sensor_count(
        "RHSensorCount", "rh_sensor_count", lambda d: d.state.rh_sensor_count
    ),
    _sensor_count(
        "CO2SensorCount", "co2_sensor_count", lambda d: d.state.co2_sensor_count
    ),
    _sensor_count(
        "VOCSensorCount", "voc_sensor_count", lambda d: d.state.voc_sensor_count
    ),
    EasyControls3SensorDescription(
        key="HeatRecoveryEfficiency",
        translation_key="heat_recovery_efficiency",
        icon="mdi:heat-wave",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_heat_recovery_efficiency,
    ),
    _timer_remaining(
        "ExtraTimerRemaining",
        "extra_timer_remaining",
        lambda d: d.state.extra_timer_remaining,
    ),
    _timer_remaining(
        "BoostTimerRemaining",
        "boost_timer_remaining",
        lambda d: d.state.boost_timer_remaining,
    ),
    _timer_remaining(
        "IndividualTimerRemaining",
        "individual_timer_remaining",
        lambda d: d.state.individual_timer_remaining,
    ),
    _temperature(
        "multisensorTemp",
        "multisensor_temp",
        lambda d: d.state.multisensor_temp,
        exists_fn=lambda d: d.state.multisensor_temp is not None,
    ),
    _humidity(
        "multisensorRH",
        "multisensor_rh",
        lambda d: d.state.multisensor_rh,
        exists_fn=lambda d: d.state.multisensor_rh is not None,
    ),
    _ppm("co2Value", "co2_value", SensorDeviceClass.CO2, lambda d: d.state.co2_value),
    _diagnostic(
        "ioExtractFan",
        "io_extract_fan",
        lambda d: d.state.io_extract_fan,
        icon="mdi:fan",
    ),
    _diagnostic(
        "ioSupplyFan",
        "io_supply_fan",
        lambda d: d.state.io_supply_fan,
        icon="mdi:fan",
    ),
    _diagnostic("rhLevel", "rh_level", lambda d: d.state.rh_level),
    _diagnostic("co2Level", "co2_level", lambda d: d.state.co2_level),
    _diagnostic("mlvState", "mlv_state", lambda d: d.state.mlv_state),
    _diagnostic("cloudStatus", "cloud_status", lambda d: d.state.cloud_status),
    _extended("supplyAirflow", "supply_airflow", lambda d: d.state.supply_airflow),
    _extended("extractAirflow", "extract_airflow", lambda d: d.state.extract_airflow),
    _extended(
        "condensationPrevention",
        "condensation_prevention",
        lambda d: d.state.condensation_prevention,
    ),
    _extended("constantFanMax", "constant_fan_max", lambda d: d.state.constant_fan_max),
    _extended("constantFanMin", "constant_fan_min", lambda d: d.state.constant_fan_min),
    _extended(
        "constantFanBalance",
        "constant_fan_balance",
        lambda d: d.state.constant_fan_balance,
    ),
    _extended(
        "timedFunctionReturnMode",
        "timed_function_return_mode",
        lambda d: d.state.timed_function_return_mode,
    ),
    *(_rh_sensor(index) for index in range(6)),
    *(_co2_sensor(index) for index in range(6)),
    *(_voc_sensor(index) for index in range(4)),
    _constant_flow(
        "measuredSupply", "measured_supply", lambda d: d.state.measured_supply
    ),
    _constant_flow(
        "measuredExtract",
        "measured_extract",
        lambda d: d.state.measured_extract,
    ),
    _constant_flow(
        "cfSupplyFanLoad",
        "cf_supply_fan_load",
        lambda d: d.state.cf_supply_fan_load,
    ),
    _constant_flow(
        "cfExtractFanLoad",
        "cf_extract_fan_load",
        lambda d: d.state.cf_extract_fan_load,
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
            EasyControls3Sensor(coordinator, description)
            for description in SENSORS
            if description.exists_fn(coordinator.data)
        ]
    )


class EasyControls3Sensor(EasyControls3BaseEntity, SensorEntity):
    entity_description: EasyControls3SensorDescription

    def __init__(
        self,
        coordinator: EasyControls3Coordinator,
        description: EasyControls3SensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._device.state.serial_nr}_{description.key}"

    @property
    def native_value(self) -> StateType | datetime.date:
        return self.entity_description.value_fn(self._device)

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self._device)
