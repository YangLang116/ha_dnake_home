"""实体控制路径测试：验证命令参数与状态变化。"""
from __future__ import annotations

from unittest.mock import patch

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    DOMAIN as CLIMATE_DOMAIN,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_TEMPERATURE,
    HVACMode,
)
from homeassistant.components.cover import (
    ATTR_POSITION,
    DOMAIN as COVER_DOMAIN,
    SERVICE_SET_COVER_POSITION,
)
from homeassistant.components.fan import (
    ATTR_PERCENTAGE,
    DOMAIN as FAN_DOMAIN,
    SERVICE_SET_PERCENTAGE,
)
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN, SERVICE_TURN_ON
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE
from homeassistant.core import HomeAssistant

from custom_components.dnake_home.core.assistant import DnakeClient


async def test_air_heater_set_temperature(hass: HomeAssistant, setup_entry) -> None:
    """地暖设温 -> ctrlDev setTemp，浮点温度取整。"""
    with patch.object(DnakeClient, "set_air_heater_temperature") as mock_set:
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: "climate.living_heater", ATTR_TEMPERATURE: 25.0},
            blocking=True,
        )
    mock_set.assert_called_once_with(21, 3, 25)


async def test_air_heater_hvac_mode(hass: HomeAssistant, setup_entry) -> None:
    """地暖 hvac_mode -> 电源开关。"""
    with patch.object(DnakeClient, "set_air_heater_power") as mock_power:
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: "climate.living_heater", ATTR_HVAC_MODE: HVACMode.OFF},
            blocking=True,
        )
    mock_power.assert_called_once_with(21, 3, False)


async def test_air_condition_set_mode_turns_on_when_off(
    hass: HomeAssistant, setup_entry
) -> None:
    """关机状态下切模式：先 setMode 再 powerOn。"""
    with (
        patch.object(DnakeClient, "set_air_condition_hvac_mode") as mock_mode,
        patch.object(DnakeClient, "set_air_condition_power") as mock_power,
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: "climate.living_ac", ATTR_HVAC_MODE: HVACMode.HEAT},
            blocking=True,
        )
    mock_mode.assert_called_once_with(16385, 0, 1)
    mock_power.assert_called_once_with(16385, 0, True)


async def test_fan_set_percentage(hass: HomeAssistant, setup_entry) -> None:
    """新风 100% -> 最高档（3）。"""
    with patch.object(DnakeClient, "set_air_fresh_speed") as mock_speed:
        await hass.services.async_call(
            FAN_DOMAIN,
            SERVICE_SET_PERCENTAGE,
            {ATTR_ENTITY_ID: "fan.fresh_air", ATTR_PERCENTAGE: 100},
            blocking=True,
        )
    mock_speed.assert_called_once_with(16389, 0, 3)


async def test_light_turn_on(hass: HomeAssistant, setup_entry) -> None:
    """灯开 -> cmd=on。"""
    with patch.object(DnakeClient, "turn_to") as mock_turn:
        await hass.services.async_call(
            LIGHT_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: "light.living_light"},
            blocking=True,
        )
    mock_turn.assert_called_once_with(300, 0, True)


async def test_cover_set_position(hass: HomeAssistant, setup_entry) -> None:
    """窗帘 100% -> level 254，并进入 opening 状态。"""
    with patch.object(DnakeClient, "set_level") as mock_level:
        await hass.services.async_call(
            COVER_DOMAIN,
            SERVICE_SET_COVER_POSITION,
            {ATTR_ENTITY_ID: "cover.living_cover", ATTR_POSITION: 100},
            blocking=True,
        )
        assert hass.states.get("cover.living_cover").state == "opening"

    mock_level.assert_called_once_with(301, 0, 254)
