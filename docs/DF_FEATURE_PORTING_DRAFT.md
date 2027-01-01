# Gearfort × Dwarf Fortress：玩法盘点与移植草案

> 状态：讨论基线 / 非承诺完成表。目标不是逐条复制 DF，而是把它的“个体模拟—劳动组织—空间工程—社会后果—世界历史”深度，转换成 Minecraft 可操作、可观察、可持续扩展的系统。
> 参考范围：Dwarf Fortress Fortress Mode（Steam 与 Premium 共有的主要模拟概念），兼列 Adventure / Legends / Worldgen 中值得扩展的方向。不同 DF 版本会有差异；具体规则落地前以明确版本的 DF Wiki 页面复核。

## 0. 读表方法

### 当前项目状态定义

- **已定**：用户已明确选择该方向，但可能只有文档或骨架，还没有实现。
- **部分规划**：已有相关设计/路线图，但缺少完整状态、数据或验收。
- **未规划**：目前没有形成 Gearfort 方案。
- **后期候选**：值得保留为 DF 深度目标，但不应抢占早期可玩闭环。

这份表区分**设计规划**与**已经实现**。当前仓库仍是 M2 工程骨架；居民、采矿、I/O Dock、GTM 工坊和 UI 均未达到可玩验收。

### 移植原则

1. **借 DF 的因果链，不照搬它的 UI 或隐藏规则**：玩家先能看见原因，再能发出指令，最后能追踪结果。
2. **世界方块是物理事实，Gearfort 是组织事实**：方块/掉落/容器/GTM 机器不各自复制一份。
3. **有界模拟优先**：当前维度、已加载区块、登记的据点/区域中模拟；不要因一个系统强制加载世界或每 tick 扫全图。
4. **个体差异产生故事**：同一事件因技能、偏好、关系、经历不同而出现不同反应；避免纯随机惩罚。
5. **玩家建造是输入，不被 AI 擅自改写**：RTS 做标记/规划；第一人称放置机器和接线；产线保护模式下居民只处理指定 I/O。
6. **后果可恢复、有预警、有回滚**：灾难可以严重，但系统要让玩家看出风险来源，且存档迁移与多人生效可验证。

## 1. DF 主要玩法全景

