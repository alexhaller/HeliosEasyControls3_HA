# ruff: noqa: N999 -- module/package names are fixed by the HA domain and the upstream project
from __future__ import annotations

import asyncio
import datetime
import logging
from dataclasses import dataclass, field

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from .const import DOMAIN
from .deviceList import deviceInfo, extraDeviceTypes
from .KWLStates import CellState, KWLState

LOGGER = logging.getLogger(__name__)


class WriteRejected(HomeAssistantError):
    """The device did not acknowledge a write command."""


class DeviceTimeout(HomeAssistantError, TimeoutError):
    """The device accepted the connection but did not answer in time."""


class InvalidReply(HomeAssistantError):
    """The reply is too short to be a unit's read frame."""


# Upper bound for one connect + request + reply round trip. A unit that accepts
# the socket but never answers would otherwise block polling and, through the
# lock, every write behind it.
_EXCHANGE_TIMEOUT = 10  # seconds
# The closing handshake gets its own short bound instead of websockets' 10 s
_CLOSE_TIMEOUT = 2  # seconds


# ---------------------------------------------------------------------------
# Read buffer offsets  (byte index = offset * 2 / offset * 2 + 1)
# formula: buf_offset = range_buf_start + (register - range_reg_start)
# ---------------------------------------------------------------------------

# General info (buf = reg)
# Application firmware version, one component per word, little-endian (buf 2-10)
_BUF_SW_VERSION_FIRST = 2
_SW_VERSION_WORDS = 9
_BUF_SERIAL_MSW = 14
_BUF_SERIAL_LSW = 15
_BUF_MACHINE_TYPE = 16
_BUF_MACHINE_MODEL = 17

# Hardware state (buf_start=63, reg_start=4352)
_BUF_FAN_SPEED = 64
_BUF_TEMP_EXTRACT = 65
_BUF_TEMP_EXHAUST = 66
_BUF_TEMP_OUTDOOR = 67
_BUF_TEMP_SUPPLY = 69
_BUF_EXTR_FAN_RPM = 72
_BUF_SUPP_FAN_RPM = 73
_BUF_RH_LEVEL = 70
_BUF_CO2_LEVEL = 71
_BUF_RH_VALUE = 74
_BUF_CO2_VALUE = 75
_BUF_MULTISENSOR_TEMP = 80
_BUF_MULTISENSOR_RH = 81
_BUF_RH_SENSOR_0 = 84  # ..89
_BUF_CO2_SENSOR_0 = 90  # ..95
_BUF_VOC_SENSOR_0 = 102  # ..105

# Software state (buf_start=106, reg_start=4608)
_BUF_STATE = 107
_BUF_MODE = 108
_BUF_DEFROSTING = 109
_BUF_BOOST_TIMER = 110
_BUF_INDIVIDUAL_TIMER = 111
_BUF_EXTRA_TIMER = 112
_BUF_WEEKLY_TIMER = 113
_BUF_CELL_STATE = 114
_BUF_UPTIME_YEARS = 115
_BUF_UPTIME_HOURS = 116
_BUF_CURRENT_UPTIME = 117
_BUF_FILTER_REMAINING = 118
_BUF_LIMP_MODE = 119
_BUF_EMERGENCY_STOP = 122
_BUF_DEVICE_ENABLED = 124
_BUF_MLV_STATE = 126
_BUF_CLOUD_STATUS = 129

# Output (buf_start=138, reg_start=4864)
_BUF_IO_EXTRACT_FAN = 139
_BUF_IO_SUPPLY_FAN = 140
_BUF_IO_ERROR = 141
_BUF_IO_HEATER = 142
_BUF_IO_EXTRA_HEATER = 143
_BUF_IO_BYPASS = 144

# Settings (buf_start=182, reg_start=20480)
_BUF_EXTR_FAN_BALANCE = 187
_BUF_SUPP_FAN_BALANCE = 188
_BUF_INDIVIDUAL_EXTR_FAN = 189
_BUF_INDIVIDUAL_SUPP_FAN = 190
_BUF_MAX_RH = 192
_BUF_MAX_CO2 = 193
_BUF_EXTRA_ENABLED = 194
_BUF_EXTRA_AIR_TEMP = 195
_BUF_EXTRA_EXTR_FAN = 196
_BUF_EXTRA_SUPP_FAN = 197
_BUF_EXTRA_TIME = 198
_BUF_INDIVIDUAL_AIR_TEMP = 199
_BUF_CF_FAN_SPEED_UNIT = 200  # A_CYC_CF_FAN_SPEED_UNIT (0x5012), newer firmware only
_BUF_RH_CTRL_AWAY = 201
_BUF_CO2_CTRL_AWAY = 202
_BUF_AWAY_SPEED = 203
_BUF_AWAY_AIR_TEMP = 204
_BUF_FILTER_REMINDER_DIS = 205  # inverted: 1 = reminder disabled
_BUF_FILTER_REMINDER_AUTO_TIME = 206
_BUF_RH_CTRL_HOME = 207
_BUF_CO2_CTRL_HOME = 208
_BUF_HOME_SPEED = 209
_BUF_HOME_AIR_TEMP = 210
_BUF_MAX_FANSPEED_EXTRACT = 212
_BUF_BOOST_RH_CTRL = 213
_BUF_BOOST_CO2_CTRL = 214
_BUF_BOOST_SPEED = 215
_BUF_BOOST_AIR_TEMP = 216
_BUF_MAX_FANSPEED_SUPPLY = 217
_BUF_COOLRECOVERY_DISABLED = 218  # inverted: 1 = cool recovery off
_BUF_MLV_SUPPLY_LOWER_LIMIT = 223
_BUF_SUPPLY_AIR_DEFROST_TEMP = 224
_BUF_MLV_SUMMER_SETPOINT = 231
_BUF_MLV_WINTER_SETPOINT = 233
_BUF_CELL_TYPE = 240
_BUF_FILTER_INTERVAL = 239  # in days, not months
_BUF_RH_LEVEL_MODE = 245
_BUF_BOOST_DURATION = 246
_BUF_INDIVIDUAL_DURATION = 247
_BUF_FILTER_CHANGED_DAY = 248
_BUF_FILTER_CHANGED_MONTH = 249
_BUF_FILTER_CHANGED_YEAR = 250
_BUF_SUPPLY_HEATING_MODE = 251
_BUF_PARTIAL_BYPASS = 253
_BUF_BYPASS_LOCKED = 254  # inverted: 1 = bypass off
_BUF_POST_HEATER_WINTER_SETPOINT = 256

# Constant flow (buf_start=281, reg_start=32768). Firmware 1.0.9 keeps self-test
# registers at 0x8001-0x8006; only 1.0.29 is verified to hold the constant-flow
# setpoints there, so the block is used from that version on only.
_BUF_CONSTANT_FLOW = 281
_CONSTANT_FLOW_RANGE_WORDS = 16
_CF_MIN_FIRMWARE = (1, 0, 29)
_BUF_CF_AWAY_SUPPLY_AIRFLOW = 282
_BUF_CF_AWAY_EXTRACT_AIRFLOW = 283
_BUF_CF_HOME_SUPPLY_AIRFLOW = 284
_BUF_CF_HOME_EXTRACT_AIRFLOW = 285
_BUF_CF_BOOST_SUPPLY_AIRFLOW = 286
_BUF_CF_BOOST_EXTRACT_AIRFLOW = 287
_BUF_MEASURED_SUPPLY = 290
_BUF_MEASURED_EXTRACT = 291
_BUF_CF_LIMITER_ACTIVE = 293
_BUF_CF_SUPPLY_FANLOAD = 294
_BUF_CF_EXTRACT_FANLOAD = 295

