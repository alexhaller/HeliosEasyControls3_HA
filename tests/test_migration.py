"""Migration of entries left under a legacy domain.

HeliosEasyControls3_HA is v2 of this integration, EasyControls3_homeassistant
the frawe/EasyControls3_homeassistant project it was forked from.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.helios_easycontrols3.const import DOMAIN, LEGACY_DOMAINS
from custom_components.helios_easycontrols3.EasyControls3Instance import (
    EasyControls3Instance,
)

from .conftest import HOST, SERIAL

ENTITY_ID = "sensor.helios_outside_temperature"


LEGACY_DOMAIN_PARAM = pytest.mark.parametrize("legacy_domain", LEGACY_DOMAINS)


def _add_legacy_install(
    hass: HomeAssistant, legacy_domain: str, unique_id: str | None = HOST
) -> MockConfigEntry:
    """Register an entry, device and entity the way v2 left them behind."""
    legacy = MockConfigEntry(
        domain=legacy_domain,
        title="Helios Keller",
        unique_id=unique_id,
        data={"host": HOST},
    )
    legacy.add_to_hass(hass)

    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=legacy.entry_id,
        identifiers={(legacy_domain, str(SERIAL))},
        name="KWL 360 W ET",
    )
    er.async_get(hass).async_get_or_create(
        "sensor",
        legacy_domain,
        f"{SERIAL}_OutsideTemperature",
        config_entry=legacy,
        device_id=device.id,
        suggested_object_id="helios_outside_temperature",
    )
    return legacy


@LEGACY_DOMAIN_PARAM
@pytest.mark.usefixtures("mock_unit")
async def test_legacy_entry_is_migrated(
    hass: HomeAssistant, legacy_domain: str
) -> None:
    """Entry, device and entity move over and keep their entity ID."""
    legacy = _add_legacy_install(hass, legacy_domain)

    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()

    assert hass.config_entries.async_get_entry(legacy.entry_id) is None
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert entry.unique_id == HOST
    assert entry.title == "Helios Keller"
    assert entry.data == {"host": HOST}
    assert entry.state is ConfigEntryState.LOADED

    device_registry = dr.async_get(hass)
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, str(SERIAL)), entry.entry_id
    )
    assert device is not None
    assert device.config_entry_id == entry.entry_id
    assert device.identifiers == {(DOMAIN, str(SERIAL))}

    entity = er.async_get(hass).async_get(ENTITY_ID)
    assert entity is not None
    assert entity.platform == DOMAIN
    assert entity.config_entry_id == entry.entry_id
    assert entity.device_id == device.id
    # Loaded under its old entity ID, not as a fresh sensor.*_2 next to it
    assert hass.states.get(ENTITY_ID) is not None
    assert hass.states.get(f"{ENTITY_ID}_2") is None


@LEGACY_DOMAIN_PARAM
@pytest.mark.usefixtures("mock_unit")
async def test_entry_without_unique_id_adopted_when_added_by_hand(
    hass: HomeAssistant, legacy_domain: str
) -> None:
    """The real upgrade path: an early entry has no unique_id, and nothing sets
    the new domain up at startup until the user adds it with the unit's host."""
    legacy = _add_legacy_install(hass, legacy_domain, unique_id=None)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data={"host": HOST}
    )
    await hass.async_block_till_done()

    assert result["type"] in (FlowResultType.CREATE_ENTRY, FlowResultType.ABORT)
    assert hass.config_entries.async_get_entry(legacy.entry_id) is None
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    entity = er.async_get(hass).async_get(ENTITY_ID)
    assert entity is not None
    assert entity.platform == DOMAIN
    assert entity.config_entry_id == entry.entry_id
    assert hass.states.get(ENTITY_ID) is not None
    assert hass.states.get(f"{ENTITY_ID}_2") is None
    # No duplicate next to the migrated entity, under any platform
    same_unique_id = [
        e
        for e in er.async_get(hass).entities.values()
        if e.unique_id == f"{SERIAL}_OutsideTemperature"
    ]
    assert [e.entity_id for e in same_unique_id] == [ENTITY_ID]


@pytest.mark.usefixtures("mock_unit")
async def test_nothing_to_migrate(hass: HomeAssistant) -> None:
    """A fresh install sets up without creating any entry."""
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()

    assert hass.config_entries.async_entries(DOMAIN) == []


@LEGACY_DOMAIN_PARAM
@pytest.mark.usefixtures("mock_unit")
async def test_legacy_integration_still_installed(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture, legacy_domain: str
) -> None:
    """With the old folder still present nothing is touched."""
    legacy = _add_legacy_install(hass, legacy_domain)

    with patch(
        "custom_components.helios_easycontrols3.async_get_integration",
        AsyncMock(),
    ):
        assert await async_setup_component(hass, DOMAIN, {})
        await hass.async_block_till_done()

    assert hass.config_entries.async_get_entry(legacy.entry_id) is legacy
    assert hass.config_entries.async_entries(DOMAIN) == []
    assert er.async_get(hass).async_get(ENTITY_ID).platform == legacy_domain
    assert f"Remove the old custom_components/{legacy_domain}" in caplog.text


