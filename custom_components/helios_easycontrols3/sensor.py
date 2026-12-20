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
    name: str,
    value_fn: Callable[[EasyControls3Instance], float | None],
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        name=name,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=value_fn,
        exists_fn=exists_fn,
    )


def _humidity(
    key: str,
    name: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        name=name,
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
    name: str,
    device_class: SensorDeviceClass,
    value_fn: Callable[[EasyControls3Instance], int | None],
) -> EasyControls3SensorDescription:
    """Describe an optional gas sensor: created and available while it reports."""

    def reports(device: EasyControls3Instance) -> bool:
        return value_fn(device) is not None

    return EasyControls3SensorDescription(
        key=key,
        name=name,
        device_class=device_class,
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=value_fn,
        exists_fn=reports,
        available_fn=reports,
    )


def _fan_rpm(
    key: str, name: str, value_fn: Callable[[EasyControls3Instance], int | None]
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        name=name,
        icon="mdi:fan",
        native_unit_of_measurement="RPM",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=value_fn,
    )


def _uptime(
    key: str,
    name: str,
    unit: UnitOfTime,
    state_class: SensorStateClass,
    value_fn: Callable[[EasyControls3Instance], int | None],
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        name=name,
        icon="mdi:timer-outline",
        native_unit_of_measurement=unit,
        state_class=state_class,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=value_fn,
    )


def _timer_remaining(
    key: str, name: str, value_fn: Callable[[EasyControls3Instance], int | None]
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        name=name,
        icon="mdi:timer-outline",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=value_fn,
    )


def _sensor_count(
    key: str, name: str, value_fn: Callable[[EasyControls3Instance], int]
) -> EasyControls3SensorDescription:
    return EasyControls3SensorDescription(
        key=key,
        name=name,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=value_fn,
    )


def _diagnostic(
    key: str,
    name: str,
    value_fn: Callable[[EasyControls3Instance], int | None],
    icon: str | None = None,
    exists_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
) -> EasyControls3SensorDescription:
    """Raw register value, off by default: useful for support, not for daily use."""
    return EasyControls3SensorDescription(
        key=key,
        name=name,
        icon=icon,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=value_fn,
        exists_fn=exists_fn,
        available_fn=available_fn,
    )


def _extended(
    key: str, name: str, value_fn: Callable[[EasyControls3Instance], int | None]
) -> EasyControls3SensorDescription:
    """Diagnostic value of the extended block, which not every reply carries."""
    return _diagnostic(
        key, name, value_fn, available_fn=lambda d: d.state.extended_supported
    )


def _constant_flow(
    key: str, name: str, value_fn: Callable[[EasyControls3Instance], int | None]
) -> EasyControls3SensorDescription:
    return _diagnostic(
        key,
        name,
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
        f"RH Sensor {index}",
        value,
        exists_fn=reports,
        available_fn=reports,
    )


def _co2_sensor(index: int) -> EasyControls3SensorDescription:
    return _ppm(
        f"co2Sensor_{index}",
        f"CO2 Sensor {index}",
        SensorDeviceClass.CO2,
        lambda d: d.state.co2_sensors[index],
    )


