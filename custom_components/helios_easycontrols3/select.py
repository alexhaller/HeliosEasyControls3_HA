from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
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
class EasyControls3SelectDescription(SelectEntityDescription):
    value_fn: Callable[[EasyControls3Instance], str | None]
    set_fn: Callable[[EasyControls3Instance, str], Awaitable[None]]
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True


def _state_name(device: EasyControls3Instance) -> str | None:
    state = device.state.kwl_state
    return state.name if state is not None else None


def _register_select(
    key: str,
    translation_key: str,
    value_to_option: dict[int, str],
    value_fn: Callable[[EasyControls3Instance], int | None],
    set_fn: Callable[[EasyControls3Instance, int], Awaitable[None]],
    icon: str | None = None,
    available_fn: Callable[[EasyControls3Instance], bool] = lambda _: True,
) -> EasyControls3SelectDescription:
    """Describe a setting whose register values map to named options."""
    option_to_value = {option: value for value, option in value_to_option.items()}

    def current_option(device: EasyControls3Instance) -> str | None:
        value = value_fn(device)
        if value is None:
            return None
        return value_to_option.get(value)

    return EasyControls3SelectDescription(
        key=key,
        translation_key=translation_key,
        icon=icon,
        entity_category=EntityCategory.CONFIG,
        options=list(value_to_option.values()),
        value_fn=current_option,
        set_fn=lambda d, option: set_fn(d, option_to_value[option]),
        available_fn=available_fn,
    )


SELECTS: tuple[EasyControls3SelectDescription, ...] = (
    EasyControls3SelectDescription(
        key="State",
        translation_key="kwl_state",
        options=[state.name for state in KWLState],
        value_fn=_state_name,
        set_fn=lambda d, option: d.switch_mode(KWLState[option]),
    ),
    _register_select(
        "TempControlMode",
        "temp_control_mode",
        # A_CYC_SUPPLY_HEATING_ADJUST_MODE: supply air / extract air / cooling mode
        {0: "Supply", 1: "Extract", 2: "Extract+"},
        lambda d: d.state.supply_heating_adjust_mode,
        lambda d, v: d.set_supply_heating_adjust_mode(v),
    ),
    _register_select(
        "heatExchanger",
        "heat_exchanger",
        # A_CYC_CELL_TYPE: 0=aluminium is not offered on Helios units
        {1: "Plastic", 2: "Enthalpy"},
        lambda d: d.state.heat_exchanger,
        lambda d, v: d.set_heat_exchanger(v),
    ),
    _register_select(
        "rhLevelMode",
        "rh_level_mode",
        # A_CYC_RH_LEVEL_MODE
        {0: "Automatic", 1: "Manual"},
        lambda d: d.state.rh_level_mode,
        lambda d, v: d.set_rh_level_mode(v),
    ),
    _register_select(
        "timedFunctionMode",
        "timed_function_mode",
        # A_CYC_TIMED_FUNCTION_MODE: the mode the unit holds during the date range
        {0: "At Home", 1: "Away", 2: "Standby"},
        lambda d: d.state.timed_function_mode,
        lambda d, v: d.set_timed_function_mode(v),
        icon="mdi:airplane-clock",
        available_fn=lambda d: d.state.extended_supported,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: EasyControls3ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = config_entry.runtime_data
    async_add_entities(
        [EasyControls3Select(coordinator, description) for description in SELECTS]
    )


class EasyControls3Select(EasyControls3BaseEntity, SelectEntity):
    entity_description: EasyControls3SelectDescription

    def __init__(
        self,
        coordinator: EasyControls3Coordinator,
        description: EasyControls3SelectDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self._device.state.serial_nr}_{description.key}"

    @property
    def current_option(self) -> str | None:
        return self.entity_description.value_fn(self._device)

    @property
    def available(self) -> bool:
        return super().available and self.entity_description.available_fn(self._device)

    async def async_select_option(self, option: str) -> None:
        await self.entity_description.set_fn(self._device, option)
        await self.coordinator.async_request_refresh()
