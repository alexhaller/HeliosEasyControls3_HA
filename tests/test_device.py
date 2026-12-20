"""Parsing and command building of the device layer, on a synthetic reply frame."""

from __future__ import annotations

import datetime
from unittest.mock import AsyncMock

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from websockets.exceptions import ConnectionClosedError

from custom_components.helios_easycontrols3.easycontrols3_instance import (
    _WRITE_OK,
    EasyControls3Instance,
    InvalidReply,
    WriteRejected,
    _minutes_to_time,
)
from custom_components.helios_easycontrols3.kwl_states import KWLState

from .conftest import HOST, set_state

# Range length markers of the reply layout, as buffer offset -> word count
MARKERS = {
    0: 36,
    63: 43,
    106: 25,
    131: 7,
    138: 7,
    145: 7,
    152: 30,
    182: 76,
    258: 23,
    281: 16,
    297: 200,
    497: 169,
    666: 39,
}


def _frame(
    version: tuple[int, ...] = (1, 0, 29), markers: dict[int, int] | None = None
) -> bytes:
    words = [0] * 705
    for offset, length in (markers or MARKERS).items():
        words[offset] = length
    words[248] = 1  # filter changed day
    words[249] = 1  # filter changed month
    words[284] = 50  # home supply base airflow
    data = bytearray(b"".join(w.to_bytes(2, "big") for w in words))
    # The firmware version is the one little-endian field, right-aligned in buf 2-10
    for index, part in enumerate(version[::-1]):
        offset = 10 - index
        data[offset * 2 : offset * 2 + 2] = part.to_bytes(2, "little")
    return bytes(data)


def _parsed(data: bytes) -> EasyControls3Instance:
    device = EasyControls3Instance(HOST)
    device._parse_data(data)
    return device


def test_firmware_version() -> None:
    assert _parsed(_frame((1, 0, 29))).state.sw_version == "1.0.29"


@pytest.mark.parametrize(
    ("version", "supported"),
    [((1, 0, 9), False), ((1, 0, 28), False), ((1, 0, 29), True), ((1, 1, 0), True)],
)
def test_constant_flow_only_on_verified_firmware(
    version: tuple[int, ...], supported: bool
) -> None:
    """0x8001-0x8006 are self-test registers on 1.0.9, setpoints from 1.0.29."""
    device = _parsed(_frame(version))
    assert device.state.cf_supported is supported
    assert device.state.cf_base_airflow.get("home_supply") == (
        50 if supported else None
    )


def test_constant_flow_needs_its_range_marker() -> None:
    assert not _parsed(_frame(markers={**MARKERS, 281: 17})).state.cf_supported


def test_extended_block_skipped_when_layout_differs() -> None:
    assert _parsed(_frame()).state.timed_function_enabled is False
    assert (
        _parsed(_frame(markers={**MARKERS, 497: 170})).state.timed_function_enabled
        is None
    )


def test_extended_block_support_follows_every_reply() -> None:
    device = EasyControls3Instance(HOST)
    assert device.state.extended_supported is False
    device._parse_data(_frame())
    assert device.state.extended_supported is True
    device._parse_data(_frame(markers={**MARKERS, 497: 170}))
    assert device.state.extended_supported is False
    device._parse_data(_frame())
    assert device.state.extended_supported is True


@pytest.mark.parametrize("length", [0, 2, 36, 281 * 2, 281 * 2 + 1])
def test_short_reply_is_rejected_before_anything_is_parsed(length: int) -> None:
    """The constant-flow marker (word 281) is the last word every parse reads."""
    device = EasyControls3Instance(HOST)
    with pytest.raises(InvalidReply) as excinfo:
        device._parse_data(_frame()[:length])
    assert excinfo.value.translation_key == "invalid_reply"
    assert excinfo.value.translation_placeholders == {
        "length": str(length),
        "minimum": "564",
    }
    # Not even the device info at the start of the frame was taken over
    assert device.state.serial_nr is None
    assert device.state.sw_version is None


