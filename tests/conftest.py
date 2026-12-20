"""Fixtures for the Helios easyControls 3.0 tests."""

from __future__ import annotations

from collections.abc import Generator
from types import ModuleType
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.helios_easycontrols3 import EasyControls3Coordinator
from custom_components.helios_easycontrols3.EasyControls3Instance import (
    EasyControls3Instance,
)

SERIAL = 12345
HOST = "192.168.1.126"


@pytest.fixture
def mock_unit() -> Generator[None]:
    """Answer every poll as a unit with a fixed serial, without any network."""

    async def read(self: EasyControls3Instance) -> None:
        self._SerialNR = SERIAL
        self._deviceModel = "KWL 360 W ET"
        self._deviceType = "KWL"

    with (
        patch.object(EasyControls3Instance, "readCurrentData", read),
        patch.object(EasyControls3Instance, "test_connection", return_value=True),
    ):
        yield


def mock_device() -> MagicMock:
    """A device whose properties are set per test and whose writes are recorded."""
    device = MagicMock(spec=EasyControls3Instance)
    device.serialNR = SERIAL
    return device


def blank_device() -> EasyControls3Instance:
    """A real device before its first reply: no optional hardware, no constant flow."""
    device = EasyControls3Instance(HOST)
    device._SerialNR = SERIAL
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
