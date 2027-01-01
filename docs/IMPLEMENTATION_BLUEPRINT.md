# Gearfort 实现蓝图（AI/协作者交接规格）

> 本文是给实现者的工程契约。需求讨论与完整 DF 盘点见 [`DF_FEATURE_PORTING_DRAFT.md`](DF_FEATURE_PORTING_DRAFT.md)；迭代规则见 [`DEVELOPMENT_PLAYBOOK.md`](DEVELOPMENT_PLAYBOOK.md)。
>
> **实现状态提醒：** 当前代码是 M2 骨架。本文的数据类型、状态机和路径是实现目标，不代表仓库里已经存在对应类或可玩行为。每个任务开始前必须重新核对源码和当前 `git status`。

## 1. 项目目标与不变量

Gearfort 是 Minecraft 1.20.1 Forge / Java 17 / GTCEu Modern 7.5.3 的据点管理模组与独立整合包。它移植 DF 的劳动组织、个体与因果叙事，同时保留 Minecraft 的真实世界和 GTM 真实机器。

### 强制不变量

1. **Minecraft server 是世界操作唯一权威**。客户端只发送有权限的命令、显示服务端状态。
2. **真实 `BlockState`、真实 `ItemStack`、真实容器/实体背包、真实 GTM Machine/RecipeLogic 各自是事实来源**。Gearfort 不另造一份可消费物品或加工结果。
3. **Gearfort 模拟纯数据**。`com.gearfort.sim` 不得引用 Minecraft、Forge、GTM、LDLib、KubeJS 类型。
4. **物品转移必须通过实际抽取/放入/实体拾取验证数量**。库存索引、订单目标和 reservation 不是物品。
5. **每个世界目标同时只允许一个有效 reservation**；过期 reservation 可回收，但释放前重新核验现实状态。
6. **未加载区块不强制加载**。依赖实体或方块的任务暂停；重载后 reconcile。
7. **玩家建造的机器/管线是玩家设计**。产线保护模式下居民只使用明确登记的 I/O 端点，不拆/放/配置线路，不向机器内部越权塞料。
8. **MC 水/岩浆物理不被改写**；GTM mB 管网和世界流体不能互相静默重复记账。
9. 任何功能必须有服务端可回读状态、失败原因、权限判定、存档版本处理和对应验收。

## 2. 系统责任图

```text
玩家 RTS / 第一人称
  └─ 发出 command（指定、授权、设目标库存、管理区域）
       ↓ 服务端权限 + 校验
Gearfort Service Layer (Minecraft 主线程)
  ├─ World Observation：方块/区块/FluidState/实体/能力快照
  ├─ Designation & Zone：工作范围、过滤、访问政策
  ├─ Job Board：挑选、reservation、优先级、阻塞、恢复
  ├─ Resident Adapter：真实 Gearfort 居民实体、导航与背包
  ├─ Inventory Adapter：容器/掉落物/居民背包/GTM 能力
  ├─ GTM Adapter：真实机器/配方运行状态/实际 I/O 能力
  ├─ Optional Actor Adapter：车万女仆等第三方 actor，只做只读/交接
  └─ Event/Chronicle：可追溯发生了什么、谁造成、为何失败
       ↕ immutable DTO / commands
com.gearfort.sim (纯 Java)
  ├─ FortressState / ResidentProfile / WorkPolicy
  ├─ Designation / ZoneSpec / StockpileRule
  ├─ JobRecord / Reservation / BlockedReason
  ├─ WorkOrder / ProductionCell / TransferRecord
  ├─ Need/Thought/Event summaries
  └─ deterministic reducers + validation
```

初期不创建专用模拟线程。世界查询、能力访问、实体导航和方块修改都在服务端主线程。纯 Java reducer 可单测，但输入必须是不可变快照。性能先用预算化 tick dispatcher、队列和事件 dirty index 管理。

## 3. 目标源码布局

新建类前先查现有类职责，避免重复造结构；实现时优先小包、明确接口。

```text
src/main/java/com/gearfort/
  entity/                 # GearfortResidentEntity、属性与实体注册
  command/                # 玩家命令入口，只做解析/权限/调用 service
  network/                # C2S 命令、S2C 快照；所有 C2S 服务端重新校验
  data/                   # SavedData、schema version、NBT codec/migration
  service/
    fortress/             # 据点创建、状态 facade、server tick dispatcher
    designation/          # 世界范围扫描/格子观察/采矿指定
    jobs/                 # job planner/dispatcher/reservation/timeout
    inventory/            # index/transfer saga/stockpile registry
    resident/             # actor adapter/navigation/work execution
    workshop/             # production order/production cell/IO dock
    gtm/                  # optional mod presence +真实 GTM machine adapter
    thirdparty/           # optional TLM/其他实体 adapter
    events/               # world facts -> Chronicle event
  world/
    cell/                 # CellKey/MC block coordinate mapping
    observation/          # block/entity/fluid snapshots; chunk-loaded gate
  client/                 # RTS screen/camera/render only
  sim/                    # 纯 Java 数据与规则；不许 MC imports
```

## 4. 基础坐标和空间模型

### `CellKey`

用户定案：一个逻辑格 = MC 2×2×2 方块；允许单方块精修。逻辑格只是空间索引/批量选择单元，不代表 DF 的楼层或相机切片。

```java
record CellKey(ResourceLocation dimension, int x, int y, int z) {}
record BlockKey(ResourceLocation dimension, int x, int y, int z) {}
```

坐标从 MC block 坐标映射到 cell 时必须使用 `Math.floorDiv(blockCoord, 2)`，负坐标不能用 `/ 2` 截断。子块偏移为 `floorMod(coord, 2)`，每个 cell 内是 8 个独立 offset。**Cell 仅作空间索引/显示/区域选择单位，绝不能压成单一 BlockState；它不要求新增世界楼层视图。**

### 区块门禁

所有对 `Level` 的观察前先确认目标 chunk 已加载且处于可 tick 状态。不要用 `getChunk` 等可能触发加载的路径作为“只读检查”。若未加载：job -> `BLOCKED_CHUNK_UNLOADED`，不推进、不销毁 reservation 的逻辑记录（reservation 可设 expiry）；chunk load 后重新核验方块/实体/路径。

## 5. 纯 Java 领域契约

实现者可以调整命名，但不可省略下面的语义。

### 状态对象

```text
FortressState
  schemaVersion, fortressId, dimension, origin, revision
  residents: Map<UUID, ResidentProfile>
  workPolicies: Map<PolicyId, WorkPolicy>
  zones: Map<ZoneId, ZoneSpec>
  designations: Map<DesignationId, Designation>
  jobs: Map<JobId, JobRecord>
  workOrders: Map<OrderId, WorkOrder>
  stockpileRules: Map<ZoneId, StockpileRule>
  inventoryIndex: Map<InventoryEndpointId, InventorySnapshot>
  reservations: Map<ResourceKey, Reservation>
  transfers: Map<TransferId, TransferRecord>
  productionCells: Map<CellId, ProductionCell>
  events: bounded event summaries / cursor
```

`InventorySnapshot` 仅是上次观测/受控写入的索引：endpoint、dimension/pos/side、item key、observed count、reserved count、lastObservedServerTick、revision、confidence。它不得被当作独立可扣除的库存。

### Job 生命周期

```text
QUEUED
  -> RESERVED
  -> TRAVELLING
  -> WORKING
  -> CARRYING (如有物品)
  -> DELIVERING
  -> COMPLETED

任意未完成态 -> BLOCKED(reason, retryAt?) -> 原状态/QUEUED（重试时重新核验）
任意未完成态 -> CANCELLED(reason)
```

记录至少有：job id/type/priority、source order/designation、目标资源 key、owner actor type+UUID、reservation id+expiry、created/updated tick、attempt count、last failure reason、expected outcome、实际 outcome refs、revision。

阻塞原因是 enum/id，不存只有本地化文本：

```text
CHUNK_UNLOADED, TARGET_CHANGED, TARGET_RESERVED, NO_TOOL, TOOL_TIER_LOW,
NO_PATH, DANGER, OUTSIDE_WORK_AREA, OUTSIDE_SCHEDULE, NO_SOURCE_STOCK,
SOURCE_CHANGED, PARTIAL_TRANSFER, DESTINATION_FULL, MACHINE_MISSING,
MACHINE_UNFORMED, MACHINE_BUSY, RECIPE_MISMATCH, NO_ENERGY, NO_FLUID,
PIPELINE_BLOCKED, PROTECTED_LINE, PERMISSION_DENIED, ACTOR_UNAVAILABLE,
UNKNOWN_RECOVERY_REQUIRED
```

UI 显示本地化文本 + 相关目标/位置/最近一次核验时间。

### Ownership 与 Reservation

