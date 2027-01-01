# Gearfort 开发手册：复用、资产、子代理与自我迭代

## 1. 产品原则

Gearfort 是“真实可改造的 Minecraft 世界 + DF 式组织管理 + GTM 实际机器”的管理游戏。只复用可替代通用基础设施的模组，核心玩法真相由 Gearfort 拥有：居民身份/工单/排班/房间/区域/优先级/库存索引。不得让第三方模组同时维护第二套居民或第二套工单真相。

| 对象 | 权威来源 | Gearfort 角色 |
|---|---|---|
| 地形、矿石、天然石、掉落 | Minecraft/GTM 世界 | designation、实体工作调度、危险观察 |
| 居民 | Gearfort 持久实体 | 身份、劳动、工作、需求和状态 |
| 容器与物品 | Minecraft ItemStack/Capability | 可用量索引、reservation、取放工作 |
| GTM 加工 | 真实 GTM 机器/RecipeLogic | 居民供料取货、工单和阻塞展示 |
| 世界水/岩浆 | Minecraft FluidState/ticks | 采样水深/危险/可达性，不覆盖物理 |
| 2D UI、图标、地图层 | Gearfort 客户端呈现 | 图层、选区、提示和视觉一致性 |

## 2. 可复用模组候选（Forge 1.20.1）

这是候选评估，不代表已下载、锁版或纳入发行包。准入前每个候选都要在干净实例做依赖闭包、专用服务端启动、GTCEu 7.5.3 共存、配置/存档和完整许可审核。