def test_short_reply_keeps_the_last_parsed_state() -> None:
    device = _parsed(_frame())
    with pytest.raises(InvalidReply):
        device._parse_data(_frame((1, 1, 0))[:100])
    assert device.state.sw_version == "1.0.29"
    assert device.state.cf_supported


def test_failed_parse_leaves_the_state_untouched() -> None:
    """The state is swapped as a whole, so there is no half-updated instance."""
    device = _parsed(_frame())
    before = device.state
    with pytest.raises(InvalidReply):
        device._parse_data(_frame((1, 1, 0))[:100])
    assert device.state is before


def test_every_reply_builds_a_new_state() -> None:
    device = _parsed(_frame())
    before = device.state
    device._parse_data(_frame((1, 1, 0)))
    assert device.state is not before
    assert before.sw_version == "1.0.29"
    assert device.state.sw_version == "1.1.0"


def test_extended_values_do_not_outlive_their_block() -> None:
    data = bytearray(_frame())
    data[(666 + 21) * 2 + 1] = 1  # timed function enabled
    device = _parsed(bytes(data))
    assert device.state.timed_function_enabled is True

    device._parse_data(_frame(markers={**MARKERS, 497: 170}))

    assert device.state.extended_supported is False
    assert device.state.timed_function_enabled is None


@pytest.mark.parametrize("words", [282, 290, 296])
def test_reply_ending_inside_the_constant_flow_range(words: int) -> None:
    device = _parsed(_frame()[: words * 2])
    assert device.state.sw_version == "1.0.29"
    assert not device.state.cf_supported
    assert device.state.cf_base_airflow.get("home_supply") is None


def test_reply_ending_after_the_constant_flow_range() -> None:
    device = _parsed(_frame()[: 297 * 2])
    assert device.state.cf_supported
    assert device.state.cf_base_airflow.get("home_supply") == 50


@pytest.mark.parametrize(
    "words",
    [
        497,  # ends right before the weekly schedule marker
        498,  # the weekly schedule does not fit
        666,  # ends right before the extended range marker
        667,  # the extended range does not fit
        704,  # one word short of the extended range
    ],
)
def test_extended_block_skipped_when_it_does_not_fit(words: int) -> None:
    data = bytearray(_frame())
    data[(666 + 21) * 2 + 1] = 1  # timed function enabled
    assert _parsed(bytes(data)).state.timed_function_enabled is True

    device = _parsed(bytes(data[: words * 2]))
    assert device.state.sw_version == "1.0.29"
    assert device.state.timed_function_enabled is None


def test_unknown_device_codes(caplog: pytest.LogCaptureFixture) -> None:
    data = bytearray(_frame())
    data[17 * 2 + 1] = 250  # machine model
    device = EasyControls3Instance(HOST)
    device._parse_data(bytes(data))
    device._parse_data(bytes(data))

    assert device.state.device_model == "Unknown model (250)"
    assert caplog.text.count("Unknown Helios device codes") == 1


@pytest.mark.parametrize(
    ("code", "expected"), [(107, "40055-005"), (106, "Unknown type (106)")]
)
def test_device_type_beyond_the_table(code: int, expected: str) -> None:
    """Confirmed codes past the table are named; the gap stays unknown."""
    data = bytearray(_frame())
    data[16 * 2 + 1] = code  # machine type
    assert _parsed(bytes(data)).state.device_type == expected


async def test_individual_mode_uses_configured_duration() -> None:
    device = _parsed(_frame())
    set_state(device, individual_mode_duration=datetime.time(0, 15))
    device._exchange_data = AsyncMock(return_value=_WRITE_OK)

    await device.switch_mode(KWLState.Individual)

    sent = device._exchange_data.await_args.args[0]
    assert device._build_write_command((0x1204, 0), (0x1205, 15)) == sent


