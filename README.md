# DNake Assistant 狄耐克集成

狄耐克集成是一个非官方提供支持的 Home Assistant 集成，通过局域网 HTTP 网关控制狄耐克（Dnake）IoT 智能设备。

## 一、支持设备

| 设备 | 网关类型 `ty` | 平台 | 能力 |
|---|---|---|---|
| 灯光 | 256 | `light` | 开 / 关 |
| 窗帘 | 514 | `cover` | 打开 / 关闭 / 停止 / 设定开合度（设备量程 0–254 映射到 0–100%） |
| 空调 | 16665 | `climate` | 开关、16–32 ℃、制热/制冷/送风/除湿、三档风速、摆风 |
| 地暖 | 2048 | `climate` | 开关、16–35 ℃；附带阀门、故障码、面板锁定、高温保护等属性 |
| 新风 | 16926 | `fan` + `sensor` | 开关、四档风速（低速/中速/高速/强劲）；同设备下生成 PM2.5 传感器 |

> 网关 `readAllDevState` 还会返回面板内部通道（`769` 空调通道、`1793` 新风通道、`1537`、`16384`、`32768`）。
> 实测 `769` 是同一台空调的墙面面板视图（会镜像 16665 的状态），`1793` 同理对应新风，
> 因此这些通道默认不生成实体，避免重复。
> 部分机型不支持摆风（`setSwing` 返回 `no`），此时空调实体的摆风操作会给出警告且状态不变。

## 二、安装

> Home Assistant 版本要求：**Core ≥ 2025.1.0**（使用 `ConfigEntry.runtime_data` 与新版 `OptionsFlow` API）

1. [HACS](https://hacs.xyz/) > 右上角三个点 > Custom repositories >
   Repository: `https://github.com/YangLang116/ha_dnake_home.git` & Category: Integration > ADD
2. 在 HACS 的 New / Available for download 中找到 Dnake Home > DOWNLOAD
3. 重启 Home Assistant

也可以直接拷贝：`./install.sh /path/to/homeassistant/config`

## 三、配置

在 设置 > 设备与服务 > 添加集成 > Dnake Home，填写：

- 网关 IP：狄耐克智能家居网关的局域网地址
- 网关用户名 / 密码：默认 `admin` / `123456`
- 状态刷新间隔：轮询 `readAllDevState` 的秒数（1–3600，默认 10）

每个配置条目对应一个网关，可添加多个条目；刷新间隔可随时在集成的「选项」中修改，保存后自动重载。

## 四、工作原理

```
config entry → DnakeClient(HTTP + Basic Auth)
             → GET /smart/iot.info    取 fromDev/toDev
             → GET /smart/speDev.info 取设备清单
             → DnakeCoordinator       每 scan_interval 秒 POST readAllDevState
                                      → 按 (devNo, devCh) 广播给所有实体
实体 → hass.async_add_executor_job(client 命令) → POST ctrlDev → 立即刷新协调器
```

- 网关无响应时实体自动变为 `unavailable`（由协调器统一处理），不会抛异常。
- 每条指令都会带上 `uuid`；缺少 `uuid` 网关会返回 `{"result":0,"text":"FAILED with:-1"}`。
- 窗帘在行程中每 0.5 s 单独回读位置（`readDev`），到达目标或超时（120 s）后停止并做一次全量刷新。

协议报文样例见仓库中的 `debug.md`、`airCondition.md`、`airFresh.md`、`airHeater.md`。

## 五、开发与测试

```bash
# 创建环境（Python 3.13）
conda create -n ha_dnake python=3.13 -c conda-forge
conda activate ha_dnake

# 安装测试依赖（自动安装匹配版本的 Home Assistant 与 pytest 插件）
pip install -r requirements_test.txt

# 运行测试
pytest
```

测试覆盖：集成初始化/卸载、网关失败时的 unavailable 与重试、灯/窗帘/空调/地暖/新风/PM2.5 实体状态、
各类控制指令下发的参数、配置流程（连接校验、重复网关中止）与选项流程。

> 已在 Home Assistant 2026.2.3（pytest-homeassistant-custom-component 0.13.316）下验证通过。
> 注意：该测试插件依赖 Unix 特性（`fcntl`、`socketpair` 等），在原生 Windows 上跑测试需要额外垫片，建议在 Linux / WSL / CI 中执行。

## 六、项目说明与支持

- 本项目是基于社区反馈整理的非官方集成，与狄耐克官方无关。
- 如需部署协助或针对特定场景的定制化开发，可联系 [1004145468@qq.com](mailto:1004145468@qq.com)。