# The ranges up to the constant-flow marker are in every reply and are read
# without a check, so a reply has to reach at least that word.
_MIN_REPLY_WORDS = _BUF_CONSTANT_FLOW + 1

# Extended block (reg_start=46000). The ranges for absent hardware — notably the
# two tornado blocks of a post-heater module — are omitted from the reply, so
# this block's position shifts per unit and has to be resolved at parse time.
_BUF_WEEKLY_SCHEDULE = 497
_WEEKLY_SCHEDULE_RANGE_WORDS = 169
_EXTENDED_RANGE_WORDS = 39
_EXT_CONDENSATION_PREVENTION = 1
_EXT_SUPPLY_AIRFLOW = 3
_EXT_EXTRACT_AIRFLOW = 4
_EXT_TOR_CONNECTED = 9
_EXT_CF_FAN_SPEED = 14
_EXT_TIMED_ENABLED = 21
_EXT_TIMED_START_DAY = 22
_EXT_TIMED_START_MONTH = 23
_EXT_TIMED_START_YEAR = 24
_EXT_TIMED_END_DAY = 25
_EXT_TIMED_END_MONTH = 26
_EXT_TIMED_END_YEAR = 27
_EXT_TIMED_MODE = 28
_EXT_TIMED_RETURN_MODE = 29
_EXT_CONSTANT_FAN_MAX = 31
_EXT_CONSTANT_FAN_MIN = 32
_EXT_CONSTANT_FAN_BALANCE = 33
_EXT_CONSTANT_AIRFLOW_ALERT = 34

# ---------------------------------------------------------------------------
# Write register addresses
# ---------------------------------------------------------------------------
_REG_STATE = 0x1201
_REG_MODE = 0x1202
_REG_BOOST_TIMER = 0x1204
_REG_INDIVIDUAL_TIMER = 0x1205
_REG_WEEKLY_TIMER = 0x1207
_REG_INDIVIDUAL_EXTR_FAN = 0x5007
_REG_INDIVIDUAL_SUPP_FAN = 0x5008
_REG_MAX_RH = 0x500A
_REG_MAX_CO2 = 0x500B
_REG_EXTRA_AIR_TEMP = 0x500D
_REG_EXTRA_EXTR_FAN = 0x500E
_REG_EXTRA_SUPP_FAN = 0x500F
_REG_EXTRA_TIME = 0x5010
_REG_INDIVIDUAL_AIR_TEMP = 0x5011
_REG_RH_CTRL_AWAY = 0x5013
_REG_CO2_CTRL_AWAY = 0x5014
_REG_AWAY_FAN_SPEED = 0x5015
_REG_AWAY_AIR_TEMP = 0x5016
_REG_FILTER_REMINDER = 0x5017
_REG_RH_CTRL_HOME = 0x5019
_REG_CO2_CTRL_HOME = 0x501A
_REG_HOME_FAN_SPEED = 0x501B
_REG_HOME_AIR_TEMP = 0x501C
_REG_BOOST_RH_CTRL = 0x501F
_REG_BOOST_CO2_CTRL = 0x5020
_REG_BOOST_FAN_SPEED = 0x5021
_REG_BOOST_AIR_TEMP = 0x5022
_REG_COOLRECOVERY_DISABLED = 0x5024
_REG_CELL_TYPE = 0x503A
_REG_BOOST_DURATION = 0x5040
_REG_INDIVIDUAL_DURATION = 0x5041
_REG_SUPPLY_HEATING = 0x5045
_REG_PARTIAL_BYPASS = 0x5047
_REG_BYPASS_LOCKED = 0x5048
_REG_EXTR_FAN_BALANCE = 0x5005
_REG_SUPP_FAN_BALANCE = 0x5006
_REG_EXTRA_ENABLED = 0x500C
_REG_FILTER_REMINDER_AUTO_TIME = 0x5018
_REG_MAX_FANSPEED_EXTRACT = 0x501E
_REG_MAX_FANSPEED_SUPPLY = 0x5023
_REG_MLV_SUPPLY_LOWER_LIMIT = 0x5029
_REG_SUPPLY_AIR_DEFROST_TEMP = 0x502A
_REG_MLV_SUMMER_SETPOINT = 0x5031
_REG_MLV_WINTER_SETPOINT = 0x5033
_REG_RH_LEVEL_MODE = 0x503F
_REG_POST_HEATER_WINTER_SETPOINT = 0x504A
_REG_CF_AWAY_SUPPLY_AIRFLOW = 0x8001
_REG_CF_AWAY_EXTRACT_AIRFLOW = 0x8002
_REG_CF_HOME_SUPPLY_AIRFLOW = 0x8003
_REG_CF_HOME_EXTRACT_AIRFLOW = 0x8004
_REG_CF_BOOST_SUPPLY_AIRFLOW = 0x8005
_REG_CF_BOOST_EXTRACT_AIRFLOW = 0x8006
_REG_TIMED_ENABLED = 46021
_REG_TIMED_START_DAY = 46022
_REG_TIMED_START_MONTH = 46023
_REG_TIMED_START_YEAR = 46024
_REG_TIMED_END_DAY = 46025
_REG_TIMED_END_MONTH = 46026
_REG_TIMED_END_YEAR = 46027
_REG_TIMED_MODE = 46028

_FAN_SPEED_REG: dict[KWLState, int] = {
    KWLState.AtHome: _REG_HOME_FAN_SPEED,
    KWLState.Away: _REG_AWAY_FAN_SPEED,
    KWLState.Intensive: _REG_BOOST_FAN_SPEED,
}

_CF_AIRFLOW_REG: dict[str, int] = {
    "away_supply": _REG_CF_AWAY_SUPPLY_AIRFLOW,
    "away_extract": _REG_CF_AWAY_EXTRACT_AIRFLOW,
    "home_supply": _REG_CF_HOME_SUPPLY_AIRFLOW,
    "home_extract": _REG_CF_HOME_EXTRACT_AIRFLOW,
    "boost_supply": _REG_CF_BOOST_SUPPLY_AIRFLOW,
    "boost_extract": _REG_CF_BOOST_EXTRACT_AIRFLOW,
}

_CF_AIRFLOW_BUF: dict[str, int] = {
    "away_supply": _BUF_CF_AWAY_SUPPLY_AIRFLOW,
    "away_extract": _BUF_CF_AWAY_EXTRACT_AIRFLOW,
    "home_supply": _BUF_CF_HOME_SUPPLY_AIRFLOW,
    "home_extract": _BUF_CF_HOME_EXTRACT_AIRFLOW,
    "boost_supply": _BUF_CF_BOOST_SUPPLY_AIRFLOW,
    "boost_extract": _BUF_CF_BOOST_EXTRACT_AIRFLOW,
}

_READ_REQUEST = bytes.fromhex("0300f6000000f900")
_WRITE_OK = bytes.fromhex("0200f500f700")

# ---------------------------------------------------------------------------
# Frame parsing helpers
# ---------------------------------------------------------------------------


def _word(data: bytes, offset: int) -> int:
    return data[offset * 2] * 256 + data[offset * 2 + 1]


def _low(data: bytes, offset: int) -> int:
    return data[offset * 2 + 1]


def _kelvin_word_to_celsius(data: bytes, offset: int) -> float:
    return round(_word(data, offset) / 100 - 273.15, 1)