@pytest.mark.parametrize(
    ("mode", "items"),
    [
        (KWLState.AtHome, ((0x1201, 0), (0x1204, 0), (0x1205, 0))),
        (KWLState.Away, ((0x1201, 1), (0x1204, 0), (0x1205, 0))),
        (KWLState.Intensive, ((0x1204, 30), (0x1205, 0))),
        (KWLState.Individual, ((0x1204, 0), (0x1205, 15))),
    ],
)
async def test_every_mode_has_its_own_switch_command(
    mode: KWLState, items: tuple[tuple[int, int], ...]
) -> None:
    device = _parsed(_frame())
    set_state(
        device,
        intensive_duration=datetime.time(0, 30),
        individual_mode_duration=datetime.time(0, 15),
    )
    device._exchange_data = AsyncMock(return_value=_WRITE_OK)

    await device.switch_mode(mode)

    sent = device._exchange_data.await_args.args[0]
    assert device._build_write_command(*items) == sent


@pytest.mark.parametrize("unit", [0, 1, 2, 255, 256, 65535])
def test_constant_flow_unit_reads_full_word(unit: int) -> None:
    data = bytearray(_frame())
    data[400:402] = unit.to_bytes(2, "big")
    assert _parsed(bytes(data)).state.cf_fan_speed_unit == unit


@pytest.mark.parametrize(
    "data",
    [
        _frame((1, 0, 9)),  # Reserved zero must not be interpreted as l/s.
        _frame((1, 0, 28)),
        _frame(()),  # Missing firmware version.
        _frame(markers={**MARKERS, 281: 17}),
    ],
)
def test_constant_flow_unit_cleared_when_unsupported(data: bytes) -> None:
    device = _parsed(_frame())
    assert device.state.cf_fan_speed_unit == 0
    device._parse_data(data)
    assert device.state.cf_fan_speed_unit is None


@pytest.mark.parametrize(
    "data", [_frame((1, 0, 9)), _frame(markers={**MARKERS, 281: 17})]
)
def test_constant_flow_values_cleared_when_unsupported(data: bytes) -> None:
    """Values of an earlier reply must not survive as if they were current."""
    frame = bytearray(_frame())
    for word in (290, 291, 293, 294, 295):
        frame[word * 2 + 1] = 7
    device = _parsed(bytes(frame))
    assert device.state.cf_base_airflow.get("home_supply") == 50
    assert device.state.measured_supply == 7
    assert device.state.measured_extract == 7
    assert device.state.cf_limiter_active is True
    assert device.state.cf_supply_fan_load == 7
    assert device.state.cf_extract_fan_load == 7

    device._parse_data(data)

    assert not device.state.cf_supported
    assert device.state.cf_base_airflow.get("home_supply") is None
    assert device.state.measured_supply is None
    assert device.state.measured_extract is None
    assert device.state.cf_limiter_active is None
    assert device.state.cf_supply_fan_load is None
    assert device.state.cf_extract_fan_load is None


def test_constant_flow_unit_before_first_reply() -> None:
    assert EasyControls3Instance(HOST).state.cf_fan_speed_unit is None


@pytest.mark.parametrize("word", [248, 249])
def test_unset_filter_date_does_not_break_parsing(word: int) -> None:
    """A never-set filter date (day 248 or month 249 = 0) must not fail the parse."""
    data = bytearray(_frame())
    data[word * 2 + 1] = 0
    device = _parsed(bytes(data))
    assert device.state.filter_changed is None
    assert device.state.filter_due is None
    assert device.state.cf_supported  # parsing went on past the date


def test_set_filter_date_still_parsed() -> None:
    data = bytearray(_frame())
    data[250 * 2 + 1] = 26  # year since 2000
    device = _parsed(bytes(data))
    assert device.state.filter_changed == datetime.date(2026, 1, 1)
    assert device.state.filter_due == datetime.date(2026, 1, 1) + datetime.timedelta(
        days=device.state.filter_interval or 0
    )


