# Gearfort Resident AI 实现设计

> 这是实现目标，不代表当前已有 Resident AI。仓库目前是 M2 骨架；本文需通过垂直切片和真实 Forge server 回读逐项验证。

## 1. 设计目标

居民不是玩家逐格遥控的机器人，也不是在后台扣数值的头像。每位 Gearfort 居民有稳定身份与真实 Minecraft Entity。AI 选择目标，Gearfort Job 定义可执行工作，Minecraft Navigation/碰撞/方块/实体执行行动。

任何 AI 行为都应能回答：

- **为什么现在行动？** 哪个需求、排班、警报、工作单/法律触发？
- **为什么选择这项工作？** 为什么它胜过其它候选？
- **为什么选择该居民？** 技能、工具、工作组、位置、权限如何匹配？
- **为什么阻塞？** 哪条前置条件不成立？
- **现实中发生了什么？** Entity、BlockState、ItemStack、容器或机器如何变化？

失败是正常状态；AI 应暂停、重试、取消、寻求玩家处理或说明原因，不可静默失败。

## 2. 分层：Goal → Job → Action → World result

```text
Resident Profile / Needs / Skill / Schedule / Personality / Memories
             ↓ 低频目标评估
Goal / Desire（生存、安全、工作单、职位、社交、学习、关系）
             ↓ 提出候选意图
Job Planner / Assignment（全局限预算、过滤和公平分配）
             ↓ 持久化一个具体任务并占有 reservation
Entity Job Executor（loaded MC server entity）
             ↓ Navigation → 交互 → 真实结果回读
Minecraft BlockState / ItemEntity / Inventory Capability / GTM machine
             ↓
Job state + Need/Thought/Event + explain trace
```

**Goal 不直接改世界；Job 不决定一生想做什么；Action 不操作虚拟库存。**

### 模块边界

- `com.gearfort.sim`：纯 Java Profile、Need、Skill、Policy、Goal、JobRecord、DecisionTrace/reducer；禁止 MC/Forge/GTM imports。
- Forge service：读世界快照、查能力、分配 reservation、导航实体、执行世界/物品操作、观察实际结果。
- 客户端：显示服务端 decision/Job 状态和原因，发送 command；不本地定夺分派或改居民数据。
- 初期不用专用 AI 线程。用服务端 tick dispatcher、候选预算、dirty indexes、事件触发降低成本。

## 3. 两级决策

### 3.1 全局 Job Planner

Designation、WorkOrder、Hauling Need、Needs/Alert/法律形成候选 Job；planner 过滤不可能项，再匹配 actor。硬约束至少包括：

- Work Detail/劳动许可和工作岗位；
- 区域/房间/生产线访问策略；
- schedule/alert/duty；
- 目标真实存在、loaded、未被别人占用；
- 工具/物资/最低技能要求；
- 当前主 Job/携带物/医疗/撤离状态；
- path estimate 和目标交互站位。

建议排序：**硬约束 → urgency class → 玩家优先级/法律 → deadline/公平轮转 → suitability/skill → 路径成本**。不能只按最近距离，也不能永远让同一个高技能人获得所有好任务。

分派时 Job claim、target reservation、Resident assignment 必须服务端原子确认；任一失败都不得留下半成功状态。多人 stale revision 应拒绝。

### 3.2 居民个体 utility

个体低频重估 Goal；先删掉不可执行/越权目标，再按可解释因素计分：

```text
score(goal) = urgency(need / alert / deadline)
            × personality & value weight
            × opportunity / availability
            × relationship and social context
            − travel / danger / interruption cost
            + policy / workgroup priority
```

权重按纯数据规则计算，不是不可审计的自由生成。相同输入和 seed 应稳定；同分候选的随机 tie-break 记录 seed/trace。人格只影响偏好，不得绕过权限、现实库存、安全或配方。

### 3.3 Urgency class

