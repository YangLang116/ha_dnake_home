"""集成初始化 / 卸载 / 可用性测试。"""
from __future__ import annotations

from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dnake_home.core.assistant import DnakeClient, DnakeError

from .const import DOMAIN, ENTRY_DATA


async def test_setup_creates_entities(hass: HomeAssistant, setup_entry) -> None:
    """首次刷新后各类设备都应生成实体并带上真实状态。"""
    assert setup_entry.state is ConfigEntryState.LOADED

    assert hass.states.get("climate.living_ac").state == "off"
    assert hass.states.get("climate.living_heater").state == "heat"
    assert hass.states.get("fan.fresh_air").state == "on"
    assert hass.states.get("light.living_light").state == "on"
    assert hass.states.get("cover.living_cover").state == "open"
    assert hass.states.get("sensor.fresh_air_pm2_5").state == "12"


async def test_entity_attributes(hass: HomeAssistant, setup_entry) -> None:
    """空调 / 地暖的关键属性来自网关状态字段。"""
    ac = hass.states.get("climate.living_ac").attributes
    assert ac["current_temperature"] == 14
    assert ac["temperature"] == 24
    assert ac["fan_mode"] == "middle"

    heater = hass.states.get("climate.living_heater").attributes
    assert heater["current_temperature"] == 20
    assert heater["temperature"] == 31
    assert heater["valve"] == 1
    assert heater["high_temp_protect"] == 40


async def test_coordinator_failure_marks_unavailable(
    hass: HomeAssistant, setup_entry, mock_gateway
) -> None:
    """网关读取失败时实体应变为 unavailable，而不是抛出异常。"""
    mock_gateway.side_effect = DnakeError("gateway down")

    await setup_entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    assert hass.states.get("climate.living_ac").state == "unavailable"
    assert hass.states.get("fan.fresh_air").state == "unavailable"


async def test_setup_retries_when_gateway_unreachable(hass: HomeAssistant) -> None:
    """网关不可达时条目进入重试状态。"""
    entry = MockConfigEntry(
        domain=DOMAIN, data=dict(ENTRY_DATA), unique_id=ENTRY_DATA["gateway_ip"]
    )
    entry.add_to_hass(hass)

    with (
        patch.object(DnakeClient, "query_iot_info", side_effect=DnakeError("no route")),
        patch.object(DnakeClient, "close"),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload_entry(hass: HomeAssistant, setup_entry) -> None:
    """卸载后条目为 NOT_LOADED 且能再次加载。"""
    assert await hass.config_entries.async_unload(setup_entry.entry_id)
    await hass.async_block_till_done()
    assert setup_entry.state is ConfigEntryState.NOT_LOADED

    await hass.config_entries.async_setup(setup_entry.entry_id)
    await hass.async_block_till_done()
    assert setup_entry.state is ConfigEntryState.LOADED