@pytest.mark.parametrize(
    ("minutes", "expected"),
    [
        (0, datetime.time(0, 0)),
        (1439, datetime.time(23, 59)),
        (1440, None),
        (65535, None),
    ],
)
def test_minutes_to_time_out_of_range(
    minutes: int, expected: datetime.time | None
) -> None:
    assert _minutes_to_time(minutes) == expected


@pytest.mark.parametrize(
    ("word", "attribute"),
    [
        (198, "extra_mode_duration"),
        (246, "intensive_duration"),
        (247, "individual_mode_duration"),
    ],
)
def test_out_of_range_duration_does_not_break_parsing(
    word: int, attribute: str
) -> None:
    """1440 min = 24 h does not fit a time of day; the rest must still parse."""
    data = bytearray(_frame())
    data[word * 2 : word * 2 + 2] = (1440).to_bytes(2, "big")
    device = _parsed(bytes(data))
    assert getattr(device.state, attribute) is None
    assert device.state.filter_changed == datetime.date(2000, 1, 1)


async def test_switch_to_unknown_duration_is_a_clean_error() -> None:
    data = bytearray(_frame())
    data[246 * 2 : 246 * 2 + 2] = (1440).to_bytes(2, "big")
    device = _parsed(bytes(data))
    device._exchange_data = AsyncMock(return_value=_WRITE_OK)
    with pytest.raises(HomeAssistantError) as excinfo:
        await device.switch_mode(KWLState.Intensive)
    assert excinfo.value.translation_key == "intensive_duration_unknown"
    device._exchange_data.assert_not_awaited()


@pytest.mark.parametrize(
    ("mode", "register"),
    [
        (KWLState.AtHome, 0x501B),
        (KWLState.Away, 0x5015),
        (KWLState.Intensive, 0x5021),
    ],
)
async def test_fan_speed_is_written_to_the_register_of_its_mode(
    mode: KWLState, register: int
) -> None:
    device = EasyControls3Instance(HOST)
    device._exchange_data = AsyncMock(return_value=_WRITE_OK)

    await device.set_fan_speed(55, mode)

    sent = device._exchange_data.await_args.args[0]
    assert device._build_write_command((register, 55)) == sent


async def test_individual_fan_speed_is_refused_instead_of_dropped() -> None:
    device = EasyControls3Instance(HOST)
    device._exchange_data = AsyncMock(return_value=_WRITE_OK)

    with pytest.raises(ServiceValidationError) as excinfo:
        await device.set_fan_speed(55, KWLState.Individual)

    assert excinfo.value.translation_key == "individual_fan_speed"
    device._exchange_data.assert_not_awaited()


@pytest.mark.parametrize(
    "error",
    [ConnectionRefusedError(), TimeoutError(), ConnectionClosedError(None, None)],
)
async def test_test_connection_false_when_unreachable(error: Exception) -> None:
    device = EasyControls3Instance(HOST)
    device._exchange_data = AsyncMock(side_effect=error)
    assert await device.test_connection() is False


async def test_test_connection_false_on_truncated_reply() -> None:
    device = EasyControls3Instance(HOST)
    device._exchange_data = AsyncMock(return_value=b"\x00\x01")
    assert await device.test_connection() is False


async def test_test_connection_true_on_valid_reply() -> None:
    device = EasyControls3Instance(HOST)
    device._exchange_data = AsyncMock(return_value=_frame())
    assert await device.test_connection() is True


async def test_test_connection_does_not_swallow_bugs() -> None:
    device = EasyControls3Instance(HOST)
    device._exchange_data = AsyncMock(side_effect=ValueError("bug"))
    with pytest.raises(ValueError, match="bug"):
        await device.test_connection()


async def test_unacknowledged_write_is_a_translated_error() -> None:
    device = EasyControls3Instance(HOST)
    with pytest.raises(WriteRejected) as excinfo:
        device._check_write_response(b"\x00\x01", "mode switch")
    assert excinfo.value.translation_key == "write_rejected"
    assert excinfo.value.translation_placeholders == {
        "context": "mode switch",
        "response": "0001",
    }
