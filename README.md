# ai-music-workflow

面向游戏音频策划的音乐需求工作流 Skill。它先学习你过往需求文档的写法，然后根据你的想法生成沿用你团队版式的 Excel 需求文档，再按需生成 AI 音乐工具的提示词，或者针对音乐公司的交付成品写反馈文档。

可在 [WorkBuddy](https://www.workbuddy.cn) 以及其他支持 Skill 的 Agent（如 Claude Code、Google Antigravity）中使用。

## 功能

- **学习写作习惯**：从过往需求文档中提炼语气、字段习惯、审美倾向和各类音乐的惯例，保存为个人画像。
- **生成需求文档**：直接填充你自己的 Excel 模板，字体、行高、列宽、边框与原文档一致。
- **整理交付文件夹**：参考图、视频、临时曲等素材随文档一起归档，并生成素材清单 `ASSETS.md`。
- **AI 音乐提示词**：内置 Suno、Lyria 适配，规则来自各平台官方文档；可以自行添加其他工具。
- **音乐公司反馈**：按时间点或整体印象生成结构化的修改意见文档。

## 环境要求

- Python 3，以及 Agent 可以调用的命令行环境。
- Python 依赖（`openpyxl`、`Pillow`、`python-docx`）在需要时自动安装，无需手动操作。

## 安装

1. 从 [Releases](https://github.com/hmglife/ai-music-workflow/releases) 下载最新的 `ai-music-workflow-x.y.z.zip`。
2. 解压后，把 `ai-music-workflow` 文件夹放到 Agent 的 skills 目录：
   - WorkBuddy：`~/.workbuddy/skills/`（个人）或 `<项目>/.workbuddy/skills/`（团队共享）
   - 其他 Agent：参考其文档中的 skills 目录位置
3. 升级时直接替换整个文件夹。你的数据不在 Skill 目录里，不受影响。

## 快速开始

首次使用需要依次完成三条指令，完成前工作流不会产出文档。

| 对 Agent 说 | 作用 |
|---|---|
| 初始化 | 创建用户数据目录 `~/Documents/ai-music-workflow/` |
| 开始蒸馏 | 提供几份过往需求文档（发文件、给路径、粘贴内容均可），生成个人画像 |
| 生成模板 | 提供一份真实需求单，生成你的 Excel 模板；没有的话可以先用标准骨架 |

之后直接说需要什么：

```
帮我写一份大厅音乐的需求文档
把这份需求转成 Suno 提示词
我听完了音乐公司的小样，帮我写反馈
```

换了电脑或重装过？告诉 Agent 旧数据目录或备份 zip 的位置，说“帮我导入”即可，不需要重新蒸馏。

## 交付文件夹

每个需求生成一个独立的文件夹，可以整包发给音乐公司：

```
deliveries/
└── GameX/
    └── 20260901_GameX_StudioX_battle_arena_music_order/
        ├── 20260901_GameX_StudioX_battle_arena_music_order.xlsx
        ├── Image/
        ├── Audio/
        └── ASSETS.md
```

- 命名规则：`<日期>_<项目>_<制作方>_<场景>_<主题>_music_order`，反馈文档以 `_music_feedback_v<N>` 结尾。
- 默认按项目分文件夹，项目未知时放在 `_unsorted/`。
- 默认位置是 `~/Documents/ai-music-workflow/deliveries/`，可以修改；修改后已有案子会一起移动过去。

## 数据与隐私

所有个人数据集中在一个目录，与 Skill 分开存放：

```
~/Documents/ai-music-workflow/
├── profile.md       个人画像
├── inbox/           用于蒸馏的历史文档
├── templates/       Excel 模板
├── feedback/        提示词调优记录
├── adapters/        自行添加的 AI 工具适配
└── deliveries/      交付文件夹
```

- 发布包不包含任何模板、画像或示例需求单。
- `ASSETS.md` 只记录相对路径，不会暴露本机目录结构。
- 如果“文档”目录开启了网盘同步，可以用环境变量 `AI_MUSIC_WORKFLOW_HOME` 把数据目录放到不同步的位置。

## 文档

- [使用说明](docs/usage.md)：完整功能说明和常见问题
- [更新日志](CHANGELOG.md)
- [贡献指南](CONTRIBUTING.md)：修改本 Skill 时需要遵守的约定

## 许可证

[MIT](LICENSE)
