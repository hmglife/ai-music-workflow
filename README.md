# ai-music-workflow

> 给**游戏音频策划**的音乐设计工作流 —— 一个标准 Skill，可在 [WorkBuddy](https://www.workbuddy.cn)
> 以及任何支持 Skill 的 Agent（Google Antigravity、Claude Code 等）里使用。
>
> *An AI-assisted music design workflow for game audio designers.*

把一句「想要个紧张点的大厅音乐」，变成一份**排版和你手写的一模一样**的专业需求文档；
再按需转成 AI 作曲工具的精准提示词，或转成给音乐公司的修改反馈文档。

---

## 它解决什么问题

音频策划的日常不是写文档，但**文档写不清楚，返工的是整个制作周期**。这套工作流针对三件事：

| 痛点 | 它怎么做 |
|---|---|
| 每次写需求都在重新组织语言，风格还不统一 | 先**学习你过往的真实文档**，之后按你的语气、术语、字段习惯来写 |
| 手动排版 Excel，字体行高总是对不齐 | **填充你自己的模板**而非新建表格，字体、行高、列宽原样继承 |
| 参考图、录屏、临时曲散落在聊天记录里 | 自动归档成**能整包发给音乐公司的交付文件夹** |

产出长这样——不是一个孤零零的 Excel，而是对方拿到就能开工的一整包（文件夹与文档同名）：

```
音乐设计/20260901_GameX_StudioX_battle_arena_music_order/
├── 20260901_GameX_StudioX_battle_arena_music_order.xlsx   需求文档（版式 = 你的模板）
├── Image/                概念图、关键视觉
├── Video/                参考录屏
├── Audio/                临时参考曲、哼唱
└── ASSETS.md             每个素材是什么、为什么重要
```

---

## 三个阶段，各自独立

你需要哪一步就用哪一步，它不会硬拉着你往下走。

1. **学习你的风格** —— 读你过往的需求文档，提炼出写作语气、审美倾向、各音乐类型的惯例
2. **生成需求文档** —— 一句想法 → 结构完整、版式统一的 Excel（日常主要用这个）
3. **把需求往下走** —— 分两条路：
   - **交给 AI 作曲** → 生成 Suno / Lyria 的精准提示词（严格依据各平台官方文档，附调优建议）
   - **交给音乐公司** → 听完成品后生成结构化的修改反馈文档

---

## 安装

1. 到 [Releases](https://github.com/hmglife/ai-music-workflow/releases) 下载最新的 `ai-music-workflow-x.y.z.zip`
2. 解压，把整个 `ai-music-workflow` 文件夹放进**你所用 Agent 的技能目录**：
   - WorkBuddy 个人使用：`~/.workbuddy/skills/`
   - WorkBuddy 团队共享：`<项目>/.workbuddy/skills/`
   - 其他 Agent：它自己的 skills 目录
3. 没有第三步：**第一次使用会自动在 `~/Documents/ai-music-workflow/` 建好数据根**（画像、
   源文档、模板、调优笔记都放这里），旧机器的数据可以整包导入。技能目录本身不含任何用户数据，
   以后升级直接替换即可。

**不需要装 Python，不需要敲 `pip`。** 只要有 Python 3 和一个终端，缺少的组件工作流会在需要时
自己补上。核心 Excel 由 Skill 自带脚本（`openpyxl`）生成，不依赖 WorkBuddy 或任何宿主工具。

然后在对话里说人话就行：

> 「帮我写一份 Lobby 音乐需求文档」
> 「把这个需求转成 Suno 提示词」
> 「我听了音乐公司做的成品，帮我写反馈」

完整上手请看 **[QUICKSTART.md](QUICKSTART.md)**（5 分钟），详细说明看 **[USAGE.md](USAGE.md)**。

---

## 关于模板（发布包不含）

**公开发布版不附带任何 Excel 模板**：模板带着某位设计师的团队字体、行高和字段习惯，
既属于私人工作资料，也不该替别人决定版式。`~/Documents/ai-music-workflow/templates/` 由首次使用时创建，
初始为空。

安装后第一件事：把一份你写过的真实需求文档交给工作流，说一句
「用这份文档做成我的 CG 模板」——字体、行高、列宽、边框原样保留，只清空内容，
之后每一份需求单都和你手写的一样。没有现成文档也能先用默认两列表，只是不带你的版式。

---

## 隐私

这个工作流会学习你的真实工作文档，所以隐私边界是硬性设计，不是口头承诺：

- **技能目录里没有任何用户数据**。画像、蒸馏源文档、私人模板、调优笔记统一放在
  `~/Documents/ai-music-workflow/`（可用 `AI_MUSIC_WORKFLOW_HOME` 改位置），升级 / 重装 / 删除
  Skill 都碰不到它
- **整包管理**：一个文件夹即可备份或迁移（`profile_store.py export` / `import`）。
  注意 `inbox/` 是真实需求文档，若「文档」目录开启网盘同步，建议把数据根指到不同步的位置
- 打包脚本仍会在生成压缩包后**重新开包自检**，发现任何私人文件就**删包并报错**，作为兜底

示例文档（若随包分发）全部脱敏（`GameX` / `Character A` 这种占位）。

---

## 兼容性提醒

**文档通道按环境分工**（详见 `references/document_channels.md`）：

| 工作 | WorkBuddy | 其他 Agent |
|---|---|---|
| 读取 Word / Excel / PDF | 内置 `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-sheetagent` | Agent 自带读取工具，否则 `scripts/read_materials.py` |
| 生成核心 Excel | **`build_requirement.py` 填模板** | **同一个脚本** |
| 额外要 Word / PPT | `workbuddy-docx` / `workbuddy-pptx` / `workbuddy-local-office-edit` | Agent 自带 Office 工具，否则同名 `.md` |

WorkBuddy 会因为「生成 Excel」自动触发内置的表格能力，这是正常的：它负责读取与检查，
**最终交付的 Excel 仍由模板填充脚本产出**——通用生成器不读模板，会丢掉团队字体和行高。

还有一条硬约束：需求文档常常要发给外部音乐公司，所以 **Excel 里的参考图必须是传统嵌入图**。
某些工具会写成 Excel 365 的「单元格内图片」，在旧版 Excel、WPS 和邮件预览里会显示成
`#VALUE!` —— 对方打不开图，这份文档就废了一半。

---

## 版本

当前 **v2.1.0**。版本号规则和完整改动历史见 [CHANGELOG.md](CHANGELOG.md)。

2.1.0 起多了三件自动做的事：交付前跑一遍**质检闸门**（`scripts/verify_delivery.py`，有 FAIL 不交付）；
`ASSETS.md` 跟随交付语言（英文需求单不再配中文清单）；长需求正文会自动分节排版、左列合并，
**不会被压短或截断**。

AI 音乐平台会**下线**旧模型（Suno 在 2026-09-09 一次性退役了 v4 到 v5.5），
所以每个适配器都记录了官方来源和最后核对日期。重要项目开工前先扫一眼日期。

---

## License

MIT