1. `EMERGENCY`：火、溺水、近战威胁、撤离警报、危及生命伤病；
2. `CRITICAL_NEED`：达到严重阈值的食物/睡眠/医疗行为；
3. `ROLE_DUTY`：战备值守、岗位责任、到期 mandate；
4. `ACTIVE_JOB`：已开始且安全可完成的工作；
5. `SCHEDULED_WORK`：工作组/生产计划任务；
6. `OPTIONAL`：社交、学习、爱好、探索和仪式。

同级按玩家策略、deadline、公平轮转、技能与距离排序。UI 必须说明最终选择的优先原因。

## 4. 主任务、辅助目标、排班与中断

- 一个居民同时一个主 Job；可有不占 reservation 的弱辅助目标，例如空闲时社交。
- Schedule 模板定义工作、睡眠、用餐、休息、训练、警备时段；紧急 Need/Alert 可打断普通时段。
- 职业由玩家指定为权限/岗位目标，实践中居民逐步适应/成长；高技能者附近新人可获得旁观学习加成，不抢目标 Job。
- Alert 可调整劳动/区域/军事 duty，切换前显示受影响居民和订单。
- 被打断时保存 Job phase/target/recovery token。释放不安全 reservation；已经真实携带的 ItemStack 留在居民真实背包/实体数据。
- 恢复前重新核验目标是否存在、是否被别人搬走、chunk/路径/权限/容器/GTM 状态；不能证明时进入恢复/隔离，不重复做物品动作。

## 5. Job 执行状态机

```text
QUEUED → RESERVED
       → TRAVELLING_TO_SOURCE / TRAVELLING_TO_WORKSITE
       → PRECONDITION_CHECK → WORKING
       → CARRYING → DELIVERING → VERIFYING_WORLD_RESULT → COMPLETED

任何未完成态 → BLOCKED(reason, retryPolicy, observedRevision)
任何未完成态 → SUSPENDED(reason, savedPhase, recoveryToken)
任何未完成态 → CANCELLED(reason)
```

### Executor 每步

1. 检查 Entity/维度/chunk/schedule/alert/permissions。
2. 检查 reservation；过期不表示任务完成，需重新 claim。
3. 执行前读取真实 BlockState/entity/capability；选合理交互站位。
4. 使用 Minecraft Navigation；到达后重新检查 reach/遮挡/危险。
5. 执行一次 bounded action；物品操作读取实际 extract/insert 返回值。
6. 回读 BlockState、ItemStack、Entity、Inventory、GTM state；不能只凭 command `ok` 完成 Job。
7. 发 Domain Event、Need/Thought、DecisionTrace，更新 Job state。

每个 Job adapter 都实现 `precondition → bounded execute → observe result`；不能在单个 tick 循环清整片世界。

## 6. 路径与空间规划

- **宏观过滤**：CellKey（MC 2×2×2）、Room/Zone、门/楼梯/交通成本先过滤候选目的地。
- **微观移动**：Minecraft Navigation 处理真实碰撞、门、液体、台阶和实体路径。
- **工作站位**：job adapter 计算方块边/容器边可交互的 reachable position，不能把方块中心盲设成目标点。
- CellKey 是空间索引，不是居民走路格，也不代表 DF Z-level。
- 未加载 chunk 不触发加载：Job block `CHUNK_UNLOADED`；实体工作暂停。载入后检查 BlockState/endpoint/owner 再恢复。
- 路径失败有 cooldown/失败次数/失败坐标，避免每 tick 重寻。多次失败后给 `NO_PATH` 和可用解决方式。
- 门/方块/FluidState/威胁变化使局部 path dirty；不全图重算。

## 7. 需求/心理模型桥接

目标是 DF 宽 Need、长期 Memory/Personality/Stress/Family/Religion/Illness。实现上共用行为接口：

