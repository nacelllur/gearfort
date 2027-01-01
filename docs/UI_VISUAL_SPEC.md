# Gearfort UI 统一视觉规格 v0.1

> 目标：DF 原生管理界面的信息组织 + 90 年代 PC 游戏像素美学 + Minecraft 世界为视觉主体。
> RTS 宿主：本整合包的 `RTS Building: Build From Above`。Gearfort 只做叠加 UI 与 server 管理交互，不实现/控制另一套 RTS 镜头。
> 状态：规格草案；需要与真实 RTS Building Forge 1.20.1 jar 进行 safe-area/鼠标输入实测。

## 1. 视觉原则

1. **玩家视角是主体**：第一人称、RTS Building、Minecraft Observer 都显示同一 Minecraft 世界；Gearfort UI 是贴在世界上的管理层。
2. **常态轻、打开后密**：世界上只留顶部概况、角落功能按钮和必要状态提示；玩家点开后进入 DF 式大型管理窗口，容纳多列表/分页/筛选。
3. **像素风是组件语言，不是全画面滤镜**：像素边框、图标与状态符号用于 UI；不强迫把 Minecraft 世界材质/字体改成像素滤镜。
4. **信息优先、装饰克制**：不做发光霓虹/玻璃拟态/卡片瀑布流；用深底、浅文字、金铜强调色和清楚表格线承载高密度状态。
5. **事实/未知/陈旧分开**：数值旁能看见它是实时观察、预留后估算还是 stale；未知不要用 0 冒充。
6. **状态有文字和形状，不只靠颜色**：正常/警告/错误有文字短码或 icon，颜色只是辅助。

## 2. 参考画面分析

用户提供的 DF UI 截图呈现如下结构：

- 顶边：长条要塞概况（名称、人口、情绪分布、资源分类、时间/季节）。
- 世界中央：保留大面积实际世界；选中的大管理窗口覆盖世界主体区域。
- 大窗口顶边：一级全局 tabs；下一行二级 tabs。
- 窗口左列：劳动/职业分类图标列表。
- 主内容：高密度 entity roster，人物 portrait、姓名、职业/状态、少量 action icons、许可 checkbox。
- 底边：键位提示/批量动作帮助。
- 世界边缘：小型通知/警报及 RTS/宿主工具区域。

Gearfort 采用同一信息层级，但将窗口内容改成自身实体/Job/Stockpile/ProductionCell；不复制 DF 字体/素材、不隐藏可见许可与真实库存事实。

## 3. 模式与可用区域

### 视角模式

| 模式 | 相机/世界操作 owner | Gearfort UI |
|---|---|---|
| First Person | Minecraft 原生第一人称 | 极简 crosshair context/Inspector/通知；靠近瞄准 cell/block 可出上下文命令 |
| RTS | RTS Building | Gearfort top summary + corner entry + DF 大窗口；不得改 RTS 相机/G/射线/Range Hiding |
| Observer | Minecraft spectator | 只读 Inspector/地图信息；所有写命令 disabled，服务端也拒绝 |

不做 DF 式单层显示、不做 Gearfort 独立楼层切换或剖面相机。`CellKey` 的 2×2×2 只参与范围索引与命令精修。

### RTS Building safe area

- 首次实现必须对目标锁定版本截全屏，实测上游 topbar、右侧 minimap/模式按钮、底部快捷栏的实际占位。
- Gearfort top summary 放在不挡 RTS topbar 的安全区；无法在顶边安全叠加时，作为紧贴底部快捷栏上方的窄条。
- Gearfort 角落按钮不能覆盖右侧 minimap、楼层/模式控件，也不能改变 G 进出 RTS、WASD、中键/右键/滚轮/Space/Shift 的语义。
- Gearfort 大窗口覆盖中央主要区域，窗口关闭后回到原 camera position/rotation/zoom/RTS mode。若宿主窗口目前无法安全 overlay，先做 render/input compatibility spike，不修改 RTS Building 私有代码。

