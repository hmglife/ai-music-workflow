# 更新日志

本项目的所有重要变更都记录在这里。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [2.2.0] - 2026-12-04

### 新增

- 交付目录按项目分类：`deliveries/<项目代号>/<案子名>/`，项目代号取自命名中的 `PROJECT` 段，无法识别的放入 `_unsorted/`。
- `workflow.py delivery-dir`：按案子名返回交付文件夹路径，所有 Agent 用同一个入口。
- `workflow.py import-deliveries`：把旧位置的案子复制到当前交付目录并按项目归类，原文件保留。
- `workflow.py set-delivery-root`：修改默认交付目录时，已有案子会移动到新目录并逐文件校验；有冲突时不做任何修改。
- `workflow.py set-category`：把项目代号映射到自定义的文件夹名。
- 用户自建的 AI 工具适配文件放在 `<DATA_HOME>/adapters/`，升级 Skill 不会丢失。
- `profile_store.py import` 同时导入适配文件、交付文件夹和交付目录设置。
- `references/excel_layout.md`：Excel 版式保证和质检项说明。
- `CONTRIBUTING.md`：修改本 Skill 时必须遵守的约定。

### 变更

- 交付物默认存放在用户数据目录 `<DATA_HOME>/deliveries/`，不再依赖工作区。
- 首次使用完成三条固定指令后，开工检查会附带一次交付目录提醒；回答与否都不影响继续工作。
- `SKILL.md` 重新组织，规则集中在开头，篇幅缩减约一半。
- 空白模板默认列宽改为 A=20、B=150，单元格使用细黑边框。
- 文档改为 `README.md` + `docs/usage.md`，原 `QUICKSTART.md` 的内容并入 README。

### 修复

- “用这个模板写需求单”之类的请求被误判为“生成模板”。
- 读取交付目录状态时会改写配置文件。
- `SKILL.md` 的描述字段超过 1024 字符。
- 部分文档仍写着交付物放在工作区。

### 移除

- 不再自动扫描工作区及其上级目录里的旧归档文件夹。需要旧案子时，告诉工作流旧文件的位置即可导入。
- 打包和自检脚本（`package_skill.py`、`audit_all.py`）以及迭代流程文档移出发布包，改由维护者本地工具提供。

## [2.1.1] - 2026-12-03

### 变更

- Skill 指令文件（`SKILL.md`、`references/`、`adapters/`）统一使用英文；面向用户的文档和对话仍使用中文。
- 适配文件中的证据标签改为 `[Official]` / `[Hands-on]`。

### 修复

- 说出固定指令的同时附带文件时，被识别为提供材料，而没有执行该指令。
- 提示词生成说明中残留“没有画像也可以生成通用结果”的旧描述，与开工检查冲突。
- 适配文件模板和脚本说明中的中英混排残留。

## [2.1.0] - 2026-12-01

### 新增

- 三条固定指令（初始化 / 开始蒸馏 / 生成模板）和开工检查 `workflow.py gate`：配置、画像、模板不齐时不产出任何文档。
- `workflow.py route`：根据当前状态判断用户提供的材料对应哪一步。
- `make_template.py --blank`：没有历史文档时生成标准骨架模板。
- 没有历史文档时，可根据口述习惯生成标注来源的基础画像。
- 交付质检 `verify_delivery.py`：检查清单语言、行高、合并单元格、正文是否完整、图片、占位符和素材路径，有 FAIL 不交付。
- `build_requirement.py` 新增 `--no-expand-long-cells`、`--col-width-b`、`--no-merge-labels`。
- `collect_assets.py --lang en|cn|auto`。

### 修复

- 英文需求单配套生成了中文 `ASSETS.md`。
- 超过 Excel 单行高度上限的长正文被截断显示。现在会自动拆分到多行，文字保持完整。
- 拆分后左列标签未合并、长文本居中显示。

## [2.0.0] - 2026-12-01

### 变更

- 所有用户数据集中到 `~/Documents/ai-music-workflow/`（可用 `AI_MUSIC_WORKFLOW_HOME` 修改），Skill 目录不再包含任何个人数据。
- `profile_store.py` 改为数据目录管理工具：`init`、`paths`、`status`、`check`、`migrate`、`import`、`export`、`backup`、`stamp`。

### 升级说明

需要一次迁移，由工作流自动执行：`init` 后 `migrate`，旧位置的数据只复制不删除。

### 修复

- 画像跨多个版本升级时可能跳过中间版本要求的修订。现在按版本顺序逐条应用。
- 发布包不再包含 `.gitignore`（部分 Skill 平台不接受点文件），仓库中保留。

## [1.1.0] - 2026-12-01

未单独发布，内容随 2.0.0 一起发布。

### 新增

- 区分 WorkBuddy 和其他 Agent 的文档通道；核心 Excel 在所有环境下都由同一脚本生成。
- 交付命名规则 `<YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order`，文件夹与 Excel 同名。
- 无法安装 `openpyxl` 时的降级方案。
- 画像版本标记和升级适配表。

### 修复

- 更新已过时的 WorkBuddy 工具名称。
- 文档中提到的模板文件实际未随包提供。
- 打包脚本在 Skill 与工作区位于不同磁盘时报错。

## [1.0.0] - 2026-09-11

首个公开版本。

### 新增

- 从设计师过往需求文档蒸馏个人画像。
- 根据想法生成符合模板版式的 Excel 需求文档。
- Suno、Lyria 提示词适配文件，以及新增工具的适配模板。
- 针对音乐公司交付成品的反馈文档。
- 交付文件夹自动归档参考图片、视频和音频，并生成 `ASSETS.md`。
- 依赖按需自动安装。

[2.2.0]: https://github.com/hmglife/ai-music-workflow/releases/tag/v2.2.0
[2.1.1]: https://github.com/hmglife/ai-music-workflow/releases/tag/v2.1.1
[2.1.0]: https://github.com/hmglife/ai-music-workflow/releases/tag/v2.1.0
[2.0.0]: https://github.com/hmglife/ai-music-workflow/releases/tag/v2.0.0
[1.0.0]: https://github.com/hmglife/ai-music-workflow/releases/tag/v1.0.0