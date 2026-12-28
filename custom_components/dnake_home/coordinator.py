"""Dnake 状态协调器：统一轮询网关全量状态，供所有实体共享。"""
from __future__ import annotations

import inspect
import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .core.assistant import DnakeClient, DnakeError
from .core.constant import DOMAIN

_LOGGER = logging.getLogger(__name__)

DeviceKey = tuple[int, int]
DeviceStates = dict[DeviceKey, dict[str, Any]]

# HA 2025.x 起 DataUpdateCoordinator 支持显式传入 config_entry（2026.8 起强制要求）
_SUPPORTS_CONFIG_ENTRY = (
    "config_entry" in inspect.signature(DataUpdateCoordinator.__init__).parameters
)


class DnakeCoordinator(DataUpdateCoordinator[DeviceStates]):
    """按 ``scan_interval`` 轮询 ``readAllDevState``，按 (devNo, devCh) 索引。"""

    def __init__(
        self,
        hass: HomeAssistant,
        client: DnakeClient,
        devices: list[dict[str, Any]],
        gateway_id: str,
        scan_interval: int,
        config_entry: ConfigEntry | None = None,
    ) -> None:
        extra: dict[str, Any] = {}
        if _SUPPORTS_CONFIG_ENTRY:
            extra["config_entry"] = config_entry
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
            **extra,
        )
        self.client = client
        self.devices = devices
        self.gateway_id = gateway_id

    async def _async_update_data(self) -> DeviceStates:
        try:
            states = await self.hass.async_add_executor_job(self.client.read_all_dev_state)
        except DnakeError as err:
            raise UpdateFailed(str(err)) from err
        return {
            (state["devNo"], state["devCh"]): state
            for state in states
            if "devNo" in state and "devCh" in state
        }