- Gearfort job 的 owner 是一个 Gearfort actor UUID。
- 第三方女仆使用 adapter owner（`actorType=touhou_little_maid` + maid UUID），不是 Gearfort resident。
- Reservation key 使用规范化世界资源 key：block target、entity UUID、inventory slot/stack predicate、machine endpoint 等。
- 获取 reservation 在服务端主线程串行执行；先读 revision/现实状态，再 claim；若占用则返回现有 owner/reason。
- reservation expiry 不能自动等于成功/取消；过期重派前重新读世界和 endpoint。

## 6. 持久化、事件和恢复

### 存档

- `SavedData` 保存 Gearfort 逻辑事实、政策、job 状态、reservation、transfer saga 阶段、最后观察索引和 schema version。
- 每个 schema version 有明确 migration；未知新版本应安全拒绝/只读告警，不清空存档。
- Chunk/entity 的真实数据仍由 Minecraft 自己保存；Gearfort SavedData 不复制 BlockState 或 ItemStack 总量。
- index 是可重建缓存：保存用于离线 UI，但加载时逐 endpoint reconcile；显示 stale 标记，不能把旧数量当实时可用库存。

### Transfer saga（跨真实容器不是数据库原子事务）

不要宣称多容器/实体转移完全原子。使用显式阶段与真实回读来做到不复制、尽量不丢，并可恢复：

```text
PLANNED -> SOURCE_RESERVED -> SOURCE_EXTRACTED -> CARRIER_OWNS_STACK
        -> DESTINATION_INSERTED(partialCount) -> COMPLETED
```

- 每步记录 `transferId`、source/destination、item identity/NBT/count、已观察数量、actor、阶段、revision。
- `extractItem(..., simulate=true)` 只用于计划；执行后要看实际返回 ItemStack。
- 目的端插入要保留 `insertItem` 返回的 remainder；仅已插入部分算 delivered，余量留在 carrier 或建立后续 transfer。
- 若服务器在真实抽取和持久化 saga 更新之间崩溃，恢复必须 reconcile source、carrier、destination；无法证明时转 `UNKNOWN_RECOVERY_REQUIRED` 并冻结自动重试，绝不盲目再生成一份。
- GTM machine input/output 通过其 capability/RecipeLogic 实际状态核验；加工中物品不能再作为箱库存提供。

### Chronicle event

领域事件只记录事实与引用，不把 UI 文本当事件真相。基础字段：event id/type/server tick/world time/fortress id/actor refs/target refs/cause/observed before+after/related job or transfer/revision. 初期 bounded ring + 关键事件持久化；大历史可后续做分档存档。

## 7. World Mutation / Mining 适配器

### 指定与过滤

- Designation 可用任意 3D box + include/exclude block tags + 单块 refine override；保留来源玩家、revision、active flag。
- 原版/GTM 方块注册表是资源来源。一个 cell 多种材料就多种显示标签；只要 8 个子块任一是矿就显示含矿，实际任务仍是 BlockKey 级。
- 玩家 BreakEvent 在服务端按用户规则阻止矿石与天然石 tag；圆石和建筑方块不拦。需要 tag 清单和测试矩阵。
- block tag 的天然石判别不可仅按 `instanceof StoneBlock` 猜；用数据标签，明确可由 pack/datapack 扩展。

### Miner job 执行

1. planner 只从已加载 chunk 的 designation 目标枚举，分批处理，不全图扫描。
2. 目标必须是矿石/天然石允许 tag，工具等级满足规则，路径/工作区/排班/危险校验通过。
3. claim BlockKey reservation；执行前再查 BlockState 与 tool。
4. 服务端执行真实 break/drop 流程；需要一个最小 spike 选择 Forge 1.20.1 正确的 loot context/破坏 API，确保 Fortune/Silk Touch/模组 loot table 与真实掉落一致且不触发双掉落。
5. 方块变化成功后读取真实世界结果，再完成 mining job；掉落实体或落点物品是下一条 hauling job 的现实输入。
6. 失败/区块卸载/目标被玩家改动：不掉物；释放或保留 claim 按 reconciliation 结果处理。

禁止通过“计算 loot 后 destroyBlock 又让原版掉一次”双发。也禁止单纯调用 `setBlock(air)` 后另复制一次 drops，除非被真实 loot 回读测试证明安全。

### 工具

工具耐久不扣是用户定案。先做接口 `MiningToolProfile`：tier、speed multiplier、source item identity、optional durability policy=false。Tinkers adapter 独立 optional module；不能让纯 Java sim import TConstruct。玩家 tool 与居民 tool 语义分开。

## 8. Resident Actor 与调度

### 实体边界

- `GearfortResidentEntity` 是世界中的持久实体；Profile 由 UUID 索引，实体 NBT 只保存必要恢复引用/短期执行态。
- 每个服务器 tick 不做复杂规划。建议初期 dispatcher：实体移动由 MC tick；危险/目标验证约 5 ticks；job dispatch 每 10–20 ticks；需求每 100 ticks；房间/库存索引由事件 dirty 更新。
- 一名居民同一时刻一个主 job，可有轻量辅助/被动行为；被需求/警报抢占时记录暂停原因并保留/释放 reservation 策略。
- 寻路初期使用 MC Navigation，但 job planner 负责目标站位、路径失败冷却和局部重试；不先写全自研寻路。

### Scheduling

`WorkPolicy` 至少包括：allowed labor ids、优先级、允许区域、schedule periods、危险阈值、工具要求、是否可协助、最大 carry count/stack policy。Policy 是数据；客户端 UI command 由服务端验证授权。

### 居民需求

首批 need 只做食物、睡眠、安全、休息/社交其一组最小闭环。每次行为由 event 驱动：need threshold → job request → 实际寻路/摄取/休息 → 观察结果 → thought/event。不能定时扣数字然后无对应行为。

## 9. Stockpile、物品观察与 Hauling

### Endpoint 抽象

```text
InventoryEndpoint
  id, type (BLOCK_ENTITY / RESIDENT / ITEM_ENTITY / GTM_MACHINE)
  dimension, position/entityUuid, capability side/handler key
  owner policy, filters, lastObservedTick, indexRevision
```

实际 ItemHandler 可能不暴露可稳定的 slot identity，adapter 需把 handler fingerprint + slot + item predicate 当短期 source token；执行前重新 simulate/extract 核验。

### Stockpile / Zone 规则

- ZoneSpec 定义 2×2×2 cell selection、单块 refine、owner/access、优先级、允许/拒绝 item tags、容量策略、用途（storage/IO input/IO output/work/home/meeting）。
- MVP 用箱子/兼容 `IItemHandler` 做真实 endpoint；地面 stockpile 的 ItemEntity 也可作为来源，但要处理 entity merge/pickup/despawn。
- 不周期扫描整个据点；区块加载时局部 scan 一次，之后由受控 transfer、容器变化 hooks、ItemEntity spawn/merge/pickup 和 chunk unload 维护 dirty index。若模组容器无法挂钩，标记 stale 并对小范围/按需读回。

### Haul 流程

```text
需求端提出 Need(item predicate, count, destination)
 -> 按 policy/路径/优先级选真实来源
 -> reservation
 -> actor 走到 source
 -> 实际 extract / 拾取
 -> carrier 持有真实 stack（持久化或实体背包）
 -> 走到 destination
 -> 实际 insert / 放置
 -> 记录实际 delivered count / remainder
```

MVP 限定箱子→居民→箱子和掉落实体→居民→箱子。不要一开始做分堆、多居民协同、矿车和跨维度网络。

## 10. GTM 真实机器 / 产线单元 / 管道

### `ProductionCell`

```text
ProductionCell
  cellId, fortressId, revision
  controllerRefs: list<BlockKey>       # world positions only, not machine copy
  recipeSelector: registered GTM recipe id or output target policy
  inputDockEndpoints, outputDockEndpoints
  protectionMode: RESIDENT_IO_ONLY | RESIDENT_DIRECT_MACHINE_IO | MANUAL_ONLY
  autoNetworkPolicy: observe endpoints; never emulate in-pipe inventory
  input/output filters, target stock rules, priority, active flag
```

- 用户操作：RTS 指定生产单元/Docks/policies，第一人称实际放机器/连接 GTM item/fluid pipes、装 Covers、配机器。默认 Gearfort 不挖/放/改线。
- `RESIDENT_IO_ONLY`：居民只能进出 Dock；内部机器和线路由玩家/GTM 控制。
- `RESIDENT_DIRECT_MACHINE_IO`：仅明确允许的单方块端点可供料/取货；必须检查真实能力的 simulate/execute 差异。
- Steam 可先用居民到机器或 Dock 的模式；GTM 蒸汽机自动物流能力按真实版本验证，不猜。
- GTM LV+ Conveyor/Pump/Robot Arm/pipe network 是玩家自动化；Gearfort 读取 Dock/机器真实状态，不能假装搬运过管道中的 stack。

### 订单

