# Gearfort 路线图（设计完整、按垂直切片推进）

## 已冻结的范围

- Forge 1.20.1 + GTM 7.5.3；
- 蒸汽起始阶段 + GTM LV–UHV 九档可玩子集（GTCEu 的 UEV 及以上不开放）；
- 不引入 GTOE 内容、不新增 GT 机器/矿石/多方块内容；
- Gearfort 管居民与物流，GTM 真实机器负责加工；
- 独立自研模组（纯 Java sim + Forge 适配 + GTM 数据桥），不依赖 MineColonies/Millénaire/MCA 等运行时模组。
- 长期目标包含 83 项 DF 深度玩法；逐项选择记录见 `docs/IMPLEMENTATION_DECISIONS.md`，实现契约和 AI 任务卡见 `docs/IMPLEMENTATION_BLUEPRINT.md`。
- Alpha 目标是包含主要系统的完整可玩循环；通过多个稳定、可运行、可存读档的纵向切片累积实现，不把未完成系统当空 UI 占位。

## Slice 0：开发基底（当前）

- 可离线构建与启动的独立模组；
- 纯 Java sim 骨架 + NBT 边界 + 命令 + 测试物品；
- GTM 电压表软桥；
- 隔离开发包白名单组装、校验和 smoke 启动；
- 纯 Java 冒烟测试和开发客户端 smoke。

## Slice 1：Charter founding（当前推荐下一切片）

- 第一人称宪章选址 Preview / Confirm / Cancel；
- server 创建 FortressId、owner、dimension/origin；
- SavedData schema/revision/Chronicle founding event；
- UI readback：新建/已有/无权/数据 stale 四态；
- 不创建尚未定案的初始居民或物资。

## Slice 2：领域骨架与坐标

- 2×2×2 `CellKey` / `BlockKey` 映射，负坐标正确；
- Work Detail、Resident AI Goal/Job/Executor/Reservation 状态机的纯 Java 契约；
- 持久化 schema version / command revision 基线；
- UI/命令最小状态回读和拒绝原因。

## Slice 3：真实采矿与居民物流

- Resident Entity、Designation、规则化 Stockpile 和可解释 Job；
- 真实方块级采矿、真实掉落、真实携带和真实入箱；
- loaded-chunk gate、玩家 BreakPolicy、reservation 并发防重和恢复对账；
- 工程 UI：范围预览、确认/取消、目标状态与“为什么阻塞”。

## Slice 4：GTM 工坊 I/O 闭环

- 玩家建立 ProductionCell，第一人称放真实机器/管路，设置保护模式；
- 记账员任命后开放目标库存/定量订单；
- 输入/输出 Dock 为真实容器；
- 居民只服务 Dock；GTM RecipeLogic 真实加工；缺料/缺能/输出满从真实状态显示。

## Slice 5：居民完整日常与心理系统

- 依据 `docs/RESIDENT_AI_DESIGN.md` 实现 DF 宽需求、长期记忆/人格/压力、家庭关系与技能成长；
- 酒馆、信仰、带教、艺术、宠物、病理/医疗按依赖切片接入；
- 所有 need/thought 来自可回溯事件和实际行为；
- resident/Job/订单/环境原因在 Inspector 中可解释。

## Slice 6：农业、动物与跨 actor 劳动

- 农业/食物/动物真实方块与实体；女仆 Farm/Fishing/Shears optional adapter；
- Gearfort resident 与 TLM task 区域互斥；真实箱子交接；
- 食物、种子、动物产品的 resource reserve/use policy。

## Slice 7：空间、生产园区与 UI

- 自动识别房间+玩家标注用途，交通成本区域、统一权限、警报预设；
- 第一人称/RTS Building/MC 观察者模式入口；Gearfort overlay 不重造楼层相机；Inspector/Chronicle/治理面板；
- GTM 自动化阶段驱动职业/岗位/法律变化；生产单元与区域级订单；
- UI review gate：normal/blocked/stale/permission-denied 全状态与截图证据。

## Slice 8：治理、贸易与世界生成

- 记账员、治理职位、请愿/期限订单/法律提案与执行；
- 访客完整身份、移民容量、broker/真实贸易物品；
- 自研参数化世界生成、文明/历史/冲突/贸易关系；
- Chronicle 全系统事件图谱、世界地点、远征任务。

## Slice 9：危机与后期模拟

- 分部位医疗/病理、完整军事/围城/司法阴谋、押送和囚室；
- Strange Mood 灵感危机、完整家庭/继承、退役/遗迹/重返；
- 单人全暂停先验证 Forge/GTM/entity tick 范围；多人永不全局暂停；
- Detail → Settlement → District Summary 只降阶 AI/UI/事件频率，不降阶真实 GTM/库存事实。

## Slice 10：整合包 Alpha / 发布

- 模组清单锁定与来源/许可审计；
- 配置、存档迁移、性能与兼容性回归；
- 新手引导与开发文档。