| 候选 | 能省的工作 | 决定 | 原因与边界 |
|---|---|---|---|
| [Tinkers’ Construct](https://github.com/SlimeKnights/TinkersConstruct) + [Mantle](https://github.com/SlimeKnights/Mantle) | 工具材料、部件、采掘能力与成长 | Alpha 兼容候选，优先验证 | 符合已定匠魂路线；读取采掘等级/速度需验证 API。居民工具不扣耐久；不要未经评估改变玩家工具规则。锁 Forge 1.20.1 的具体 jar。 |
| [Farmer’s Delight](https://github.com/vectorwing/FarmersDelight) | 食物、烹饪站、作物与厨房 | Alpha 兼容候选 | 减少自制食物内容；吃饭需求仍由 Gearfort 负责。先选核心模组，不一次引入大量 addon。 |
| [Structurize](https://github.com/ldtteam/structurize) | 扫描/保存/预览蓝图、旋转镜像 | 独立原型试验，不作核心依赖 | 来自 MineColonies 生态并带额外库；验证文件格式/API 适配。Gearfort 自己拥有施工工单和材料预留。 |
| [RTS Building: Build From Above](https://modrinth.com/mod/rts-building-build-from-above) | RTS 镜头、批量建造、范围工具、存储交互 | 独立隔离 profile 原型 | 可快速验证俯视操作，但其 RTS 进度、存储和远程挖掘与 Gearfort 重叠。不得默认与 Gearfort 相机/命令同时启用；可借鉴交互，不复制核心真相。 |
| [MineColonies](https://github.com/ldtteam/minecolonies) | 居民 AI、蓝图、courier、研究、工作请求 | 不作为运行依赖；仅参考行为/UX | 与 Gearfort 居民、工单、库存和施工高度重叠，容易出现双真相且依赖族较重。可在独立参考环境观察，不搬代码或素材。 |
| [Villager Workers](https://www.curseforge.com/minecraft/mc-mods/workers) / [Townstead](https://www.curseforge.com/minecraft/mc-mods/townstead) | NPC 劳动、需求、排班或区域工作 | 不纳入核心包；作可行性对照 | 复用实体看似省工，但 NPC 状态、库存、工作授权和持久化归对方；难匹配 Gearfort 逻辑格、任务和 GTM 事务。 |
| [Tom’s Simple Storage](https://www.curseforge.com/minecraft/mc-mods/toms-storage) / [Sophisticated Storage](https://www.curseforge.com/minecraft/mc-mods/sophisticated-storage) | 容器扩容、终端、升级 | 可选容器内容，暂不做全局网络仓库 | 远程终端会掩盖居民搬运。Alpha 优先原版箱子；若加入，先只提供物理容器，不依赖网络自动物流。 |
| [Pipez](https://www.curseforge.com/minecraft/mc-mods/pipez) | 玩家物品/流体/能量管道 | 可选，待验证 | 可用于玩家自动化；Gearfort 观察真实 capability 端点，不做竞争管网。早期物流平衡优先通过配方/进度而非篡改端点。 |
| [Touhou Little Maid / 车万女仆](https://github.com/TartaricAcid/TouhouLittleMaid) | 可雇佣式女仆实体和农田、钓鱼、剪毛等专职任务 | 新增为 Alpha 可选劳动力模组；首轮兼容验证候选 | 官方有 Forge 1.20.1 构建，内建 Farm、Fishing、Shears 等 task；复用其成熟 AI，Gearfort 提供登记/区域/产物入库适配。不是普通 Gearfort 居民的替代实体，也不共用相同工作目标。 |
| 家具/装饰模组 | 床、桌、柜与厨房装饰 | 按视觉与许可逐个筛选 | 家具方块可复用；房间语义、床分配和居民使用仍归 Gearfort。 |
| JEI、Jade、ModernFix、FerriteCore | 配方查看、方块信息、通用优化 | 保留现有 profile，持续验证 | 辅助内容不拥有核心玩法真相；每次更新仍检查版本/兼容。 |

### 模组准入门

必须通过：精确 MC/Forge 版本；GTCEu 7.5.3 与依赖闭包启动；客户端/服务端 side 清楚；无关键职责重叠；新增世界内容及卸载风险评估；许可/再分发允许；manifest + SHA-256 + 来源 URL + 测试证据入档。未过门只留研究表，不进 lock、不进包。

初始小包建议：现有 GTM/LDLib/JEI/Jade/优化项，加 Tinkers + Mantle、Farmer’s Delight 两条兼容试验。RTS Building、Structurize 分 profile 原型；验证后明确采用“直接依赖 / 文件格式适配 / 只借鉴 UX”之一。

车万女仆与上述轻量工具类不同，是明确的可选玩法系统：即使不选作 Gearfort 的强制依赖，也可以成为整合包的可选劳动力来源。发行 manifest 必须注明 required/optional；仅在选择该 profile 时纳入。先锁 `touhoulittlemaid-1.5.3-forge+mc1.20.1.jar` 对应官方版本、运行依赖、完整许可证条款和 SHA-256，GTCEu 7.5.3 共存测试通过后才写入 lock。

### 车万女仆职责边界

- 车万女仆保留自己的实体、任务模式、好感/主人关系、装备/背包和采集 AI。Gearfort 不把女仆伪装成 Gearfort 居民，也不接管女仆内部物品。
- 推荐分工：Gearfort 居民承担矿山、建筑、据点 hauling、工坊 Dock 物流；女仆承担有限工作区中的农业、钓鱼、剪羊毛等专职生态工作。玩家可通过职位/区域安排是否引入女仆劳动力。
- 一个工作区/目标在某时刻只有一个系统拥有 reservation：Gearfort worker 或 Touhou Maid task。两边任务不能重复覆盖/收割同一作物、重复捞同一产物或争抢同一个羊群目标。
- 女仆收获先进入女仆自身背包/掉落实体，之后通过显式交接区、箱子或经过审核的服务端适配器进入 Gearfort 可用库存。Gearfort 仅在实际 ItemStack 入箱后记账，不复制女仆背包内容。
- 女仆自己的食物、战斗、跟随/主人命令继续由原模组拥有；Gearfort 不能对其再扣一次需求或发放薪酬。是否纳入要塞总人口统计可另加只读 census 适配，但不改变其 ownership。
- 首版只启用并验收 farming、fishing、shearing 三类任务及区域边界；暂不接管女仆战斗、建造、机器操作或 Gearfort 的 GTM 供料。
- 一旦 Forge event/API 无法可靠识别 task 区域或真实入库数量，则先让女仆在限定箱区工作、Gearfort 只读箱库存；不靠猜测活动/观察总量去做增量记账。

## 3. 2D 美术与素材治理

Minecraft 主体为 3D 方块与实体，2D 素材优先用于 RTS/HUD 图标、地图符号、居民头像/情绪、工作状态、科技图标、通知徽章、UI 框与字体。不要为了 2D 素材改写 3D 方块视觉体系。

### 免费公开许可来源

- **Kenney（优先）**：官方资产页单包通常 CC0 1.0，可用于图标/UI/原型。入口 <https://kenney.nl/assets>；许可说明 <https://kenney.nl/support>。下载具体包时保存随包 license、作者、URL、日期和 SHA-256；不使用 Kenney 商标/logo，不把整个素材库重新打包发布。
- **OpenGameArt（逐资产审核）**：许可混合，逐项检查 CC0、CC-BY、CC-BY-SA、CC-BY-NC 等；不能把站点整体视为公用。入口 <https://opengameart.org/>。
- itch.io、个人 GitHub 和素材商店同样按具体包许可登记；“免费”不自动代表可商用、可改编或可随包再分发。

### 美术流程

1. 先定 Gearfort 视觉 brief：煤黑/石灰岩底色、铜/蒸汽暖色、矿物分类色、清晰轮廓；像素或矢量选一个 UI 基准，固定图标网格和线宽。
2. 用灰盒 UI 与世界截图做小型拼版；先验证居民/劳动/警报/矿物/机器状态十余个关键符号在 16/24/32 px、暗色背景、中文布局与色觉差异下可读。
3. `assets/THIRD_PARTY_ASSETS.md` 逐项登记 asset ID、作者、原页面、下载日期、原始许可、改动说明、hash、使用位置；发行时保留 attribution 要求。
4. 原始素材包放本机被忽略缓存；仓库只提交实际用到的必要资源与许可记录。CC-BY-SA 先评估衍生义务；NC 不进入发行路径。
5. 资源变更检查 atlas、透明边缘、缩放采样、语言布局、对比度、像素边缘和客户端加载；MR 留截图/许可清单。

UI 视觉构成、布局 safe area、DF 大窗口、≤3 次点击、Tom→AE2 Storage UI Shell 规则以 `docs/UI_VISUAL_SPEC.md` 为准；AI/协作者不各做一套 panel/look。

### 整合包图标

`art/gearfort-icon.png`（128×128）、`gearfort-icon-512.png`（4× 最近邻放大）与 `gearfort-icon.svg` 由 `tools/generate_icon.py` 纯标准库生成（无 Pillow 依赖），像素网格、DF 配色与 GEARFORT 石刻标题都定义在脚本内；改视觉直接改脚本再重跑 `py -3.11 tools/generate_icon.py`，不要手改 PNG。AI 图像生成不可用时，本脚本是图标/像素素材的兜底路径。

## 4. 垂直切片开发流程

切片按可观察玩家闭环定义，不按类或页面数量。规格写清玩家目标、单一权威、输入输出、状态机、失败形状、存档变化、多人/权限、性能预算、验收与回滚。

1. **模块路由**：读 `MODULE.md`、模块路由、当前 MR 和 Git status；确认根/分支/基点，不改运行实例。
2. **收敛切片**：选一个竖切片，标记其外的需求；先查现有模组/资产能否替代通用基础设施。
3. **规格与风险审查**：定义服务端权威、事务和玩家可见失败。物品复制、区块、GT capability、客户端渲染做最小 spike。
4. **构建前关联 MR**：复制 MR 模板并入队真实范围/分支/基点；每次构建将 SHA、命令、结果、日志和 jar hash 追加到同一 MR。
5. **实现**：纯 Java 领域逻辑与 Forge 边界分层；世界修改由服务端执行；物品先真实提取/插入后提交索引；客户端只发命令/渲染快照。
6. **分层验收**：L0 静态/纯 Java；L1 离线构建/注册；L2 隔离客户端与服务端回读；按需多人、区块卸载和性能测试。
7. **完成定义**：玩家闭环、权威状态回读、重复/丢失测试、存读档一致、文档/manifest 更新。编译最多 M2；主菜单最多 M3。
8. **交接**：最终 SHA 验证后本地 MR 并通知唯一主线集成会话；开发会话不合并主线、不部署共享实例。

### 首版切片顺序

1. 稳定干净开发 profile、注册、保存读取。
2. 一名 Gearfort 居民实体可生成、命名、保存和回读。
3. designation → 已加载区块破坏真实石/矿 → 掉落实体 → 居民拾取 → 原版箱存放；覆盖争抢、玩家同时操作、区块卸载和取消。
4. 一台真实 GTM 蒸汽单方块机器 + item-only 配方：订单预留 → 取货 → 插入能力 → GTM 加工 → 取出 → 入库。
5. 三视角入口（First Person / RTS Building / Minecraft Observer）+ 2×2×2 数据选区 + 第一人称近距 block 命令；不制作 DF 楼层切片镜头。Observer 只读；RTS camera 由宿主模组掌控。
6. 房间/床/进食/排班和 Alpha 完整循环。

## 5. 子代理使用逻辑

子代理是可选并行研究/评审工具，不拥有决策权。任务边界清楚、输出可独立核对时才委派；单文件小改、需求变化中、涉及共享写入时不委派。输入需包含最小背景、工作树路径、问题、禁区和证据格式。

| 角色 | 委派内容 | 不委派 |
|---|---|---|
| `explore` | 本地 API/代码/注册/依赖定位，返回文件与行号 | 架构拍板、提交 MR |
| `general` | 不重叠的独立文档/代码子任务 | 和主任务同时编辑共享核心文件 |
| `deepseek-review` | 状态机、复制漏洞、兼容与规格反方审查 | 代替主 agent 做最终实机验收 |
| `mc-vision` / `mc-vision-review` | 指定截图的楼层/LOD/UI/视觉检查和疑难复核 | 由截图证明服务端账本正确 |
| GTOE 专项 agent | 匹配的建筑/模块领域审查 | 自动改其他仓库或部署 |

协议：主 agent 明确问题和事实来源 → 拆成互不重叠的任务 → 要求结论、证据、未验证假设 → 主 agent 用代码/官方文档/实机逐条核验 → 采纳建议或选择性移植，不盲目合并 → 记录采纳/拒绝原因。冲突以源码、官方版本页、服务端回读和用户已定决策为准。代理不能把推测写成通过。

## 6. 自我迭代闭环

```text
游玩/真机证据
 → 复现步骤、版本、预期/实际
 → 分类：规则/可用性/性能/兼容/美术/存档
 → 定最小根因和责任边界（Gearfort / GTM / MC / 依赖）
 → 写可机器判断或可盲测验收标准
 → 只选一个垂直切片修复
 → 纯 Java + Forge/服务端/客户端分层验证
 → 对照 TPS、重复物品、丢物、完成率、玩家完成时间
 → 更新 MODULE、ROADMAP、MR 证据与已知问题
 → 试玩复核，继续/回退/拆分
```

### 反馈指标

- **闭环完成率**：生产订单到真实产物入库成功数 / 总订单数。
- **物品守恒**：来源提取、居民携带、机器消耗/输出、仓储变化逐事务对账；不平立即失败。
- **居民有效劳动率**：推进工作 ticks / 在线 ticks；按缺料、路径、排班区分阻塞。
- **玩家介入负担**：每条生产链需人工搬运或重复点击次数。
- **性能**：50/100 居民下 server tick cost、路径重算、ItemEntity 数和库存扫描量；设预算后优化。
- **可理解性**：盲测玩家解释“为什么停工”；解释错就先改善状态反馈。

### 迭代纪律

- 一轮只改一个主要玩法假设，附带少量必要修复。
- 先修状态真相和确定性错误，再调数值，再加新内容。
- 规则改动写迁移策略；不可逆世界改动必须有备份、回滚和旧存档试验。
- 测真实边界：玩家/居民争抢、部分插入成功、区块卸载、存档重载、机器阻塞；不写只复述实现的测试。
- 复盘明确玩家变化、证据、下一轮唯一目标。

## 7. 发布与许可

整合包 lock 记录 mod ID、版本、loader、side、来源、依赖、SHA-256、许可和用途。2D 资产逐项登记。每版保存 changelog、兼容性、存档迁移、回滚方式和 L0–L3 证据；无许可记录的 JAR/图片不得进发行包。
