"""Numbers read and write their own device value; constant-flow labels track the
device without changing values or writes."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.helios_easycontrols3 import EasyControls3Coordinator, number
from custom_components.helios_easycontrols3.KWLStates import KWLState
from custom_components.helios_easycontrols3.number import (
    CONSTANT_FLOW_NUMBERS,
    NUMBERS,
    ConstantFlowNumber,
    EasyControls3Number,
    async_setup_entry,
)

from .conftest import (
    SERIAL,
    blank_device,
    mock_coordinator,
    mock_device,
    set_state,
    setup_platform,
)
from .test_device import MARKERS, _frame, _parsed

DESCRIPTIONS = {description.key: description for description in NUMBERS}

# Description key -> (device property read, device method written, the arguments
# it gets for an entered 12.7: whole-number registers truncate, temperatures do not)
SETTINGS: dict[str, tuple[str, str, tuple[Any, ...]]] = {
    "atHomeFanSpeed": ("AtHomeFanSpeed", "setFanSpeed", (12, KWLState.AtHome)),
    "awayFanSpeed": ("AwayFanSpeed", "setFanSpeed", (12, KWLState.Away)),
    "intensivFanSpeed": ("IntensivFanSpeed", "setFanSpeed", (12, KWLState.Intensive)),
    "individualExtractFanSpeed": (
        "IndividualExtractFanSpeed",
        "setIndividualExtractFanSpeed",
        (12,),
    ),
    "individualSupplyFanSpeed": (
        "IndividualSupplyFanSpeed",
        "setIndividualSupplyFanSpeed",
        (12,),
    ),
    "extraExtractFanSpeed": ("ExtraExtractFanSpeed", "setExtraExtractFanSpeed", (12,)),
    "extraSupplyFanSpeed": ("ExtraSupplyFanSpeed", "setExtraSupplyFanSpeed", (12,)),
    "homeAirTempTarget": ("HomeAirTempTarget", "setHomeAirTempTarget", (12.7,)),
    "awayAirTempTarget": ("AwayAirTempTarget", "setAwayAirTempTarget", (12.7,)),
    "boostAirTempTarget": ("BoostAirTempTarget", "setBoostAirTempTarget", (12.7,)),
    "extraAirTempTarget": ("ExtraAirTempTarget", "setExtraAirTempTarget", (12.7,)),
    "individualAirTempTarget": (
        "IndividualAirTempTarget",
        "setIndividualAirTempTarget",
        (12.7,),
    ),
    "maxRH": ("maxRH", "setMaxRH", (12,)),
    "maxCO2": ("maxCO2", "setMaxCO2", (12,)),
    "extractFanBalance": ("extractFanBalance", "setExtractFanBalance", (12,)),
    "supplyFanBalance": ("supplyFanBalance", "setSupplyFanBalance", (12,)),
    "maxFanSpeedExtract": ("maxFanSpeedExtract", "setMaxFanSpeedExtract", (12,)),
    "maxFanSpeedSupply": ("maxFanSpeedSupply", "setMaxFanSpeedSupply", (12,)),
    "postHeaterWinterSetpoint": (
        "postHeaterWinterSetpoint",
        "setPostHeaterWinterSetpoint",
        (12.7,),
    ),
    "mlvSupplyLowerLimit": ("mlvSupplyLowerLimit", "setMlvSupplyLowerLimit", (12.7,)),
    "supplyAirDefrostTemp": (
        "supplyAirDefrostTemp",
        "setSupplyAirDefrostTemp",
        (12.7,),
    ),
    "mlvSummerSetpoint": ("mlvSummerSetpoint", "setMlvSummerSetpoint", (12.7,)),
    "mlvWinterSetpoint": ("mlvWinterSetpoint", "setMlvWinterSetpoint", (12.7,)),
    "filterReminderAutoTime": (
        "filterReminderAutoTime",
        "setFilterReminderAutoTime",
        (12,),
    ),
}
CONSTANT_FLOW_KEYS = {description.key for description in CONSTANT_FLOW_NUMBERS}


def test_every_number_is_covered() -> None:
    assert len(DESCRIPTIONS) == len(NUMBERS)
    assert set(DESCRIPTIONS) == set(SETTINGS)
    assert CONSTANT_FLOW_KEYS == {
        "cfBaseAirflow_away_supply",
        "cfBaseAirflow_away_extract",
        "cfBaseAirflow_home_supply",
        "cfBaseAirflow_home_extract",
        "cfBaseAirflow_boost_supply",
        "cfBaseAirflow_boost_extract",
    }


@pytest.mark.parametrize("key", SETTINGS)
def test_state_follows_the_device_property(key: str) -> None:
    device = mock_device()
    entity = EasyControls3Number(mock_coordinator(device), DESCRIPTIONS[key])

    assert entity.unique_id == f"{SERIAL}_{key}"
    for value in (17, None):
        setattr(device, SETTINGS[key][0], value)
        assert entity.native_value == value


@pytest.mark.parametrize("key", SETTINGS)
async def test_setting_writes_the_value(key: str) -> None:
    _, method, args = SETTINGS[key]
    device = mock_device()
    coordinator = mock_coordinator(device)
    entity = EasyControls3Number(coordinator, DESCRIPTIONS[key])

    await entity.async_set_native_value(12.7)

    getattr(device, method).assert_awaited_once_with(*args)
    coordinator.async_request_refresh.assert_awaited_once_with()


async def test_constant_flow_numbers_only_with_constant_flow() -> None:
    device = blank_device()

    _, entities = await setup_platform(number, device)
    assert set(entities) == set(DESCRIPTIONS)

    set_state(device, cf_supported=True)
    _, entities = await setup_platform(number, device)
    assert set(entities) == set(DESCRIPTIONS) | CONSTANT_FLOW_KEYS


async def _cf_entities() -> tuple[EasyControls3Coordinator, list[ConstantFlowNumber]]:
    coordinator = MagicMock(spec=EasyControls3Coordinator)
    coordinator.data = _parsed(_frame())
    coordinator.async_request_refresh = AsyncMock()
    hass = MagicMock()
    entry = MagicMock()
    entry.runtime_data = coordinator
    add_entities = MagicMock()
    await async_setup_entry(hass, entry, add_entities)
    return coordinator, [
        entity
        for entity in add_entities.call_args.args[0]
        if isinstance(entity, ConstantFlowNumber)
    ]


async def test_all_constant_flow_numbers_follow_unit_changes() -> None:
    coordinator, entities = await _cf_entities()
    assert len(entities) == 6
    keys = (
        "away_supply",
        "away_extract",
        "home_supply",
        "home_extract",
        "boost_supply",
        "boost_extract",
    )
    ids = [f"{coordinator.data.serialNR}_cfBaseAirflow_{key}" for key in keys]
    for code, unit in ((0, "L/s"), (1, "m³/h"), (2, "%"), (256, None), (0, "L/s")):
        data = bytearray(_frame())
        data[400:402] = code.to_bytes(2, "big")
        for index in range(6):
            data[(282 + index) * 2 : (283 + index) * 2] = (30 + index).to_bytes(
                2, "big"
            )
        coordinator.data._parseData(bytes(data))
        assert [entity.native_unit_of_measurement for entity in entities] == [unit] * 6
        assert [entity.native_value for entity in entities] == list(range(30, 36))
        assert [entity.unique_id for entity in entities] == ids
        assert all(entity.native_min_value == 0 for entity in entities)
        assert all(entity.native_max_value == 300 for entity in entities)

    set_state(coordinator.data, cf_fan_speed_unit=None)
    assert all(entity.native_unit_of_measurement is None for entity in entities)

    for data in (_frame((1, 0, 9)), _frame(markers={**MARKERS, 281: 17})):
        coordinator.data._parseData(_frame())
        assert all(entity.native_unit_of_measurement == "L/s" for entity in entities)
        coordinator.data._parseData(data)
        assert all(entity.native_unit_of_measurement is None for entity in entities)


@pytest.mark.parametrize("unit", [0, 1, 2, 255])
async def test_constant_flow_writes_still_use_raw_values(unit: int) -> None:
    coordinator, entities = await _cf_entities()
    data = bytearray(_frame())
    data[400:402] = unit.to_bytes(2, "big")
    coordinator.data._parseData(bytes(data))
    coordinator.data._set_int = AsyncMock()
    for index, entity in enumerate(entities):
        await entity.async_set_native_value(42)
        coordinator.data._set_int.assert_awaited_with(0x8001 + index, 42)
    assert coordinator.async_request_refresh.await_count == 6


async def test_air_temp_targets_use_the_web_ui_limits() -> None:
    coordinator = MagicMock(spec=EasyControls3Coordinator)
    coordinator.data = _parsed(_frame())
    hass = MagicMock()
    entry = MagicMock()
    entry.runtime_data = coordinator
    add_entities = MagicMock()
    await async_setup_entry(hass, entry, add_entities)
    limits = {
        entity.unique_id.split("_", 1)[1]: (
            entity.native_min_value,
            entity.native_max_value,
        )
        for entity in add_entities.call_args.args[0]
        if entity.unique_id.endswith("AirTempTarget")
    }

    assert limits == {
        "homeAirTempTarget": (5.0, 25.0),
        "awayAirTempTarget": (5.0, 25.0),
        "boostAirTempTarget": (5.0, 25.0),
        "individualAirTempTarget": (5.0, 25.0),
        "extraAirTempTarget": (-10.0, 40.0),
    }


async def test_constant_flow_numbers_unavailable_once_unsupported() -> None:
    coordinator, entities = await _cf_entities()
    coordinator.last_update_success = True
    assert all(entity.available for entity in entities)

    coordinator.data._parseData(_frame((1, 0, 9)))

    assert not any(entity.available for entity in entities)
    assert all(entity.native_value is None for entity in entities)
