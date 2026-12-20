"""The bytes sent to the unit, and where the extended block is found in a reply."""

from __future__ import annotations

import datetime
from collections.abc import Awaitable, Callable
from unittest.mock import AsyncMock

import pytest

from custom_components.helios_easycontrols3.easycontrols3_instance import (
    _READ_REQUEST,
    _WRITE_OK,
    EasyControls3Instance,
    WriteRejected,
    _find_extended_start,
)
from custom_components.helios_easycontrols3.kwl_states import KWLState

from .conftest import HOST, set_state
from .test_device import MARKERS, _frame, _parsed

Setter = Callable[[EasyControls3Instance], Awaitable[None]]

# Ranges of a post-heater module (g_tornado_0 / g_tornado_1, 33 registers each),
# which a unit that has one puts between the weekly schedule and the extended block
TORNADO_WORDS = 33
EXTENDED_WORDS = 39
EXT_TIMED_ENABLED = 21
EXT_TIMED_START_DAY = 22


def _write_frame(*items: tuple[int, int]) -> bytes:
    """The write frame as the README describes it, built independently of the code.

    Little-endian words: the word count without the checksum, the command 0x00F9,
    a register/value pair per item, and the sum of all those words.
    """
    words = [len(items) * 2 + 2, 0x00F9]
    for register, value in items:
        words += [register, value]
    words.append(sum(words) & 0xFFFF)
    return b"".join(word.to_bytes(2, "little") for word in words)


async def _sent(setter: Setter) -> bytes:
    device = _parsed(_frame())
    set_state(
        device,
        intensive_duration=datetime.time(0, 30),
        individual_mode_duration=datetime.time(0, 15),
    )
    device._exchange_data = AsyncMock(return_value=_WRITE_OK)
    await setter(device)
    device._exchange_data.assert_awaited_once()
    sent = device._exchange_data.await_args.args[0]
    assert isinstance(sent, bytes)
    return sent


def test_read_request_and_acknowledgement_bytes() -> None:
    assert bytes.fromhex("0300f6000000f900") == _READ_REQUEST
    assert bytes.fromhex("0200f500f700") == _WRITE_OK


@pytest.mark.parametrize(
    ("setter", "expected"),
    [
        # one register: temperature in 1/100 K
        (lambda d: d.set_home_air_temp_target(21.3), "0400f9001c5005731ec4"),
        (lambda d: d.set_away_air_temp_target(5.0), "0400f9001650a76cbabd"),
        (lambda d: d.set_extra_air_temp_target(-10.0), "0400f9000d50cb66d5b7"),
        (lambda d: d.set_mlv_winter_setpoint(0.0), "0400f9003350b36ae3bb"),
        # one register: plain values, with the fan speed clamped to 1..100
        (lambda d: d.set_fan_speed(55, KWLState.AtHome), "0400f9001b5037004f51"),
        (lambda d: d.set_fan_speed(0, KWLState.Away), "0400f900155001001351"),
        (lambda d: d.set_fan_speed(250, KWLState.Intensive), "0400f900215064008251"),
        (lambda d: d.set_max_co2(2000), "0400f9000b50d007d858"),
        (lambda d: d.set_cf_base_airflow("boost_extract", 300), "0400f90006802c012f82"),
        # one register: flags, two of them inverted
        (lambda d: d.set_weekly_timer_enabled(True), "0400f900071201000513"),
        (lambda d: d.set_bypass_setting(True), "0400f900485000004551"),
        (lambda d: d.set_bypass_setting(False), "0400f900485001004651"),
        (lambda d: d.set_cool_heat_recovery(True), "0400f900245000002151"),
        (lambda d: d.set_filter_reminder_enabled(False), "0400f900175001001551"),
        (lambda d: d.set_timed_function_enabled(True), "0400f900c5b30100c3b4"),
        # one register: durations in minutes, clamped to 1..1440
        (
            lambda d: d.set_intensive_duration(datetime.time(1, 30)),
            "0400f90040505a009751",
        ),
        (
            lambda d: d.set_extra_mode_duration(datetime.time(0, 0)),
            "0400f900105001000e51",
        ),
        (
            lambda d: d.set_individual_mode_duration(datetime.time(23, 59)),
            "0400f90041509f05dd56",
        ),
        (lambda d: d.turn_off_on(True), "0400f900021205000413"),
        (lambda d: d.turn_off_on(False), "0400f90002120000ff12"),
        # several registers in one frame
        (
            lambda d: d.switch_mode(KWLState.AtHome),
            "0800f9000112000004120000051200000b37",
        ),
        (
            lambda d: d.switch_mode(KWLState.Away),
            "0800f9000112010004120000051200000c37",
        ),
        (lambda d: d.switch_mode(KWLState.Intensive), "0600f90004121e00051200002625"),
        (lambda d: d.switch_mode(KWLState.Individual), "0600f9000412000005120f001725"),
        (
            lambda d: d.set_timed_function_start(datetime.date(2027, 1, 2)),
            "0800f900c6b30200c7b30100c8b31b00741c",
        ),
        (
            lambda d: d.set_timed_function_end(datetime.date(2255, 12, 31)),
            "0800f900c9b31f00cab30c00cbb3ff00891d",
        ),
    ],
)
async def test_write_frame_bytes(setter: Setter, expected: str) -> None:
    assert (await _sent(setter)).hex() == expected