```text
WorkOrder = desired output stock policy + allowed recipe/machine constraints + priority + pause/stop conditions
```

订单 planner 读实际储物 endpoint、预留量、GTM recipe/机器状态。缺料生成 haul job；保护单元且无可达 Dock 时阻塞。GT recipe 真正执行由 GTM RecipeLogic；Gearfort 只能读状态/故障原因/输入输出变化。recipe 注册由 GTM/KubeJS/datapack，不做 runtime recipe clone。

### I/O Dock

MVP 用真实箱子/可容器 block entity。Dock 有用途和 filter；输入 Dock 可以由居民供料和玩家管线读取，输出 Dock 可由管线写入、居民搬出。一个 Dock endpoint 每个物品 transfer 只由一个 actor/network 负责。UI 必须显示 endpoint owner 模式，避免 Gearfort resident 和 GTM cover 同时搬同一方向。

## 11. 第三方女仆 Actor Adapter（optional）

- 不能要求基础 `gearfort` 在没有车万女仆时加载类；用 `ModList` gate + 独立 optional source/module 或 reflection-safe adapter。
- 女仆自己的任务、背包、主人、好感、进食、移动由 Touhou Little Maid 控制。Gearfort 不给女仆再发一份采矿/搬运任务。
- Farm/Fishing/Shears 的工作区必须与 Gearfort job target 做互斥登记；若 TLM API 无法提供可靠 reservation，女仆区域完全独立，Gearfort 不在里面排同类 job。
- 女仆物资由真实女仆背包 -> 显式真实箱子交接；Gearfort 只观察箱子当前实际数量。禁止根据“女仆应该收了几件”推算库存。
- 先作为 pack optional profile 集成，不改基础 `pack/manifest.json` 的必装 mods；准入要锁版本/许可/side/依赖/hash 与 GTM compatibility。

## 12. 客户端 RTS / 网络协议

### 命令形状

C2S 只发送意图与标识，不信任客户端的世界状态、数量和权限：

```text
CreateDesignation(box, filters, expectedFortressRevision)
SetWorkPolicy(policyId, changes, expectedRevision)
CreateWorkOrder(productionCellId, outputRule, expectedRevision)
SetProductionProtection(cellId, mode, expectedRevision)
CancelJob(jobId, expectedRevision)
```

服务端检查：玩家身份/据点 access、dimension、目标区块加载、范围上限、实体/端点归属、当前 revision、模组 presence、真实 capability。拒绝时返回结构化 reason + 新 revision。

### UI 快照

S2C snapshot 只发送需要显示的 DTO：resident summary、zone bounds、job status/reason、inventory observed values+stale flag、production cell state。避免每 tick 同步完整 inventory/Level；changed revision 才推送。

## 13. 低层验收矩阵

### L0/L1（纯 Java + 工程）

- 坐标：正/负坐标 cell map roundtrip；八子块枚举不漏不重。
- Job state：所有允许/拒绝转移；reservation timeout/renew/reconcile。
- Inventory saga：full insert、partial insert、empty extract、changed source、remainder、未知恢复。
- 多人命令 revision stale 拒绝；无权限命令不改 state。
- NBT schema migration、损坏/未知版本的保守恢复。

### L2（隔离 Forge server/client）

- 两居民争同一方块只一份掉落；玩家并发试挖由规则阻止或先完成后居民取消。
- 未加载区块不加载；加载后目标改变则取消且不掉物。
- Fortune/Silk Touch/模组矿掉落只调用一次正确 loot path。
- ItemEntity merge/despawn/pickup 与箱子满/部分插入后物品总量可核对。
- 居民、chunk、server restart 中断在 transfer 每个阶段后能 reconcile。
- GTM machine missing/unformed/no power/no recipe/output full 显示正确原因；Gearfort 不发模拟产物。
- GTM pipeline connected/disconnected/filter mismatch/stock threshold stop；居民只碰 dock。
- optional TLM absent 时 base profile 正常启动；present 时女仆任务工作、Gearfort 不重复 job，真实交接入库。

### 性能

- 基准人口 7/25/50；每步记录 tick time、每 tick job candidates、block lookups、path attempts、inventory endpoint observations、ItemEntity 数。
- 禁止每 tick 全据点扫描；job scheduler 必须有每 tick work budget 和 cursor。

## 14. 分派给其他 AI 的工作卡

每张卡由主会话给一个实现者；一个任务只编辑声明的文件集合。实现者遇到 API 事实不确定，先做可复现 spike/引用本地 jar 源码，不可凭印象直接大面积实现。

### CARD-01：CellKey 与 2×2×2 坐标

- **输入**：本文 §4；Minecraft 1.20.1 坐标。
- **可改文件**：`src/main/java/com/gearfort/world/cell/**`、对应纯 Java tests。
- **实现**：`CellKey`/`BlockKey` 转换、8 子块枚举、负坐标正确性、范围框迭代 API。
- **不要做**：扫描 Level、渲染 RTS、保存世界数据。
- **验收**：所有整数 block 坐标 floor mapping roundtrip；相邻区块和负边界测试通过；sim 无 MC import。

### CARD-02：Job/Reservation 纯 Java reducer

- **输入**：本文 §5；DF feature draft §4A。
- **可改文件**：`sim/job/**` 或现有 `sim/JobOrder.java` 的小范围演进、纯 Java tests。
- **实现**：状态转移、blocked reason、reservation ownership/expiry/reconcile token、revision。
- **不要做**：Forge Entity/Level、物品 Capability、scheduler 世界查找。
- **验收**：非法状态转移拒绝；同资源只一个 owner；expiry 后只有重新校验才可重新 claim。

### CARD-03：SavedData schema 与事件恢复

- **输入**：本文 §6。
- **可改文件**：`data/**`，除非先经主会话同意不改 sim 领域 API。
- **实现**：codec schema version、migration hook、未知版本保守处理、transfer phase 持久化。
- **不要做**：真实抽取/插入、居民任务 AI。
- **验收**：roundtrip、旧 schema fixture、坏数据/未知版本不清档；日志可解释。

### CARD-04：Designation + 世界方块观察

- **输入**：本文 §4/§7；已有 mining policy。
- **可改文件**：`service/designation/**`、`world/observation/**`、对应 server tests。
- **实现**：tag 过滤、box/refine、loaded-chunk gate、dirty cell observation；只生成候选目标，不直接掉落。
- **不要做**：开采 loot、库存结算、RTS camera。
- **验收**：负坐标、8 block 聚合、混合矿物、未加载 chunk 不触发 load、tag 可 datapack 扩展。

### CARD-05：Player BreakPolicy

- **输入**：本文 §7；矿石/天然石禁手挖，cobblestone 可挖。
- **可改文件**：Forge event subscriber 与数据 tags。
- **实现**：服务端取消玩家对 policy tags 的 BreakEvent；权限/creative policy 明确。
- **不要做**：取消所有石方块、影响机器 break path。
- **验收**：原版矿、deepslate ore、GTM ore、天然石被挡；cobblestone/building block 正常；dedicated server 无 client class 引用。

### CARD-06：Mining loot spike（先验证后实现）

- **输入**：本文 §7；Forge 1.20.1 / GTM 7.5.3 本地依赖。
- **可改文件**：`tools/` spike 或隔离 test harness；正式实现需单独批准。
- **实现**：找出服务端正确执行一次方块破坏并应用 loot context/fortune/silk touch/GT drops 的 API 路径。
- **不要做**：同时 `destroyBlock` 与手工 spawn drops；不要触碰主线代码直到有证据。
- **交付**：API 依据、最小代码、原版石/煤矿/GTM ore 各一条测试、掉落计数证明。

### CARD-07：InventoryEndpoint + Transfer saga

- **输入**：本文 §6/§9。
- **可改文件**：`service/inventory/**` 与领域 DTO；勿改 Mining event。
- **实现**：Handler endpoint wrapper、模拟/执行插入、partial remainder、transfer phase、stale index。
- **不要做**：虚拟物品库存；跨 endpoint 声称 DB 原子。
- **验收**：部分插入/来源变化/容器满/重启恢复无复制，不能证明时冻结并告警。

### CARD-08：Resident Entity 与执行框架

- **输入**：本文 §8；Architecture 纯 Java 边界。
- **可改文件**：`entity/**`、`service/resident/**`、entity registration。
- **实现**：持久 UUID/Profile ref、job claim/heartbeat、MC Navigation、工作 tick budget；先做可站定/移动/取消的测试行为。
- **不要做**：完整 need/social/RTS UI、直接扣 Gearfort 虚拟库存。
- **验收**：重启后实体身份稳定；服务端 authoritative；chunk unload 暂停；dimension/权限校验。

### CARD-09：Hauling MVP