```text
NeedEvaluator -> unmet goal + urgency + evidence
BehaviorProvider -> Job/goal proposal (eat/sleep/social/pray/create/learn/family/medical)
Personality/Values -> utility weights / preferred method / opinion
Event -> Thought/Emotion -> memory selection -> recall/trait change
Stress evaluator -> relief/crisis jobs + UI warning
```

- Need 完成依赖真实行为/地点/物品/交互，不可只减少一个数值。
- Thought 引用 source Event；Inspector 可说明原因。
- Memory 是限容量的短期 → 中期 episodic → 长期 salient，不复制无限 Chronicle 文本。
- Strange Mood 按完整决策实现：打断、指定工位/材料、预约资源、预警、干预、危机后果和存档恢复。

## 8. 技能、职业和带教

- 工作组决定“能否做”；居民 Skill/Tool/Policy 决定“是否合格/效率”；职业指派决定“常用岗位”，不是把居民锁死。
- 技能只能由有效工作/训练事件增长；长期不使用的生疏按慢频规则处理；技能变化产生 event 以便回看。
- 高技能者附近低技能者工作时产生旁观学习加成；先定义距离、同任务/同工位条件和每次加成上限，不能凭无限邻近刷级。
- 偏好调整候选与满意度，但不可替代 Tool Tier/GT Recipe/真实权限。

## 9. AI 性能预算

初始建议值须经 profiling 调整：

| 逻辑 | 频率/触发 |
|---|---|
| Entity movement/collision | Minecraft tick |
| Active Job bounded action | loaded Entity tick |
| Danger/target/chunk revalidate | 5–10 ticks 或世界事件 |
| Global Job dispatch | 10–20 ticks，候选分片 + per-tick budget |
| Need/Personality utility reevaluate | ~100 ticks；critical event 立即 |
| Inventory observation | 成功 transfer/容器事件/加载/按需，禁止全体每 tick 扫描 |
| Memory/relationship periodic update | 低频 batched time event |

Budget 配置至少有 `maxCandidatesPerTick`、`maxPathAttemptsPerTick`、`maxEndpointReadsPerTick`。Profile 7/25/50 resident 记录 tick p95、候选数、导航失败、真实 endpoint reads、实体数与可见 UI 更新。

## 10. Actor Adapter 与第三方 AI

```text
ActorRef = { actorType: gearfort_resident | touhou_maid | vanilla_entity | other_adapter, UUID }
```

- Gearfort Resident 使用核心 JobPlanner/Executor。
- TLM maid 的自身 Task/Owner/Inventory/Need 归 TLM；Adapter 只观察身份/工作区/实际交接箱。
- 若第三方无 reservation API，则区划互斥：Gearfort 与 TLM 不得对相同作物/鱼/羊发相同 Job。
- 不 teleport 女仆，不读/改内部背包，不把 maid 伪装成 Gearfort Resident。

## 11. Detail 到 District 降阶

用户要求每居民一持久 Entity 与真实 GTM 加工。后期只能降低规划频率、候选批处理、UI 汇总、旧事件压缩，不删居民 UUID/Profile。

| 精度 | 行为 |
|---|---|
| Detail | loaded interactive resident 真实导航、完整 Job、Need events |
| Settlement | loaded 但远离玩家：降低 dispatcher 频率/批量候选；MC/GTM ticking 仍真实 |
| District Summary | 未加载区只显示最近观察的居民群组统计/陈旧库存；不完成 block/item/GTM Job |

恢复 Detail reconcile Entity/chunk/Job/reservation/inventory/GTM。无法核验的结果冻结，不靠 AI“追赶”产物。

## 12. UI 必须解释 AI

居民 Inspector 默认短句展示当前主 Job、状态、阻塞原因、目标位置/endpoint、最后观察时间、下一动作。展开能看本次 Goal、受哪些工作组/排班/政策/技能/路径约束、最近 Event。不能把整段权重公式常驻 UI。

