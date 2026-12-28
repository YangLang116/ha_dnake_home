"""灯光（ty=256）。"""
from __future__ import annotations

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import DnakeCoordinator
from .core.constant import DEV_TYPE_LIGHT
from .entity import DnakeEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DnakeCoordinator = entry.runtime_data
    async_add_entities(
        DnakeLight(coordinator, device)
        for device in coordinator.devices
        if device.get("ty") == DEV_TYPE_LIGHT
    )


class DnakeLight(DnakeEntity, LightEntity):
    """Dnake 灯光开关。"""

    _entity_prefix = "light"
    _model = "灯光控制"

    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    @property
    def is_on(self) -> bool:
        # 实测同族设备用 powerOn 表示开关，灯光历史实现用 state，两者都兼容
        state = self._state
        return state.get("state", state.get("powerOn", 0)) == 1

    async def async_turn_on(self, **kwargs) -> None:
        await self._async_call(
            self.coordinator.client.turn_to, self._dev_no, self._dev_ch, True
        )

    async def async_turn_off(self, **kwargs) -> None:
        await self._async_call(
            self.coordinator.client.turn_to, self._dev_no, self._dev_ch, False
        )
