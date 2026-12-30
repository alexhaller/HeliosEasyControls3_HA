"""Every entity has a name in each translation file, and the files match."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from custom_components.helios_easycontrols3 import (
    binary_sensor,
    date,
    number,
    select,
    sensor,
    switch,
    time,
)

COMPONENT = Path(binary_sensor.__file__).parent
LANGUAGES = sorted(path.stem for path in (COMPONENT / "translations").glob("*.json"))

# Platform -> every entity description it can create
DESCRIPTIONS: dict[str, tuple[Any, ...]] = {
    "binary_sensor": binary_sensor.BINARY_SENSORS,
    "date": date.DATES,
    "number": (*number.NUMBERS, *number.CONSTANT_FLOW_NUMBERS),
    "select": select.SELECTS,
    "sensor": sensor.SENSORS,
    "switch": switch.SWITCHES,
    "time": time.TIMES,
}

# The English names the entities had while they were hard-coded. Entity IDs of
# new installations are derived from them, so they must not change by accident.
ENGLISH_NAMES = {
    ("binary_sensor", "BypassOpen"): "Bypass Status",
    ("binary_sensor", "torConnected"): "Post Heater Module Connected",
    ("date", "timedFunctionStart"): "Timed Function Start",
    ("number", "atHomeFanSpeed"): "Fan Speed At Home",
    ("number", "intensivFanSpeed"): "Fan Speed Intensive",
    ("number", "boostAirTempTarget"): "Intensive Air Temp Target",
    ("number", "maxCO2"): "CO2/VOC Limit",
    ("number", "cfBaseAirflow_boost_extract"): "Base Airflow Intensive Extract",
    ("select", "State"): "KWL State",
    ("select", "TempControlMode"): "Temperature Control Mode",
    ("sensor", "AirRH"): "Air Relative Humidity",
    ("sensor", "TotalUptimeYears"): "Uptime Years Component",
    ("sensor", "RHSensorCount"): "External RH Sensor Count",
    ("sensor", "rhSensor_0"): "RH Sensor 0",
    ("sensor", "co2Sensor_5"): "CO2 Sensor 5",
    ("sensor", "vocSensor_3"): "VOC Sensor 3",
    ("switch", "OnOffSwitch"): "On/Off",
    ("switch", "coolHeatRecovery"): "Cool Recovery",
    ("time", "intensiveDuration"): "Intensive Mode Duration",
}


def _load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((COMPONENT / name).read_text(encoding="utf-8"))
    return data


def _leaves(data: dict[str, Any], prefix: str = "") -> dict[str, str]:
    """Flatten a translation file to dotted key -> text."""
    result: dict[str, str] = {}
    for key, value in data.items():
        if isinstance(value, dict):
            result.update(_leaves(value, f"{prefix}{key}."))
        else:
            result[f"{prefix}{key}"] = value
    return result


def _name(strings: dict[str, Any], platform: str, description: Any) -> str:
    name: str = strings["entity"][platform][description.translation_key]["name"]
    return name.format(**(description.translation_placeholders or {}))


def test_strings_and_english_translation_are_identical() -> None:
    assert (COMPONENT / "strings.json").read_bytes() == (
        COMPONENT / "translations" / "en.json"
    ).read_bytes()


def test_supported_translations_exist() -> None:
    assert {"de", "en", "hu"} <= set(LANGUAGES)


@pytest.mark.parametrize("language", LANGUAGES)
def test_translation_has_the_keys_and_placeholders_of_strings(language: str) -> None:
    strings = _leaves(_load("strings.json"))
    translation = _leaves(_load(f"translations/{language}.json"))

    assert set(translation) == set(strings)
    for key, text in strings.items():
        assert translation[key].strip()
        assert set(re.findall(r"\{(\w+)\}", translation[key])) == set(
            re.findall(r"\{(\w+)\}", text)
        ), key


@pytest.mark.parametrize("platform", DESCRIPTIONS)
def test_every_entity_has_a_translated_name(platform: str) -> None:
    strings = _load("strings.json")
    names = strings["entity"][platform]
    used = set()
    for description in DESCRIPTIONS[platform]:
        key = description.translation_key
        assert key is not None, description.key
        # hassfest only accepts lowercase snake_case translation keys
        assert re.fullmatch(r"[a-z0-9_]+", key), key
        assert key in names, key
        # The name comes from the translation alone
        assert not isinstance(description.name, str)
        assert _name(strings, platform, description)
        used.add(key)
    # No name is left over for an entity that no longer exists
    assert used == set(names)


def test_entity_names_within_a_platform_are_unique() -> None:
    for language in LANGUAGES:
        strings = _load(f"translations/{language}.json")
        for platform, descriptions in DESCRIPTIONS.items():
            names = [_name(strings, platform, d) for d in descriptions]
            assert len(names) == len(set(names)), (language, platform)


@pytest.mark.parametrize(("platform", "key"), ENGLISH_NAMES)
def test_english_names_are_the_former_hard_coded_ones(platform: str, key: str) -> None:
    (description,) = (d for d in DESCRIPTIONS[platform] if d.key == key)

    assert (
        _name(_load("strings.json"), platform, description)
        == (ENGLISH_NAMES[(platform, key)])
    )


def test_every_icon_belongs_to_an_entity() -> None:
    """icons.json is the only place icons are set, keyed like the names."""
    icons = _load("icons.json")["entity"]
    keys = {
        platform: {description.translation_key for description in descriptions}
        for platform, descriptions in DESCRIPTIONS.items()
    }
    keys["fan"] = {"ventilation"}

    assert set(icons) <= set(keys)
    for platform, entries in icons.items():
        assert set(entries) <= keys[platform], platform
        for key, entry in entries.items():
            assert set(entry) == {"default"}, key
            assert re.fullmatch(r"mdi:[a-z0-9-]+", entry["default"]), key
    for descriptions in DESCRIPTIONS.values():
        assert all(description.icon is None for description in descriptions)
    assert icons["fan"] == {"ventilation": {"default": "mdi:hvac"}}