AI 项目的 UI 继续受 `UI_VISUAL_SPEC.md` 约束：DF roster row、≤3 clicks 到常用操作、World View 主体、像素窗口、上下文 Inspector。

## 13. 实施顺序

1. 一名持久 Resident Entity/Profile/UUID 绑定与 save/load；
2. Job Executor skeleton：一个 bounded 测试 job、导航、状态机、blocked reason；
3. WorkGroup/Skill/Schedule resolver；
4. JobDispatcher + fairness/reservation；
5. 真实 mining job 与 loot path；
6. 真实 hauling/Transfer saga；
7. 一项 Need → 实际行为 → Event/Thought；
8. 更多 Needs/Memory/Family/Religion/Illness/Strange Mood/军事等按独立垂直切片接入。

## 14. 验收矩阵

- 两 resident 争同一目标只一个 owner；多人 stale assignment 拒绝；
- 目标 unloaded/改方块/玩家先打掉/门锁/液体/实体堵路，reason code 正确；
- schedule/Alert/need 打断后能挂起/恢复；已携带 stack 不丢不复制；
- source partial stack/target full/ItemEntity merge/居民死亡与背包恢复；
- 玩家改 WorkDetail/priority/Zone 后下个 planner revision 反映变更，不覆盖正在执行的未确认物品 transfer；
- 同状态 deterministic tie-break；fairness 能避免同一 resident 长期垄断工作；
- 7/25/50 resident budget profile；无每 tick 全地图搜索。

## 15. 禁止捷径

- 每 tick 每居民遍历所有 Job/世界 block；
- 通过 teleport 完成常规移动/工作；
- Job command 成功但未确认 BlockState/ItemStack 就 Completed；
- chunk unloaded 仍执行实体工作或合成 GTM 产物；
- 用随机数代替 candidate filter/决策原因；
- AI 私自改玩家 WorkDetail/政策/生产线路/法律；
- 把 TLM/其他模组实体纳入 Gearfort Resident 账本；
- 一次提交实现全套 DF 心理/关系/家庭系统而无可分层测试。

## 16. AI 协作者任务卡

### CARD-AI-01 DecisionTrace / utility DTO
- 纯 Java Goal candidate/filter/score breakdown/seed DTO；无 MC imports。
- 测试 hard reject reason、同输入 deterministic、personality 只影响偏好分。

### CARD-AI-02 WorkGroup / Skill / Schedule resolver
- 劳动许可、职业、技能门槛、排班/警报覆盖的确定性判断。
- 不创建实体/世界 Job；测重叠工作组/过期 revision。

### CARD-AI-03 JobDispatcher / fairness
- candidate budget、priority、fairness、suitability、reservation request。
- 不全图每 tick 扫描；测 cursor continuation、同目标单 owner、长期 fairness。

### CARD-AI-04 Resident Entity Executor
- UUID/Profile/NBT、Navigator adapter、Job state tick/blocked/cancel/suspend。
- 不写掉落/虚拟库存；测 save-load/chunk pause/path cooldown。

### CARD-AI-05 Need → behavior slice
- 单一 Need（食物或睡眠）到真实 Behavior Job、结果观察、Thought/Event。
- 不一次写全部 Needs；未实际满足不得减值。

### CARD-AI-06 Memory/Personality
- 有容量和来源 event 的 memory selection/recall/trait change reducer。
- 不改 Chronicle 原事实；测容量/确定性/因果引用。

### CARD-AI-07 Resident Inspector
- server snapshot/decision trace renderer；正常/blocked/stale/denied 四态。
- UI 满足三击、高密度、状态原因和安全 command。

## 17. AI 任务交付内容

协作者交付需附一条完整 trace：输入 snapshot → 过滤掉的候选及原因 → 胜出候选因素 → reservation owner → Entity action → 实际 world readback → Job state/event/UI 状态；适用时附 7/25/50 resident profile。若无法解释为什么选择，slice 不算完成。