| 系统组 | DF 玩法 | Gearfort 状态 | Minecraft 移植草案 | 优先级 |
|---|---|---|---|---|
| 据点建立 | 远征队、选址、初始物资、据点旗/名称 | 部分规划 | Charter 建立据点；选址扫描水、地形、矿物、可达地表与威胁；初始居民/物资作为可配置远征清单 | P0 |
| 时间与控制 | 暂停、速度、季节、警报 | 未规划 | 单人 RTS 暂停只暂停 Gearfort AI/任务；Minecraft/机器 tick 不暂停的边界要明确。多人不全局暂停；首版不倍速 | P1 |
| Designations | 挖掘、砍树、采集、平整、建造/拆除指定 | 已定（采矿方向） | 任意范围框选，精修到 2×2×2 逻辑格或 MC 子方块；服务端生成方块级任务 | P0 |
| 逻辑地图 | 多 Z 层、地形/矿层、房间与交通 | 已定（2×2×2） | 8 个子块分别观察；按 floorDiv 对齐；地图剖层与世界真实方块做投影，不生成另一份地质 | P0 |
| 居民个体 | 姓名、身份、年龄、职业、技能、属性、偏好 | 部分规划/仅骨架 | Gearfort Resident 实体 + Profile；玩家第一人称和 RTS 读写同一服务端状态 | P0 |
| 劳动与 Work Details | 劳动类别、个人许可、职业团队 | 已定方向/未实现 | Work Policy 把 resident、maid（可选第三方）按劳动/区域/时段分组；每项任务单一 reservation owner | P0 |
| Job/Task 系统 | 来源多样、领取/挂起/取消/阻塞/优先级 | 部分规划/骨架 | 统一 Job 状态机：created→reserved→travelling→working→carrying→delivered / blocked / cancelled；失败原因一等数据 | P0 |
| 排班/作息 | 工作、睡眠、吃饭、训练、警戒轮换 | 已定主/副工作和排班方向 | 日程模板 + 主工作/辅助工作；需求和警报可中断低优先任务；避免模拟器每 tick 全员决策 | P1 |
| 技能成长 | 工作练习、熟练度、属性、技能生锈 | 部分规划 | 技能由有效工作时间/成功结果获得；工具/配方门槛与速度由技能影响；首版少量劳动技能，无“所有动作都加 XP” | P1 |
| 房间/Location | 卧室、餐厅、工坊、仓库、酒馆、神殿等 | 已定逻辑格判房间 | 2×2×2 cell graph + 门/楼梯/梯子连接；空间拓扑事件 dirty 更新；房间功能、家具品质与位置成员表 | P1 |
| Stockpiles | 过滤、优先级、链接、take/give、堆放限制 | 部分规划 | 容器为真实物品真相；库存区是接受规则与位置集合；实际搬运才变更库存，不做虚拟库存复制 | P0 |
| Manager / Work Orders | 目标数量、条件、周期、工坊限制 | 部分规划；GTM方向已定 | 目标库存订单 → 机器/配方选择 → 搬运工作；GTM RecipeLogic 真加工；订单只读真实产出 | P0 |
| 工坊生产 | 机器任务队列、材料、技能、质量 | GTM 集成已定/未实现 | Steam 人力供料；LV+ 玩家可布置 GTM pipes/Covers；Protected line 让居民只服务 I/O Dock | P0/P1 |
| 建造 | 蓝图、材料请求、工人分阶段施工 | 未规划为完整系统 | Blueprint/designation → 材料 reservation → 建造 job → 服务端逐块放置；保留玩家第一人称施工路径，未授权不替玩家破坏/改线 | P1 |
| 采矿/地质 | 矿层、矿脉、隐藏洞穴、矿工技能/工具 | 已定 | GTM/MC 原版矿物方块；机器/居民实际破坏并出真实掉落；玩家禁止挖矿石/天然石但可挖圆石；未加载区暂停 | P0 |
| 物流 | hauling、专职搬运、物品路径与吞吐 | 已定方向 | 真实实体/背包/容器间转移事务；搬运能力影响堆积、订单吞吐；GTM 管路只由 GTM 转移 | P0 |
| 农业 | farm plot、季节作物、种子、轮作 | 未规划；车万女仆可选替代 | Farm designation；可用 Touhou Little Maid Farm task，但独立拥有实体/背包/AI；单区单 owner，产物进实体交接箱 | P1 |
| 食物工业 | 捕鱼、狩猎、采集、养殖、屠宰、烹饪、酿酒 | 居民需求部分规划 | 先用 Farmer’s Delight 等现成内容做真实产物；Gearfort 处理采集劳动/库存目标/居民摄取；逐步扩展种子/酒/食材链 | P1 |
| 动物管理 | 圈舍、放牧、繁殖、奶、蛋、剪毛、宠物 | 未规划；剪毛可选女仆 | Vanilla/模组实体为动物真相；动物区/数量目标/繁殖结果异步观察；女仆 Shears 任务可承接剪毛但不可与 Gearfort 工人抢羊 | P1 |
| 物品品质/财富 | 工匠质量、材料价值、装饰价值、财富 | 未规划 | 先读实际 ItemStack/NBT/模组质量；Quality 只进入房间/订单/贸易评估，不凭空改 GTM 物品属性 | P2 |
| 需求与情绪 | 饥饿、口渴/酒、睡眠、社交、祈祷、创造、学习、刺激等 | 部分规划/骨架含少数需求 | 需求是驱动任务的 need vector；行为事件产生 thought；个体 facets 影响权重；先做食物/睡眠/安全/社交/休闲 | P1 |
| Thoughts / Memories | 事件情绪、近期记忆、长期记忆、人格变化 | 部分规划 | EventLog → 重要度/人格滤镜 → emotion → stress；记忆压缩成可解释摘要，持久化只保留重要事件 | P2 |
| 关系/家庭 | 朋友、敌人、亲属、婚姻、生育、继承 | 未规划 | Relationship graph + 社交事件；先做熟人/好友/冲突；家庭/年龄/生育作为后期长期存档系统 | P3 |
| 社会聚会 | 会议区、酒馆故事/诗歌/舞蹈/演奏、流言 | 未规划 | Meeting/Inn Zone + schedule；聚会生成关系、情绪与 rumor event；AI 可用文本模板与历史实体生成叙事，不需做完整音乐系统 | P2 |
| 信仰 | 个人崇拜、宗教组织、祭坛/神殿、牧师、仪式 | 未规划 | 世界/据点信仰只先做 belief affiliation + temple room + prayer need；不创造现实宗教映射；仪式用事件/服务状态 | P3 |
| 公会/教学 | 职业公会、Guildhall、演示/教学、学习需求 | 未规划 | 技能达到人数门槛后生成 guild；Guildhall 提供 demonstration job/训练加速/社交场景；可后期接研究 | P2 |
| 艺术/雕刻 | 平滑、雕刻、雕像、工艺、书籍、作品叙事 | 未规划 | MC 方块装饰与实际家具为物理；Gearfort 记录作者/品质/题材/事件；装饰房间影响价值与审美 thought | P2 |
| Strange Mood / Artifact | 工匠受灵感驱动，索要材料，产唯一神器或崩溃 | 未规划 | 角色事件触发限次“灵感工程”：材料清单与专属工位 reservation；完成产出唯一命名作品/纪念物；缺料造成可解释压力，不照搬永久疯癫随机惩罚 | P3 |
| 医疗 | 诊断、伤口、清创、缝合、骨折、手术、医院库存 | 未规划 | 先按伤害类别 + 医疗等级 + 床位/药品做可回读治疗队列；Minecraft combat 伤害是输入；不自制完整生理器官模型 | P2 |
| 死亡/葬礼 | 尸体搬运、墓地、坟墓、哀悼、遗物 | 未规划 | 死亡事件 → corpse entity 真实存在 → Burial job/纪念地点 → 关系者 grief thought → Chronicle；避免无限尸体/掉落复制 | P2 |
| 军事 | 小队、装备模板、训练计划、站岗/巡逻/警报 | 未规划 | Gearfort squad 与真实 MC 实体；站岗/防守区域/撤离命令；训练作为 schedule job；战斗仍由 MC 实际战斗系统结算 | P2 |
| 战术/防御工程 | 门/桥/陷阱/炮台、拉杆、警戒区、攻城 | 未规划 | 尽量复用红石/机械方块/GTM/Create 实际机制；Gearfort 管警报、门禁、区域禁入和居民避险 | P2/P3 |
| 入侵/事件 | 野兽、伏击、围城、洞穴生物、巨兽、灾难 | 未规划 | 先接 Minecraft 原生 raid/mob 事件；按威胁级别切换 alert、居民 shelter、产线停机；后续加入专属洞穴生态/事件导演 | P2 |
| 贵族/治理 | Mayor、manager、broker、military leader、办公室、奢侈需求 | 未规划 | 职位是权限/审批/需求规则，不是纯装饰；先实现 Mayor/Manager 两种职责，再做头衔、办公室、mandate | P2 |
| Petitions / Mandates | 居民/公会/信仰提出建设请求；贵族生产/出口命令 | 未规划 | Event-driven petition：人数/需求/经济阈值触发；玩家 Accept/Reject；mandate 是带期限订单/出口规则并有社会后果 | P3 |
| 司法/阴谋 | 犯罪、证据、证人、调查、审讯、判决、监狱、派系阴谋 | 未规划 | 先做清晰可审计的规则违规/偷窃事件；case file 保存证据来源与置信度；禁止无证惩罚；大型阴谋/多身份后期 | P3 |
| 贸易 | 商队、贸易站、broker、估价、请求清单、外交、赠礼 | 未规划 | 先用 Minecraft Wandering Trader/现有交易模组为载体，Gearfort 给订单/贸易库存/居民搬货；远期自有季节商队与外交 | P2 |
| 访客/移民 | 难民、旅客、商人、学者、乐师、长期居民 | 未规划；女仆为独立 optional NPC | 先做 Gearfort 自有新居民到达与入住；第三方女仆/商人明确 non-citizen/contractor，不混入人口权威 | P2 |
| 经济/人口增长 | 财富与贸易影响移民，人口增长造成住房/食物压力 | 未规划 | 以真实库存/住房/服务 capacity 驱动 arrival；先固定小规模，不用无限增殖；把人口上限与性能预算绑定 | P2 |
| 资源循环 | 采矿、冶炼、制造、副产品、废物处理、回收 | GTM 真机器方向已定 | 以 GTM recipes/真实机器作为工业图；Gearfort work order 读真实 registry/recipe 与端点；不能 duplicate recipe logic | P0/P1 |
| 工程/机械 | 轴系、风车、水车、泵、齿轮、绞盘、矿车 | 由 MC/GTM/可选 Create 承担物理 | 不复刻 DF 机械。玩家亲自设计 GTM/原版/可选 Create 产线；Gearfort 管保护模式、I/O Dock、订单/堵塞状态 | P1 |
| 流体工程 | 水深、含水层、压力、泵、洪水、岩浆、黑曜石 | 部分规划，物理取舍已定 | 世界水/岩浆完全 MC 原生；Gearfort 采样水深 0/1/2 与居民风险；GTM FluidHandler/管道管工业 mB；不复制 DF 流体体积账本 | P1/P2 |
| 坍塌/地质风险 | 支撑、挖空、重力坍塌、落石/陷阱 | 未规划 | 第一阶段只读 MC 原生重力/方块更新；后期 cave-in 作为局部结构事件，必须服务端权威、有限半径和可取消预警 | P3 |
| 温度/天气/污染 | 寒热、雨雪、湿衣、血/脏污、腐败/miasma、火 | 部分仅提到事故/危险 | 复用 MC 天气/火/液体；Gearfort 对居民/物品做低频暴露标签；不做逐格热传导；先让火/淹水/毒气兼容性清晰 | P2/P3 |
| 种族/文明/世界地图 | 多文明、历史人物、地点、贸易关系、势力战争 | 未规划 | 首版不自建完整世界生成；利用 MC 维度/结构/村庄/模组实体作地点，Gearfort 保存据点周边势力与事件 | P3 |
| Adventure Mode | 角色组队、任务、遗迹、世界探索、传闻 | 未规划 | 不单独仿造另一套 roguelike；先支持玩家第一人称探索是市长/工程师视角；后期通过据点任务/远征/遗迹系统拓展 | P3 |
| Legends Mode | 年表、历史人物、地点/神器/战争的关系查询 | 部分规划（编年史/事件） | 每个重大系统发统一 Chronicle Event；人物/地点/作品/冲突建立可导航引用；最终提供“要塞史书/事件图谱” | P2→核心长期特色 |
| UI/可解释性 | 居民档案、任务列表、区域层、库存、通知、历史查询 | 已定方向/未实现 | RTS 是管理工作台；第一人称是世界操作；同一服务端状态、只读 HUD 提供“为什么不工作”与实际端点 | P0 |
| 多人/权限 | 玩家共同治理、委托、争议、世界操作授权 | 已定单一服务端权威/未实现 | 每个据点/区域/产线设 owner/roles；任务 reservation 原子化；一个玩家改线路另一个玩家下单时有版本冲突提示 | P1 |
| 存档/时间一致性 | 存读档、区块卸载/加载、崩溃恢复、历史持续 | 已规划边界/未实现完整玩法 | 持久数据只存事实、reservation 与版本；加载时 reconcile 真实方块/容器/GTM 状态；未知中断不能当作成功交货 | P0 |
| 管理和自动化 | work order 条件、站立命令、警戒、厨房/石材策略 | 未规划为完整模块 | 统一 Rule/Policy 引擎，支持库存阈值、区域、优先级、时段、是否允许资源；避免每个系统造专属脚本引擎 | P1 |