- **输入**：本文 §9；依赖 CARD-07/08。
- **可改文件**：`service/jobs/hauling/**`。
- **实现**：箱子↔居民、掉落物→居民→箱子；reservation、导航、真实 stack、blocked reason。
- **不要做**：管道网络、女仆 inventory、工作订单生产计划。
- **验收**：来源提取后携带真实物；目标满 partial recovery；并发不丢不复制；chunk unload 可继续。

### CARD-10：GTM machine adapter discovery

- **输入**：本文 §10；GTM 7.5.3 本地 jar/官方 docs。
- **可改文件**：`service/gtm/**`、compileOnly API adapter。
- **实现**：optional presence、机器位置/RecipeType/状态/能力快照；不要写供料动作。
- **不要做**：复制 RecipeLogic、模拟 EU/加工、手动发产物。
- **验收**：无 GTM 或 machine absent 安全返回；未成型/停机/真实 recipe 状态可读；没有 classloading crash。

### CARD-11：ProductionCell + I/O Dock order planner

- **输入**：本文 §10；依赖 CARD-07/10。
- **可改文件**：`sim/workshop/**` + `service/workshop/**`。
- **实现**：受保护产线/端点登记/desired stock rule/停机原因；居民只对 Dock 生成 haul jobs。
- **不要做**：修改管道、runtime 注册 GT recipe、虚构 output。
- **验收**：保护模式不给机器内部 job；缺料/机器停机/输出满反馈准确；目标库存达标后停止再供料。

### CARD-12：Optional Touhou Little Maid integration

- **输入**：本文 §11；TLM 1.5.3 Forge 1.20.1 API/license。
- **可改文件**：独立 optional adapter package/profile/metadata。
- **实现**：presence gate、maid identity read-only、工作区互斥（若 API 支持）、指定箱交接观察。
- **不要做**：修改 TLM entity/task、把女仆注册成 Gearfort Resident、搬运其背包物品但无真实交互。
- **验收**：无 TLM base profile 加载；有 TLM 工作不会有 Gearfort 重复目标；物资仅按实际容器变化入索引。

### CARD-13：网络命令与权限

- **输入**：本文 §12；Gearfort authority model。
- **可改文件**：`network/**`、service permission facade。
- **实现**：单条 command 的 C2S/S2C DTO、server validation、revision check、拒绝 reason。
- **不要做**：客户端写 SavedData/直接 setBlock。
- **验收**：过期 revision、跨维度、无权玩家、超大选区被服务端拒绝并说明。

### CARD-14：三视角入口与 RTS Building 叠加 UI spike

- **输入**：本文 §4、§20、§25；RTS Building Forge 锁定 jar/documentation。
- **可改文件**：`client/**` 与只读 S2C DTO。
- **实现**：First Person 走 MC 默认；RTS 走 RTS Building 原相机；Observer 走 MC spectator mode；Gearfort 增加模式入口/权限说明、top summary/角落入口和 DF 大窗口，不能自己渲染固定楼层或切片视图。
- **不要做**：新建相机、替换 G/滚轮/相机输入、做自有楼层剖切、画复制 minimap/楼层控件、把 Range Hiding 当真实删除、让 spectator 绕过服务端权限。
- **验收**：三模式切换和 return roundtrip；RTS Building G/射线/垂直相机控制不冲突；Observer 暂存/恢复 player game mode 有权限/安全测试；Gearfort window Esc 只关窗口；dedicated server 不加载 client class。

### CARD-15：DF needs + thought event vertical slice

- **输入**：本文 §8/§13；已有 Resident Profile。
- **可改文件**：`sim/needs/**`、`sim/events/**` 与纯 Java tests。
- **实现**：只选一个 need（睡眠或食物）做阈值→行动意图→结果 event→thought；后续再扩充。
- **不要做**：一次性实现所有 DF needs/memories/personality。
- **验收**：相同输入 deterministic；未满足原因可追溯 event；无 Minecraft imports。

## 15. 协作者任务交接格式

复制此模板填写，不要只给“请实现某系统”：

```text
任务 ID / 标题：
目标玩家闭环：
背景和用户定案：链接 IMPLEMENTATION_BLUEPRINT.md 的章节
前置任务与依赖 SHA：
允许修改的文件/目录：
禁止修改：
服务端权威/现实状态来源：
输入与输出 DTO：
状态机/失败原因：
线程/区块/权限约束：
验收命令与预期证据：
回滚方式：
交付内容：变更文件、关键决策、未解决假设、测试结果、提交 SHA
```

## 16. AI 实现者开始任务前必须阅读

1. `README.md`：产品目标/当前成熟度。
2. 本文：实现契约与自己的 CARD。
3. `docs/ARCHITECTURE.md`：领域层/Forge 边界。
4. `MODULE.md`：当前主切片/阻塞/验收等级。
5. 目标类与调用点；运行 `git status -sb`、`git log -3 --oneline`，不能假设此前会话未改文件。
6. 若接模组 API：查本地 jar/官方对应版本源码和 mods.toml side/依赖，写出证据，不按新版本 API 猜。

## 17. PR/提交完成定义

一个协作者任务完成必须同时提供：

- 清晰的功能边界和未做项；
- 代码/文档落在允许文件范围；
- L0/L1 测试日志；需世界行为的任务有 L2 真机回读/录屏或结构化证据；
- 所有物品/方块/任务权威和恢复边界说明；
- 未验证 API、性能与兼容性假设单独列出；
- 不包含二进制 mod jar/玩家存档/密钥/运行环境；
- 代码格式通过 `git diff --check`；
- 更新该系统文档与路线图成熟度，不把编译通过说成已可玩。

## 18. GTM 科技、生产结构与社会立法共同演进

Gearfort 的科技阶段不能只是一串电压解锁。每个阶段都应改变**谁做工作、工作在哪里发生、资源如何流动、社会规则如何保护/限制生产**。但游戏法规不能伪造/替代 GTM 的配方、电力与真实机器结果。

### 阶段演进模型

| 阶段 | 生产结构演化 | 居民/社会角色变化 | 可出现的立法议题（候选） |
|---|---|---|---|
| Steam 开拓 | 家庭/手工工坊、锅炉、蒸汽单机；居民跨仓搬料，Dock 是主要边界 | 矿工、搬运、工匠、炉工；工会/记账员开始出现 | 工时与轮班、工伤照护、公共仓库/私产、工匠行会、粮食储备 |
| LV | GTM Covers/管道开始自动供料，局部生产单元；居民服务 I/O Dock | 物流岗位减少/转向维护、采矿和建筑；机械师/线路技师出现 | 机器所有权、自动化岗位转训、停机安全、管线/厂房访问权限 |
| MV–HV | 多机器产线、过滤/精确供料、集中仓储；物流网络与生产区分化 | 订单经理、维护组、品质检验、专职安保；工作详细分组 | 自动化收益分配、危险工种补偿、环境/噪声/火灾规范、工艺知识/专利 |
| EV–IV | 多方块与连续流程、化学/热/高压风险；跨区物流与研究协作 | 工程师、研究者、医护、法规/审计岗位；出现专业组织与职业迁移 | 压力容器/高危流体许可、排放处理、研究伦理、战争工业动员规则 |
| LuV–UV | 高密度自动化、精密与并行产线；人工物流只保留 Dock/例外处理 | 居民从搬运转向规划、维护、科研、教育、文化与治理 | 自动化社会保障、劳动参与/休闲权、能源/资源配额、研究成果公有/私有 |
| UHV / 后期 | 超大型真实 GTM 工厂仍由 GTM ticking；Gearfort 管辖区级生产目标、物流瓶颈与文明治理 | 管理者只处理异常、战略物流、研究/外交/危机；居民群体工作可分层模拟 | 跨据点协调、资源/污染/军事总量预算、自治权限、文明级紧急法令 |

阶段表是系统内容框架，不是机械硬门槛清单。真实科技进度应由玩家实际建造/使用 GTM 机器、产线与能源设施证明。Gearfort 读取 GTM registry/机器能力/实际状态；不另造“假 GTM 升级”。法律可以要求许可、预算或人员配置，但不能把不存在的配方/机器假装解锁。

### 法律与政策数据模型

法律作为有版本、有提出者、有范围、有生效时间的据点/文明策略，不是散落在 UI 的布尔开关：

```text
LawRecord
  lawId, version, scope (FORTRESS / REGION / CIVILIZATION)
  status (PROPOSED / DEBATING / RATIFIED / SUSPENDED / REPEALED)
  proposerRefs, sponsors, effectiveAt, expiry/renewalRule
  affectedLaborTags, zones, productionCellTags, tradeCategories
  policyEffects (permissions, quotas, schedules, required safety jobs, tax/benefit)
  exceptions, appealRule, evidenceEventIds, revision
```