### 推荐布局（1280×720 参考）

```text
┌────────────────── Gearfort Top Summary（高度 34–42 px）────────────────────┐
│ 模式/人口/情绪/食物·饮料/关键 warning/时代·季节           RTS Building safe │
├── Corner Actions ─────── 世界实景主区（始终可见/RTS Building 管理）── Minimap│
│  42–48 px icon rail           选择/世界对象/生产单元/居民 overlay          │
│  hover/键盘 tooltip                                                    │
│                                                                          │
├── Context Toast / 当前目标 / 简短输入提示               RTS 原生 bottom bar │
└──────────────────────────────────────────────────────────────────────────┘
```

大管理窗口打开后：

```text
┌──────────────────Gearfort Window（世界仍在背景）──────────────────────────┐
│ 一级 tabs：生物 | 任务 | 地点/区域 | 劳动 | 工作单 | 贵族/治理 | 对象 | 法令│
│ 二级 tabs：当前页功能分类                                                 │
├──────── 左侧分类（约 190–240 px） ───────┬──── 主表/筛选/详情 ──────────────┤
│ 图标+文本类别，选中高亮                   │ 行：icon/avatar / name / role │
│ 过滤/新增组                               │ state / task / permission / □ │
│                                           │ 可排序、过滤、批量 action      │
├────────────────────────── Bottom key help / action strip ──────────────────┤
└──────────────────────────────────────────────────────────────────────────┘
```

### 响应式退化

- 1280×720：左分类列 + 主内容表完整展示。
- 窄屏/高 UI scale：左分类列可折叠成 icon rail；底部 key help 可滚动或收纳到 `?`；重要状态列不消失。
- 列表过宽时横向滚动或通过列显隐；不得让中文/状态名重叠按钮。

## 4. 设计 token

### 色板（建议值，可按实际截图调）

| Token | HEX | 用途 |
|---|---|---|
| `ui.screen` | `#181A19` | 主面板底色/窗口背景 |
| `ui.window` | `#262824` | 子窗口/列表底 |
| `ui.windowRaised` | `#383A36` | 一级 tab/分类按钮底 |
| `ui.worldDim` | `#00000066` | 大窗口后方轻微背景压暗（仍保持可辨认世界） |
| `ui.borderDark` | `#0E100E` | 外缘/像素硬边 |
| `ui.borderMid` | `#767565` | 内层 bevel/分隔线 |
| `ui.accentCopper` | `#D7A52D` | 选中、主要 tab、确认态边框 |
| `ui.textMain` | `#E0DED5` | 主要文本 |
| `ui.textMuted` | `#9B998F` | 说明/次要信息 |
| `state.ok` | `#61C78A` | 正常/完成（同时配 check/icon） |
| `state.warning` | `#E4C456` | 等待/警告/stale（配文字或 `!`） |
| `state.blocked` | `#D75C53` | 错误/拒绝/危险 |
| `state.info` | `#65CFD0` | 数据/对象/蓝色选中信息 |
| `state.social` | `#AC79D8` | 纪事/宗教/社会类别辅助色 |

不要大面积使用纯色光晕；accent 一次只强调一个主要 action/selected row。

### 字体与尺寸

- 小型像素标题可用 8×8/8×12 位图感 font；长中文、高密度列表优先清晰 CJK bitmap/pixel-friendly font，不能牺牲可读性。
- 主列表基线建议 14–16 px（游戏 GUI 像素单位）；窗口标题 15–18 px；帮助/二级状态 11–13 px。
- 常用网格：4 px 基础间距；row 30–36 px；按钮至少 28×28 px 可点面积。
- 图标按 16×16 或 20×20 逻辑格设计；小图标旁在 tooltip 或标签中提供文本名称。
- 像素边框 1–2 px 倍增绘制；禁止抗锯齿模糊边缘，像素纹理 nearest-neighbor scale。

## 5. 组件目录与规范

### 5.1 `TopFortressStrip`