## 2A. 补充盘点：容易被漏掉但很有 DF 味道的细项

| 玩法 | 作用 | Gearfort 草案 | 阶段 |
|---|---|---|---|
| 交通成本标记 | 高/普通/低/禁止路径偏好，缓解拥堵 | 逻辑格路径成本图；给主干道、矿道、危险区加权；不强制穿墙 | P1 |
| Dump / Refuse / 自动整理 | 区分可用库存、垃圾、尸体/副产品、待处理物 | 物品 disposition + dump designation；尸体/食物腐坏/工业废物独立政策；防止误扔价值物有确认/撤销 | P1/P2 |
| Wheelbarrow / 批量搬运 | 提升搬运效率与路径约束 | 原版/模组车辆和 Create/GTM 可视运具作端点；搬运吞吐/负载/通道宽度影响 job cost | P2 |
| 厨房禁用清单 | 防止把种子/稀缺原料做掉 | 配方/原料保留量 policy；订单生成前检查 stockpile minima 与 reserved quantities | P1 |
| 石材使用限制 | 防止把稀有石材消耗在低价值用途 | 资源策略标签：保留、允许建造、允许工艺、出口禁止；GTM 材料层提供稀有度数据 | P1 |
| Workshop Master / 绑定工匠 | 指定工坊只由特定居民或技能人员使用 | Workshop ownership/skill gate；玩家可以设置专属技师/轮班组，产线保护仍由玩家掌控 | P1/P2 |
| Bookkeeper / Stocks 盘点精度 | 让库存报表可信度随人员投入提升 | 早期 UI 直接显示容器真实精确量；远端/未加载区只显示最后观测时间和置信状态，不能伪造过时精确数 | P1 |
| Broker / 贸易评估 | 影响估价/交易效率 | 居民谈判/贸易技能影响报价；交易 UI 同时列出真实数量、库存来源、带走物品和运输 job | P2 |
| Demand vs Mandate | 软性请愿与有期限强制生产/禁售 | Petitions 可接受/拒绝；Mandate 要有明确对象、期限、豁免、责任链和可申诉日志；Alpha 先只做愿望/目标库存 | P3 |
| 访客住宿与长期居民 | 旅客、商人、学者、流亡者有各自目的 | Visitor actor 生命周期、房间/饮食/离开条件；是否转为居民由玩家决定，不把访客自动塞进人口名单 | P2 |
| 亲属与儿童 | 家庭纽带、出生/成长、监护 | 先做家属关系/探访事件；儿童实体、成长和劳动法律会显著扩大设计，放长期版本 | P3 |
| 宠物/主人绑定 | 陪伴、护卫、情绪与动物管理 | 复用 MC owner/passenger/animal 语义；宠物丧失形成关系事件；第三方实体只读接入 | P2 |
| 尸体/墓葬/纪念 | 避免遗体被当普通垃圾，形成哀悼/记忆 | corpse category、回收/安葬/火化/纪念物 designation；关键人物墓碑链接 Chronicle | P2 |
| 疾病/综合征/毒素 | 环境与生物造成持续症状/传染/治疗需求 | 不复制 DF 复杂病理；先将 MC status effects、毒/火/水/模组效果映射为 injury/illness case，给 UI 原因 | P2/P3 |
| 体液/污染/腐坏 | 血污、脏水、腐败/miasma 影响情绪/食物 | 首版尊重 MC 原生 drops/实体与食品规则；后期加局部污秽标签，不污染 GTM FluidStack | P3 |
| 地下光照/黑暗偏好 | 房间照明影响行为、舒适和怪物风险 | 读取 MC light level 与方块光源；居民 work policy 可避黑暗/节能；不另造照明模拟 | P1/P2 |
| 矿道支护与安全 | 挖掘导致结构风险，安排支撑 | 玩家自建支撑/框架作为真实方块；Gearfort 标记“未支护风险”并预警；后期可选局部坍塌事件 | P2/P3 |
| 矿车/轨道运输 | 长距离搬运、液体运输、路线机械化 | 优先玩家建造真实运输；Gearfort 识别装/卸货 Dock，统计吞吐与堵点，不私有化轨道物品 | P2 |
| 区域/房间权限 | 谁可用某房、库存、工坊、禁区 | Permission policy 同时用于居民、门/容器/工位与多玩家；受保护产线配置单独权限 | P0/P1 |
| Alert / Siege mode | 常态、封锁、撤离、训练、战备切换 | Alert preset 原子改变区域通行/居民 job allowlist/门控/军队任务；改变前预览受影响居民和订单 | P2 |
| Announcements / 消息历史 | 重要事件提示且可回看 | 分类/严重级/去重/跟踪实体/跳转坐标；所有通知源自 Chronicle event，不在客户端自己编造 | P0 |
| Retire / Abandon / Reclaim | 退役要塞、废弃后可重返、成为遗迹 | 服务器保存堡垒状态快照；退役冻结/简化 simulation；废弃建立可探索遗址；重返 reconcile 方块/实体 | P3 |
| 文化禁忌/出口规定 | 文明习俗改变可交易物与外交后果 | 外交关系表 + item/category policies；玩家确认贸易批次，系统列出文化/法令冲突及潜在后果 | P3 |
| 监狱/押送/审讯 | 司法系统的空间化过程 | 只在 crime evidence/case ownership 成熟后做；押送是实际居民 job，囚室是房间属性；不可瞬间改状态 teleport | P3 |
| 工匠偏好/材料审美 | 某居民偏好材料/题材/工作，影响质量/情绪 | Item tag/material preference 与实际 GTM material；偏好是选择权重，不能绕过配方许可/产物真相 | P2 |
| 作品题材与历史图案 | 艺术品记载事件/人物/地点，成为传奇 | Chronicle event 自动为雕刻/命名作品提供可选主题；作品 metadata 指向真实历史实体，不生成不一致故事 | P2 |
| 研究/学者/图书馆 | 讨论、读书、写书、知识传播 | 研究工作 order + 实际书本/资料 + Library location；先让研究解锁规则/蓝图信息，不重新发明 GTM 配方解锁 | P2 |
| 训练演示/师徒 | 公会/兵营传授技能，满足学习/社交需求 | demonstration group job：一个教师多个观摩者；共享训练事件，技能成长与社交 thought 同时发生 | P2 |
| 军队服装/装备/补给 | 制服模板、装备领取、弹药、军需物流 | Gearfort 只生成 equipment demand/装配 job；装备是玩家可见真实 ItemStack；训练/警戒计划决定装备是否需常驻 | P2 |
| 守卫/执法/押送职责冲突 | 士兵兼任警卫/司法角色 | 劳动/小队角色独立 assignment，冲突用可配置优先级与岗位占用提示，不出现一个居民同时执行两个任务 | P3 |

