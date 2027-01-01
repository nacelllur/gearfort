# Gearfort 模块状态

## 目标与边界
- 独立 Forge 1.20.1 整合包与模组：DF 风格据点管理 + Minecraft 第一人称沙盒 + GTM 真实工业。
- Gearfort 拥有居民/劳动/工单/房间/区域/优先级/库存索引；真实方块、实体物品、容器和 GTM RecipeLogic 保持各自权威。
- 不引入 GTOE 内容；不并行维护 MineColonies/DF 居民账本；不抽象离线加工。

## 仓库
- 仓库：`nacelllur/gtoecore`，模块路径 `modules/gearfort`。
- 工作树：`D:/opencode gtoecore/pr-worktrees/gearfort`。
- 分支：`feature/gearfort-import`。
- 关联本地 MR：`D:/opencode gtoecore/merge-requests/pending/MR-20270101-024315-gearfort-8c47d85c.md`。

## 依赖与版本
- Minecraft 1.20.1、Forge 47.x、Java 17、GTM 7.5.3、LDLib。
- 目标内容：Steam + LV–UHV 九档。
- 可选整合包内容需先通过兼容/许可/side/依赖闭包检查，写入锁文件后才进入标准 profile。
- 车万女仆是可选劳动力集成：女仆实体/任务由原模组拥有，Gearfort 只做独立的工区与真实入库桥接。

## 成熟度
- 当前：M2（骨架）；此前有启动进入世界证据，但资产缓存/退出路径尚未闭环，不据此报 M3/M4。
- 当前主切片：Charter founding 技术竖切片；玩家第一步是宪章定址。其后按 `docs/IMPLEMENTATION_BLUEPRINT.md` CARD-01/02 建立坐标与 Job/Reservation 契约，再做真实方块采矿/居民物流/GTM I/O。

## 验收层级
- L0：diff、静态检查、纯 Java 模拟回归、许可证与清单检查。
- L1：离线 Gradle build/check、资源与注册数据验证。
- L2：隔离客户端/专用服务端加载，实体、能力、存档读回和玩法闭环。
- L3：最终整合包、多人、长时性能、升级/回滚与发布验收（仅集成会话负责正式部署）。

## 当前阻塞
1. 工程 Forge 开发依赖版本与可运行 smoke runtime 不一致，资产 bootstrap 和完整退出码需修正。
2. 当前代码还是 M2 骨架；真实居民、世界方块事务、Work Detail/Job/Stockpile 与真实 GTM adapter 仍待实现。
3. 单人全局暂停要验证能冻结 Minecraft/GTM/实体真实 tick；没有 spike 证据前不做玩家承诺。
4. 世界生成、完整社会/病理/军事/司法/贸易等目标需要拆成依赖切片，不得并行堆空壳。
5. 车万女仆与 GTM 7.5.3 共存、任务区域隔离和产物交接尚未实测；第三方素材逐项核许可。

## 回滚
- 代码按 MR/提交回滚；pack 依赖由 lock 还原；世界存档先备份并通过 NBT 版本迁移策略升级，禁止直接改共享实例。

## 下一提交
- 实现 Charter founding：选址 Preview → server Confirm → FortressId/owner/dimension/origin 持久化 → UI 可回读；不生成尚未定案的开局居民或物资。