@pytest.mark.parametrize(
    ("setter", "items"),
    [
        (lambda d: d.set_home_air_temp_target(21.3), ((0x501C, 29445),)),
        (lambda d: d.set_away_air_temp_target(5.0), ((0x5016, 27815),)),
        (lambda d: d.set_fan_speed(55, KWLState.AtHome), ((0x501B, 55),)),
        (lambda d: d.set_fan_speed(250, KWLState.Intensive), ((0x5021, 100),)),
        (lambda d: d.set_max_co2(2000), ((0x500B, 2000),)),
        (lambda d: d.set_bypass_setting(True), ((0x5048, 0),)),
        (lambda d: d.set_cf_base_airflow("away_supply", 65535), ((0x8001, 65535),)),
        (
            lambda d: d.switch_mode(KWLState.AtHome),
            ((0x1201, 0), (0x1204, 0), (0x1205, 0)),
        ),
        (lambda d: d.switch_mode(KWLState.Intensive), ((0x1204, 30), (0x1205, 0))),
        (
            lambda d: d.set_timed_function_start(datetime.date(2027, 1, 2)),
            ((46022, 2), (46023, 1), (46024, 27)),
        ),
    ],
)
async def test_write_frame_follows_the_documented_layout(
    setter: Setter, items: tuple[tuple[int, int], ...]
) -> None:
    sent = await _sent(setter)

    assert sent == _write_frame(*items)
    words = [int.from_bytes(sent[i : i + 2], "little") for i in range(0, len(sent), 2)]
    assert len(sent) % 2 == 0
    assert words[0] == len(words) - 1 == len(items) * 2 + 2
    assert words[1] == 0x00F9
    assert words[-1] == sum(words[:-1]) & 0xFFFF


def test_checksum_wraps_at_sixteen_bits() -> None:
    frame = EasyControls3Instance(HOST)._build_write_command(
        (0xFFFF, 0xFFFF), (0x8001, 0x8000)
    )
    assert frame == _write_frame((0xFFFF, 0xFFFF), (0x8001, 0x8000))
    assert frame[-2:] == (
        (6 + 0xF9 + 0xFFFF + 0xFFFF + 0x8001 + 0x8000) & 0xFFFF
    ).to_bytes(2, "little")


async def test_unacknowledged_write_raises() -> None:
    device = EasyControls3Instance(HOST)
    device._exchange_data = AsyncMock(return_value=b"")

    with pytest.raises(WriteRejected):
        await device.set_home_air_temp_target(21.0)


def _reply(*tail: int, total: int | None = None) -> bytes:
    """A reply whose ranges after the weekly schedule have the given lengths.

    The timed function start day of every 39-word range holds that range's own
    start offset, so a test can tell which range was read.
    """
    words = [0] * 666
    for offset, length in MARKERS.items():
        if offset < 666:
            words[offset] = length
    for length in tail:
        start = len(words)
        block = [0] * length
        block[0] = length
        if length == EXTENDED_WORDS:
            block[EXT_TIMED_ENABLED] = 1
            block[EXT_TIMED_START_DAY] = start % 256
        words += block
    data = b"".join(word.to_bytes(2, "big") for word in words)
    return data if total is None else data[: total * 2]


