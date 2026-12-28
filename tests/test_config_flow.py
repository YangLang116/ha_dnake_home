"""配置流程与选项流程测试。"""
from __future__ import annotations

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dnake_home.core.assistant import DnakeClient, DnakeError

from .const import DOMAIN, ENTRY_DATA, IOT_INFO


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    """填写正确信息 -> 创建条目。"""
    with (
        patch.object(DnakeClient, "query_iot_info", return_value=IOT_INFO),
        patch.object(DnakeClient, "close"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=dict(ENTRY_DATA)
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"Dnake Home ({ENTRY_DATA['gateway_ip']})"
    assert result["data"] == ENTRY_DATA


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    """网关不可达 -> 表单报 cannot_connect。"""
    with (
        patch.object(DnakeClient, "query_iot_info", side_effect=DnakeError("boom")),
        patch.object(DnakeClient, "close"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=dict(ENTRY_DATA)
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_duplicate_gateway_aborts(hass: HomeAssistant) -> None:
    """同一网关 IP 不允许重复添加。"""
    MockConfigEntry(
        domain=DOMAIN, data=dict(ENTRY_DATA), unique_id=ENTRY_DATA["gateway_ip"]
    ).add_to_hass(hass)

    with (
        patch.object(DnakeClient, "query_iot_info", return_value=IOT_INFO),
        patch.object(DnakeClient, "close"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=dict(ENTRY_DATA)
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow_updates_scan_interval(
    hass: HomeAssistant, setup_entry
) -> None:
    """选项流程可修改刷新间隔并触发重载。"""
    result = await hass.config_entries.options.async_init(setup_entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={"scan_interval": 30}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert setup_entry.options["scan_interval"] == 30
    assert setup_entry.state is config_entries.ConfigEntryState.LOADED