- **议题出现**：GTM tech milestone、事故、居民需求/冲突、人口/自动化比例、组织 petition、贸易/战争事件触发提案；触发本身要写 Chronicle。
- **玩家治理**：玩家查看影响预览、辩论/征询相关居民/公会/组织、表决/批准；法律生效可以有过渡期和准备任务。
- **执行**：law policy 进入统一 WorkPolicy/AccessPolicy/WorkOrder planner；如要求防护罩、备件、医护/训练，则生成实际 job，不直接给数值加成。
- **冲突**：法律冲突用优先级、范围和生效时间解决；任何 job blocked reason 要能指出违反哪条 law、可用豁免或申诉路径。
- **后果**：合规/违规事件、支持/反对情绪、生产效率/安全变化有真实来源事件，不做每 tick 随机扣声望。
- **多玩家**：只有 governance permission 能提出/批准/暂停/废除；命令 revision stale 时拒绝并显示当前法规版本。

立法是 GTO 时代与 DF 社会玩法的连接层：每当自动化替代一种劳动，不是简单删除岗位，而是产生培训、工会、收益分配、安全与身份变化的治理决策。

### 生产组织结构

统一使用 `ProductionCell`、真实 GTM machine refs、Input/Output Dock、`WorkOrder` 和 `LawPolicy`：

```text
家庭/手工站点
 → Steam 机器工坊（居民直供或 Dock）
 → LV 单元（玩家接 Conveyor/Item Pipe，居民只服务 Dock）
 → 中高压多工位网络（GTM RecipeLogic + GTM Pipe/Cover）
 → 自动化生产园区（区域订单 + 异常队列 + 审计/法规政策）
```

- `ProductionCell` 描述世界中的实体，不复制机器或管线内容。
- `ProductionDistrict` 是多个 ProductionCell/Stockpile/transport endpoint 的组织关系，可有预算、负责人和法规范围；不是一台虚拟合成器。
- Gearfort WorkOrder 可引用 GTM recipe ID、真实机器类型/位置、目标库存和限制；机器缺电/配方不匹配/输出满来自真实 GTM adapter。
- 居民物流只发生在真实容器/居民背包/Dock；管道货物由 GTM 自己转移，Gearfort 只观察入口/出口和机器变化。
- 工业副产品、废料和资源保留量作为真实 ItemStack/FluidStack 的 policy，不由抽象产线悄悄删掉。

## 19. 后期模拟降阶（Detail → District）

后期“简化模拟”是对 AI 决策、UI 呈现、事件频率和远距居民社会更新降阶，不是生成假物品或假 GTM 产物。用户已定居民必须对应稳定持久实体、真实机器加工；因此降阶必须保留每个 Resident UUID/Profile 和每台 Machine world reference。

### 三种运行精度

| 精度 | 使用场景 | 居民/工作 | 生产/物品 | 物化规则 |
|---|---|---|---|---|
| **Detail** | 玩家所在已加载区域/近距离交互 | MC 实体导航、完整 job 状态机、实时 needs/危险 | 真实掉落/容器/GT machines ticking；逐次 transfer saga | 当前常规默认 |
| **Settlement** | 已加载据点但玩家远离的非交互区域 | 实体可仍存在；降低规划频率，按工作组批量选候选；重要事件/危险仍精确 | 真实 GTM/MC 继续按各自 tick；Gearfort 低频观察 endpoint，不虚拟加工 | 进入区块/成为交互目标时恢复 Detail，并刷新观察索引 |
| **District Summary** | 后期地图总览/世界生成阶段/明确退休要塞 | 只压缩 UI 与统计，居民档案逐人保留；离线行动若未获用户明确规则则暂停 | 绝不计入真实 GTM 产出；存货只从已观察的真实 endpoint 汇总并标 stale | 玩家打开/加载该区后展开每个实体/endpoint 并 reconcile |

### 约束

1. 未加载区块中的真实 GTM 机器按 Minecraft/GTM 原规则停 tick；Gearfort 不补算停机期间产量。
2. 未加载居民不执行需要实际导航/方块操作的工作；若未来增加抽象生活/外交/人口变化，必须是单独的 world-level event simulator，不能完成真实 Block/Inventory/GTM Job。
3. District Summary 可用 `ResidentGroupSnapshot`（职业/技能分布/需求分位/任务队列统计）作 UI 聚合，但每名居民的 UUID、关系和记忆仍可单独查询。
4. 汇总数据存 `sourceRevision + observedAt + confidence`；不允许把过期库存呈现为精确实时数。
5. Detail 恢复先 reconcile：entity alive/position、chunk loaded、job owner/reservation、容器 ItemStack、机器 RecipeLogic；无法证明的 transfer 进入冻结恢复。
6. 后期性能优化优先降低决策频率/批量规划、索引 dirty 更新、记录压缩与 UI aggregation；不优先减少可玩居民身份或改写 GTM 物理。

### 退休据点模式

退休/废弃允许设定居民迁出、建筑留存与历史继续，但实时 GTM 生产只在 Minecraft 世界实际 ticking 时发生。若玩家选择彻底废弃且区域卸载，生产停止；重返时按真实方块/库存/机器状态恢复，不做离线收益补发。

## 20. UI 信息架构与交互评审门

UI 是系统可玩的前置条件。统一像素组件、三击深度、窗口版式、色板和仓储 provider 规范见 [`UI_VISUAL_SPEC.md`](UI_VISUAL_SPEC.md)。每个领域切片必须有最小可读 UI/反馈，不能先堆数据系统最后再补大面板。所有 UI 显示服务端真相、状态新鲜度与失败原因。

### 顶层界面结构

1. **World View（第一人称/正常视角）**：观察/操作真实 MC 世界、机器、居民、I/O Dock；轻量 HUD 显示当前选中对象、任务状态、保护模式。
2. **Mayor View（RTS）**：使用整合包的 Forge 1.20.1 `RTS Building: Build From Above` 原生 2.5D 斜俯视/相机视角进行规划和建造。Gearfort 不实现固定单层切片、剖面渲染或另一套自由相机。
3. **Observer View（Minecraft 观察者模式）**：提供原版 spectator mode 作为可选只读观察视角，用于自由穿行/查看同一 Minecraft 世界；进入前保存玩家原游戏模式，退出/切换时恢复。观察者身份不能绕过 Gearfort 玩家权限、真实破坏/容器/工作命令校验。
4. **RTS Building 控件所有权**：使用 RTS Building 提供的相机、平移/旋转/缩放、垂直移动、世界射线和 Range Hiding。Gearfort 不注册第二套 RTS camera、不覆盖其 G/鼠标/滚轮/WASD/高度键，也不把自身 UI 伪装成其内部 topbar 工具，除非上游提供并验证公开 extension API。
5. **Gearfort 角落功能按钮**：在 RTS Building 世界画面之上以小型 HUD 按钮打开居民、工作、区域/Designations、库存、工坊、警报、纪事/治理窗口；关闭后返回 RTS Building 原生 RTS 状态。按钮使用 Gearfort 独立 keybind/明确点击区域；不要假设能把按钮注入 RTS Building 私有工具栏。
6. **顶部要塞状态条**：Gearfort 在不遮住 RTS Building 自有 topbar/模式按钮的预留区域显示人口/心情/食物/当前阻塞等摘要；具体 anchoring 需按锁定的 RTS Building 1.20.1 jar 截图实测。若没有安全空位，缩成靠下的窄信息条，不盖/移动上游控件。
7. **DF 式大型管理窗口**：具体项目打开后可占据大部分视口，参考 DF：一级全局页签、二级子页签、左侧劳动/对象分类、右侧高密度居民/任务列表、底部快捷键提示。窗口保留 RTS Building 画面边缘上下文，并将其 minimap/模式控件区域排除在 Gearfort 覆盖之外。Esc/关闭返回 RTS Building 原视角。
8. **Inspector（上下文检查器）**：选中居民/Job/容器/房间/GTM machine 后才出现；可停靠或折叠，展示详情/原因/可执行操作。
9. **Chronicle / Reports 与 Governance**：纪事关系图/事件报告、法律提案/影响预览/表决等从 Gearfort 角落按钮打开为 DF 式独立大窗口，不挤进常驻 HUD。

这些是信息架构，不要求所有面板同时铺满屏幕。RTS 模式视觉层级：MC 世界实景第一、RTS Building 原生镜头/模式控件不被遮挡、顶部概况第二、Gearfort 角落入口第三、被主动打开的 DF 式管理窗口第四。第一人称/Observer 模式只显示相应轻量 HUD，不强制渲染 RTS 窗口。任何功能窗口可关闭/返回且不丢未提交编辑；关闭后原视角/玩家模式/选中上下文恢复。Gearfort 不自行改 RTS 相机，也不以 Observer mode 绕过权限。

### 核心交互循环

```text
选择 First Person / RTS Building / Minecraft Observer 之一观察同一 MC 世界
 → 点击角落小按钮打开对应 DF 风格功能窗口（或点击顶部指标进入筛选）
 → 选择列表项目/地图实体/范围
 → Inspector 显示事实/新鲜度/可执行动作
 → 操作进入 Preview（范围、玩家权限、资源花费、受影响任务）
 → Confirm/Cancel
 → 服务端校验 revision/权限/现实状态
 → 回传成功或结构化拒绝原因
 → UI 更新状态/事件链接/undo（仅适用操作）
```