def _voc_sensor(index: int) -> EasyControls3SensorDescription:
    return _ppm(
        f"vocSensor_{index}",
        f"VOC Sensor {index}",
        SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS_PARTS,
        lambda d: d.state.voc_sensors[index],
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
        "Outside Temperature",
        lambda d: d.state.outside_temperature,
    ),
    _temperature(
        "SupplyTemperature", "Supply Temperature", lambda d: d.state.supply_temperature
    ),
    _temperature(
        "IndoorTemperature", "Indoor Temperature", lambda d: d.state.indoor_temperature
    ),
    _temperature(
        "ExhaustTemperature",
        "Exhaust Temperature",
        lambda d: d.state.exhaust_temperature,
    ),
    _humidity("AirRH", "Air Relative Humidity", lambda d: d.state.air_rh),
    EasyControls3SensorDescription(
        key="CurrentFanSpeed",
        name="Current Fan Speed",
        icon="mdi:fan",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.state.current_fan_speed,
    ),
    _fan_rpm("ExtractFanRPM", "Extract Fan RPM", lambda d: d.state.extract_fan_rpm),
    _fan_rpm("SupplyFanRPM", "Supply Fan RPM", lambda d: d.state.supply_fan_rpm),
    EasyControls3SensorDescription(
        key="CellState",
        name="Cell State",
        icon="mdi:heat-wave",
        value_fn=_cell_state,
    ),
    EasyControls3SensorDescription(
        key="filterChanged",
        name="Last Filter Change",
        icon="mdi:calendar-sync-outline",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.state.filter_changed,
    ),
    EasyControls3SensorDescription(
        key="filterDue",
        name="Next Filter Change",
        icon="mdi:calendar-alert-outline",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.state.filter_due,
    ),
    EasyControls3SensorDescription(
        key="FilterRemainingDays",
        name="Filter Remaining Days",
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
        "Uptime Years Component",
        UnitOfTime.YEARS,
        SensorStateClass.TOTAL_INCREASING,
        lambda d: d.state.total_uptime_years,
    ),
    _uptime(
        "TotalUptimeHours",
        "Uptime Hours Component",
        UnitOfTime.HOURS,
        SensorStateClass.TOTAL_INCREASING,
        lambda d: d.state.total_uptime_hours,
    ),
    _uptime(
        "CurrentUptimeHours",
        "Current Uptime Hours",
        UnitOfTime.HOURS,
        SensorStateClass.MEASUREMENT,
        lambda d: d.state.current_uptime_hours,
    ),
    _sensor_count(
        "RHSensorCount", "External RH Sensor Count", lambda d: d.state.rh_sensor_count
    ),
    _sensor_count(
        "CO2SensorCount", "CO2 Sensor Count", lambda d: d.state.co2_sensor_count
    ),
    _sensor_count(
        "VOCSensorCount", "VOC Sensor Count", lambda d: d.state.voc_sensor_count
    ),
    EasyControls3SensorDescription(
        key="HeatRecoveryEfficiency",
        name="Heat Recovery Efficiency",
        icon="mdi:heat-wave",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_heat_recovery_efficiency,
    ),
    _timer_remaining(
        "ExtraTimerRemaining",
        "Extra Mode Timer Remaining",
        lambda d: d.state.extra_timer_remaining,
    ),
    _timer_remaining(
        "BoostTimerRemaining",
        "Intensive Mode Timer Remaining",
        lambda d: d.state.boost_timer_remaining,
    ),
    _timer_remaining(
        "IndividualTimerRemaining",
        "Individual Mode Timer Remaining",
        lambda d: d.state.individual_timer_remaining,
    ),
    _temperature(
        "multisensorTemp",
        "Multisensor Temperature",
        lambda d: d.state.multisensor_temp,
        exists_fn=lambda d: d.state.multisensor_temp is not None,
    ),
    _humidity(
        "multisensorRH",
        "Multisensor Humidity",
        lambda d: d.state.multisensor_rh,
        exists_fn=lambda d: d.state.multisensor_rh is not None,
    ),
    _ppm("co2Value", "CO2 Value", SensorDeviceClass.CO2, lambda d: d.state.co2_value),
    _diagnostic(
        "ioExtractFan",
        "Extract Fan Output",
        lambda d: d.state.io_extract_fan,
        icon="mdi:fan",
    ),
    _diagnostic(
        "ioSupplyFan",
        "Supply Fan Output",
        lambda d: d.state.io_supply_fan,
        icon="mdi:fan",
    ),
    _diagnostic("rhLevel", "RH Level", lambda d: d.state.rh_level),
    _diagnostic("co2Level", "CO2 Level", lambda d: d.state.co2_level),
    _diagnostic("mlvState", "MLV State", lambda d: d.state.mlv_state),
    _diagnostic("cloudStatus", "Cloud Status", lambda d: d.state.cloud_status),
    _extended("supplyAirflow", "Supply Airflow", lambda d: d.state.supply_airflow),
    _extended("extractAirflow", "Extract Airflow", lambda d: d.state.extract_airflow),
    _extended(
        "condensationPrevention",
        "Condensation Prevention",
        lambda d: d.state.condensation_prevention,
    ),
    _extended(
        "constantFanMax", "Constant Fan Max Value", lambda d: d.state.constant_fan_max
    ),
    _extended(
        "constantFanMin", "Constant Fan Min Value", lambda d: d.state.constant_fan_min
    ),
    _extended(
        "constantFanBalance",
        "Constant Fan Balance",
        lambda d: d.state.constant_fan_balance,
    ),
    _extended(
        "timedFunctionReturnMode",
        "Timed Function Return Mode",
        lambda d: d.state.timed_function_return_mode,
    ),
    *(_rh_sensor(index) for index in range(6)),
    *(_co2_sensor(index) for index in range(6)),
    *(_voc_sensor(index) for index in range(4)),
    _constant_flow(
        "measuredSupply", "Measured Supply Airflow", lambda d: d.state.measured_supply
    ),
    _constant_flow(
        "measuredExtract",
        "Measured Extract Airflow",
        lambda d: d.state.measured_extract,
    ),
    _constant_flow(
        "cfSupplyFanLoad",
        "Constant Flow Supply Fan Load",
        lambda d: d.state.cf_supply_fan_load,
    ),
    _constant_flow(
        "cfExtractFanLoad",
        "Constant Flow Extract Fan Load",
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