- 常驻但不臃肿；按玩家关注顺序：据点名/模式 → 人口/心情 → 食物与关键库存 → blocked count → GTM stage → season/time/alert。
- 只展示摘要。每个指标 clickable，下钻打开对应 window 并设置 filter。
- 资源数字需有 observed time/stale state；例如 `箱 24 · 08:12`，未加载则 `上次 07:40 · STALE`。
- 超宽数据用显示优先级：warning > critical stock > population/mood > stage/time；其余进入右侧 expand button。

### 5.2 `CornerActionRail`

- RTS 角落固定 40–46 px 宽/高 icon button，不放大标题。
- 一级入口建议：居民/生物、指定与任务、储物、工坊/订单、警报、安全、社会/纪事。
- 徽标只显示小数字（blocked jobs/unread events），不使用弹跳/脉冲大动画。
- 键盘焦点、tooltip 和 controller focus 必须可用；tooltip 出现在窗口内侧，不出屏/盖 minimap。
- 点击后默认打开对应 **大管理窗口**，而不是小 popover；小 popup 仅用于轻量选择/确认。

### 5.3 `MajorManagementWindow`

- 一个主窗口占主视野；初期不同时弹三个 competing windows。
- 顶边一级 tabs 始终稳定；第二行二级 tabs；当前 tab 状态边框/底色明确。
- 左栏分类可滚动、可搜索；分类是长期稳定信息架构，disabled 类显示解锁条件/原因。
- 主表采用 DF roster 结构；选中行左右边框/背景强化，不依赖纯颜色。
- 底部提供当前页面可用 keybind/actions 和批量动作；无权限按钮要 disabled+原因，不要直接消失导致玩家找不到。
- 切 tab 不丢 selection/filter/scroll state；Esc 一次关闭当前弹层/Inspector，第二次关闭大窗口/回 RTS。

### 5.4 `DenseEntityRow`

推荐字段（列按页面裁切）：

```text
[portrait/icon] Name / UUID short | Profession/Group | Current activity / blocked reason | skill hints | permissions/checks
```

- 名前有固定最大宽度和完整 tooltip；角色颜色是辅助语义，不把颜色当身份唯一表示。
- Current activity 优先显示动词和目标，如“搬运 → 原料箱”；blocked 以 `! 缺工具`/`! 目标未加载` 显示。
- 多列排序/搜索在主表上方；column labels 小但可读；选中居民后在 inspector 显示完整档案。
- 批量 checkbox 有三态/全选范围说明，避免把不可见列表项默默一起改。

### 5.5 `ContextInspector`

- 只有选中对象/第一人称近距目标时出现；可收起或 pin。
- 固定头部：类型图标、名称、位置/实体状态、关闭；正文分“状态/任务/需求/权限/最近事件”。
- `Why blocked` 永远排在 detail 的上半部。
- 主要动作最多 1–2 个；危险/不可逆动作有明确红色文本与 preview。

### 5.6 `ContextCommandMenu`（第一人称近距）

- crosshair 目标处小 label；按 Gearfort modifier/keybind 打开窄菜单，原版右键 interaction 保持原义。
- 菜单基于 `BlockKey -> CellKey -> detected room/zone -> actions` 的服务端 snapshot。
- 提供“查看/指定工作/改变房间用途/设为 Dock/取消当前 designation”等上下文动作；只有授权动作显示可执行状态。
- 房间改用途时先显示实际识别边界 overlay；玩家可确认/取消，不能只因点中一块门把就改整栋房。
- 超距、视线阻挡、target stale、chunk unloaded 时菜单显示阻塞原因，不能使用旧 hit target 执行命令。

### 5.7 `StorageProviderSwitch`

- 顶层存储窗口是 **Gearfort Storage UI Shell**，下面 provider 可替换：
  - Early provider：Tom’s Simple Storage network/真实容器 endpoints；
  - Late provider：AE2 storage network/真实 cells/ME interfaces/样本端点。