这些细项大多不是孤立功能，依赖 shared primitives：zone/access policy、Item disposition、Chronicle、真实库存 reservation、角色关系图、Alert presets 与 schedule。

## 2. Gearfort 已覆盖/部分覆盖/缺失摘要

### 已定方向（不是已实现）

- Steam 起始 + GTM LV–UHV 九档；真实 GTM 机器实际加工，Gearfort 只提供居民与物流入口。
- 2×2×2 逻辑格可聚合观察 8 个真实 MC 方块；选区可从任意范围精修到子方块。
- 原版/GTM 地质；居民/机械实际开采；未加载区块暂停；玩家不能手挖矿石/天然石，圆石可挖；工具成长走 Tinkers，取消工具耐久。
- MC 原生水/岩浆物理；Gearfort 只采样危险/水深；工业流体/GTM mB 分账。
- GTM 生产链中玩家负责接机器/管路；产线保护模式下居民只从专门 I/O 区供料/取货。
- Gearfort 核心居民、劳动、工单、库存索引与社会真相；车万女仆是 optional 独立 NPC 工作系统，可承接农务/钓鱼/剪羊毛，再通过真实交接入库。

### 已有但仍是骨架

- 纯 Java Resident/Need/JobOrder/FortressState 与 SavedData/NBT 边界。
- 测试命令、Charter、Steam + LV–UHV 电压桥。
- 文档里有居民需求/工作订单方向，但没有真实居民实体/工作场景。

