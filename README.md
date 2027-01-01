# Gearfort（齿轮要塞）

> Dwarf Fortress 式据点管理 · Minecraft 沙盒 · GregTech CEu Modern 真实工业

Gearfort 是一款 Minecraft 1.20.1 Forge 整合包与独立模组，目标是让玩家从第一人称与市长视角共同管理一座由居民劳动、真实 Minecraft 世界和 GTM 机器组成的要塞。

## 当前状态

- 版本：早期开发基底，尚非可玩 Alpha。
- 当前成熟度：M2（工程骨架）；Game Loop 与居民闭环尚未完成。
- 开发路线：独立自研 Gearfort 核心，不维护第二套 MineColonies/DF 居民与库存真相。
- 当前主切片：真实方块开采与居民物流，之后接一台真实 GTM 蒸汽机器供料/取货。

## 已确定的设计

- Minecraft 1.20.1、Forge、Java 17、GregTech CEu Modern 7.5.3。
- Steam 起始阶段 + GTM LV–UHV 九档；GTM UEV 及以上不开放。
- 1 个 Gearfort 逻辑格对应 MC 2×2×2；八个子方块仍是独立的真实方块。
- 使用 Minecraft/GTM 原版地质与矿物；居民/机械在真实世界方块上开采并产生真实掉落。
- Minecraft 水/岩浆物理保持原样；Gearfort 只观察并判定危险、房间与可达性。
- GTM 真实机器及 RecipeLogic 负责加工；Gearfort 负责居民、工单和物流，不重复扣料/发产物。
- 可选加入车万女仆，复用其农业、钓鱼和剪羊毛任务；Gearfort 与女仆模组各自拥有独立实体/任务，只通过真实交接库存互通。
- 玩家/整合包作者通过 GTM、KubeJS 或数据包写配方；Gearfort 订单引用已注册配方。
- 不引入 GTOE 内容。

## 开发环境

- JDK 17
- Forge 1.20.1（工程当前使用 47.3.0；隔离 runtime 兼容验证仍在进行）
- GTM 7.5.3 与 LDLib；JAR 按 `pack/manifest.json` 中记录的版本与 SHA-256 由开发者本机准备，不随源码仓库分发。
- Python 3.11（本地开发脚本）

构建步骤和隔离客户端脚本见 [`docs/DEV_PACK.md`](docs/DEV_PACK.md)。本地缺少缓存依赖时可在线解析，或从可信本地实例按 manifest 校验后准备；不要将模组 JAR 或游戏运行时提交到仓库。

## 文档

- [架构边界](docs/ARCHITECTURE.md)
- [路线图](docs/ROADMAP.md)
- [开发包说明](docs/DEV_PACK.md)
- [开发手册：模组复用、素材许可、子代理与迭代](docs/DEVELOPMENT_PLAYBOOK.md)
- [Dwarf Fortress 玩法全景与移植草案](docs/DF_FEATURE_PORTING_DRAFT.md)
- [实现蓝图：数据契约、模块接口、事务与 AI 任务卡](docs/IMPLEMENTATION_BLUEPRINT.md)
- [模块状态与验收等级](MODULE.md)

## 许可

Gearfort 源码采用 MIT License，见 [`LICENSE`](LICENSE)。第三方模组、Minecraft、GTM 与未来引入的美术素材不由本许可重新授权；整合包会逐项记录其来源、版本与许可。