### 关键设计规则

- **相机单一所有者**：RTS 模式相机/鼠标/键盘/Range Hiding 由 RTS Building 控制；第一人称相机由 Minecraft 控制；Observer 相机由 Minecraft spectator 控制。Gearfort 不实现/切换自有楼层剖切相机。
- **实景 overlay**：只在宿主可见世界上叠加选区、工作、禁区、危险和生产单元边界；颜色不是唯一编码，使用形状/图标/文字。
- **RTS 世界优先**：角落只放小按钮，没打开功能不能遮住建筑/居民；顶部短摘要，不放长日志。
- **DF 式功能窗口**：打开后用列表密度承载居民、Job、库存、订单等内容；排序/过滤/分页直接可见；保留快捷键和键盘焦点；地图仍能看见一部分。
- **顶部概况可下钻**：人口、食物、警报、停工等指标点击后打开带对应过滤器的窗口，而非跳转到不相关全局页面。
- **角落导航分组稳定**：据点（居民/区域/房间/库存）、生产（订单/工坊）、安全（警报/军队/事故）、社会（访客/法律/纪事）；Alpha 可逐步启用按钮，但位置与语义稳定。
- **永远可见“为什么”**：Resident、Job、WorkOrder、ProductionCell 至少显示 state、reason、目标、owner、lastObserved/updated time、下一可行操作。
- **摘要先行、细节可展开**：先显示“7 个工作中/3 个等料/1 个 stale”，点击进入条目；不得把 83 系统全堆进一个巨型屏。
- **编辑与执行分离**：选中/绘制只改变本地 preview；会破坏世界、转物品、改变法律/权限的操作必须 server confirm。
- **批量操作有影响预览**：框选范围、工作组调整、警报切换、法律批准显示受影响实体/订单/库存/区域，并给取消机会。
- **可撤销边界明确**：Designation、filter、policy、assignment 可 Undo（带 revision）；真实采矿、GTM recipe 成品、贸易交割、医疗结果不可假 Undo，只能建立补偿/新事件。
- **显示 stale 与冲突**：区块未加载、容器未观察、多人编辑版本冲突明确标记；禁止灰掉后仍让按钮执行旧数据。
- **不使用只靠悬停的关键操作**：按钮有文本/图标/键盘焦点；中文和英文文本长度伸缩；缩放/窄屏可用。
- **一键定位**：从公告/订单/居民状态跳到 dimension/BlockPos 和 Inspector；在 RTS Building 中只调用其验证过的定位/相机 API，若无公开 API 则通过通用坐标提示/玩家视角定位，不反射私有相机字段；返回保留原视角与选择。
- **危险操作先解释后确认**：禁挖/摧毁/丢弃/处决/废弃/战争/法规批准说明范围、不可逆后果、所需权限。
- **可访问性**：键鼠均可完成主流程；地图图层图例、色盲友好、UI scale、文本摘要、快捷键提示可配置。

### UI 切片验收

每个 Slice 的验收必须有以下证据：

1. 新手能从页面发现下一步，不需要聊天命令/文档外知识。
2. 关键状态能从服务端回读，显示数量/时间与 stale 状态。
3. 成功和至少一种拒绝/阻塞路径都能解释原因并提供下一步。
4. 多人 revision 冲突不会静默覆盖另一个玩家操作。
5. 1280×720 与高 UI scale、中文长文本下顶部状态条/角落按钮/功能窗口不重叠；窗口关闭后当前视角可完整操作。
6. 截图检查可验证层级/视图；交互测试可验证选区、取消、确认与返回行为。
7. 第一人称/RTS Building/Observer 三种模式切换 roundtrip：RTS G/WASD/中键/右键/滚轮/垂直移动/Range Hiding 均不冲突；Observer 退出恢复原 game mode/位置规则；Gearfort 窗口 Esc 关闭不改变底层相机模式。

### UI Review Gate（主会话把关）

UI PR/MR 需提供：信息架构图/页面状态表、关键流程截图或录屏、正常/blocked/stale/permission-denied 四态、键鼠操作路径、服务端 DTO 与 revision 说明。没有这些证据，功能只算数据/后端切片，不可标记为玩家可玩。

## 21. 后续系统实现切片的扩展规则

- 每个 DF 系统新增前先标注 `GTM stage dependency`、`law dependency`、`UI surface`、`world truth owner`、`late-sim precision`。
- 一轮只做一个玩家闭环，但接口要能被后续法律/Chronicle/生产结构复用。
- 新法规不能直接绕过 GTM/MC 实物；必须落到 Job/Access/Order/Alert/Trade policy。
- 新后期抽象必须声明哪些实体/endpoint 被聚合、何时暂停、恢复 reconcile 如何做、是否会影响实际产物。默认禁止离线生产收益。
- 首版 Alpha 目标“完整循环”解释为：所有目标系统均在路线中并串成可玩循环，不代表每个大型系统同一提交实现；阶段切片上线后要始终可玩、可保存、可回滚。

## 22. 遵循 83 项决策的协作者补充任务卡

### CARD-16：单人全局暂停技术 spike

- **目标**：证明 Forge 1.20.1 单人中能否冻结世界、实体、GTM 机器与 Gearfort scheduler；多人不得暂停。
- **实现**：独立 test mod/harness，记录 server tick、Level tick、GT machine progress/energy/fluid、resident AI 在 pause on/off 的变化。
- **禁止**：先写 RTS pause UI 并只暂停 Gearfort 数据；不得把测试结果推断为全局冻结。
- **验收**：有 tick 证据；保存/多人连接/暂停解除期间不跳 tick、不重复生产；若物理不支持给出清楚替代设计建议。

### CARD-17：完整世界生成 Domain Spec

- **目标**：定义 seed/config/schema、宏观地形/文明/历史生成数据、站点与 Minecraft dimension/chunk 的映射契约。
- **实现**：纯 Java deterministic worldgen model 与 JSON schema/fixture；暂不改 Minecraft ChunkGenerator。
- **禁止**：直接覆盖/破坏玩家已有世界；不得让宏观生成重复生成 GTM 矿脉方块。
- **验收**：同 seed/config determinism、不同 seed差异、schema migration、玩家 MC 物理世界 ownership 边界写清。

### CARD-18：GTM 时代/生产/法律 milestone schema

- **目标**：将科技里程碑、ProductionCell/ProductionDistrict、工作岗位变化与 LawRecord 连接。
- **实现**：纯数据 schema、触发器/event 规则、影响 preview DTO；不要做 GUI。
- **禁止**：自定义 GTM 电压/recipe unlock 或虚拟生产。
- **验收**：Steam→LV automation milestone 可从真实机器/pipe evidence 触发提案；法规只改政策/订单/权限，不改 GTM RecipeLogic。

### CARD-19：法规/立法状态机

- **目标**：实现 proposal→debate/consult→ratified→effective→suspended/repealed 状态机、权限、适用范围、例外/申诉、影响预览。
- **实现**：纯 Java + Chronicle event；policy adapter interface，先接一种可测试规则（例如资源 reserve 或危险工位访问）。
- **禁止**：法规通过后直接产出物品、强制修改方块或静默给人口/声望加减。
- **验收**：过期 revision/无权操作拒绝；冲突 law priority deterministic；每次生效/违规可追溯；至少一条 UI state fixture。

### CARD-20：District Summary 聚合器

- **目标**：对大量 Resident Profile/Job/endpoint 生成可查询的区级统计快照，不改变底层身份和世界事实。
- **实现**：由 event/revision 更新 group snapshot；字段含 sourceRevision/observedAt/confidence/stale；支持展开回单体。
- **禁止**：批量生成 Items、完成未执行 Job、离线推进 GTM 机器。
- **验收**：聚合值可由底层 records 重算一致；stale 可观察；Detail 恢复 reconcile；Resident UUID 不丢失。

### CARD-21：UI Shell/信息架构 prototype

- **目标**：在真实 RTS Building 画面上打通顶部摘要、角落入口、DF 式大型管理窗口、Inspector/返回；有模式入口时明确 First Person / RTS / Observer 差异。
- **实现**：只读 mock DTO 可先灰盒，但至少接真实 server snapshot 的一个示例。
- **禁止**：把所有功能塞进一个页面；禁止 client 直接写 world/state。
- **验收**：1280×720/高 UI scale/中文长文本；实际 RTS Building 的 G/镜头/射线/Range Hiding 输入矩阵无冲突；选择→Inspector→Preview→Confirm/Cancel→结果/原因；截图与录屏随交付。

### CARD-22：暂停菜单与暂停原因 UI（依赖 CARD-16）