### 最大未规划面

1. **行政与日常组织**：Work Details、区域权限、Standing Orders、订单条件、优先级/警报。
2. **生活内容**：完整饮食/饮酒/房间/家具/社交/技能/关系/动物/农业循环。
3. **社会制度**：公会、信仰、酒馆、访客、贵族、请愿/命令、司法。
4. **生死与风险**：医疗、墓葬、火灾/中毒/污染、围城/军事/训练、洞穴威胁。
5. **世界叙事**：商队/外交/贸易、移民、远征、遗迹、传奇历史、神器/作品。
6. **玩家工具层**：Blueprint、stockpile filters/links、房间面板、日志/地图关系图、可理解的诊断 UI。

## 3. 建议的分层移植路线

### Layer A：DF 的“命令—工作—真实结果”骨架（现在）

目标：不是完整居民生活，而是玩家能管理一个真实世界生产链。

1. Resident Entity + 身份/排班/工作详情的持久化。
2. Designation/Zone/Stockpile/WorkOrder 的统一模型与服务端命令。
3. 真实采矿方块 → 真实 ItemEntity → 搬运 → 箱子。
4. Gearfort 产线单元、GTM 真实机器端点、受保护管路、I/O Dock、目标库存订单。
5. 工作失败都返回结构化原因：未加载、不可达、没工具、被抢占、无库存、机器失败、端点不符。

