"""测试公共夹具。"""
from __future__ import annotations

from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dnake_home.core.assistant import DnakeClient

from .const import DEVICES, DOMAIN, ENTRY_DATA, IOT_INFO, STATES

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """允许加载 custom_components 下的集成。"""
    yield


@pytest.fixture
def mock_gateway():
    """把网关 HTTP 接口替换为内存假数据，返回 read_all_dev_state 的 mock。"""
    with (
        patch.object(DnakeClient, "query_iot_info", return_value=IOT_INFO),
        patch.object(DnakeClient, "query_device_list", return_value=DEVICES),
        patch.object(DnakeClient, "read_all_dev_state", return_value=STATES) as read_all,
        patch.object(
            DnakeClient, "read_dev_state", return_value={"result": "ok", "level": 127}
        ),
        patch.object(DnakeClient, "close"),
    ):
        yield read_all


@pytest.fixture
async def setup_entry(hass, mock_gateway):
    """创建配置条目并完成集成初始化，返回该条目。"""
    entry = MockConfigEntry(
        domain=DOMAIN, data=dict(ENTRY_DATA), unique_id=ENTRY_DATA["gateway_ip"]
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
