"""Dnake Home 集成入口。"""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr

from .coordinator import DnakeCoordinator
from .core.assistant import DnakeClient, DnakeError
from .core.constant import DOMAIN, MANUFACTURER

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.CLIMATE,
    Platform.COVER,
    Platform.FAN,
    Platform.LIGHT,
    Platform.SENSOR,
]

DEFAULT_SCAN_INTERVAL = 10

type DnakeConfigEntry = ConfigEntry[DnakeCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: DnakeConfigEntry) -> bool:
    """建立客户端与协调器，并加载各平台。"""
    gateway_ip: str = entry.data["gateway_ip"]
    client = DnakeClient(
        gateway_ip,
        entry.data["auth_username"],
        entry.data["auth_password"],
    )

    try:
        iot_info = await hass.async_add_executor_job(client.query_iot_info)
        iot_device_name = iot_info.get("iot_device_name")
        gw_iot_name = iot_info.get("gw_iot_name")
        if not iot_device_name or not gw_iot_name:
            raise DnakeError(f"iot.info 缺少网关标识: {iot_info}")
        client.from_device = iot_device_name
        client.to_device = gw_iot_name
        devices = await hass.async_add_executor_job(client.query_device_list)
    except DnakeError as err:
        client.close()
        raise ConfigEntryNotReady(f"连接网关 {gateway_ip} 失败: {err}") from err

    gateway_id = f"gateway_{gw_iot_name}"
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, gateway_id)},
        name="Dnake Gateway",
        manufacturer=MANUFACTURER,
        model="Smart Home Gateway",
        sw_version=iot_info.get("sdk_version"),
        configuration_url=f"http://{gateway_ip}",
    )

    coordinator = DnakeCoordinator(
        hass,
        client,
        devices,
        gateway_id,
        scan_interval=max(
            1,
            int(
                entry.options.get(
                    "scan_interval",
                    entry.data.get("scan_interval", DEFAULT_SCAN_INTERVAL),
                )
            ),
        ),
        config_entry=entry,
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        client.close()
        raise

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: DnakeConfigEntry) -> None:
    """选项变更后重载条目，使新的刷新间隔生效。"""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: DnakeConfigEntry) -> bool:
    """卸载平台并释放网络资源。"""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: DnakeCoordinator = entry.runtime_data
        await coordinator.async_shutdown()
        coordinator.client.close()
    return unload_ok