### Layer B：要塞能活下去

1. 房间/床/食物/睡眠/安全/基本 schedule。
2. Stockpile filter / priority / link-to-workshop。
3. Farmer’s Delight 内容、车万女仆 farm/fishing/shears optional integration；真实交接区入库。
4. 需求 UI、居民档案、“why blocked” 与低频事件记忆。
5. 火/水/环境风险对工单的暂停/撤离影响。

### Layer C：经济与社会涌现

1. 访问者/迁入/商队和贸易站；用现有 MC 旅行者/结构作载体，再向 Gearfort 自有访问者扩展。
2. 职业技能/工会/导师/演示；高质量产物、装饰、房间价值与财富。
3. 酒馆/社交/事件传闻/信仰空间；个体偏好和记忆推动需求。
4. 贵族职位/管理审批/请愿/mandate；将其做成状态规则和期限工作单。
5. 事件 Chronicle 成为“轻量 Legends”：可以追踪谁、在哪、因何做出某物/发生某事。

### Layer D：危机、文明与长期模拟

1. 医疗与死亡纪念；可解释伤势和治疗任务。
2. 小队、训练、警戒区、围城、战后救援/安葬。
3. 司法/犯罪/证据/派系阴谋（必须在事件审计成熟后再做）。
4. 地下洞穴生态、遗迹、区域威胁、特殊生物与远征。
5. 城镇/势力/文明/外交/长时历史与世界事件。
6. 冒险者视角内容可作为第一人称远征活动，不另造与 MC 本体脱节的 movement/combat 物理。

