"""新风（ty=16926）。"""
from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.percentage import (
    percentage_to_ranged_value,
    ranged_value_to_percentage,
)

from .coordinator import DnakeCoordinator
from .core.constant import DEV_TYPE_AIR_FRESH
from .entity import DnakeEntity

SPEED_COUNT = 4  # 实测 setFlow 0..3 有效（4 返回 no）：低速/中速/高速/强劲
_SPEED_RANGE = (1, SPEED_COUNT)  # HA 百分比换算要求 1 起始区间，设备档位 +1 后落入其中


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DnakeCoordinator = entry.runtime_data
    async_add_entities(
        DnakeAirFresh(coordinator, device)
        for device in coordinator.devices
        if device.get("ty") == DEV_TYPE_AIR_FRESH
    )


class DnakeAirFresh(DnakeEntity, FanEntity):
    """Dnake 新风系统（ty=16926）。"""

    _entity_prefix = "air_fresh_fan"
    _model = "新风系统"

    _attr_speed_count = SPEED_COUNT
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )
    _enable_turn_on_off_backwards_compatibility = False

    @property
    def is_on(self) -> bool:
        return self._state.get("powerOn", 0) == 1

    @property
    def percentage(self) -> int | None:
        if not self.is_on:
            return None
        speed = self._state.get("speed")
        if not isinstance(speed, int) or not 0 <= speed < SPEED_COUNT:
            return None
        return round(ranged_value_to_percentage(_SPEED_RANGE, speed + 1))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        state = self._state
        return {"mode": state.get("mode"), "error_code": state.get("errorCode")}

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        if not self.is_on and not await self._async_call(
            self.coordinator.client.set_air_fresh_power,
            self._dev_no,
            self._dev_ch,
            True,
            refresh=percentage is None,
        ):
            return
        if percentage is not None:
            await self.async_set_percentage(percentage)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_call(
            self.coordinator.client.set_air_fresh_power,
            self._dev_no,
            self._dev_ch,
            False,
        )

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        speed = round(percentage_to_ranged_value(_SPEED_RANGE, percentage)) - 1
        speed = max(0, min(speed, SPEED_COUNT - 1))
        await self._async_call(
            self.coordinator.client.set_air_fresh_speed,
            self._dev_no,
            self._dev_ch,
            speed,
        )
