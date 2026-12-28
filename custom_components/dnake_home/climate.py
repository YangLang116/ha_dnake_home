"""空调（ty=16665）与地暖（ty=2048）。"""
from __future__ import annotations

from typing import Any

from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import (
    FAN_HIGH,
    FAN_LOW,
    FAN_MIDDLE,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import DnakeCoordinator
from .core.constant import DEV_TYPE_AIR_CONDITION, DEV_TYPE_AIR_HEATER
from .core.utils import get_key_by_value
from .entity import DnakeEntity

_TURN_ON_OFF = ClimateEntityFeature.TURN_ON | ClimateEntityFeature.TURN_OFF

# 网关 mode: 1 制热 / 2 制冷 / 3 送风 / 4 除湿
_MODE_TO_HVAC = {
    1: HVACMode.HEAT,
    2: HVACMode.COOL,
    3: HVACMode.FAN_ONLY,
    4: HVACMode.DRY,
}
_HVAC_TO_MODE = {hvac: mode for mode, hvac in _MODE_TO_HVAC.items()}

# 网关 swing: 0 关闭 / 1 开启 / 2 横向 / 3 纵向（沿用历史取值，避免破坏已有自动化）
_SWING_TABLE = {0: "关闭摆动", 1: "开启摆动", 2: "横向摆风", 3: "纵向摆风"}

# 网关 speed: 0 低速 / 1 中速 / 2 高速
_FAN_TABLE = {0: FAN_LOW, 1: FAN_MIDDLE, 2: FAN_HIGH}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DnakeCoordinator = entry.runtime_data
    entities: list[ClimateEntity] = []
    for device in coordinator.devices:
        dev_type = device.get("ty")
        if dev_type == DEV_TYPE_AIR_CONDITION:
            entities.append(DnakeAirCondition(coordinator, device))
        elif dev_type == DEV_TYPE_AIR_HEATER:
            entities.append(DnakeAirHeater(coordinator, device))
    async_add_entities(entities)


class DnakeAirCondition(DnakeEntity, ClimateEntity):
    """Dnake 空调（ty=16665）。"""

    _entity_prefix = "air_condition"
    _model = "空调控制"

    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1
    _attr_min_temp = 16
    _attr_max_temp = 32
    _attr_hvac_modes = [
        HVACMode.OFF,
        HVACMode.HEAT,
        HVACMode.COOL,
        HVACMode.FAN_ONLY,
        HVACMode.DRY,
    ]
    _attr_fan_modes = list(_FAN_TABLE.values())
    _attr_swing_modes = list(_SWING_TABLE.values())
    _attr_supported_features = (
        _TURN_ON_OFF
        | ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.FAN_MODE
        | ClimateEntityFeature.SWING_MODE
    )

    @property
    def _is_on(self) -> bool:
        return self._state.get("powerOn", 0) == 1

    @property
    def hvac_mode(self) -> HVACMode:
        if not self._is_on:
            return HVACMode.OFF
        return _MODE_TO_HVAC.get(self._state.get("mode"), HVACMode.OFF)

    @property
    def current_temperature(self) -> float | None:
        return self._state.get("tempIndoor")

    @property
    def target_temperature(self) -> float | None:
        return self._state.get("tempDesire")

    @property
    def fan_mode(self) -> str:
        return _FAN_TABLE.get(self._state.get("speed"), FAN_LOW)

    @property
    def swing_mode(self) -> str:
        return _SWING_TABLE.get(self._state.get("swing"), _SWING_TABLE[0])

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_call(
            self.coordinator.client.set_air_condition_power,
            self._dev_no,
            self._dev_ch,
            True,
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_call(
            self.coordinator.client.set_air_condition_power,
            self._dev_no,
            self._dev_ch,
            False,
        )

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
            return
        mode = _HVAC_TO_MODE.get(hvac_mode)
        if mode is None:
            return
        need_power_on = not self._is_on
        if not await self._async_call(
            self.coordinator.client.set_air_condition_hvac_mode,
            self._dev_no,
            self._dev_ch,
            mode,
            refresh=not need_power_on,
        ):
            return
        if need_power_on:
            await self._async_call(
                self.coordinator.client.set_air_condition_power,
                self._dev_no,
                self._dev_ch,
                True,
            )

    async def async_set_temperature(self, **kwargs: Any) -> None:
        temperature = int(kwargs["temperature"])
        await self._async_call(
            self.coordinator.client.set_air_condition_temperature,
            self._dev_no,
            self._dev_ch,
            temperature,
        )

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        speed = get_key_by_value(_FAN_TABLE, fan_mode, 0)
        await self._async_call(
            self.coordinator.client.set_air_condition_fan_mode,
            self._dev_no,
            self._dev_ch,
            speed,
        )

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        swing = get_key_by_value(_SWING_TABLE, swing_mode, 0)
        await self._async_call(
            self.coordinator.client.set_air_condition_swing_mode,
            self._dev_no,
            self._dev_ch,
            swing,
        )


class DnakeAirHeater(DnakeEntity, ClimateEntity):
    """Dnake 地暖（ty=2048）。

    网关状态字段：powerOn / tempIndoor / tempDesire / valve / errorCode /
    panelLocked / highTempProtect / lowTempProtectEnable（无 mode 字段）。
    """

    _entity_prefix = "air_heater"
    _model = "地暖控制"

    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1
    _attr_min_temp = 16
    _attr_max_temp = 35
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_supported_features = _TURN_ON_OFF | ClimateEntityFeature.TARGET_TEMPERATURE

    @property
    def hvac_mode(self) -> HVACMode:
        return HVACMode.HEAT if self._state.get("powerOn", 0) == 1 else HVACMode.OFF

    @property
    def current_temperature(self) -> float | None:
        return self._state.get("tempIndoor")

    @property
    def target_temperature(self) -> float | None:
        return self._state.get("tempDesire")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        state = self._state
        return {
            "valve": state.get("valve"),
            "error_code": state.get("errorCode"),
            "panel_locked": state.get("panelLocked"),
            "high_temp_protect": state.get("highTempProtect"),
            "low_temp_protect": state.get("lowTempProtectEnable"),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_call(
            self.coordinator.client.set_air_heater_power,
            self._dev_no,
            self._dev_ch,
            True,
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_call(
            self.coordinator.client.set_air_heater_power,
            self._dev_no,
            self._dev_ch,
            False,
        )

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode not in (HVACMode.HEAT, HVACMode.OFF):
            return
        await self._async_call(
            self.coordinator.client.set_air_heater_power,
            self._dev_no,
            self._dev_ch,
            hvac_mode == HVACMode.HEAT,
        )

    async def async_set_temperature(self, **kwargs: Any) -> None:
        temperature = int(kwargs["temperature"])
        await self._async_call(
            self.coordinator.client.set_air_heater_temperature,
            self._dev_no,
            self._dev_ch,
            temperature,
        )