## 4. 关键系统的移植决策草案

### A. DF 劳动与 MC 实体寻路

- Designation 是“要做什么”；Work Detail 是“谁可以做”；Job 是具体目标；Work Order 是长期目标。这四层不要揉成一个 task 字符串。
- Job 保留 sourceId、target block/entity/container、reservation、priority、deadline、claimed worker、blocked reason、reconcile token。
- 规划用逻辑格/房间/区域图快速过滤候选目标；实体最终按 Minecraft 真实碰撞、楼梯、门、液体导航。
- 大型区域异步分块索引，变化事件只 dirty 相邻逻辑格/房间，不全图扫描。

### B. DF Stockpile 与 Gearfort/女仆/管道

- 容器和 ItemEntity 是唯一物品实体；库存索引是按规则查到的快照，不是第二个持有者。
- 每次转移使用 `transferId + source + destination + expectedStack + actualCount`；成功以实际 extract/insert 回读为准。
- 同一目标只有一个 worker reservation；第三方女仆 task 使用独立 owner，避免对同一农田/动物再次排工作。
- GTM pipe network 自己拥有转运过程，Gearfort 不生成 in-pipe inventory。Gearfort 只读取 I/O Dock、容器、机器能力和订单结果。
- UI 区分“据点可用库存、已预留、居民携带、机器输入、机器输出、外部运输”，但其中只有前几种索引可用量，实际 stacks 仍在原容器。

### C. DF 需求/压力与 Minecraft 节奏

- 需求是倾向而不是每个要素都要有独立生存条；先实现“状态→自主工作→满足→thought”的因果链。
- 每个 thought 保存 source event 与权重，让玩家能知道居民为何不满。
- 单人可以暂停 Gearfort 命令/居民决策，但不伪装成能冻结 Minecraft 物理/机器；多人用计划模式而非全服暂停。
- 首版不复制 DF 的极端精神崩溃惩罚；先做可读压力阈值、主动休息和工作效率/离岗变化。

### D. DF 世界层与 Minecraft 地形

- MC 原版生成决定地表/矿石/流体；Gearfort 不额外生成一份 DF 地质。
- 逻辑格允许分别标记矿石/墙体/水/可达，不将混合 cell 误判为单一类型。
- 玩家从 3D 世界构建的建筑是物理拓扑；房间/房屋/工坊是 Gearfort 识别出来的语义标签。
- 视角复用 MC 第一人称、RTS Building、Minecraft Observer；不移植 DF 的固定 Z 层剖切相机。2×2×2 仅作逻辑索引/区域精修；玩家第一人称近距瞄准 BlockKey 可发上下文命令。

### E. DF 世界历史与 Gearfort 叙事

- 任一系统产生统一 Event：MiningCompleted、ResidentInjured、RecipeBlocked、VisitorArrived、RoomImproved、ArtifactCreated 等。
- Event 记录 server time/day、相关 entity/block/item IDs、参与者、原因、观测证据、玩家命令来源和结果。
- Chronicle 用事件关系图查询“谁做了什么/为什么/用了什么/后来影响谁”，为压力/关系/社会系统提供共同基础。
- 不预生成完整世界编年史；先让玩家要塞的真实行为自己产生传奇，再接外部世界。

## 5. 推荐验收顺序与依赖

```text
持久居民 + 事件记录
   ↓
Designation / WorkDetail / Job / Stockpile
   ↓
真实采矿 + 搬运 + 区块卸载/并发防重
   ↓
GTM 产线 + 管路保护 + I/O Dock + 目标库存 WorkOrder
   ↓
房间/床/食物/排班/需求/thought
   ↓
农业/女仆/动物/食物链 + 区域互斥 + 真实产物入库
   ↓
房间价值/技能/社交/记忆/Chronicle
   ↓
贸易/访客/迁入/公会/信仰/治理
   ↓
医疗/军事/司法/危机/远征/世界历史
```

每个箭头要求上一层的存档与事务边界已经稳定。不能因为某个 DF 子系统有趣，就先绕开库存/工作所有权/服务端回读。

## 6. 首版（Alpha）明确不追求的内容