@pytest.mark.parametrize(
    ("tail", "start"),
    [
        ((EXTENDED_WORDS,), 666),
        ((TORNADO_WORDS, EXTENDED_WORDS), 699),
        ((TORNADO_WORDS, TORNADO_WORDS, EXTENDED_WORDS), 732),
        # A range after the extended block does not move it
        ((TORNADO_WORDS, EXTENDED_WORDS, 14), 699),
    ],
)
def test_extended_block_is_found_by_walking_the_markers(
    tail: tuple[int, ...], start: int
) -> None:
    data = _reply(*tail)

    assert _find_extended_start(data) == start
    device = _parsed(data)
    assert device.state.extended_supported is True
    assert device.state.timed_function_enabled is True
    assert device.state.timed_function_start is None  # month and year are 0
    # The day read is the one of the range at the shifted position
    assert data[(start + EXT_TIMED_START_DAY) * 2 + 1] == start % 256


@pytest.mark.parametrize(
    "tail",
    [
        (),  # the reply ends with the weekly schedule
        (TORNADO_WORDS,),  # only a post-heater range follows
        (TORNADO_WORDS, TORNADO_WORDS),
        (EXTENDED_WORDS + 1,),  # a range of another length
    ],
)
def test_missing_extended_block(tail: tuple[int, ...]) -> None:
    data = _reply(*tail)

    assert _find_extended_start(data) is None
    device = _parsed(data)
    assert device.state.extended_supported is False
    assert device.state.timed_function_enabled is None


@pytest.mark.parametrize(
    ("tail", "total"),
    [
        ((EXTENDED_WORDS,), 704),  # one word short
        ((EXTENDED_WORDS,), 667),  # only the marker is left
        ((TORNADO_WORDS, EXTENDED_WORDS), 737),  # shifted, one word short
        ((TORNADO_WORDS, EXTENDED_WORDS), 690),  # ends inside the post-heater range
        ((EXTENDED_WORDS,), 600),  # ends inside the weekly schedule
    ],
)
def test_truncated_extended_block(tail: tuple[int, ...], total: int) -> None:
    data = _reply(*tail, total=total)

    assert _find_extended_start(data) is None
    device = _parsed(data)
    assert device.state.extended_supported is False
    assert device.state.timed_function_enabled is None
    # The ranges in front of it are still read
    assert device.state.filter_interval == 0


def test_walk_stops_at_a_zero_length_marker() -> None:
    """A marker of 0 would never advance; the walk gives up instead of looping."""
    data = bytearray(_reply(TORNADO_WORDS, EXTENDED_WORDS))
    data[666 * 2 : 666 * 2 + 2] = b"\x00\x00"

    assert _find_extended_start(bytes(data)) is None


def test_walk_needs_the_weekly_schedule_marker() -> None:
    data = bytearray(_reply(EXTENDED_WORDS))
    data[497 * 2 : 497 * 2 + 2] = (170).to_bytes(2, "big")

    assert _find_extended_start(bytes(data)) is None


def test_extended_values_are_read_at_the_shifted_offsets() -> None:
    data = bytearray(_reply(TORNADO_WORDS, TORNADO_WORDS, EXTENDED_WORDS))
    base = 732
    for offset, value in ((3, 111), (4, 222), (28, 2), (29, 1), (31, 900), (34, 1)):
        data[(base + offset) * 2 : (base + offset) * 2 + 2] = value.to_bytes(2, "big")
    for offset, value in ((22, 2), (23, 1), (24, 27), (25, 31), (26, 12), (27, 27)):
        data[(base + offset) * 2 + 1] = value
    device = _parsed(bytes(data))

    assert device.state.supply_airflow == 111
    assert device.state.extract_airflow == 222
    assert device.state.timed_function_mode == 2
    assert device.state.timed_function_return_mode == 1
    assert device.state.constant_fan_max == 900
    assert device.state.constant_airflow_alert is True
    assert device.state.timed_function_start == datetime.date(2027, 1, 2)
    assert device.state.timed_function_end == datetime.date(2027, 12, 31)
