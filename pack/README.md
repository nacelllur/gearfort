# Gearfort 开发整合包覆盖层

本目录只保存**开发基底的可版本控制文件**：模组清单、选项和运行说明。二进制模组 JAR 不入库，由 `tools/bootstrap_libs.py` 按 manifest 哈希复制到被忽略的 `libs/`。

## 基线

- Minecraft 1.20.1
- Forge 47.3.0（构建与开发运行使用同一版本）
- GregTech CEu Modern 7.5.3
- Steam 为非电力起始阶段，随后使用 GTM LV–UHV 九档电压；不引入 GTOE 内容
- 自研模组：`gearfort-1.20.1-0.1.0.jar`

## 不在本开发基底内

- 不包含 `gtoecore`、`gtoenuclear`、`gtoemining`、`multiblock-acceptance` 等 GTOE 模组；
- 不包含 Create、AE2、MineColonies、Millénaire、MCA 等额外玩法/内容模组；
- Embeddium 当前因开发客户端的 Mixin target mismatch 暂不加入；
- Gearfort 不模拟机器加工；真实 GTM 机器运行配方，居民供料/取货由 Gearfort 接管。

## 构建与启动

在模块根目录执行：

```powershell
py -3.11 tools/bootstrap_libs.py
py -3.11 tools/bootstrap_assets.py
gradle build simSmokeTest --offline --no-daemon --console=plain
gradle runClient --offline --no-daemon --console=plain
gradle runClient -PgearfortSmoke=true --offline --no-daemon --console=plain
```

`runClient` 使用独立 `run/client/`；smoke 参数会在服务端启动成功后打印 `GEARFORT_SMOKE server ready` 并自动关闭客户端。

详细说明见 `docs/DEV_PACK.md`。