- **目标**：显示 paused state、谁暂停、单人/多人规则、解除后可能推进的系统。
- **实现**：服务端 pause authority + S2C status；如果 CARD-16 证明物理无法冻结，不得交付声称“全暂停”。
- **验收**：单人真实 tick freeze proof、多人拒绝/不可用 proof、解除后状态无重复。

## 23. GTM/立法/模拟层 UI 交付合同

任何涉及产业/社会治理的协作者交付应有四种截图/状态 fixture：

1. **正常运行**：显示真实 machine/recipe/endpoint/订单数量与观察时间。
2. **缺资源/停机**：显示 GTM adapter 的真实 cause、来源 endpoint、下一步。
3. **法规/权限冲突**：指出具体 LawRecord、适用范围、豁免或申诉入口。
4. **远距/stale/district summary**：显示 last observed、confidence、可展开单体，不冒充实时数量。

玩家操作必须能被发现：主按钮用动词，Preview 显示范围/人员/库存影响；确认后 server 返回 success/refusal DTO。纯数据 API 合并不代表 UI slice 完成。

## 24. 第一个实现切片与新手开局入口

玩家第一个动作与工程实现顺序需要区分：

- **玩家第一个动作**：宪章定址，在想建立据点的位置预览并确认。
- **工程第一个垂直切片**：Charter founding，`preview → server confirm → FortressId/owner/dimension/origin SavedData → UI readback → cancel/failure rules`。
- **第一个玩法闭环**：据点建成后，一名真实 Gearfort Resident Entity 执行一个 job，把真实方块/实体产出的物品携带并放入真实容器；成功状态必须跨存档恢复。

Charter slice 不得默认 spawn 未经用户定案的开局居民组或发放初始物资。它只验证创建事实、owner 和位置。玩家首次打开 Mayor View 先看到当前 MC 层实景与少数基本操作，不立即露出全部政策/社会面板。

30 分钟完整引导是 Alpha 玩家体验目标；首个闭环可以停在采矿/居民运输/库存，只有最小 GTM Steam 机台的供能/配方前置经过实机验证后，才要求首次会话完成蒸汽加工。不能用教程奖励物资或模拟 RecipeLogic 跳过真实 bootstrap。

开局关键内容没有被本轮 83 项决定覆盖，包括 Charter 来源/可重制规则、初始居民规模/物资、边界迁移窗口和首发 GTM 配方。这些必须先获得用户决策再写常量；AI 不应擅自补成产品事实。详见 [`ONBOARDING_AND_FIRST_SESSION.md`](ONBOARDING_AND_FIRST_SESSION.md)。

### Charter founding 交付卡（第一实现任务）

- **输入**：`IMPLEMENTATION_BLUEPRINT.md` §1/§6/§12/§20/§24、`ONBOARDING_AND_FIRST_SESSION.md` §2/§3/§7/§8。
- **允许修改**：Charter item、fortress domain ID、SavedData schema/codec、对应 C2S/S2C DTO、Charter UI/Inspector；新增小型相关 tests。
- **功能**：未创建据点时打开选址 Preview（只读当前已加载信息）；Confirm 后在 server authority 建立 FortressId/owner/dimension/origin/create Chronicle event；cancel 不改存档；重复创建/跨维度/权限失败返回结构化原因；Reload 后可回读。
- **明确不做**：自动 spawn 居民/发物品、自动平整/建实体建筑、强加载候选位置周围 chunk、生成世界、开局工单、假人口数字。
- **UI**：第一人称 Charter context + DF 原生窗口；字段少、状态/未知值明确；Preview/Confirm/Cancel；创建成功后按钮转到据点摘要。
- **验收**：单人创建/多人无权/重复 charter/取消/stale revision/服务器保存后重进；截图包括 preview/成功/拒绝三态。

### 30 分钟引导交付卡（底层闭环完成后）

- **依赖**：Resident Entity + Designation + Job/Reservation + Transfer saga + 可读取 InventoryEndpoint。
- **阶段**：Charter → Mayor View 教框选 → Resident roster/Work Details → 真实采矿 → 真实搬运入库 → 记账员任命/订单 → 若启动成本已验证则 GTM Dock/机器；否则显示下一章节目标。
- **引导推进**：只由真实领域事件推进（fortress created/designation confirmed/job delivered/order unlocked/machine observed），不可由固定延迟或玩家点“下一步”伪完成。
- **容错**：每个阶段至少有一个 blocked/stale/permission-denied 分支和操作性恢复建议；可 skip/reopen，不改变经济/实体状态。
- **完成证据**：玩家无需聊天/OP 命令；复现步骤、完整 log、画面状态、服务端 inventory/job 回读与保存重载结果。

## 25. RTS Building Integration Contract

- RTS Building 是 pack 的 RTS 相机/世界交互宿主；Gearfort 是 overlay 管理 UI 与服务端 domain。
- 基线参考 jar：Forge 1.20.1 `rtsbuilding-forge-1.20.1-1.1.5.jar`（正式准入需按 manifest 锁定版本/hash；升级需复测 controls）。
- RTS Building 常见基础 controls：`G` 进/出 RTS，WASD 相机移动，中键拖动平移，右键拖动旋转/短点执行 world interaction，滚轮缩放，Space/Shift 垂直升降；键位可 remap，不能 hardcode 成 Gearfort 按键。
- Range Hiding 由 RTS Building 控制：客户端临时隐藏视线遮挡块并让射线穿透；不删除服务器方块，不等价 Gearfort mining/designation。
- Gearfort 输入处理只在自有窗口/按钮命中时消费鼠标/键盘；其他输入不得取消/吞掉 RTS Building camera/world interaction。面板打开时限定窗口输入焦点；Esc/关闭将 input focus 交还上游。
- 若需检测“RTS mode active”，先查该准确版本是否有公开 API；无公开 API 时做单独兼容 spike，禁止反射私有字段/Mixin 猜测作为正式依赖。可先让 Gearfort 自己的 keybind 独立打开 overlay，用户已经在 RTS Building 视角时照常工作。
- Gearfort overlay 不应把按钮画到 RTS Building 专属 minimap/模式控制区域；首轮用真实锁定版本截图设 safe rectangles，再配置响应式布局。
- 两个 mod 可能争夺 overlay z-order/render stage：先 prototype Forge GUI overlay render event 和 mouse hit testing，不改 RTS Building 上游代码；出现冲突提供独立 compatibility shim 并锁版本。
- Regression 必须覆盖：RTS mode on/off、Gearfort window open/closed、Range Hiding on/off、camera movement/zoom/rotation/vertical shift、世界 block interaction、UI scale、玩家 remapped keybind。

## 26. 第一人称近距单元格命令

房间/功能区的精细操作不必每次先打开 RTS 面板。玩家在 Minecraft 第一人称自由移动到目标附近，使用原生 crosshair/interaction hit result 指向前方 BlockKey，Gearfort 提供轻量上下文命令。

### 输入与实体解析

```text
Minecraft 当前 HitResult.BlockHitResult
 + hit BlockPos / face / dimension
 -> server verify loaded chunk + reach distance + ray/world hit validity
 -> BlockKey
 -> floorDiv(x,2), floorDiv(y,2), floorDiv(z,2) => CellKey
 -> action availability from tags / ZonePolicy / Job state / PlayerRole
```

- 逻辑格是 2×2×2 索引/批量组；默认命令对准玩家实际瞄准的 MC Block，用户可明确切换为“对整 Cell”批量操作。
- 默认右键方块仍执行 Minecraft 原生交互。Gearfort 近距命令用独立 modifier/keybind 或 context prompt；不能覆盖 RTS Building 的 G/鼠标/世界射线，也不能覆盖箱子/机器/TLM 的原生 use。
- 选取目标后显示轻量提示/可用命令：采矿指定/取消指定、房间用途、储物区、查看当前 Job、查看容器/工位等。项目按 block/entity/cell 动态变化，不显示死按钮。
- 房间是跨多个 MC Blocks/Cells 的语义对象。玩家瞄准房间内任一点可打开“标记当前识别空间用途”；先显示服务端 boundary overlay/面积，确认后写入用途，不把单个 BlockKey 当整间房。
- RTS 框选与第一人称点选都调用同一个 DomainCommand/Service；selection provider 不同，不创建两套 Job/Room/Designation 状态机。

### 安全与输入边界

- C2S 只传 intent + target BlockKey/observed revision；服务端重新算 reach/permission/tag/Zone/BlockState/Job owner。
- 遮挡、目标不可见、超距、chunk unloaded、目标改变、role denied 均返回结构化 reason；不可依赖客户端自己报“射线命中”作为权限/现实证明。
- Observer View 为只读，不允许写操作/容器 transfer/任命/Designation；若允许只读 Inspector，也只读服务端 DTO。
- 不穿透正常 MC 障碍；玩家在 RTS Building 模式需沿用其 Range Hiding 让 RTS ray 穿透。Gearfort 不自行修改射线/camera private state。
- 未确认的 Preview 在玩家离开距离/目标 revision 改变时失效；轻量逻辑标记可 Undo（revision CAS），方块破坏/物品/RecipeLogic 结果不假 Undo。
- 近距上下文菜单的具体按键/手势尚待 UI playtest；适配前必须先验证 vanilla、RTS Building、GTM、TLM 的 use/input 冲突矩阵。

