# Mods

本开发基底不把模组 JAR 提交到 Git。

- 必装 GTM 依赖与辅助模组列在 `../manifest.json`，由 `tools/bootstrap_libs.py` 校验哈希后复制到被忽略的 `libs/`，随后 ForgeGradle `runClient` 在 `run/client/mods/` 加载。
- 自研 `gearfort-1.20.1-0.1.0.jar` 由 Gradle 构建后复制进去。
- 不要把 GTOE 模组放入这里；本基底不使用任何 GTOE 内容。
