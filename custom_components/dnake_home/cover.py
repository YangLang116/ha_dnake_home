"""窗帘（ty=514）。"""
from __future__ import annotations

import logging
import time
from datetime import timedelta

from homeassistant.components.cover import CoverEntity, CoverEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from .coordinator import DnakeCoordinator
from .core.assistant import DnakeError
from .core.constant import DEV_TYPE_COVER
from .entity import DnakeEntity

_LOGGER = logging.getLogger(__name__)

LEVEL_MAX = 254  # 网关位置量程 0..254
POLL_INTERVAL = timedelta(milliseconds=500)  # 行程中回读位置的间隔
MAX_TRAVEL_SECONDS = 120  # 行程上限，防止定时器永久运行


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DnakeCoordinator = entry.runtime_data
    async_add_entities(
        DnakeCover(coordinator, device)
        for device in coordinator.devices
        if device.get("ty") == DEV_TYPE_COVER
    )


class DnakeCover(DnakeEntity, CoverEntity):
    """Dnake 窗帘（支持开、关、停止、设定位置）。"""

    _entity_prefix = "cover"
    _model = "窗帘控制"
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(self, coordinator: DnakeCoordinator, device: dict) -> None:
        super().__init__(coordinator, device)
        self._target_level: int | None = None  # 行程目标；None 表示静止
        self._poll_level: int | None = None  # 行程中从设备回读的实时位置
        self._unsub_poll: CALLBACK_TYPE | None = None
        self._deadline: float = 0.0

    # ------------------------------------------------------------------ 状态
    @property
    def _current_level(self) -> int:
        if self._poll_level is not None:
            return self._poll_level
        return int(self._state.get("level", 0))

    @property
    def current_cover_position(self) -> int:
        return round(self._current_level * 100 / LEVEL_MAX)

    @property
    def is_closed(self) -> bool:
        return self._current_level == 0

    @property
    def is_opening(self) -> bool:
        return (
            self._target_level is not None
            and self._target_level > self._current_level
        )

    @property
    def is_closing(self) -> bool:
        return (
            self._target_level is not None
            and self._target_level < self._current_level
        )

    # ------------------------------------------------------------------ 控制
    async def async_set_cover_position(self, **kwargs) -> None:
        await self._async_move(round(kwargs["position"] * LEVEL_MAX / 100))

    async def async_open_cover(self, **kwargs) -> None:
        await self._async_move(LEVEL_MAX)

    async def async_close_cover(self, **kwargs) -> None:
        await self._async_move(0)

    async def async_stop_cover(self, **kwargs) -> None:
        if await self._async_call(
            self.coordinator.client.stop, self._dev_no, self._dev_ch, refresh=False
        ):
            await self._async_read_level()
            await self._async_finish_motion()

    async def _async_move(self, target: int) -> None:
        if not await self._async_call(
            self.coordinator.client.set_level,
            self._dev_no,
            self._dev_ch,
            target,
            refresh=False,
        ):
            return
        self._target_level = target
        self._poll_level = self._current_level
        self._deadline = time.monotonic() + MAX_TRAVEL_SECONDS
        self._start_timer()
        self.async_write_ha_state()

    # ------------------------------------------------------------------ 行程回读
    @callback
    def _start_timer(self) -> None:
        self._stop_timer()
        self._unsub_poll = async_track_time_interval(
            self.hass, self._async_poll_level, POLL_INTERVAL
        )

    def _stop_timer(self) -> None:
        if self._unsub_poll is not None:
            self._unsub_poll()
            self._unsub_poll = None

    async def _async_poll_level(self, now=None) -> None:
        await self._async_read_level()
        if (
            self._target_level is None
            or self._poll_level == self._target_level
            or time.monotonic() > self._deadline
        ):
            await self._async_finish_motion()

    async def _async_read_level(self) -> None:
        try:
            state = await self.hass.async_add_executor_job(
                self.coordinator.client.read_dev_state, self._dev_no, self._dev_ch
            )
        except DnakeError as err:
            _LOGGER.debug("读取 %s 位置失败: %s", self.entity_id, err)
            return
        level = state.get("level")
        if level is None:
            return
        self._poll_level = int(level)
        self.async_write_ha_state()

    async def _async_finish_motion(self) -> None:
        """结束行程：停掉定时器，并用一次全量刷新对齐最终状态。"""
        self._stop_timer()
        self._target_level = None
        self._poll_level = None
        await self.coordinator.async_refresh()

    async def async_will_remove_from_hass(self) -> None:
        self._stop_timer()
        await super().async_will_remove_from_hass()