### UI 设计

- 默认仅显示准星附近短标签（名称/用途/可用动作数），按独立 modifier/keybind 打开像 DF 风格的紧凑上下文菜单；不常驻遮挡世界。
- Preview 显示 BlockKey/CellKey、范围、操作数量、权限与受影响 Job；确认由服务端执行后给 Chronicle/toast。
- 从上下文菜单进入 Inspector 后仍能看来源 endpoint、新鲜度、当前 Job 与阻塞原因；关闭回到 First Person 原相机。

### 验收

- 对天然石/矿石、圆石、箱、门、居民、GTM Machine、I/O Dock 做上下文命令测试；原生右键使用不被 Gearfort 抢走。
- 房间用途标记显示 service-side boundary；确认后 room id/成员与 UI 状态一致。
- 模拟遮挡/超距/未加载/多人抢先修改/权限不足，所有写操作由 server 拒绝并显示原因。
- 第一人称/RTS Building/Observer 切换时 modifier 焦点无串扰；Observer 写入全部拒绝。

## 27. 预定核心模组 Adapter 与 StorageProvider

当前要围绕 DF 管理体验联动的外部系统已明确：**Tinkers’ Construct、GTM 7.5.3、Tom’s Simple Storage、AE2、车万女仆、Create；魔法模组待定**。这些是产品目标，不代表版本已锁定或同包兼容已通过。版本/依赖以 `pack/manifest.json` 和后续 pack lock 为准。

### Adapter contract

```text
ModAdapterDescriptor
  modId, supportedVersionRange, side, optional/required
  providedCapabilities: itemEndpoint / fluidEndpoint / recipeInfo / machineState /
                        toolProfile / actorTask / energyEndpoint / researchDomain
  ownedTruths: list (what the mod itself remains authoritative for)
  supportedActions: read / transfer-through-capability / assign-policy / observe-event
  unsupportedActions: explicit list
```

每个 integration 都在存在性检测后注册 capabilities。核心 Gearfort 不静态依赖可选模组类；缺少 mod 时 adapter 不加载或返回 `ProviderUnavailable`。未知版本不猜 API。

### Tinkers’ Construct

- Adapter 读工具 tier/speed/material/parts/可采性等适用 API，转换为 Gearfort 的 `MiningToolProfile` 只读 DTO。
- Resident mining 规则允许 Gearfort policy 不扣耐久；TConstruct tool stack 本身仍是 TConstruct authority。
- Player tool durability 不由 Gearfort 统一取消；若 pack 有 balance override，另用 TCon 官方 data/config 路径定义并实测。
- 工具等级不足是 `TOOL_TIER_LOW`；速度影响 Job work estimate，但不修改 MC loot output 或凭空提高产量。

### GTCEu Modern 7.5.3

- `GtmMachineAdapter` 只查询真实 machine controller/reference、RecipeType/recipe id、运行/失败状态、能力和实际 Item/Fluid endpoints。
- 配方生成由 GTM/KubeJS/datapack 注册；真实 `RecipeLogic` 扣输入/发输出。
- Gearfort work order 只产生 input/output Dock hauling、endpoint/库存 target 与解释 UI。
- Item/Fluid Pipes、Conveyor/Pump/Robot Arm/Covers 的运输归 GTM；Gearfort 不能并行对内部机器端点排 resident transport，除用户明确关掉 auto network 且保护模式允许。

### Tom’s Storage / AE2 `StorageProvider`

```text
interface StorageProvider {
  ProviderId id();
  List<EndpointSnapshot> enumerateVisibleEndpoints(AccessContext context, Budget budget);
  ObservedStock readStock(EndpointRef endpoint, Filter filter);
  TransferResult requestTransfer(TransferIntent intent); // only if provider guarantees real transfer API
  CapabilitySet capabilities(); // browse/query, extract/insert, autocrafting, network topology, etc.
}
```

- **Base provider**：vanilla/Forge `IItemHandler` 容器。
- **TSS provider**：TSS network terminal/query/connector 可观察的容器网络。Gearfort 只把它视作可用的网络 storage provider；若让居民提供/取货，必须明确实际提取进入 resident inventory/实际插入 endpoint，不能直接用网络 count 更新 resident carrier。
- **AE2 provider**：将 AE2 network/storage/interface/export/import endpoints 作为高阶 provider；ME network 自动搬运由 AE2 拥有。Gearfort 区分“网络可用量”“本地容器量”“resident-carried 量”，并注明各自 observedAt。
- 两 provider 都装时可分别呈现网络；不能把同一容器通过 TSS+AE2 双索引加两次。去重优先用规范 endpoint identity/实际 block position/handler reference；无可靠 identity 时分别显示 provider scope 并避免做全局求和。
- Provider 只有在 API 能证明实际 transfer 成功/数量时才允许 Gearfort 调用写入。纯查询网络只读，不充当抽象扣/加库存 API。
- Storage UI Shell 的 tabs/filter/Reserve/来源 stale 统一；provider capabilities 缺失则隐藏/disable 功能并解释原因。
- Tom→AE2 科技迁移不能自动搬空或重写 ItemStack；由玩家实际建设、连接、配置 AE2，Gearfort 只提供可审计的迁移/接入 preview。

### Create

- Create belts/funnels/chutes/contraptions/kinetic power/fluid pipes 都是玩家真实建设与实际运行内容；Gearfort 识别可用 item/fluid handlers 或 Dock。
- 玩家可以在 machine-to-machine segment 选择 Create 或 GTM logistics；每个输入/输出边记录 `TransportOwner = GTM_PIPE | CREATE | RESIDENT_DOCK | MANUAL`，同一边不能被两个 owner 同时推送。
- 没有稳定 API 的 visible belt entities 不先抽象成 provider；可先用 end Dock/chest 观察实际 ItemEntity/Handler 结果。
- Gearfort 不自建 shafts/kinetic simulation，不强制把机械动力动力折算 EU。

### Touhou Little Maid

- `TlmActorAdapter` 仅在 TLM 存在时注册；读取 UUID/大致工作状态/已知任务区/实际输出 endpoint（只使用公开/可靠 API）。
- TLM Farm/Fishing/Shears 和 Gearfort resident work area 使用 owner lock：如无可靠 reservation API，则 UI 禁止同区同时启用两套 task。
- TLM maid 自己的任务物资先进入其自己背包，经过真实容器交接后才进入 Gearfort inventory index。
- TLM 缺失时 baseline profile 零引用 TLM 类/registry，启动和其它功能正常。

### Magic extension slot

- 魔法模组具体用户未定；只留 capabilities：`MagicEnergyEndpoint`、`SpellWorkstation`、`ResearchDomain`、`RitualLocation`（optional interface）。
- 不在 base code 创建 `mana` 单位或假想转换比；具体模组 adapter 提供真实 API/单位/消耗结果。
- 每个 magic adapter 单独决定需不需要客户端、服务端、数据包、library；两个魔法模组可能同时存在，capability key 需 namespace 区分。

### Integration matrix tests

至少独立 profile 测：

| Profile | 必须验证 |
|---|---|
| Base Gearfort + GTM | core 加载、GTM machine state read、RecipeLogic 不被 Gearfort duplicated |
| + TConstruct/Mantle | server/client load、tool profile/tier/speed read、mining loot/silk/fortune 与耐久策略 |
| + Tom’s Storage | container/network query、真实 transfer capability、权限/端点去重 |
| + AE2 | ME network stock/read、interface transfer、provider stale/disconnect、端点去重 |
| + Tom + AE2 | 双 provider 共存、同容器计数不重复、显示各 provider scope |
| + Create | belt/funnel/pipe 和 GTM pipe 接触、TransportOwner 只有一方、物品守恒 |
| + TLM | TLM absent/present、农/渔/剪毛 work area mutex、真实箱交接 |
| Magic candidate (later) | 一旦模组选定，公开 API/side/单位/许可/GTM 共存与全 profile 启动 |

未经该模组组合验证的 UI/adapter 只能标为 prototype；`pack/manifest.json` 不加入未通过版本。

Resident AI 的 Goal/Job/Executor 分层、调度、决策可解释、性能预算与协作者任务卡见 [`RESIDENT_AI_DESIGN.md`](RESIDENT_AI_DESIGN.md)。AI 设计必须遵守本蓝图的 Job/Reservation/Transfer saga/Actor ownership 契约，不得凭空改世界或库存。