- UI 同一套搜索/过滤/库存类别/保留量/位置/来源新鲜度/转运任务列；provider 能力差异显示为 capabilities，而不是两个完全不同的管理系统。
- Tom’s/AE2 是真实物品存储/网络事实来源；Gearfort 记录位置/网络引用、可观察量、reserved index、transfer jobs，不复制成 Gearfort 独立可消费库存。
- **Tom’s 前期**：优先把原版箱/链接容器作为 Stockpile endpoints；如果 TSS 有跨容器网络终端，可作为玩家 Storage Shell 的 provider，但居民 hauling 是否要进入该网络必须明确一个 transaction 边界，不把 remote terminal 的瞬时 access 伪装成居民物理运输。
- **AE2 后期**：可将 ME network/ME Interface/Storage Bus 作为高阶 endpoint；AE2 自动转运属于玩家技术，不得由居民再次搬相同 ItemStack。Gearfort 观察 network stock + machine endpoints，并标明“AE2 自动网络/居民物流/真实箱”owner。
- 升级/切 provider 前显示迁移预览：看到同一真实物品的网络引用去重、可访问性、stale/未加载 endpoint、被 reservation 的 Job；不搬/复制/重写物品。
- 没有 provider（TSS/AE2 未安装或连接掉线）时，基础 vanilla chest provider 仍可用。
- Gearfort 计划对接：base vanilla/Forge endpoint → Tom’s Simple Storage（早期 network provider）→ AE2（后期 ME provider）。魔法模组未指定，后续有独立 namespaced resource/workstation adapter；不强塞进 item StorageProvider。

### 5.8 `ConfirmPreviewDialog`

- 显示目标范围/当前选中数、受影响居民和 Job 数、真实来源/目的地、可逆性、当前 revision。
- Primary/Cancel 都有明确文本；默认 focus 放 Cancel 或最安全选项；Enter 只触发明确 primary。
- server reject 后保留用户输入草案但刷新 current revision/失败原因，不能假装保存成功。

## 6. 三层点击深度规则

“任意功能不超过 3 次点击”按常用工作流程验收：

1. **第 1 层：功能入口** —— 点击角落 button / 顶部 metric / 第一人称近距 context。
2. **第 2 层：对象列表与过滤** —— 直接进入当前类别，高频 filter 显示为 tab/预设，不先进单独筛选页。
3. **第 3 层：精细动作/属性编辑** —— 选对象后 inspector 或行内 editor；Confirm/Preview 算第 3 次动作时需要放在同一详情页的 primary button。

跨三层仍无法到达功能时，必须增加搜索/命令 palette 或把参数移到可见列，不用更深的 settings tree。例子：

- 查看某居民为什么停工：Residents button → 点该居民（Inspector 已显示原因）。
- 改某劳动组：Work button → 左类 Work Detail/Group → inline 修改+保存。
- 对单方块指定 mining：第一人称靠近瞄准 → context action “指定采矿” → Preview/Confirm。
- 设置库存低限：Storage button → 选目标 item/tag → inline minimum/reserve editor。
- 开发/审计日志：Chronicle button → 选事件类别 → 点事件。

## 7. 交互/动效规格

- 开大窗口：短 100–160 ms 像素窗/遮罩淡入；不移动或重置宿主 RTS camera。
- Hover/focus 只变亮 1px border 或文本色；禁止大型 scale/bounce。
- 列表加载使用小状态字/分页；不要旋转现代圆形 spinner，使用轻量文字 `读取中…`。
- 重要状态变化用小 toast 2–4 秒，点击可打开关联 Inspector；错误/警报可留在底栏直到处理。
- 局部窗口不滚动整个页面；每个滚动区域明确滚动条/当前 focus。
- 键盘：Esc back hierarchy、上下选择列表、Enter open/confirm、Space toggle checkbox（安全动作除外）、`/` 搜索；与 Minecraft/RTS Building remapped keys 协调，UI 聚焦时只由当前窗口消费键位。
- Pause overlay（若技术 spike 通过）在 top status 明确标识“单人已暂停”；观察者和多人不显示可操作的全局 pause switch。

