# Gearfort（齿轮要塞）

![Gearfort 整合包图标](art/gearfort-icon.png)

> Dwarf Fortress 式据点管理 · Minecraft 沙盒 · GregTech CEu Modern 真实工业

Gearfort 是一款 Minecraft 1.20.1 Forge 整合包与独立模组，目标是让玩家从第一人称与市长视角共同管理一座由居民劳动、真实 Minecraft 世界和 GTM 机器组成的要塞。

## 当前状态

- 版本：早期开发基底，尚非可玩 Alpha。
- 当前成熟度：M2（工程骨架）；Game Loop 与居民闭环尚未完成。
- Alpha 0.1 产品目标：完整要塞经营循环（居民生活/生产/社会/贸易/医疗/军事等形成真实互动）；按依赖分批上线，不能以未连接的 UI/空系统冒充完整。
- 开发路线：独立自研 Gearfort 核心，不维护第二套 MineColonies/DF 居民与库存真相。
- 当前主切片：按 [`docs/IMPLEMENTATION_BLUEPRINT.md`](docs/IMPLEMENTATION_BLUEPRINT.md) CARD-01/02 建立空间与 Job/Reservation 领域契约，再做真实方块开采、居民物流和 GTM 蒸汽 I/O。

## 已确定的产品设计（不代表已实现）

- Minecraft 1.20.1、Forge、Java 17、GregTech CEu Modern 7.5.3。
- Steam 起始阶段 + GTM LV–UHV 九档；GTM UEV 及以上不开放。
- 1 个 Gearfort 逻辑格对应 MC 2×2×2；八个子方块仍是独立的真实方块。
- 不做 DF 式固定楼层切片镜头；使用第一人称、RTS Building 和 Minecraft 观察者模式观察/管理同一世界。
- 使用 Minecraft/GTM 原版地质与矿物；居民/机械在真实世界方块上开采并产生真实掉落。
- Minecraft 水/岩浆物理保持原样；Gearfort 只观察并判定危险、房间与可达性。
- GTM 真实机器及 RecipeLogic 负责加工；Gearfort 负责居民、工单和物流，不重复扣料/发产物。
- 可选加入车万女仆，复用其农业、钓鱼和剪羊毛任务；Gearfort 与女仆模组各自拥有独立实体/任务，只通过真实交接库存互通。
- 玩家/整合包作者通过 GTM、KubeJS 或数据包写配方；Gearfort 订单引用已注册配方。
- 不引入 GTOE 内容。
- 核心循环：宪章定址 → RTS 观察/指定 → Work Details/排班分工 → 居民真实工作与搬运 → 真实 Stockpile/Dock → GTM RecipeLogic 加工 → Work Order 按真实库存收敛 → 社会/治理/Chronicle 反馈。
- 单人可显式全局暂停；多人不暂停。该行为需先做 Forge/GTM tick 技术 spike 和可玩 UI。
- 目标包含自研参数化世界生成、完整 DF 社会/家庭/信仰/医疗/军事/司法与贸易；Alpha 是完整玩法闭环目标，按依赖拆成多个逐步可玩的切片。
- 后期允许居民 AI/汇总 UI 降阶，但不删除居民身份，也不补算未加载区块中的 GTM 机器产物。

## 核心玩法循环（设计目标）

```text
Charter 定址建立据点
 → 选择第一人称/RTS Building/观察者视角，基于真实世界指定区域/目标
 → 配置职业、Work Detail、排班、记账员与政策
 → 居民真实领取 Job、行动、开采/交接物品
 → 真实仓库/Dock 与 GTM 机器运行
 → Work Order 按实际库存/机器状态继续或收敛
 → 需求、关系、法规、贸易和 Chronicle 对结果产生反馈
 → 科技与文明发展带来新的生产/社会目标
```

GTM 阶段要推动社会组织和法规变化：Steam 以人工搬运为主；LV+ 玩家连接 GTM 管路，居民转向 I/O Dock、维护/采矿；更高阶段发展到园区生产、研究/治理和文明级政策。法律只能影响权限、工作政策、订单、预算和真实服务任务，不能替 GTM 伪造配方/产物。

UI 是每个可玩切片的必需交付：第一人称、RTS Building 与 MC 观察者模式查看同一个世界；不做 DF 式楼层切片镜头。Inspector 能解释居民/订单/机器为什么阻塞，所有危险/批量操作有 Preview 和服务端 Confirm。UI Review Gate 和模式边界见实现蓝图 §20/§25。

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
- [实现决策：83 项逐条定案](docs/IMPLEMENTATION_DECISIONS.md)
- [开局与新手引导](docs/ONBOARDING_AND_FIRST_SESSION.md)
- [UI 统一视觉规格与组件库](docs/UI_VISUAL_SPEC.md)
- [Resident AI 设计](docs/RESIDENT_AI_DESIGN.md)
- [RTS Building Overlay 组件样机](ui/rtsbuilding-overlay-concept.html)
- [模块状态与验收等级](MODULE.md)

## 许可

Gearfort 源码采用 MIT License，见 [`LICENSE`](LICENSE)。第三方模组、Minecraft、GTM 与未来引入的美术素材不由本许可重新授权；整合包会逐项记录其来源、版本与许可。