- 完整随机世界生成器和 DF Legends 数据库。
- 冒险模式完整角色创建、技能树、任务和对话。
- 复杂器官、手术、感染传播和部位伤害模拟。
- 完整政治、犯罪调查、司法审判、贵族等级链和秘密组织。
- 真实液体深度/压力重写、含水层新流体和全图热模拟。
- 每个物品的几十种材质状态、磨损、污染、温度和历史图案。
- 500+ 居民目标未实测前不承诺人口规模；先用 7/25/50 居民逐档 profile。
- 把 MineColonies 或女仆实体强行变成 Gearfort Resident；它们是可选独立 actor adapter。

不追求不等于永久删除；这些系统需要先有共同底座（实体/事件/权限/库存/Job/空间/Chronicle），到对应层再评估。

## 7. DF Wiki 参考索引

- [Fortress Mode](https://dwarffortresswiki.org/index.php/Dwarf_fortress_mode) — 总体系统、labor、burrows、locations、nobles。
- [Labor](https://dwarffortresswiki.org/index.php/Labor)、[Work Orders](https://dwarffortresswiki.org/index.php/Work_orders)、[Manager](https://dwarffortresswiki.org/index.php/Manager)、[Workshop](https://dwarffortresswiki.org/index.php/Workshop) — 工作系统。
- [Stockpiles](https://dwarffortresswiki.org/index.php/Stockpiles)、[Hauling](https://dwarffortresswiki.org/index.php/Hauling)、[Standing Orders](https://dwarffortresswiki.org/index.php/Standing_orders)、[Burrows](https://dwarffortresswiki.org/index.php/Burrows) — 物流与工作范围。
- [Farming](https://dwarffortresswiki.org/index.php/Farming)、[Food](https://dwarffortresswiki.org/index.php/Food)、[Fishing Industry](https://dwarffortresswiki.org/index.php/Fishing_industry)、[Meat Industry](https://dwarffortresswiki.org/index.php/Meat_industry)、[Pasture](https://dwarffortresswiki.org/index.php/Pasture) — 食物/动物。
- [Thoughts](https://dwarffortresswiki.org/index.php/Thought)、[Needs](https://dwarffortresswiki.org/index.php/Need)、[Stress](https://dwarffortresswiki.org/index.php/Stress)、[Memory](https://dwarffortresswiki.org/index.php/Memory_(thought))、[Relationships](https://dwarffortresswiki.org/index.php/Relationship) — 居民个体。
- [Locations](https://dwarffortresswiki.org/index.php/Locations)、[Tavern](https://dwarffortresswiki.org/index.php/Tavern)、[Temple](https://dwarffortresswiki.org/index.php/Temple)、[Guildhall](https://dwarffortresswiki.org/index.php/Guildhall)、[Library](https://dwarffortresswiki.org/index.php/Library) — 社会空间。
- [Military](https://dwarffortresswiki.org/index.php/Military)、[Training](https://dwarffortresswiki.org/index.php/Training)、[Siege](https://dwarffortresswiki.org/index.php/Siege)、[Health Care](https://dwarffortresswiki.org/index.php/Health_care)、[Justice](https://dwarffortresswiki.org/index.php/Justice) — 危机系统。
- [Nobles](https://dwarffortresswiki.org/index.php/Noble)、[Petitions](https://dwarffortresswiki.org/index.php/Petition)、[Mandates](https://dwarffortresswiki.org/index.php/Mandate)、[Trading](https://dwarffortresswiki.org/index.php/Trading)、[Immigration](https://dwarffortresswiki.org/index.php/Immigration) — 治理/经济。
- [Machine Components](https://dwarffortresswiki.org/index.php/Machine_component)、[Traps](https://dwarffortresswiki.org/index.php/Trap)、[Minecart](https://dwarffortresswiki.org/index.php/Minecart)、[Pressure](https://dwarffortresswiki.org/index.php/Pressure)、[Aquifer](https://dwarffortresswiki.org/index.php/Aquifer)、[Cave-ins](https://dwarffortresswiki.org/index.php/Cave-ins) — 工程/地下风险。
- [Art](https://dwarffortresswiki.org/index.php/Art)、[Artifacts](https://dwarffortresswiki.org/index.php/Artifacts)、[Strange Mood](https://dwarffortresswiki.org/index.php/Strange_mood)、[Legends](https://dwarffortresswiki.org/legends)、[World Generation](https://dwarffortresswiki.org/index.php/World_generation)、[Adventure Mode](https://dwarffortresswiki.org/index.php/Adventurer_mode) — 创作/历史/其他模式。
