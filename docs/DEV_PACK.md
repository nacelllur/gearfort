# Gearfort 开发整合包基底说明

## 1. 范围和版本

| 项目 | 值 |
|---|---|
| 整合包名 | Gearfort / 齿轮要塞 |
| 开发路线 | 路线 1：自研主线 |
| Minecraft | 1.20.1 |
| Forge | 47.3.0（构建与开发运行一致） |
| GTM | GregTech CEu Modern 7.5.3 |
| 发展阶段 | Steam + LV、MV、HV、EV、IV、LuV、ZPM、UV、UHV |
| GTOE 内容 | 不引入 |
| 自研模组 | `gearfort` |

## 2. 开发包模组清单

运行时必需的 GTM 生态：

| JAR | 作用 |
|---|---|
| `gtceu-1.20.1-7.5.3.jar` | GTM 本体；材料、物品、配方、机器数据与电压表来源 |
| `ldlib-forge-1.20.1-1.0.50.jar` | GTM 前置 |
| `jei-1.20.1-forge-15.20.0.132.jar` | 配方查看 |
| `Jade-1.20.1-Forge-11.13.2.jar` | 方块/实体信息显示 |

性能基线（已用当前 ForgeGradle 开发客户端启动验证）：

| JAR | 作用 |
|---|---|
| `modernfix-forge-5.27.91+mc1.20.1.jar` | 启动/内存优化 |
| `ferritecore-6.0.1-forge.jar` | 内存优化 |

Embeddium 由于启动时 `VertexConsumerMixin` target mismatch 暂不加入；后续单独验证匹配版本后再纳入。

完整文件名和 SHA-256 在 `pack/manifest.json`。

**明确不包含：**

- `gtoecore`、`gtoenuclear`、`gtoemining`、`multiblock-acceptance`；
- Create、AE2、MineColonies、Millénaire、MCA Reborn 等额外玩法；
- 当前 M2 开发基底尚未实现居民物流桥；GTM 真实机器加工按原生机制运行。随着垂直切片完成，Alpha profile 扩展必须继续逐项锁定/验证，而不是将此处解释为最终 Alpha 不含这些玩法。

## 3. 文件如何组装

`tools/bootstrap_libs.py` 只从本机已安装模组目录按 manifest 白名单复制 JAR 到被忽略的 `libs/`，再由 ForgeGradle `runClient` 在 `run/client/` 启动：

`pack/manifest.json` 锁定开发整合包 JAR 文件名、版本与 SHA-256。`pack/options.txt` 和 `pack/manifest.json` 是整合包基底；ForgeGradle 负责独立解析 Forge 运行库，不依赖 GTOE 的 `GTOE.json`。

若 `downloadAssets` 因离线网络失败，运行 `py -3.11 tools/bootstrap_assets.py`；脚本从本机 Minecraft 安装按 Mojang asset index SHA-1 校验并补齐 Gradle cache。

## 4. 启动参数

- `gradle runClient`：启动 ForgeGradle 独立开发客户端；
- `gradle runClient -PgearfortSmoke=true`：启动客户端；进入世界后服务端通过并自动退出；
- 普通客户端运行目录为 `run/client/`，不读写 GTOE 的任何存档或设置。

日志中应包含：

- `Gearfort development base loaded ...`
- `GEARFORT_SERVER_STARTED Gearfort progression: Steam + GTM LV-UHV (9/15 GTM tiers), LV=32 EU/t .. UHV=2097152 EU/t`
- `GEARFORT_SMOKE server ready; requesting client shutdown`
- `GEARFORT_SMOKE stopping client`

## 5. 后续开发接入点

- 新增模拟逻辑：只改 `com.gearfort.sim`，并加 `src/test/java` 纯 Java 回归；
- 新增 Forge 注册/命令/网络/SavedData：改对应适配包，不在 sim 包引用 Minecraft；
- GTM 真实机器运行配方；`com.gearfort.gt` 后续通过 GTM API/机器能力发现配方与端点，只做居民物流适配，不复制 GTM 代码或并行结算产物；
- 新增开发包模组：先更新 `pack/manifest.json` 并校验 SHA-256，记录到 `MOD_LIST`/本文件，避免把 GTOE 内容混入。
