"""On a set-up entry the entity names come from the translation of the language."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.helios_easycontrols3.const import DOMAIN

from .conftest import HOST, SERIAL


@pytest.mark.usefixtures("mock_unit")
@pytest.mark.parametrize(
    ("language", "name"),
    [("en", "Outside Temperature"), ("de", "Außenlufttemperatur")],
)
async def test_entity_name_is_resolved_in_the_configured_language(
    hass: HomeAssistant, language: str, name: str
) -> None:
    hass.config.language = language
    entry = MockConfigEntry(
        domain=DOMAIN, title=HOST, unique_id=HOST, data={"host": HOST}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_OutsideTemperature"
    )
    assert entity_id is not None
    registered = registry.async_get(entity_id)
    assert registered is not None
    assert registered.translation_key == "outside_temperature"
    assert registered.original_name == name
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes["friendly_name"] == f"KWL 360 W ET {name}"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