def _minutes_to_time(minutes: int) -> datetime.time | None:
    """Convert a duration in minutes; None if it does not fit on a 24 h clock."""
    if minutes >= 24 * 60:
        return None
    return datetime.time(minutes // 60, minutes % 60)


def _date_or_none(day: int, month: int, year: int) -> datetime.date | None:
    """Build a date from the device's day/month/year-since-2000 triplet."""
    try:
        return datetime.date(2000 + year, month, day)
    except ValueError:
        return None


def _firmware_version(data: bytes) -> tuple[int, ...] | None:
    """Return the application firmware version the web UI shows, e.g. (1, 0, 29)."""
    parts = [
        int.from_bytes(data[offset * 2 : offset * 2 + 2], "little")
        for offset in range(
            _BUF_SW_VERSION_FIRST, _BUF_SW_VERSION_FIRST + _SW_VERSION_WORDS
        )
    ]
    if 0xFFFF in parts or not any(parts):
        return None
    while parts[0] == 0:
        parts.pop(0)
    return tuple(parts)


def _sensor_slots(
    data: bytes, first: int, count: int, absent: tuple[int, ...]
) -> tuple[int | None, ...]:
    """Read consecutive sensor words; a slot without a sensor holds an absent value."""
    words = (_word(data, first + index) for index in range(count))
    return tuple(None if word in absent else word for word in words)


def _find_extended_start(data: bytes) -> int | None:
    """Locate the extended block by walking the reply's range length markers.

    Every range starts with a word holding its own length, so the blocks after
    the weekly schedule can be walked even though the optional post-heater
    ranges may or may not be present.
    """
    total = len(data) // 2
    # The walk starts from a fixed offset, so confirm the layout up to it first.
    if (
        total <= _BUF_WEEKLY_SCHEDULE
        or _word(data, _BUF_WEEKLY_SCHEDULE) != _WEEKLY_SCHEDULE_RANGE_WORDS
    ):
        return None
    offset = _BUF_WEEKLY_SCHEDULE
    while offset < total:
        length = _word(data, offset)
        if length <= 0 or offset + length > total:
            return None
        if length == _EXTENDED_RANGE_WORDS:
            return offset
        offset += length
    return None


def _device_model(code: int) -> str | None:
    models = deviceInfo["device_model_data"]
    return models[code] if code < len(models) else None


def _device_type(code: int) -> str | None:
    types = deviceInfo["device_type_data"]
    # Newer units report codes the lookup table does not have yet
    return types[code] if code < len(types) else extraDeviceTypes.get(code)


def _kwl_state(state: int, boost_timer: int, individual_timer: int) -> KWLState:
    if individual_timer:
        return KWLState.Individual
    if boost_timer:
        return KWLState.Intensive
    if state:
        return KWLState.Away
    return KWLState.AtHome


@dataclass(frozen=True, slots=True, kw_only=True)
class DeviceState:
    """Everything one reply of the unit holds; None where it holds no value."""

    # Device info
    device_model: str | None = None
    device_type: str | None = None
    firmware_version: tuple[int, ...] | None = None
    serial_nr: int | None = None

    # Hardware state
    current_fan_speed: int | None = None
    outside_temperature: float | None = None
    supply_temperature: float | None = None
    indoor_temperature: float | None = None
    exhaust_temperature: float | None = None
    extract_fan_rpm: int | None = None
    supply_fan_rpm: int | None = None
    air_rh: int | None = None
    rh_level: int | None = None
    co2_level: int | None = None
    co2_value: int | None = None
    multisensor_temp: float | None = None
    multisensor_rh: int | None = None
    rh_sensors: tuple[int | None, ...] = (None,) * 6
    co2_sensors: tuple[int | None, ...] = (None,) * 6
    voc_sensors: tuple[int | None, ...] = (None,) * 4

    # Software state
    kwl_state: KWLState | None = None
    is_on: bool | None = None
    defrosting: bool | None = None
    boost_timer_remaining: int | None = None
    individual_timer_remaining: int | None = None
    extra_timer_remaining: int | None = None
    weekly_timer_enabled: bool | None = None
    cell_state: CellState | None = None
    total_uptime_years: int | None = None
    total_uptime_hours: int | None = None
    current_uptime_hours: int | None = None
    filter_remaining_days: int | None = None
    emergency_stop_activated: bool | None = None
    limp_mode: bool | None = None
    device_enabled: bool | None = None
    mlv_state: int | None = None
    cloud_status: int | None = None

    # Digital outputs
    bypass_open: bool | None = None
    io_extract_fan: int | None = None
    io_supply_fan: int | None = None
    io_error: bool | None = None
    io_heater: bool | None = None
    io_extra_heater: bool | None = None

    # Settings
    supply_heating_adjust_mode: int | None = None
    individual_extract_fan_speed: int | None = None
    individual_supply_fan_speed: int | None = None
    extra_air_temp_target: float | None = None
    extra_extract_fan_speed: int | None = None
    extra_supply_fan_speed: int | None = None
    extra_mode_duration: datetime.time | None = None
    individual_air_temp_target: float | None = None
    rh_control_away: bool | None = None
    co2_control_away: bool | None = None
    away_air_temp_target: float | None = None
    filter_reminder_enabled: bool | None = None
    rh_control_home: bool | None = None
    co2_control_home: bool | None = None
    home_air_temp_target: float | None = None
    rh_control_boost: bool | None = None
    co2_control_boost: bool | None = None
    boost_air_temp_target: float | None = None
    cool_heat_recovery: bool | None = None
    heat_exchanger: int | None = None
    max_co2: int | None = None
    max_rh: int | None = None
    stepless_bypass: bool | None = None
    bypass_setting: bool | None = None
    intensive_duration: datetime.time | None = None
    individual_mode_duration: datetime.time | None = None
    filter_interval: int | None = None
    filter_changed: datetime.date | None = None
    filter_due: datetime.date | None = None
    at_home_fan_speed: int | None = None
    away_fan_speed: int | None = None
    intensive_fan_speed: int | None = None
    extract_fan_balance: int | None = None
    supply_fan_balance: int | None = None
    extra_enabled: bool | None = None
    filter_reminder_auto_time: int | None = None
    max_fan_speed_extract: int | None = None
    max_fan_speed_supply: int | None = None
    mlv_supply_lower_limit: float | None = None
    supply_air_defrost_temp: float | None = None
    mlv_summer_setpoint: float | None = None
    mlv_winter_setpoint: float | None = None
    rh_level_mode: int | None = None
    post_heater_winter_setpoint: float | None = None

    # Constant flow: None, and no base airflow, unless cf_supported
    cf_supported: bool = False
    cf_fan_speed_unit: int | None = None
    cf_base_airflow: dict[str, int] = field(default_factory=dict)
    measured_supply: int | None = None
    measured_extract: int | None = None
    cf_limiter_active: bool | None = None
    cf_supply_fan_load: int | None = None
    cf_extract_fan_load: int | None = None

    # Extended block: None unless extended_supported
    extended_supported: bool = False
    condensation_prevention: int | None = None
    supply_airflow: int | None = None
    extract_airflow: int | None = None
    tor_connected: bool | None = None
    cf_fan_speed: int | None = None
    timed_function_enabled: bool | None = None
    timed_function_start: datetime.date | None = None
    timed_function_end: datetime.date | None = None
    timed_function_mode: int | None = None
    timed_function_return_mode: int | None = None
    constant_fan_max: int | None = None
    constant_fan_min: int | None = None
    constant_fan_balance: int | None = None
    constant_airflow_alert: bool | None = None

    @property
    def sw_version(self) -> str | None:
        """The firmware version as the web UI shows it, e.g. 1.0.29."""
        if self.firmware_version is None:
            return None
        return ".".join(str(part) for part in self.firmware_version)

    @property
    def rh_sensor_count(self) -> int:
        return sum(1 for v in self.rh_sensors if v is not None)

    @property
    def co2_sensor_count(self) -> int:
        return sum(1 for v in self.co2_sensors if v is not None)

    @property
    def voc_sensor_count(self) -> int:
        return sum(1 for v in self.voc_sensors if v is not None)


def _parse_state(data: bytes) -> DeviceState:
    """Build the complete state from one reply, or raise without building any."""
    if len(data) < _MIN_REPLY_WORDS * 2:
        raise InvalidReply(
            translation_domain=DOMAIN,
            translation_key="invalid_reply",
            translation_placeholders={
                "length": str(len(data)),
                "minimum": str(_MIN_REPLY_WORDS * 2),
            },
        )

    model_code = _low(data, _BUF_MACHINE_MODEL)
    type_code = _low(data, _BUF_MACHINE_TYPE)
    firmware_version = _firmware_version(data)

    co2 = _word(data, _BUF_CO2_VALUE)
    multi_temp = _word(data, _BUF_MULTISENSOR_TEMP)
    multi_rh = _word(data, _BUF_MULTISENSOR_RH)

    boost = _word(data, _BUF_BOOST_TIMER)
    fire = _word(data, _BUF_INDIVIDUAL_TIMER)
    cell_raw = _low(data, _BUF_CELL_STATE)

    filter_interval = _word(data, _BUF_FILTER_INTERVAL)
    # A unit whose filter date was never set reports day/month 0
    filter_changed = _date_or_none(
        _low(data, _BUF_FILTER_CHANGED_DAY),
        _low(data, _BUF_FILTER_CHANGED_MONTH),
        _low(data, _BUF_FILTER_CHANGED_YEAR),
    )

    cf_supported = (
        _word(data, _BUF_CONSTANT_FLOW) == _CONSTANT_FLOW_RANGE_WORDS
        and len(data) // 2 >= _BUF_CONSTANT_FLOW + _CONSTANT_FLOW_RANGE_WORDS
        and firmware_version is not None
        and firmware_version >= _CF_MIN_FIRMWARE
    )

    def cf_word(offset: int) -> int | None:
        return _word(data, offset) if cf_supported else None

    base = _find_extended_start(data)
    if base is None:
        LOGGER.debug("extended range not present in reply")

    def ext_word(offset: int) -> int | None:
        return None if base is None else _word(data, base + offset)

    def ext_low(offset: int) -> int | None:
        return None if base is None else _low(data, base + offset)

    def ext_flag(offset: int) -> bool | None:
        return None if base is None else bool(_low(data, base + offset))

    def ext_date(day: int, month: int, year: int) -> datetime.date | None:
        if base is None:
            return None
        return _date_or_none(
            _low(data, base + day), _low(data, base + month), _low(data, base + year)
        )

    return DeviceState(
        # Device info
        device_model=_device_model(model_code) or f"Unknown model ({model_code})",
        device_type=_device_type(type_code) or f"Unknown type ({type_code})",
        firmware_version=firmware_version,
        serial_nr=_word(data, _BUF_SERIAL_MSW) * 65536 + _word(data, _BUF_SERIAL_LSW),
        # Hardware state
        current_fan_speed=_low(data, _BUF_FAN_SPEED),
        outside_temperature=_kelvin_word_to_celsius(data, _BUF_TEMP_OUTDOOR),
        supply_temperature=_kelvin_word_to_celsius(data, _BUF_TEMP_SUPPLY),
        indoor_temperature=_kelvin_word_to_celsius(data, _BUF_TEMP_EXTRACT),
        exhaust_temperature=_kelvin_word_to_celsius(data, _BUF_TEMP_EXHAUST),
        extract_fan_rpm=_word(data, _BUF_EXTR_FAN_RPM),
        supply_fan_rpm=_word(data, _BUF_SUPP_FAN_RPM),
        air_rh=_low(data, _BUF_RH_VALUE),
        rh_level=_low(data, _BUF_RH_LEVEL),
        co2_level=_word(data, _BUF_CO2_LEVEL),
        co2_value=None if co2 in (0, 0xFFFF) else co2,
        multisensor_temp=None if multi_temp == 0xFFFF else float(multi_temp),
        multisensor_rh=None if multi_rh == 0xFFFF else multi_rh,
        rh_sensors=_sensor_slots(data, _BUF_RH_SENSOR_0, 6, absent=(0xFFFF,)),
        co2_sensors=_sensor_slots(data, _BUF_CO2_SENSOR_0, 6, absent=(0xFFFF,)),
        voc_sensors=_sensor_slots(data, _BUF_VOC_SENSOR_0, 4, absent=(0xFFFF, 0)),
        # Software state
        kwl_state=_kwl_state(_low(data, _BUF_STATE), boost, fire),
        is_on=_low(data, _BUF_MODE) == 0,
        defrosting=bool(_low(data, _BUF_DEFROSTING)),
        boost_timer_remaining=boost,
        individual_timer_remaining=fire,
        extra_timer_remaining=_word(data, _BUF_EXTRA_TIMER),
        weekly_timer_enabled=bool(_low(data, _BUF_WEEKLY_TIMER)),
        cell_state=CellState(cell_raw) if cell_raw < 4 else None,
        total_uptime_years=_word(data, _BUF_UPTIME_YEARS),
        total_uptime_hours=_word(data, _BUF_UPTIME_HOURS),
        current_uptime_hours=_word(data, _BUF_CURRENT_UPTIME),
        filter_remaining_days=_word(data, _BUF_FILTER_REMAINING),
        emergency_stop_activated=bool(_low(data, _BUF_EMERGENCY_STOP)),
        limp_mode=bool(_low(data, _BUF_LIMP_MODE)),
        device_enabled=bool(_low(data, _BUF_DEVICE_ENABLED)),
        mlv_state=_word(data, _BUF_MLV_STATE),
        cloud_status=_word(data, _BUF_CLOUD_STATUS),
        # Digital outputs
        bypass_open=bool(_low(data, _BUF_IO_BYPASS)),
        # The two fan outputs carry the drive level, not an on/off state.
        io_extract_fan=_word(data, _BUF_IO_EXTRACT_FAN),
        io_supply_fan=_word(data, _BUF_IO_SUPPLY_FAN),
        io_error=bool(_low(data, _BUF_IO_ERROR)),
        io_heater=bool(_low(data, _BUF_IO_HEATER)),
        io_extra_heater=bool(_low(data, _BUF_IO_EXTRA_HEATER)),
        # Settings
        supply_heating_adjust_mode=_low(data, _BUF_SUPPLY_HEATING_MODE),
        individual_extract_fan_speed=_low(data, _BUF_INDIVIDUAL_EXTR_FAN),
        individual_supply_fan_speed=_low(data, _BUF_INDIVIDUAL_SUPP_FAN),
        extra_air_temp_target=_kelvin_word_to_celsius(data, _BUF_EXTRA_AIR_TEMP),
        extra_extract_fan_speed=_low(data, _BUF_EXTRA_EXTR_FAN),
        extra_supply_fan_speed=_low(data, _BUF_EXTRA_SUPP_FAN),
        extra_mode_duration=_minutes_to_time(_word(data, _BUF_EXTRA_TIME)),
        individual_air_temp_target=_kelvin_word_to_celsius(
            data, _BUF_INDIVIDUAL_AIR_TEMP
        ),
        rh_control_away=bool(_low(data, _BUF_RH_CTRL_AWAY)),
        co2_control_away=bool(_low(data, _BUF_CO2_CTRL_AWAY)),
        away_air_temp_target=_kelvin_word_to_celsius(data, _BUF_AWAY_AIR_TEMP),
        filter_reminder_enabled=not bool(_low(data, _BUF_FILTER_REMINDER_DIS)),
        rh_control_home=bool(_low(data, _BUF_RH_CTRL_HOME)),
        co2_control_home=bool(_low(data, _BUF_CO2_CTRL_HOME)),
        home_air_temp_target=_kelvin_word_to_celsius(data, _BUF_HOME_AIR_TEMP),
        rh_control_boost=bool(_low(data, _BUF_BOOST_RH_CTRL)),
        co2_control_boost=bool(_low(data, _BUF_BOOST_CO2_CTRL)),
        boost_air_temp_target=_kelvin_word_to_celsius(data, _BUF_BOOST_AIR_TEMP),
        cool_heat_recovery=not bool(_low(data, _BUF_COOLRECOVERY_DISABLED)),
        heat_exchanger=_low(data, _BUF_CELL_TYPE),
        max_co2=_word(data, _BUF_MAX_CO2),
        max_rh=_low(data, _BUF_MAX_RH),
        stepless_bypass=bool(_low(data, _BUF_PARTIAL_BYPASS)),
        bypass_setting=not bool(_low(data, _BUF_BYPASS_LOCKED)),
        intensive_duration=_minutes_to_time(_word(data, _BUF_BOOST_DURATION)),
        individual_mode_duration=_minutes_to_time(
            _word(data, _BUF_INDIVIDUAL_DURATION)
        ),
        filter_interval=filter_interval,
        filter_changed=filter_changed,
        filter_due=(
            filter_changed + datetime.timedelta(days=filter_interval)
            if filter_changed
            else None
        ),
        at_home_fan_speed=_low(data, _BUF_HOME_SPEED),
        away_fan_speed=_low(data, _BUF_AWAY_SPEED),
        intensive_fan_speed=_low(data, _BUF_BOOST_SPEED),
        extract_fan_balance=_low(data, _BUF_EXTR_FAN_BALANCE),
        supply_fan_balance=_low(data, _BUF_SUPP_FAN_BALANCE),
        extra_enabled=bool(_low(data, _BUF_EXTRA_ENABLED)),
        filter_reminder_auto_time=_word(data, _BUF_FILTER_REMINDER_AUTO_TIME),
        max_fan_speed_extract=_low(data, _BUF_MAX_FANSPEED_EXTRACT),
        max_fan_speed_supply=_low(data, _BUF_MAX_FANSPEED_SUPPLY),
        mlv_supply_lower_limit=_kelvin_word_to_celsius(
            data, _BUF_MLV_SUPPLY_LOWER_LIMIT
        ),
        supply_air_defrost_temp=_kelvin_word_to_celsius(
            data, _BUF_SUPPLY_AIR_DEFROST_TEMP
        ),
        mlv_summer_setpoint=_kelvin_word_to_celsius(data, _BUF_MLV_SUMMER_SETPOINT),
        mlv_winter_setpoint=_kelvin_word_to_celsius(data, _BUF_MLV_WINTER_SETPOINT),
        rh_level_mode=_low(data, _BUF_RH_LEVEL_MODE),
        post_heater_winter_setpoint=_kelvin_word_to_celsius(
            data, _BUF_POST_HEATER_WINTER_SETPOINT
        ),
        # Constant flow
        cf_supported=cf_supported,
        cf_fan_speed_unit=cf_word(_BUF_CF_FAN_SPEED_UNIT),
        cf_base_airflow=(
            {key: _word(data, offset) for key, offset in _CF_AIRFLOW_BUF.items()}
            if cf_supported
            else {}
        ),
        measured_supply=cf_word(_BUF_MEASURED_SUPPLY),
        measured_extract=cf_word(_BUF_MEASURED_EXTRACT),
        cf_limiter_active=(
            bool(_low(data, _BUF_CF_LIMITER_ACTIVE)) if cf_supported else None
        ),
        cf_supply_fan_load=cf_word(_BUF_CF_SUPPLY_FANLOAD),
        cf_extract_fan_load=cf_word(_BUF_CF_EXTRACT_FANLOAD),
        # Extended block
        extended_supported=base is not None,
        condensation_prevention=ext_word(_EXT_CONDENSATION_PREVENTION),
        supply_airflow=ext_word(_EXT_SUPPLY_AIRFLOW),
        extract_airflow=ext_word(_EXT_EXTRACT_AIRFLOW),
        tor_connected=ext_flag(_EXT_TOR_CONNECTED),
        cf_fan_speed=ext_word(_EXT_CF_FAN_SPEED),
        timed_function_enabled=ext_flag(_EXT_TIMED_ENABLED),
        timed_function_start=ext_date(
            _EXT_TIMED_START_DAY, _EXT_TIMED_START_MONTH, _EXT_TIMED_START_YEAR
        ),
        timed_function_end=ext_date(
            _EXT_TIMED_END_DAY, _EXT_TIMED_END_MONTH, _EXT_TIMED_END_YEAR
        ),
        timed_function_mode=ext_low(_EXT_TIMED_MODE),
        timed_function_return_mode=ext_low(_EXT_TIMED_RETURN_MODE),
        constant_fan_max=ext_word(_EXT_CONSTANT_FAN_MAX),
        constant_fan_min=ext_word(_EXT_CONSTANT_FAN_MIN),
        constant_fan_balance=ext_word(_EXT_CONSTANT_FAN_BALANCE),
        constant_airflow_alert=ext_flag(_EXT_CONSTANT_AIRFLOW_ALERT),
    )


class EasyControls3Instance:
    def __init__(self, url: str) -> None:
        self._lock = asyncio.Lock()
        # An IPv6 address needs brackets in a URL
        host = f"[{url}]" if ":" in url else url
        self._url: str = f"ws://{host}:80"
        self._reportedUnknownDevice = False
        # Replaced as a whole by every reply, never changed in place
        self._state = DeviceState()

    @property
    def state(self) -> DeviceState:
        """What the last reply held; all None before the first one."""
        return self._state

    # ---------------------------------------------------------------------------
    # Protocol helpers
    # ---------------------------------------------------------------------------

    def _build_write_command(self, *items: tuple[int, int]) -> bytes:
        n = len(items)
        payload = bytearray()
        payload += (n * 2 + 2).to_bytes(2, "little")
        payload += b"\xf9\x00"
        for register, value in items:
            payload += register.to_bytes(2, "little")
            payload += value.to_bytes(2, "little")
        checksum = (
            sum(
                (payload[i * 2 + 1] << 8) + payload[i * 2]
                for i in range(len(payload) // 2)
            )
            & 0xFFFF
        )
        payload += checksum.to_bytes(2, "little")
        return bytes(payload)

    def _check_write_response(self, response: bytes, context: str) -> None:
        if response != _WRITE_OK:
            raise WriteRejected(
                translation_domain=DOMAIN,
                translation_key="write_rejected",
                translation_placeholders={
                    "context": context,
                    "response": response.hex(),
                },
            )
        LOGGER.debug("%s: write acknowledged", context)

    async def _exchangeData(self, request: bytes) -> bytes:
        async with self._lock:
            try:
                async with (
                    asyncio.timeout(_EXCHANGE_TIMEOUT),
                    connect(self._url, close_timeout=_CLOSE_TIMEOUT) as websocket,
                ):
                    LOGGER.debug("connected")
                    await websocket.send(request)
                    LOGGER.debug("sent")
                    response = await websocket.recv()
                    if not isinstance(response, bytes):
                        raise WebSocketException("unexpected text frame")
                    return response
            except TimeoutError as err:
                raise DeviceTimeout(
                    translation_domain=DOMAIN,
                    translation_key="device_timeout",
                    translation_placeholders={
                        "url": self._url,
                        "timeout": str(_EXCHANGE_TIMEOUT),
                    },
                ) from err

    # ---------------------------------------------------------------------------
    # Read
    # ---------------------------------------------------------------------------

    async def readCurrentData(self) -> None:
        response = await self._exchangeData(_READ_REQUEST)
        self._parseData(response)

    def _parseData(self, data: bytes) -> None:
        # The state is built completely before it replaces the last one, so a
        # reply that cannot be parsed leaves the instance as it was.
        self._state = _parse_state(data)
        model_code = _low(data, _BUF_MACHINE_MODEL)
        type_code = _low(data, _BUF_MACHINE_TYPE)
        known = (
            _device_model(model_code) is not None
            and _device_type(type_code) is not None
        )
        if not known and not self._reportedUnknownDevice:
            self._reportedUnknownDevice = True
            LOGGER.warning(
                "Unknown Helios device codes model=%s type=%s; please report them",
                model_code,
                type_code,
            )

    # ---------------------------------------------------------------------------
    # Write — mode and power
    # ---------------------------------------------------------------------------

    async def switchMode(self, wantedKWLState: KWLState) -> None:
        if wantedKWLState is KWLState.AtHome:
            cmd = self._build_write_command(
                (_REG_STATE, 0), (_REG_BOOST_TIMER, 0), (_REG_INDIVIDUAL_TIMER, 0)
            )
        elif wantedKWLState is KWLState.Away:
            cmd = self._build_write_command(
                (_REG_STATE, 1), (_REG_BOOST_TIMER, 0), (_REG_INDIVIDUAL_TIMER, 0)
            )
        elif wantedKWLState is KWLState.Intensive:
            if self._state.intensive_duration is None:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="intensive_duration_unknown",
                )
            duration = (
                self._state.intensive_duration.hour * 60
                + self._state.intensive_duration.minute
            )
            cmd = self._build_write_command(
                (_REG_BOOST_TIMER, duration), (_REG_INDIVIDUAL_TIMER, 0)
            )
        else:  # KWLState.Individual, the one remaining mode
            if self._state.individual_mode_duration is None:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="individual_duration_unknown",
                )
            duration = (
                self._state.individual_mode_duration.hour * 60
                + self._state.individual_mode_duration.minute
            )
            cmd = self._build_write_command(
                (_REG_BOOST_TIMER, 0), (_REG_INDIVIDUAL_TIMER, duration)
            )
        response = await self._exchangeData(cmd)
        self._check_write_response(response, "mode switch")

    async def turnOffOn(self, requestTurnOff: bool) -> None:
        response = await self._exchangeData(
            self._build_write_command((_REG_MODE, 5 if requestTurnOff else 0))
        )
        self._check_write_response(response, "device power")

    # ---------------------------------------------------------------------------
    # Write — fan speed
    # ---------------------------------------------------------------------------

    def checkFanSpeedLimit(self, requestedFanSpeed: int) -> int:
        return max(1, min(100, requestedFanSpeed))

    async def setFanSpeed(self, requestedFanSpeed: int, mode: KWLState) -> None:
        if mode not in _FAN_SPEED_REG:
            # Individual mode has separate supply and extract speeds
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="individual_fan_speed",
            )
        response = await self._exchangeData(
            self._build_write_command(
                (_FAN_SPEED_REG[mode], self.checkFanSpeedLimit(requestedFanSpeed))
            )
        )
        self._check_write_response(response, "fan speed set")

    async def setIntensiveDuration(self, requestedDurationTime: datetime.time) -> None:
        duration = max(
            1,
            min(0x5A0, requestedDurationTime.hour * 60 + requestedDurationTime.minute),
        )
        response = await self._exchangeData(
            self._build_write_command((_REG_BOOST_DURATION, duration))
        )
        self._check_write_response(response, "intensive duration set")

    # ---------------------------------------------------------------------------
    # Write — settings
    # ---------------------------------------------------------------------------

    async def _set_temperature(self, register: int, celsius: float) -> None:
        response = await self._exchangeData(
            self._build_write_command((register, round((celsius + 273.15) * 100)))
        )
        self._check_write_response(response, "temperature target set")

    async def _set_flag(self, register: int, enabled: bool) -> None:
        response = await self._exchangeData(
            self._build_write_command((register, int(enabled)))
        )
        self._check_write_response(response, "flag set")

    async def _set_int(self, register: int, value: int) -> None:
        response = await self._exchangeData(
            self._build_write_command((register, value))
        )
        self._check_write_response(response, "value set")

    async def setHomeAirTempTarget(self, celsius: float) -> None:
        await self._set_temperature(_REG_HOME_AIR_TEMP, celsius)

    async def setAwayAirTempTarget(self, celsius: float) -> None:
        await self._set_temperature(_REG_AWAY_AIR_TEMP, celsius)

    async def setBoostAirTempTarget(self, celsius: float) -> None:
        await self._set_temperature(_REG_BOOST_AIR_TEMP, celsius)

    async def setExtraAirTempTarget(self, celsius: float) -> None:
        await self._set_temperature(_REG_EXTRA_AIR_TEMP, celsius)

    async def setIndividualAirTempTarget(self, celsius: float) -> None:
        await self._set_temperature(_REG_INDIVIDUAL_AIR_TEMP, celsius)

    async def setIndividualExtractFanSpeed(self, speed: int) -> None:
        await self._set_int(_REG_INDIVIDUAL_EXTR_FAN, self.checkFanSpeedLimit(speed))

    async def setIndividualSupplyFanSpeed(self, speed: int) -> None:
        await self._set_int(_REG_INDIVIDUAL_SUPP_FAN, self.checkFanSpeedLimit(speed))

    async def setExtraExtractFanSpeed(self, speed: int) -> None:
        await self._set_int(_REG_EXTRA_EXTR_FAN, self.checkFanSpeedLimit(speed))

    async def setExtraSupplyFanSpeed(self, speed: int) -> None:
        await self._set_int(_REG_EXTRA_SUPP_FAN, self.checkFanSpeedLimit(speed))

    async def setExtraModeDuration(self, t: datetime.time) -> None:
        await self._set_int(_REG_EXTRA_TIME, max(1, min(0x5A0, t.hour * 60 + t.minute)))

    async def setIndividualModeDuration(self, t: datetime.time) -> None:
        await self._set_int(
            _REG_INDIVIDUAL_DURATION, max(1, min(0x5A0, t.hour * 60 + t.minute))
        )

    async def setWeeklyTimerEnabled(self, enabled: bool) -> None:
        await self._set_flag(_REG_WEEKLY_TIMER, enabled)

    async def setRhControlHome(self, enabled: bool) -> None:
        await self._set_flag(_REG_RH_CTRL_HOME, enabled)

    async def setCo2ControlHome(self, enabled: bool) -> None:
        await self._set_flag(_REG_CO2_CTRL_HOME, enabled)

    async def setRhControlAway(self, enabled: bool) -> None:
        await self._set_flag(_REG_RH_CTRL_AWAY, enabled)

    async def setCo2ControlAway(self, enabled: bool) -> None:
        await self._set_flag(_REG_CO2_CTRL_AWAY, enabled)

    async def setRhControlBoost(self, enabled: bool) -> None:
        await self._set_flag(_REG_BOOST_RH_CTRL, enabled)

    async def setCo2ControlBoost(self, enabled: bool) -> None:
        await self._set_flag(_REG_BOOST_CO2_CTRL, enabled)

    async def setFilterReminderEnabled(self, enabled: bool) -> None:
        await self._set_flag(_REG_FILTER_REMINDER, not enabled)

    async def setSupplyHeatingAdjustMode(self, mode: int) -> None:
        await self._set_int(_REG_SUPPLY_HEATING, mode)

    async def setMaxRH(self, value: int) -> None:
        await self._set_int(_REG_MAX_RH, value)

    async def setMaxCO2(self, value: int) -> None:
        await self._set_int(_REG_MAX_CO2, value)

    async def setBypassSetting(self, enabled: bool) -> None:
        await self._set_flag(_REG_BYPASS_LOCKED, not enabled)

    async def setSteplessBypass(self, enabled: bool) -> None:
        await self._set_flag(_REG_PARTIAL_BYPASS, enabled)

    async def setCoolHeatRecovery(self, enabled: bool) -> None:
        await self._set_flag(_REG_COOLRECOVERY_DISABLED, not enabled)

    async def setHeatExchanger(self, value: int) -> None:
        await self._set_int(_REG_CELL_TYPE, value)

    async def setExtractFanBalance(self, value: int) -> None:
        await self._set_int(_REG_EXTR_FAN_BALANCE, value)

    async def setSupplyFanBalance(self, value: int) -> None:
        await self._set_int(_REG_SUPP_FAN_BALANCE, value)

    async def setExtraEnabled(self, enabled: bool) -> None:
        await self._set_flag(_REG_EXTRA_ENABLED, enabled)

    async def setFilterReminderAutoTime(self, value: int) -> None:
        await self._set_int(_REG_FILTER_REMINDER_AUTO_TIME, value)

    async def setMaxFanSpeedExtract(self, value: int) -> None:
        await self._set_int(_REG_MAX_FANSPEED_EXTRACT, self.checkFanSpeedLimit(value))

    async def setMaxFanSpeedSupply(self, value: int) -> None:
        await self._set_int(_REG_MAX_FANSPEED_SUPPLY, self.checkFanSpeedLimit(value))

    async def setMlvSupplyLowerLimit(self, celsius: float) -> None:
        await self._set_temperature(_REG_MLV_SUPPLY_LOWER_LIMIT, celsius)

    async def setSupplyAirDefrostTemp(self, celsius: float) -> None:
        await self._set_temperature(_REG_SUPPLY_AIR_DEFROST_TEMP, celsius)

    async def setMlvSummerSetpoint(self, celsius: float) -> None:
        await self._set_temperature(_REG_MLV_SUMMER_SETPOINT, celsius)

    async def setMlvWinterSetpoint(self, celsius: float) -> None:
        await self._set_temperature(_REG_MLV_WINTER_SETPOINT, celsius)

    async def setRhLevelMode(self, mode: int) -> None:
        await self._set_int(_REG_RH_LEVEL_MODE, mode)

    async def setPostHeaterWinterSetpoint(self, celsius: float) -> None:
        await self._set_temperature(_REG_POST_HEATER_WINTER_SETPOINT, celsius)

    async def setCfBaseAirflow(self, key: str, value: int) -> None:
        await self._set_int(_CF_AIRFLOW_REG[key], value)

    async def setTimedFunctionEnabled(self, enabled: bool) -> None:
        await self._set_flag(_REG_TIMED_ENABLED, enabled)

    async def setTimedFunctionMode(self, mode: int) -> None:
        await self._set_int(_REG_TIMED_MODE, mode)

    async def setTimedFunctionStart(self, value: datetime.date) -> None:
        await self._set_date(
            (_REG_TIMED_START_DAY, _REG_TIMED_START_MONTH, _REG_TIMED_START_YEAR),
            value,
        )

    async def setTimedFunctionEnd(self, value: datetime.date) -> None:
        await self._set_date(
            (_REG_TIMED_END_DAY, _REG_TIMED_END_MONTH, _REG_TIMED_END_YEAR), value
        )

    async def _set_date(
        self, registers: tuple[int, int, int], value: datetime.date
    ) -> None:
        """Write day, month and year in a single frame so the date stays consistent."""
        day_reg, month_reg, year_reg = registers
        response = await self._exchangeData(
            self._build_write_command(
                (day_reg, value.day),
                (month_reg, value.month),
                (year_reg, value.year - 2000),
            )
        )
        self._check_write_response(response, "date set")

    async def test_connection(self) -> bool:
        try:
            response = await self._exchangeData(_READ_REQUEST)
            self._parseData(response)
            return True
        except (OSError, WebSocketException, InvalidReply):
            # Unreachable, no reply in time (TimeoutError is an OSError), not a
            # WebSocket peer, or a reply too short to be a unit's frame. Anything
            # else is a bug and propagates to the config flow's "unknown" error.
            LOGGER.debug("test_connection failed", exc_info=True)
            return False

    # ---------------------------------------------------------------------------
    # Sensor array accessors
    # ---------------------------------------------------------------------------

    def rhSensor(self, index: int) -> int | None:
        return self._state.rh_sensors[index]

    def co2Sensor(self, index: int) -> int | None:
        return self._state.co2_sensors[index]

    def vocSensor(self, index: int) -> int | None:
        return self._state.voc_sensors[index]

    # ---------------------------------------------------------------------------
    # Properties
    # ---------------------------------------------------------------------------

    @property
    def url(self) -> str:
        return self._url

    @property
    def deviceModel(self) -> str | None:
        return self._state.device_model

    @property
    def firmwareVersion(self) -> str | None:
        return self._state.sw_version

    @property
    def cfSupported(self) -> bool:
        return self._state.cf_supported

    @property
    def extendedSupported(self) -> bool:
        return self._state.extended_supported

    @property
    def deviceType(self) -> str | None:
        return self._state.device_type

    @property
    def serialNR(self) -> int | None:
        return self._state.serial_nr

    @property
    def instanceState(self) -> KWLState | None:
        return self._state.kwl_state

    @property
    def CurrentFanSpeed(self) -> int | None:
        return self._state.current_fan_speed

    @property
    def AtHomeFanSpeed(self) -> int | None:
        return self._state.at_home_fan_speed

    @property
    def AwayFanSpeed(self) -> int | None:
        return self._state.away_fan_speed

    @property
    def IntensivFanSpeed(self) -> int | None:
        return self._state.intensive_fan_speed

    @property
    def IntensivDuration(self) -> datetime.time | None:
        return self._state.intensive_duration

    @property
    def OutsideTemperature(self) -> float | None:
        return self._state.outside_temperature

    @property
    def SupplyTemperature(self) -> float | None:
        return self._state.supply_temperature

    @property
    def IndoorTemperature(self) -> float | None:
        return self._state.indoor_temperature

    @property
    def ExhaustTemperature(self) -> float | None:
        return self._state.exhaust_temperature

    @property
    def AirRH(self) -> int | None:
        return self._state.air_rh

    @property
    def filterInterval(self) -> int | None:
        return self._state.filter_interval

    @property
    def filterChanged(self) -> datetime.date | None:
        return self._state.filter_changed

    @property
    def filterDue(self) -> datetime.date | None:
        return self._state.filter_due

    @property
    def IsOn(self) -> bool | None:
        return self._state.is_on

    @property
    def ExtractFanRPM(self) -> int | None:
        return self._state.extract_fan_rpm

    @property
    def SupplyFanRPM(self) -> int | None:
        return self._state.supply_fan_rpm

    @property
    def CellState(self) -> CellState | None:
        return self._state.cell_state

    @property
    def Defrosting(self) -> bool | None:
        return self._state.defrosting

    @property
    def WeeklyTimerEnabled(self) -> bool | None:
        return self._state.weekly_timer_enabled

    @property
    def EmergencyStopActivated(self) -> bool | None:
        return self._state.emergency_stop_activated

    @property
    def BypassOpen(self) -> bool | None:
        return self._state.bypass_open

    @property
    def TotalUptimeYears(self) -> int | None:
        return self._state.total_uptime_years

    @property
    def TotalUptimeHours(self) -> int | None:
        return self._state.total_uptime_hours

    @property
    def CurrentUptimeHours(self) -> int | None:
        return self._state.current_uptime_hours

    @property
    def FilterRemainingDays(self) -> int | None:
        return self._state.filter_remaining_days

    @property
    def HomeAirTempTarget(self) -> float | None:
        return self._state.home_air_temp_target

    @property
    def AwayAirTempTarget(self) -> float | None:
        return self._state.away_air_temp_target

    @property
    def BoostAirTempTarget(self) -> float | None:
        return self._state.boost_air_temp_target

    @property
    def ExtraAirTempTarget(self) -> float | None:
        return self._state.extra_air_temp_target

    @property
    def IndividualAirTempTarget(self) -> float | None:
        return self._state.individual_air_temp_target

    @property
    def ExtraTimerRemaining(self) -> int | None:
        return self._state.extra_timer_remaining

    @property
    def IndividualExtractFanSpeed(self) -> int | None:
        return self._state.individual_extract_fan_speed

    @property
    def IndividualSupplyFanSpeed(self) -> int | None:
        return self._state.individual_supply_fan_speed

    @property
    def ExtraExtractFanSpeed(self) -> int | None:
        return self._state.extra_extract_fan_speed

    @property
    def ExtraSupplyFanSpeed(self) -> int | None:
        return self._state.extra_supply_fan_speed

    @property
    def ExtraModeDuration(self) -> datetime.time | None:
        return self._state.extra_mode_duration

    @property
    def IndividualModeDuration(self) -> datetime.time | None:
        return self._state.individual_mode_duration

    @property
    def BoostTimerRemaining(self) -> int | None:
        return self._state.boost_timer_remaining

    @property
    def IndividualTimerRemaining(self) -> int | None:
        return self._state.individual_timer_remaining

    @property
    def RhControlHome(self) -> bool | None:
        return self._state.rh_control_home

    @property
    def Co2ControlHome(self) -> bool | None:
        return self._state.co2_control_home

    @property
    def RhControlAway(self) -> bool | None:
        return self._state.rh_control_away

    @property
    def Co2ControlAway(self) -> bool | None:
        return self._state.co2_control_away

    @property
    def RhControlBoost(self) -> bool | None:
        return self._state.rh_control_boost

    @property
    def Co2ControlBoost(self) -> bool | None:
        return self._state.co2_control_boost

    @property
    def FilterReminderEnabled(self) -> bool | None:
        return self._state.filter_reminder_enabled

    @property
    def supplyHeatingAdjustMode(self) -> int | None:
        return self._state.supply_heating_adjust_mode

    @property
    def maxRH(self) -> int | None:
        return self._state.max_rh

    @property
    def maxCO2(self) -> int | None:
        return self._state.max_co2

    @property
    def BypassSetting(self) -> bool | None:
        return self._state.bypass_setting

    @property
    def SteplessBypass(self) -> bool | None:
        return self._state.stepless_bypass

    @property
    def CoolHeatRecovery(self) -> bool | None:
        return self._state.cool_heat_recovery

    @property
    def heatExchanger(self) -> int | None:
        return self._state.heat_exchanger

    @property
    def rhSensorCount(self) -> int:
        return self._state.rh_sensor_count

    @property
    def co2SensorCount(self) -> int:
        return self._state.co2_sensor_count

    @property
    def vocSensorCount(self) -> int:
        return self._state.voc_sensor_count

    @property
    def rhLevel(self) -> int | None:
        return self._state.rh_level

    @property
    def co2Level(self) -> int | None:
        return self._state.co2_level

    @property
    def co2Value(self) -> int | None:
        return self._state.co2_value

    @property
    def multisensorTemp(self) -> float | None:
        return self._state.multisensor_temp

    @property
    def multisensorRH(self) -> int | None:
        return self._state.multisensor_rh

    @property
    def LimpMode(self) -> bool | None:
        return self._state.limp_mode

    @property
    def DeviceEnabled(self) -> bool | None:
        return self._state.device_enabled

    @property
    def MlvState(self) -> int | None:
        return self._state.mlv_state

    @property
    def CloudStatus(self) -> int | None:
        return self._state.cloud_status

    @property
    def IoExtractFan(self) -> int | None:
        return self._state.io_extract_fan

    @property
    def IoSupplyFan(self) -> int | None:
        return self._state.io_supply_fan

    @property
    def IoError(self) -> bool | None:
        return self._state.io_error

    @property
    def IoHeater(self) -> bool | None:
        return self._state.io_heater

    @property
    def IoExtraHeater(self) -> bool | None:
        return self._state.io_extra_heater

    @property
    def extractFanBalance(self) -> int | None:
        return self._state.extract_fan_balance

    @property
    def supplyFanBalance(self) -> int | None:
        return self._state.supply_fan_balance

    @property
    def ExtraEnabled(self) -> bool | None:
        return self._state.extra_enabled

    @property
    def filterReminderAutoTime(self) -> int | None:
        return self._state.filter_reminder_auto_time

    @property
    def maxFanSpeedExtract(self) -> int | None:
        return self._state.max_fan_speed_extract

    @property
    def maxFanSpeedSupply(self) -> int | None:
        return self._state.max_fan_speed_supply

    @property
    def mlvSupplyLowerLimit(self) -> float | None:
        return self._state.mlv_supply_lower_limit

    @property
    def supplyAirDefrostTemp(self) -> float | None:
        return self._state.supply_air_defrost_temp

    @property
    def mlvSummerSetpoint(self) -> float | None:
        return self._state.mlv_summer_setpoint

    @property
    def mlvWinterSetpoint(self) -> float | None:
        return self._state.mlv_winter_setpoint

    @property
    def rhLevelMode(self) -> int | None:
        return self._state.rh_level_mode

    @property
    def postHeaterWinterSetpoint(self) -> float | None:
        return self._state.post_heater_winter_setpoint

    @property
    def cfFanSpeedUnit(self) -> int | None:
        return self._state.cf_fan_speed_unit

    def cfBaseAirflow(self, key: str) -> int | None:
        return self._state.cf_base_airflow.get(key)

    @property
    def MeasuredSupply(self) -> int | None:
        return self._state.measured_supply

    @property
    def MeasuredExtract(self) -> int | None:
        return self._state.measured_extract

    @property
    def CfLimiterActive(self) -> bool | None:
        return self._state.cf_limiter_active

    @property
    def cfSupplyFanLoad(self) -> int | None:
        return self._state.cf_supply_fan_load

    @property
    def cfExtractFanLoad(self) -> int | None:
        return self._state.cf_extract_fan_load

    @property
    def condensationPrevention(self) -> int | None:
        return self._state.condensation_prevention

    @property
    def SupplyAirflow(self) -> int | None:
        return self._state.supply_airflow

    @property
    def ExtractAirflow(self) -> int | None:
        return self._state.extract_airflow

    @property
    def TorConnected(self) -> bool | None:
        return self._state.tor_connected

    @property
    def cfFanSpeed(self) -> int | None:
        return self._state.cf_fan_speed

    @property
    def TimedFunctionEnabled(self) -> bool | None:
        return self._state.timed_function_enabled

    @property
    def TimedFunctionStart(self) -> datetime.date | None:
        return self._state.timed_function_start

    @property
    def TimedFunctionEnd(self) -> datetime.date | None:
        return self._state.timed_function_end

    @property
    def timedFunctionMode(self) -> int | None:
        return self._state.timed_function_mode

    @property
    def timedFunctionReturnMode(self) -> int | None:
        return self._state.timed_function_return_mode

    @property
    def constantFanMax(self) -> int | None:
        return self._state.constant_fan_max

    @property
    def constantFanMin(self) -> int | None:
        return self._state.constant_fan_min

    @property
    def constantFanBalance(self) -> int | None:
        return self._state.constant_fan_balance

    @property
    def ConstantAirflowAlert(self) -> bool | None:
        return self._state.constant_airflow_alert
