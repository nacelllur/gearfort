# Gearfort 架构边界（V0 基底）

## 1. 三层结构

```text
Minecraft / Forge (主线程)
  ├── 方块/物品/实体/UI/网络/SavedData 边界
  ├── gearfort.data.FortressSavedData      <- 世界存档
  ├── gearfort.command / gearfort.item     <- 玩家入口
  └── gearfort.gt.GtmBridge                <- GTM 机器/配方/库存边界适配
             │ 纯数据快照与命令
             ▼
com.gearfort.sim（纯 Java，无 Minecraft 引用）
  ├── FortressState                        <- 据点根状态
  ├── ResidentState / NeedType             <- 居民与需求
  ├── JobOrder                             <- 工单
  └── FortressEngine                       <- 确定性日结算占位
```

## 2. V0 已实现

- 居民：UUID、姓名、年龄、职业、4 项需求（0..100）、心情；
- 工单：优先级、工作量、输入/输出物品 ID 与数量、状态；
- 库存：纯字符串物品 ID 的整数账本（后续替换为物品堆/品质模型）；
- 日推进：需求增长、饥饿吃面包、疲劳休息、工单推进与完成产出；
- 持久化：`FortressStateCodec` v1 NBT 编解码；
- 入口：`/gearfort status|advance|reset|gt` 与 `fortress_charter`；
- GTM 桥：蒸汽起始阶段 + LV–UHV 九档子集；当前骨架仅读取 GTM `GTValues`，未来由真实机器适配器接入能力。

## 3. 后续必须遵守的边界

### 物品权威与物流账本

- 世界方块、掉落实体、居民背包、真实容器及 GTM 输入/输出能力各自保存真实 ItemStack；不制造第二份物品。
- Gearfort 库存索引只记录位置、可用量、预留量和搬运任务；物品离开来源后必须从来源扣除，落到目的地后才完成转移。
- 玩家背包与殖民地库存分开；一切转换经服务端原子事务并可回读。
- 真实开采使用真实方块掉落；世界流体按 Minecraft 规则运行。Gearfort 只读取并派生房间/危险信息。

### GTM 真实机器接入

- GTM 提供：材料 ID、物品 ID、配方输入输出、耗时、EU/t、电压档位、多方块结构数据；
- Gearfort 进度范围为 Steam → LV → MV → HV → EV → IV → LuV → ZPM → UV → UHV；GTCEu 7.5.3 的 UEV 及以上档位不开放；
- GTM 真实机器负责结构、配方匹配、EU/蒸汽、加工进度和产物；Gearfort 不改写或并行运行 RecipeLogic。
- 玩家通过 GTM/KubeJS/数据包定义配方；Gearfort 生产订单引用已注册配方或目标库存，不在首版运行时注册新 GTM 配方。
- Gearfort 机器适配器发现控制器、能力、状态和槽位；居民通过真实 ItemHandler/FluidHandler 端点供料/取货，确认实际插入/提取数量后再提交工作状态。
- 首切片只覆盖一台 GTM 蒸汽单方块机器、item-only 配方、一个来源和一个目标箱；后续增加流体、概率产物与多方块总线。
- 机器和居民所在区块未加载时不强制加载、不进行抽象离线加工。

### 逻辑格与世界观察

- 一个 Gearfort 逻辑格映射 MC 2×2×2；8 个真实方块独立观察，部分挖掘仍保留其余方块。
- 范围选择可粗到任意框，也可精修到单格/子方块；居民实体按真实 MC 碰撞与路径移动。
- 玩家禁止手动破坏矿石和天然石头（由标签定义）；圆石及建筑材料照常操作。机器开采必须独立防双掉落。
- 未加载区块暂停矿工工作；重载后核验目标方块、工具和预留。
- 世界水/岩浆不重写物理；上下两 MC 层采样得到 0/1/2 水深标签，2 为深水候选。有限工业管网是另一账本；世界水源 intake 不消耗源方块但按速率/容量受限。

### RTS 与第一人称

- 两个视角共享同一服务端权威模拟状态；
- 第一人称操作（开门、搬运、交谈、使用工位）必须转成服务端命令；
- 市长 RTS 视角给区域、工单和优先级，不直接控制居民个体。

### 线程

- `com.gearfort.sim` 保持纯 Java、确定性、可无 Forge 运行测试；
- 后续若引入专用模拟线程，模拟线程禁止触碰 `Level`、`Entity`、`ItemStack`、网络菜单和注册表；
- 不变快照/命令队列方案沿用现有“能工智人”验证过的原则。
