"""Fixtures for the Helios easyControls 3.0 tests."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import replace
from types import ModuleType
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.helios_easycontrols3 import EasyControls3Coordinator
from custom_components.helios_easycontrols3.easycontrols3_instance import (
    DeviceState,
    EasyControls3Instance,
)

SERIAL = 12345
HOST = "192.168.1.126"


@pytest.fixture
def mock_unit() -> Generator[None]:
    """Answer every poll as a unit with a fixed serial, without any network."""

    async def read(self: EasyControls3Instance) -> None:
        set_state(
            self, serial_nr=SERIAL, device_model="KWL 360 W ET", device_type="KWL"
        )

    with (
        patch.object(EasyControls3Instance, "read_current_data", read),
        patch.object(EasyControls3Instance, "test_connection", return_value=True),
    ):
        yield


def set_state(device: EasyControls3Instance, **changes: Any) -> None:
    """Swap in a copy of the device's state with the given fields changed."""
    device._state = replace(device.state, **changes)


def set_slot(device: EasyControls3Instance, field: str, index: int, value: Any) -> None:
    """Change one slot of a sensor tuple of the device's state."""
    slots = list(getattr(device.state, field))
    slots[index] = value
    set_state(device, **{field: tuple(slots)})


def mock_device() -> MagicMock:
    """A device whose properties are set per test and whose writes are recorded."""
    device = MagicMock(spec=EasyControls3Instance)
    device.state = MagicMock(spec=DeviceState)
    device.state.serial_nr = SERIAL
    return device


def blank_device() -> EasyControls3Instance:
    """A real device before its first reply: no optional hardware, no constant flow."""
    device = EasyControls3Instance(HOST)
    set_state(device, serial_nr=SERIAL)
    return device


def mock_coordinator(device: Any) -> MagicMock:
    coordinator = MagicMock(spec=EasyControls3Coordinator)
    coordinator.data = device
    coordinator.last_update_success = True
    coordinator.async_request_refresh = AsyncMock()
    return coordinator


async def setup_platform(
    platform: ModuleType, device: Any
) -> tuple[MagicMock, dict[str, Any]]:
    """Run a platform's setup and return its entities by description key."""
    coordinator = mock_coordinator(device)
    entry = MagicMock()
    entry.runtime_data = coordinator
    add_entities = MagicMock()
    await platform.async_setup_entry(MagicMock(), entry, add_entities)
    entities = add_entities.call_args.args[0]
    return coordinator, {entity.entity_description.key: entity for entity in entities}