## 8. Icon / 状态字形

统一有限像素字形：人/居民、镐/矿工、箱/库存、齿轮/工坊、清单/Job、床/房间、盾/警报、书/纪事、法槌/法令、心情脸。每个 icon 要有：静态像素图、active/unavailable 状态、hover 文本、中文 key label。ASCII/Pictogram 草案可先用 emoji，但正式 sprite 不使用风格混杂的系统 emoji。

## 9. UI 资产与像素技术规范

- UI logical grid 建议 16 px；边框/分隔按 1×整数像素倍增；所有 UI scale 只用整数 nearest-neighbor 缩放。
- 低分辨贴图不经过双线性抗锯齿；Minecraft GUI font 需保证中文能读，像素标题与像素图标分开，长文本采用清晰 bitmap-compatible 字体。
- UI panel 无大量 texture decoration；小边角/边框 9-slice；控件不烘焙文本到贴图。
- 语义色定为：neutral gray、stone/coal background、copper/gold selection、green ok、amber wait/stale、red blocked/danger、cyan info、purple social/story。每种语义仍配文字/icon。
- 资源目录建议：`assets/gearfort/textures/gui/{frame,icons,buttons,states}/`；新资源进 `THIRD_PARTY_ASSETS.md` 或自有版权登记。

## 10. 设计样机说明

`ui/rtsbuilding-overlay-concept.html` 是带模拟数据的布局样机，不是 MC GUI 实装，不代表实时人口/库存。之后需要在宿主 RTS Building 里做实际 screenshot/test；模块窗口在浏览器里正常不等于 Minecraft render overlay 已兼容。

## 11. UI Review 检查表

- [ ] 世界主视角未被大面积常驻控制 panel 遮挡。
- [ ] RTS Building camera/right minimap/原生 topbar safe area 没被挡/改键。
- [ ] 顶部高频 summary 与角落入口各有明确语义/tooltip。
- [ ] 打开窗口符合 DF 截图：一级/二级 tabs、左分类、密集列表、底部快捷键。
- [ ] 目标常用功能最大 3 次点击。
- [ ] 1280×720、高 UI scale、中文长文本、窄窗口截图通过。
- [ ] 使用 Tom/AE2 provider 的同一 UI Shell；provider absence/drop/stale 有明确状态。
- [ ] `preview/confirm/reject/stale/blocked` 状态完整，服务端 revision 正确。
- [ ] Keyboard/controller focus 与 RTS Building/MC 绑定键冲突测试通过。
- [ ] UI mock data 和线上真实快照视觉上明确区分，不伪装开发阶段已实现人口/机器状态。

## 12. StorageProvider 协作者交付卡

### CARD-UI-STORAGE-TSS

- **范围**：同一 UI Shell 接入 Tom’s Simple Storage/真实容器的 endpoint 浏览、搜索/过滤、观察数量/更新时间、Gearfort 真实运输 Job 状态。
- **禁止**：只读 TSS network total 后在 Gearfort index 里当作实际已入库/已拿取；无公开可靠写 API 不触发自动 transfer。
- **验收**：真实箱物品变化可回读，容器满/连接断开/stale 状态可见，居民 carrier 只按实际 ItemStack 更新，提供截图和服务端对账。

### CARD-UI-STORAGE-AE2

- **范围**：AE2 storage/network/interface 能力以同一 Shell 显示，标出 provider/network 与 endpoint owner。
- **禁止**：把 AE2 cell 数量复制成 Gearfort 虚拟库存；绕开 ME access/权限；将 Tom→AE2 接管解释成物品已自动迁移。
- **验收**：provider absent/present/disconnected、同一 endpoint 去重、AE2 自动物流 owner 与居民 hauling 不重叠、真实 transfer count 核对。