@LEGACY_DOMAIN_PARAM
@pytest.mark.usefixtures("mock_unit")
async def test_import_skips_configured_host(
    hass: HomeAssistant, legacy_domain: str
) -> None:
    """An entry re-added by hand under the new domain still adopts the legacy one."""
    legacy = _add_legacy_install(hass, legacy_domain)
    existing = MockConfigEntry(
        domain=DOMAIN, title=HOST, unique_id=HOST, data={"host": HOST}
    )
    existing.add_to_hass(hass)

    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()

    assert hass.config_entries.async_entries(DOMAIN) == [existing]
    assert hass.config_entries.async_get_entry(legacy.entry_id) is None
    entity = er.async_get(hass).async_get(ENTITY_ID)
    assert entity.config_entry_id == existing.entry_id


# Entity IDs and unique id suffixes as frawe/EasyControls3_homeassistant 1.3.0
# created them (it did not use has_entity_name, so the names carry the model).
FRAWE_ENTITIES = {
    "sensor.kwl_360_w_et_outside_temperature": ("sensor", "OutsideTemperature"),
    "sensor.kwl_360_w_et_supply_temperature": ("sensor", "SupplyTemperature"),
    "sensor.kwl_360_w_et_indoor_temperature": ("sensor", "IndoorTemperature"),
    "sensor.kwl_360_w_et_exhaust_temperature": ("sensor", "ExhaustTemperature"),
    "sensor.kwl_360_w_et_air_relativ_humidity": ("sensor", "AirRH"),
    "sensor.kwl_360_w_et_current_fan_speed": ("sensor", "CurrentFanSpeed"),
    "sensor.kwl_360_w_et_last_filter_change": ("sensor", "filterChanged"),
    "sensor.kwl_360_w_et_next_filter_change": ("sensor", "filterDue"),
    "sensor.kwl_360_w_et_co2_value": ("sensor", "CO2Value"),
    "select.select_state_of_the_kwl": ("select", "State"),
    "number.set_fan_speed_for_at_home_mode": ("number", "atHomeFanSpeed"),
    "number.set_fan_speed_for_away_mode": ("number", "awayFanSpeed"),
    "number.set_fan_speed_for_intensive_mode": ("number", "intensivFanSpeed"),
    "time.time_for_the_intensive_mode": ("time", "intensiveDuration"),
    "switch.kwl_on_off_switch": ("switch", "OnOffSwitch"),
}
FRAWE_DOMAIN = "EasyControls3_homeassistant"


@pytest.mark.usefixtures("mock_unit")
async def test_frawe_install_is_migrated_completely(hass: HomeAssistant) -> None:
    """Every entity of a frawe/EasyControls3_homeassistant 1.3.0 install keeps its
    entity ID, CO2Value gets the current unique id, and the device keeps its id."""
    legacy = MockConfigEntry(domain=FRAWE_DOMAIN, title=HOST, data={"host": HOST})
    legacy.add_to_hass(hass)
    device_registry = dr.async_get(hass)
    # frawe stored the serial number as an int
    device = device_registry.async_get_or_create(
        config_entry_id=legacy.entry_id, identifiers={(FRAWE_DOMAIN, SERIAL)}
    )
    entity_registry = er.async_get(hass)
    for entity_id, (platform, suffix) in FRAWE_ENTITIES.items():
        entity_registry.async_get_or_create(
            platform,
            FRAWE_DOMAIN,
            f"{SERIAL}_{suffix}",
            config_entry=legacy,
            device_id=device.id,
            suggested_object_id=entity_id.split(".")[1],
        )

    async def read(self: EasyControls3Instance) -> None:
        self._SerialNR = SERIAL
        self._deviceModel = "KWL 360 W ET"
        self._deviceType = "KWL"
        self._co2Value = 650

    with patch.object(EasyControls3Instance, "readCurrentData", read):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}, data={"host": HOST}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert hass.config_entries.async_get_entry(legacy.entry_id) is None
    (entry,) = hass.config_entries.async_entries(DOMAIN)

    for entity_id, (platform, suffix) in FRAWE_ENTITIES.items():
        entity = entity_registry.async_get(entity_id)
        assert entity is not None, entity_id
        assert entity.platform == DOMAIN
        assert entity.config_entry_id == entry.entry_id
        assert entity.device_id == device.id
        assert hass.states.get(entity_id) is not None, entity_id
        assert hass.states.get(f"{entity_id}_2") is None, entity_id

    assert (
        entity_registry.async_get("sensor.kwl_360_w_et_co2_value").unique_id
        == f"{SERIAL}_co2Value"
    )
    assert hass.states.get("sensor.kwl_360_w_et_co2_value").state == "650"

    # One device, the migrated one, under the identifier the entities use
    (migrated,) = dr.async_entries_for_config_entry(device_registry, entry.entry_id)
    assert migrated.id == device.id
    assert migrated.identifiers == {(DOMAIN, str(SERIAL))}
