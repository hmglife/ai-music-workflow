---
name: ai-music-workflow
description: A complete workflow for audio/music designers. It (1) distills the designer's own past requirement docs into a reusable personal profile (working style + aesthetic + how they write briefs), (2) turns a new music idea into a polished, template-conformant Excel requirement document, and (3) takes that requirement forward two ways — either generate accurate prompts for AI music tools (Suno, Lyria, or any new tool via a pluggable adapter) and tune them by feedback, OR, when the music is produced by a professional music studio instead of AI, write a structured feedback document (Excel) after the designer listens to the studio's delivery. Use when the user wants to plan music, write a music requirement document, generate AI-music prompts, or write a feedback document on a studio's music. Three fixed commands — 初始化 / 开始蒸馏 / 生成模板 — must be completed in order before any producing task; a workflow gate enforces this. 触发词：初始化、开始蒸馏、生成模板、音乐需求文档、音乐需求单、写需求、AI 音乐提示词、Suno、Lyria、音乐公司反馈、修改意见、蒸馏我的风格。
agent_created: true
author: hmglife
version: "2.1.0"
---

## 执行前必读 / 硬规则速查（先照这张表做，再读后面的细节）

本 Skill 既能在 **WorkBuddy** 里跑，也能在任何支持 Skill 的 Agent（如 Google Antigravity）里跑。
先判环境，再按下表分工。**核心 Excel 的生成路径在所有环境里完全一样。**

### 0. 三条固定指令（开工前必须依次完成）
**初始化 → 开始蒸馏 → 生成模板**。任何产出类工作（需求单 / 提示词 / 反馈文档 / 素材归档）
在这三项齐备前一律拦住，先引导用户补齐，不能跳过、也不能用「通用版先凑合」。

| 固定指令 | 作用 | 前置 |
|---|---|---|
| **初始化** | 生成 `<DATA_HOME>` 与配置（`data_home.json` + `workflow.json` + `inbox/` `templates/` `feedback/` + 说明） | 无；幂等，不覆盖已有画像 / 模板 |
| **开始蒸馏** | 从任意来源的材料产出 `profile.md` | 已初始化 + 有材料 |
| **生成模板** | 从任意真实需求单造模板；没有现成文档时可生成标准骨架 | 已初始化 + 有画像 |

命令：`python scripts/workflow.py init|status|gate|route`。**状态以真实文件为准**，
不以「已完成」标记为准；配置损坏 / 画像丢失 / 模板目录空都会重新把对应指令设为必做。
材料导入方式不限：发文件、给路径、贴内容、@ 引用、整包导入都算，由 `route` 结合当前状态
判断用户正在做哪一步指令。`<DATA_HOME> = ~/Documents/ai-music-workflow`
（可用 `AI_MUSIC_WORKFLOW_HOME` 覆盖），一律用 `profile_store.py paths` 解析，不要写死；
没有 Documents 目录时脚本自动回退 `~/.ai-music-workflow/`。技能目录里没有任何用户数据。

### 1. 判断环境
| 当前会话里能用什么 | 判定 | 文档通道 |
|---|---|---|
| `workbuddy-office-routing` / `workbuddy-sheetagent` / `workbuddy-docx` / `workbuddy-pptx` / `workbuddy-local-office-edit` / `present_files` | WorkBuddy | 用第 2 表的 WorkBuddy 列 |
| 没有上面这些，但 Agent 自带文档 / Office 工具 | 其他 Agent | 用该 Agent 自带的工具读取、出 Word/PPT |
| 都没有 | 纯脚本环境 | 只用本 Skill 的 `scripts/`；Word/PPT 降级为 Markdown |

### 2. 通道分派（不要搞混）
| 工作 | WorkBuddy | 其他 Agent / 纯脚本 |
|---|---|---|
| **读取**已有 Word / Excel / PDF / 图片（蒸馏、看需求单、看成品反馈） | 优先内置：Word/Excel 先 `workbuddy-office-routing`，表格读走 `workbuddy-sheetagent`、Word 走 `workbuddy-docx`，PDF 走 `workbuddy-pdf`，图片用内置看图能力 | 宿主自带读取工具；没有就用 `scripts/read_materials.py` |
| **生成核心 Excel**（需求单 / 反馈单） | **始终 `scripts/build_requirement.py` 填模板** | **始终 `scripts/build_requirement.py` 填模板** |
| **Excel 里的参考图** | **始终 `build_requirement.py --image`** | **始终 `build_requirement.py --image`** |
| 生成 **Word / PPT**（用户额外要才做） | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-pptx`；改已有文件用 `workbuddy-local-office-edit` | 宿主自带的 Office 工具；都没有就写同名 `.md` 并说明 |
| 修改已生成的文档 | `workbuddy-office-routing` → `workbuddy-local-office-edit`（改单元格，保持预览同步） | 重跑 `build_requirement.py` 重新生成 |
| 交付呈现 | `present_files`（Excel + `ASSETS.md` 一起给） | 列出交付夹的完整路径 |

**与 WorkBuddy 强制路由的相处方式**：WorkBuddy 会因为「生成 Excel / 读取 Word」自动触发
`workbuddy-sheetagent` / `workbuddy-office-routing`，这是正常的，**不要和它对抗，也不要禁止它**。
让它负责**读取、检查，以及用户额外要的数据加工**；但**不要让它从零生成或重排这份交付 Excel**——
通用生成器不读 `<DATA_HOME>/templates/`，会丢掉团队字体、行高、列宽和嵌图兼容性。核心 Excel 只由脚本产出。

### 3. 四条不可违反
1. **核心 Excel 只走模板填充**（`build_requirement.py`）；任何「从零新建工作簿」的通用生成器都会毁掉版式。
2. **Excel 图片只走 `--image`**；宿主的「单元格内图片」在旧 Excel / WPS / 邮件预览里会显示 `#VALUE!`。
3. **前置闸门优先于「只做用户要的那一步」**：任何产出类请求先过闸门，缺哪条固定指令就引导哪条；闸门放行后再只做用户要的那一步，做完就停；交付时把 Excel 和 `ASSETS.md` 一起给。
4. **交付前跑 `scripts/verify_delivery.py`**：有 FAIL 一条都别交付；WARN 也要如实告诉用户
   （尤其是还没补齐的参考音频）。检查项见 "Delivery quality gate"。

### 4. 交付命名（照抄公式，不要自创）
`<DELIVERY_ROOT>/<DELIVERY_NAME>/<DELIVERY_NAME>.xlsx`
`<DELIVERY_NAME> = <YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order`
（反馈单把结尾换成 `_music_feedback_v<N>`）。完整规则见「Output location & naming」。

### 5. 每次开工先过闸门（强制）
```bash
python scripts/workflow.py status --json      # 看缺哪一步
python scripts/workflow.py gate --for work    # 产出类任务前必跑；退出码 1 = 拦截
```
返回 `allowed=false` 时**只做引导**：把 `guidance` 原样告诉用户，等他完成 `required_command`
对应的固定指令，再重新跑 gate。缺画像 / 缺模板时不得用默认两列表「先做出来再说」。
`--for init|distill|template` 用于检查这三条指令自身的前置；`route --text "..." --attachment
--paths <...>` 把用户的自然语言 / 附件 / 路径映射到当前该做的指令。

### 6. 画像版本与模板状态
过闸门后再跑一次 `profile_store.py check`：`OUTDATED` 按适配表逐行修订（先 `backup` 再 `stamp`），
`NEEDS_MIGRATE` 静默 `init` + `migrate`（只复制不删）。模板以 `<DATA_HOME>/templates/` 里真实
存在的 `.xlsx` 为准；**空目录不是正常状态，而是「生成模板」未完成**，回第 5 节引导。

> 后面的章节和 `references/*.md` 是细节，按需再读；上面这张表是**必须先执行**的。

---

# AI Music Workflow

A reusable workflow built for **audio / music designers (音频策划)**. It learns one designer's
personal style once, then helps them go from a raw idea → a clean requirement document →
accurate AI-music prompts on any platform.

This skill is designed to be **packaged and shared** with other audio designers, and to run in
WorkBuddy as well as in any other Skill-capable Agent. **The skill folder contains zero personal
data**: the distilled profile, source documents, private templates and tuning notes all live in one
user-owned folder (`<DATA_HOME>`, see the rule card above). Deliverables go to the user's workspace,
not into the skill folder and not into the data home.

---

## How to talk to the user (keep the machinery invisible)

The internal structure (stage numbers like "Stage 3B", the workflow gate, adapters, scripts,
feedback files) is **for you, not for the user**. To the audio designer it should feel like a
natural, capable collaborator — not a state machine narrating its own steps.

- **Never expose internal labels.** Don't say "这是 Stage 3B" / "进入阶段二" / "触发画像门控" /
  "调用 build_requirement.py". Just do the thing and talk about the work in human terms
  (e.g. "收到，你是听了音乐公司的成品想写修改反馈对吧？我确认两点就帮你整理成反馈文档。").
- **Don't announce mechanics.** No "我先检查是否存在 profile.md"; instead, if you haven't learned
  their style yet, say it naturally: "我还没熟悉你的写法，先看几份你以前的需求会更贴你的风格。"
- **Ask like a colleague, not a form.** Confirm the few things you genuinely need, in their language,
  without listing your internal checklist.
- **Stay results-first.** Lead with what you produced or need; keep any process talk to a minimum.
- It's fine to be transparent if the user *asks* how it works — then explain plainly. By default,
  keep it seamless.

---

## Setup chain, then the stages

**Three fixed commands gate every producing stage.** A clean install has no config, no profile
and no templates; the skill must not produce anything until all three exist.

```
初始化 → 开始蒸馏 → 生成模板 → [ Stage 2 / 3A / 3B 可以开工 ]
```

| Command | What the agent does |
|---|---|
| 初始化 | `python scripts/workflow.py init` (idempotent, creates `<DATA_HOME>` + `workflow.json`); for a machine move use `profile_store.py import --from <path>` instead |
| 开始蒸馏 | read whatever material the designer handed over (files, paths, pasted text, or — with no documents — their spoken habits, producing a clearly marked baseline profile), write `<DATA_HOME>/profile.md`, show a summary and ask for corrections |
| 生成模板 | `make_template.py --source <real brief> --out <DATA_HOME>/templates/<Type>.xlsx --clear-values`; with no real document, `--blank` builds a neutral skeleton after confirming |

Call `python scripts/workflow.py gate --for work` before Stage 2 / 3A / 3B. Exit code 1 means
BLOCKED: relay its `guidance` verbatim, complete the named command, then re-run the gate. There is
no "generic output is fine for now" exception.

**Materials can arrive in any form** — an attachment, a pasted path, an @-reference, pasted
text, a whole old data home, or a backup zip. Classify the action with
`python scripts/workflow.py route --text "<utterance>" [--attachment] [--paths <p>...]`;
it uses the CURRENT state as the tie-breaker:

| What arrived / was said | Current state | Route to |
|---|---|---|
| any document, no producing verb | not initialized | 初始化 (then receive it) |
| any document, no producing verb | initialized, no profile | 开始蒸馏 (distillation input) |
| a spreadsheet brief, no producing verb | profile exists, no template | 生成模板 (template source) |
| 初始化 / 开始蒸馏 / 生成模板 | any | that command (its own preconditions still apply) |
| 帮我写需求 / 生成提示词 / 写反馈 | any | gate → that stage, or the missing command |
| 帮我接过来 / 导入旧数据 | any | 初始化 + `import` (a migration, not a re-distillation) |


```
Stage 1  Distill profile   →  Stage 2  Requirement doc  →  Stage 3  Take it forward
  (learn the designer)         (idea → Excel)               ├─ 3A  AI-music prompts (Suno / Lyria / …)
                                                            └─ 3B  Feedback doc (studio-produced music → Excel)
```

Stage 3 has **two branches** depending on who makes the music:
- **3A — AI tools**: generate platform-accurate prompts and tune them by feedback.
- **3B — Professional studio**: the requirement is sent to a music studio (not AI); after the
  designer listens to the studio's delivery, write a structured **feedback document** (Excel).

**CRITICAL — after the gate passes, do only what the user asked.** Read the user's request and decide the target:

| User intent | Run | Then stop after |
|---|---|---|
| "学习我的风格 / 蒸馏我的资料 / 重新蒸馏" | Stage 1 | Stage 1 |
| "帮我写需求文档 / 把这个需求整理成 Excel" | gate → Stage 2 | **Stage 2** |
| "给我生成 Suno/Lyria 提示词 / 这个需求怎么做成音乐" | gate → (Stage 2 if no doc) → **3A** | Stage 3A |
| "我听了音乐公司做的成品，帮我写反馈 / 写修改意见" | gate → **3B** | Stage 3B |
| "从头到尾走一遍" | 1 → 2 → 3A | Stage 3A |

Distinguish 3A vs 3B by **who produced the music**: AI tool → 3A; a human studio's delivered file
that the designer has listened to → 3B. If the user says "写反馈/修改意见" and it's clearly about a
studio's finished track (not an AI prompt result), go to **3B**.

Do **not** silently continue past what was asked. After Stage 2, if unsure, ask:
"需求文档已生成。接下来是要生成 AI 提示词，还是这首交给音乐公司做、之后我帮你写反馈文档？"

---

## Dependencies: handle them yourself, never make the designer install anything

A **Python 3 interpreter and a shell must exist** (provided by the system or the host Agent); this section
is about Python *packages*, not about installing Python itself. The user of this skill is an
**audio designer, not a Python user**. "Run `pip install openpyxl`" is a
wall at step one, and it is also frequently the *wrong* instruction: the interpreter running these
scripts is often a host-managed one, so whatever `pip` resolves to in the designer's own shell may
install into a different environment and leave the error in place.

So dependency management is **your job, silently**:

1. Before the first script run of a session (or the moment a script reports a missing dependency),
   run the installer with **the same interpreter you use for the other scripts**:
   ```bash
   python <skill>/scripts/ensure_deps.py --for excel   # or: image | word | all
   ```
   It installs into `sys.executable`, skips what is already present, and is safe to re-run.
2. Then retry the original command. Do not report the missing-dependency step to the designer at
   all — it is plumbing, and narrating it just makes the tool feel fragile.
3. **If installation genuinely fails** (no pip, no network, locked-down environment), do not relay
   the raw pip command as a to-do. Say in plain language what is degraded and offer the path
   forward — e.g. "参考图这次没能嵌进去，文档其他部分都正常，我把图放在交付夹的 `Image/` 里了"
   (a missing `Pillow` only costs the embedded image; the document itself still generates).
4. **If `openpyxl` itself cannot be installed, do not abort the delivery.** This is the one
   environment-dependent failure: the script cannot run. Degrade in this order —
   a. WorkBuddy → let `workbuddy-sheetagent` build the workbook from the same field values; any
      other Agent → use its own spreadsheet tool. Say plainly that the house template
      (font / row heights) could not be inherited this time.
   b. No host spreadsheet tool either → write `<DELIVERY_NAME>.md` with the same fields into the
      delivery folder and say Excel could not be produced in this environment.
   c. Either way, still archive the assets and refresh `ASSETS.md`; never leave the designer with
      nothing, and never pretend the template was used.

   This fallback is a **degraded path, not an alternative channel**: whenever the script runs, the
   core Excel comes from the script.

Only `openpyxl` is close to always-needed. `Pillow` matters only when embedding a reference
picture, and `python-docx` only when distilling from `.docx` source documents —
`collect_assets.py`, `profile_store.py`, `workflow.py`, `ensure_deps.py` and
`package_skill.py` are standard-library only and always work.

---

## Always do this first: workflow gate, then profile gate

At the start of **any** task, run the workflow gate first, then the data-home check. **Never
guess a path** — the scripts are the only source of truth:

```bash
python <skill>/scripts/workflow.py gate --for work   # exit 1 = BLOCKED, relay its guidance
python <skill>/scripts/workflow.py status --json     # prerequisites: init / profile / templates
python <skill>/scripts/profile_store.py check        # schema + legacy + profile version
python <skill>/scripts/profile_store.py paths        # every path the skill uses
python <skill>/scripts/profile_store.py path         # the active profile, or exit 1
```
Use `--for init|distill|template` when the user is doing one of the three setup commands, and
`workflow.py route` when their input is a document, a path or free-form speech.

**All user data lives in ONE folder** — `<DATA_HOME>`, resolved at runtime by
`profile_store.py paths` (default `~/Documents/ai-music-workflow`, overridable with
`AI_MUSIC_WORKFLOW_HOME`):

```
<DATA_HOME>/
├── profile.md          distilled profile + profile.bak-* automatic backups
├── inbox/              past requirement documents for distillation
├── templates/          the designer's own Excel templates
├── feedback/           AI-prompt tuning notes
├── data_home.json      schema/version marker
└── README.md           what this folder is / how to back it up
```

The skill folder contains **zero personal data** — replacing or deleting it cannot hurt the
designer. Pre-2.0.0 locations (`~/.workbuddy/ai-music-workflow/` and `<skill>/data/`) are still
**read** as a fallback and are migration sources, never write targets.

### Handle `check`'s status

| Status | What to do |
|---|---|
| `CURRENT` | Load the profile and continue. |
| `NEEDS_MIGRATE` | Run `profile_store.py init` then `migrate` (copies legacy data, deletes nothing), then re-run `check`. Do this silently — it is plumbing. |
| `OUTDATED` | Apply **every table row newer than the profile's marker** (all rows for an unmarked legacy profile), in ascending order. A later "no content change" row never cancels an earlier row's required edit. Revise only the sections each row lists; `backup` → write → `stamp`. Show a short summary. Never re-distil, never touch voice / aesthetics / fields / confirmed decisions. |
| `NO_PROFILE` | Guide the 开始蒸馏 command (or import an old data home). |

`check` also verifies the data home's `schema_version`: a bump means `init` (idempotent, refreshes
the structure) — **not** a rewrite of the designer's files. `stamp` writes a
`_Skill version: X.Y.Z_` marker near the top of the profile and auto-backs up the previous copy.

**If no profile exists** → **ask before assuming they're a new user.** It usually means they
upgraded or changed machines:

> "我这边还没有你的画像。你之前蒸馏过吗？如果有，把旧的数据文件夹（或备份 zip）路径给我，
> 我一次接过来，不用重新蒸馏。"

Run the import yourself — a whole data home, an old skill folder, an extracted backup, a bare
`profile.md`, or a `.zip` all work:
```bash
python <skill>/scripts/profile_store.py import --from "<whatever path they gave>"
```
Then show a short summary of what was imported so they can verify it. For a machine move,
`export --to <backup.zip>` packs the whole data home into one file.

**If they're genuinely new** → guide 开始蒸馏 (`references/distillation.md`):
> "目录已经建好，还差你的画像。把过往需求文档发我、给个路径、直接贴内容，或指定一个文件夹
> 都行，然后说「开始蒸馏」。"

There is no trivial-request exception: the gate applies to every producing task. A missing
config, profile or template is always resolved by guiding the matching fixed command first.

### Rules you must not break

- **Run the workflow gate before any producing task**; never substitute a generic document for a
  missing profile or template.
- **Always write to `<DATA_HOME>`**, never into the skill folder. `profile_store.py` resolves it.
- `migrate` / `import` **copy, never delete**. Old files are left where they were.
- Before re-distilling, run `backup`. Overwrites are auto-backed-up anyway.
- `status` prints every path, the live profile, the schema version and existing backups.
- Never re-distil just because a path looks unfamiliar, and never invent preferences.

> Resolve the **skill** folder at runtime (the directory containing this SKILL.md). `adapters/`,
> `scripts/`, `references/` are relative to it; **user data is not**.

---

## Output location & naming (important)

**Deliverables go to the user's current workspace, never into the skill folder.**

Match the designer's real archive: their existing deliveries look like this — the folder and the
document share **exactly the same name**:

```
音乐设计/
└── 20260901_GameX_StudioX_battle_arena_music_order/
    ├── 20260901_GameX_StudioX_battle_arena_music_order.xlsx
    ├── Image/   Video/   Audio/   ASSETS.md
```

### Name formula (copy it literally)

```
<DELIVERY_NAME> = <YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order
<DELIVERY_DIR>  = <DELIVERY_ROOT>/<DELIVERY_NAME>/
<DOC>           = <DELIVERY_DIR>/<DELIVERY_NAME>.xlsx
```

| Segment | Rule | Examples |
|---|---|---|
| `YYYYMMDD` | 需求发起日期，8 位无分隔；用户指定日期就用他的 | `20260901`, `20260908` |
| `PROJECT` | 项目代号，保留其原始大小写 | `GameX`, `ProjectY` |
| `STUDIO` | 音乐制作方，首字母大写 | `StudioX` |
| `SCENE` | 场景 / 音乐类型，小写 | `login`, `lobby`, `battle`, `story`, `cg` |
| `SUBJECT` | 角色 / 主题，小写、多词用 `_` | `hero`, `rival`, `duo`, `arena` |
| suffix | 固定结尾 | `_music_order` |

- **反馈单**：前面各段相同，结尾换成 `_music_feedback_v<N>`，例如
  `20260908_GameX_StudioX_login_hero_music_feedback_v1`。
- 段间只用 `_`；基本名里不放空格、中文、版本号，日期只出现在最前面。
- 字段确实不知道时填 `PROJECT=MUSIC`、`STUDIO=Studio`、`SCENE=music`、`SUBJECT=theme`；
  **不要编造项目名**，缺关键信息就先问一句。
- 文件夹与主 `.xlsx` **必须同名**。

### Delivery root

1. 在当前工作区根目录找现有的 `音乐设计/` 归档目录；没有就往上一级找。
2. 找到就直接用，**不要再套一层 `output/`**。
3. 都没有 → 在工作区根新建 `音乐设计/`；工作区不可写 → 退回 `<workspace>/output/`。
4. `<workspace>` 运行时解析，不要硬编码。

```
<DELIVERY_ROOT>/<DELIVERY_NAME>/
├── <DELIVERY_NAME>.xlsx   requirement / feedback document
├── Image/    concept art, key visuals, video stills
├── Video/    reference footage the designer sent
├── Audio/    temp tracks, voice memos, studio deliveries
├── Other/    pdf, zip, project files …
└── ASSETS.md manifest: what each file is + a note on why it matters
```

Only the kind folders that actually receive files are created — a delivery with one reference image
has `Image/` and nothing else.

**Asset file names** (inside those folders): keep a descriptive original name as-is
(`Reference Music.wav`, `Arena Scene Capture.mp4`). Rename meaningless ones (`IMG_1234.jpg`,
`audio_final_3.wav`) following the same archive's habits —
`20260901 Hero Login Motif Reference1.wav`, `Hero_Key_Visual.jpg`,
`Arena_Scene_Still.png`, `Reference Video.mp4`. Spaces or underscores are both fine; the name
must say what the file is and what it is for. `collect_assets.py` copies without renaming — rename
the copied file afterwards if needed, then re-run `collect_assets.py --out-dir <folder>` (no
`--asset`) to refresh `ASSETS.md`.

- **Always archive the designer's materials** with `scripts/collect_assets.py` — see
  "Archiving the designer's materials" below. A delivery that references "参考那个视频" without
  shipping the video is incomplete.
- **All of the designer's files live in `<DATA_HOME>`**, never in the skill folder: private
  templates, inbox source documents, tuning notes and the distilled profile. If the data home is
  missing, run the 初始化 command (`scripts/workflow.py init`); for an older install, `migrate`. Deliverables
  (below) are a separate thing — they go to the user's workspace, not into the data home.
- This keeps the skill clean and portable for sharing, and puts results where the user expects them.

---

## Archiving the designer's materials (always do this)

Audio designers hand over more than text: concept art, a screen-recording of the cutscene, a temp
track, a voice memo humming the melody. Those originals must ship **with** the document.

Whenever the designer provides ANY file (image / video / audio / anything else) — attached, or as a
path they mention — copy it into the delivery folder:

```bash
python <skill>/scripts/collect_assets.py --out-dir <DELIVERY_DIR> \
  --asset <path> [--asset <path>...] \
  --note "<path>=<what it is / why it matters>" \
  --lang <en|cn>
```

Rules:
- Run it **before** generating the Excel, so the archived paths can be referenced inside the doc.
- Give a `--note` for every asset — describe *what it is and what the music should take from it*
  ("CG 全片录屏，0:12 转场是重点同步点"), not just the file name. These notes become `ASSETS.md`.
- **`ASSETS.md` speaks the delivery language, not the designer's chat language.** `--lang en` for an
  English brief (StudioX), `--lang cn` for a domestic team; `auto` (default) reads the delivered
  workbook's sheet name, then the note language, and persists the choice. A Chinese manifest inside
  an English delivery is a defect, not a stylistic choice.
- Pass a folder to archive everything inside it recursively; files are sorted into
  `Image/` `Video/` `Audio/` `Other/` automatically (directly in the delivery folder — no extra
  nesting level).
- It **copies**, never moves — the designer's originals are untouched. Re-running is safe
  (identical files are skipped, earlier notes are preserved, and the deliverable document itself is
  never archived as an asset).
- **The manifest records relative paths only** — never the designer's absolute paths. The folder is
  handed to an outside studio; leaking the local directory layout would be a privacy leak.
- **Reference the archived relative paths inside the Excel** (e.g. `参考 Audio/temp_track.wav`,
  "录屏见 Video/xxx.mp4，0:12 为同步点") so the document and the assets are linked.
- For the Reference/Picture row, embed the image *and* keep it archived: pass the **archived** copy
  to `build_requirement.py --image Image/<file>`.
- Video files cannot be read for content — still ask for a still/screenshot when the musical intent
  depends on what's on screen, but archive the video itself regardless.
- Present the folder's key files at the end (the Excel + `ASSETS.md`), not just the Excel.

---

## Stage 1 — Distill the designer's profile

Goal: read the designer's existing requirement documents and produce a persistent profile capturing
their working style, aesthetic, and brief-writing habits.

Full procedure: **`references/distillation.md`**. Summary:
1. The 初始化 command must already have created the data home (`inbox/`, `templates/`,
   `feedback/`, `workflow.json`). Then list `<DATA_HOME>/inbox/` — resolve it with `profile_store.py paths`, never
   hardcode. Supported: `.docx`, `.xlsx`/`.xlsm`, `.txt`, `.md`; old binary `.xls` needs a re-save
   as `.xlsx`. Material handed over in the conversation (attachment, path, pasted text) counts too —
   archive it into `inbox/` first. With no historical documents at all, ask the designer to describe
   their brief-writing habits and write a **baseline profile** clearly marked as based on spoken
   input; it can be refreshed later with 重新蒸馏. Never invent preferences.
2. Extract text. In WorkBuddy, prefer its built-in readers (`workbuddy-office-routing` →
   `workbuddy-sheetagent` for sheets / `workbuddy-docx` for Word); otherwise use
   `scripts/read_materials.py`, which handles all the formats above and needs no host tools.
3. Analyze and write the profile to `<DATA_HOME>/profile.md` (the path printed by
   `profile_store.py paths`). **Never write user data into the skill folder.**
4. Show the user a short summary of what was learned and ask for corrections.

Re-distillation: if the user says "重新蒸馏 / 更新画像", run `scripts/profile_store.py backup`
first, then re-run and overwrite the profile.

**生成模板 is a fixed command, not an optional nicety.** The gate blocks all work until at least one
`.xlsx` exists in `<DATA_HOME>/templates/`. When the designer hands over a real brief (any format
of arrival), run `scripts/make_template.py --source <doc> --out
<DATA_HOME>/templates/<Type>.xlsx --clear-values` yourself — they never type the command; just
confirm which music type it maps to. With no historical document, confirm once and run
`scripts/make_template.py --blank --out <DATA_HOME>/templates/Standard.xlsx` to create a neutral
skeleton, then say it can be replaced later with their real house style.

---

## Stage 2 — Generate the requirement document (Excel)

Goal: take the designer's spoken/written idea, confirm it, professionally polish it in *their*
voice, and output a structured **Excel** that conforms to a chosen template.

Full procedure: **`references/requirement_doc.md`**. Summary:
1. **Confirm the brief.** Collect the core requirement; ask targeted questions for any gaps
   (project, scene/usage, mood, reference, length, structure, loop?, format/deliverable, deadline).
   Mirror the profile's question style; don't over-ask.
2. **Pick a template.** **List the `.xlsx` files that actually exist** in `<DATA_HOME>/templates/`.
   A public release ships **no templates at all** — a template carries one designer's house font
   and field habits. Never assume `CG.xlsx` / `Feedback.xlsx` exist. An empty folder means the
   生成模板 command is unfinished: the workflow gate has already blocked this stage, so guide that
   command (a real past document, or `--blank` after confirming) before picking a template.
   Never substitute the script's default two-column sheet. Different music types may later get
   their own templates.
3. **Polish.** Rewrite the requirement professionally, following the distilled profile for tone and
   the template for required fields. Improve layout/clarity even though the user isn't a doc expert.
   Filling a template **preserves its formatting and fonts automatically** — don't re-style.
4. **Reference materials.** The designer may attach reference images (concept art, a still from a
   reference video), reference footage, or a temp track. **Archive all of them** into the delivery
   folder with `collect_assets.py` (see "Archiving the designer's materials"), then reference the
   archived paths in the brief. Read images to inform the brief, and embed the key one into the
   Excel with `build_requirement.py --image <archived path>` (it goes into the Reference/Picture
   row, like the designer's real documents). Video content can't be read — ask for a still when the
   musical intent depends on what's on screen, but archive the video anyway.
5. **Generate Excel** with `scripts/build_requirement.py`, writing `<DELIVERY_NAME>.xlsx` into the
   **delivery folder in the current workspace** (see "Output location & naming") — NOT into the
   skill folder.
   - Run `--inspect` on the template first when unsure of the exact field labels; it now prints a
     ready-to-copy list of JSON keys.
   - Watch the script's `[warn]` lines: an unmatched key means a typo (the value gets appended at
     the end instead of landing in its row). A clamped-row warning now only appears with
     `--no-expand-long-cells` — long bodies are split automatically by default.
6. Present the delivery (Excel + `ASSETS.md`): in WorkBuddy use `present_files`; in any other
   Agent list both full paths. Ask if anything needs adjusting.

**Stop here unless the user wants prompts.**

---

## Stage 3 — Take the requirement forward (two branches)

Pick the branch by **who makes the music**:
- **3A — AI tools** (Suno / Lyria / …): generate prompts. See below.
- **3B — Professional studio**: after the designer listens to the studio's delivery, write a
  **feedback document** (Excel). Full procedure: **`references/feedback_doc.md`**. Summary:
  1. Identify the track it's about (link to the Stage-2 requirement if available).
  2. Collect the designer's reactions; ask for the music type (and whether they're giving
     **per-timestamp** notes — e.g. `0-9s`, the chorus — possibly with screenshots, or **overall**
     feedback). Adapt automatically: timeline notes → per-segment rows; otherwise → overall section.
  3. Polish the feedback in the designer's professional voice (per the distilled profile): keep it
     specific and actionable for the studio (what's off, the target, the reference), not vague.
  4. **Archive the materials** — the studio's delivered audio file, timestamp screenshots, any
     reference track used to explain the note — with `collect_assets.py` into the delivery folder,
     then generate the Excel there with `build_requirement.py`. Use `<DATA_HOME>/templates/Feedback.xlsx`
     **only if it actually exists**; otherwise the 生成模板 command must finish first — guide it
     (`make_template.py --source <real brief>` or `--blank`). Never use the script's default
     two-column sheet as a bypass.
     Preserve fonts/format; embed a key screenshot with `--image` and reference the archived paths
     in the notes. Name the folder and document per "Output location & naming", ending in
     `_music_feedback_v<N>`.
  5. Present the delivery (Excel + `ASSETS.md`) — `present_files` in WorkBuddy, full paths in any
     other Agent — and ask if anything needs adjusting.

### 3A — Generate AI-music prompts (per-platform adapters)

Goal: convert a requirement (the Stage-2 Excel, or a direct idea) into **accurate prompts** for a
specific AI music tool, strictly following that tool's **official** prompting documentation, then
tune based on the designer's feedback.

Full procedure: **`references/prompt_generation.md`**. Summary:
1. **Pick the platform.** Ask which AI tool (or read it from the brief). Built-in adapters:
   - `adapters/suno.md` — Suno (v6 family: v6 / v6-wild / v6-mini)
   - `adapters/lyria.md` — Lyria (current: Lyria 3.5, via Gemini app / API / Flow Music)
   - Any other tool → use `adapters/_TEMPLATE.md` to build a new adapter (see below).
2. **Load the adapter** and generate the prompt(s) exactly per its rules and field layout.
3. **Present** the prompt in copy-paste-ready form, with the adapter's tuning tips.
4. **Feedback loop.** When the user reports the result ("低音太弱 / 不够史诗 / 结构乱了"),
   diagnose using the adapter's troubleshooting table, revise, and — if the fix is generally useful —
   append it to `<DATA_HOME>/feedback/<platform>.md` so the skill improves over time.

### Adding a new AI music tool (extensibility)
This is a core feature. To support any tool — including future ones:
1. Copy `adapters/_TEMPLATE.md` to `adapters/<toolname>.md`.
2. **Find the official prompting docs.** Try to fetch them from the web first. If you cannot reach
   them, **instruct the user** how to find the official guide (vendor site / in-app help) and ask
   them to paste the content; then write the adapter from that.
3. Fill the adapter: official source URL + version + date checked, prompt anatomy, hard rules,
   field layout, example, troubleshooting. **Base everything on the official docs, never guesswork.**

### Keeping adapters current (official-docs sync)
Every built-in adapter records its **official source, model version, and last-checked date**.

**Check that date at the start of Stage 3A, before generating anything.** AI music platforms do not
just add versions — they *retire* the old ones. On 2026-09-09 Suno shipped v6 and removed v4–v5.5
from the picker the same day, which silently turned a correct adapter into one describing models
that can no longer be selected. A stale adapter here does not degrade gracefully; it produces
prompts for a product that no longer exists.

So:
- **Last-checked date more than ~1 month old, or the user names a version the adapter doesn't
  cover** → re-fetch the official docs before generating, update the adapter, bump the header and
  Changelog. Say so briefly; don't silently generate against stale rules.
- **Prefer a fetchable official spec.** Google publishes one for Lyria, so that adapter is fully
  sourced. Suno does not, so its adapter tags each item **[官方]** vs **[实测]** — keep that
  distinction when editing, and never promote an observation to official wording.
- **Keep the version out of filenames** (`suno.md`, `lyria.md`) — the version belongs in the header,
  so a model bump doesn't require renaming files and fixing references everywhere.
- If you can't reach the docs, say so and guide the user to supply them rather than guessing.

---

## Which channel produces which document

Full details, with the measured evidence behind them: **`references/document_channels.md`**.
Read it before producing anything other than a standard Excel requirement doc.

| Deliverable | WorkBuddy | Any other Agent |
|---|---|---|
| Excel requirement / feedback doc — **the core output** | `scripts/build_requirement.py` filling a template | **the same script**, no host dependency |
| **Any image inside an Excel deliverable** | `build_requirement.py --image` — never an in-cell image | **the same `--image`** |
| Reading existing Word / Excel / PDF | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-sheetagent`; PDF → `workbuddy-pdf` | host's readers, else `scripts/read_materials.py` |
| Word / PPT versions (only when asked) | `workbuddy-office-routing` → `workbuddy-docx` / `workbuddy-pptx`; editing an existing file → `workbuddy-local-office-edit` | host's own Office tools; if none, a same-named `.md` beside the Excel |
| Editing a finished deliverable | `workbuddy-office-routing` → `workbuddy-local-office-edit` | re-run `build_requirement.py` |
| Presenting the delivery | `present_files` (Excel + `ASSETS.md`) | list both full paths |

**WorkBuddy's forced routing is expected.** WorkBuddy auto-triggers `workbuddy-sheetagent` /
`workbuddy-office-routing` for requests like「生成 / 整理成 Excel」or「读取 Word」. Do not fight it
and do not disable it: let those channels **read** source material, **inspect** a finished
workbook, do pivot/analysis jobs the user explicitly asks for, and produce the optional Word/PPT
versions. But **never let a generic generator create or re-style the core Excel** — those build a
workbook from scratch, never read `<DATA_HOME>/templates/`, and silently lose the team's house font, row
heights and column widths. The template filler is the only channel for the requirement / feedback
document (apart from the `openpyxl`-unavailable fallback documented above).

**Excel images stay with the script.** An Excel-365 "image in cell" (`xl/richData/`) has a fallback
cell value of `#VALUE!`. These briefs go to an outside studio that may open them in an older Excel,
WPS, or a mail preview, where the concept art would show as an error instead.
`build_requirement.py` writes an ordinary anchored picture that renders everywhere. Word and PPT
have no such issue; images there go through the host channel normally.

Generic routes are fine for a **different** job the user explicitly asks for on a finished file
(e.g. "帮我在这个表里做个数据透视").

### If the designer asks for Word or PPT

Do not refuse — the content pipeline is the same, only the output format differs:

1. Build the content exactly as Stage 2 / 3B would (same brief confirmation, same profile-driven
   polish, same asset archiving into the delivery folder).
2. In WorkBuddy, load `workbuddy-office-routing` first, then produce the file with `workbuddy-docx`
   / `workbuddy-pptx` (or `workbuddy-local-office-edit` when filling an existing template); write it
   into the **same delivery folder** beside the archived assets. In another Agent use its own
   Office tools; if it has none, write a same-named `.md` and say Word/PPT is unavailable here.
3. If the designer has their own Word/PPT house template, open it and fill by **replacing
   placeholders** — that preserves its fonts and layout, same principle as the Excel path.
4. Excel remains the default for anything going to a studio: that is the format they receive today.

---

## Files in this skill

```
ai-music-workflow/
├── SKILL.md                      # this file — fixed commands + workflow gate + routing
├── README.md                     # repository landing page (GitHub), not used at runtime
├── QUICKSTART.md                 # 5-minute onboarding for a designer (not used at runtime)
├── USAGE.md                      # human-facing usage guide (for the designer, not runtime)
├── CHANGELOG.md                  # version history + the rules for bumping a version
├── references/
│   ├── distillation.md           # Stage 1 detailed procedure + version adaptation table
│   ├── requirement_doc.md        # Stage 2 detailed procedure
│   ├── prompt_generation.md      # Stage 3A detailed procedure + adapter rules
│   ├── feedback_doc.md           # Stage 3B — feedback doc for studio-produced music
│   ├── document_channels.md      # WorkBuddy / non-WorkBuddy channel rules + measured evidence
│   └── templates.md              # template conventions (a skill doc, not user data)
├── adapters/
│   ├── _TEMPLATE.md              # blueprint for any new AI music tool
│   ├── suno.md                   # Suno v6 family (official announcement + FAQ based)
│   └── lyria.md                  # Lyria 3.5 (official Gemini API docs based)
├── scripts/
│   ├── ensure_deps.py            # install missing Python deps into THIS interpreter (stdlib only)
│   ├── read_materials.py         # extract text from docx/xlsx/txt/md (no host tools needed)
│   ├── make_template.py          # turn a real doc into a blank template (keeps fonts/format)
│   ├── build_requirement.py      # fill a template (preserves format) + optional --image embed
│   ├── collect_assets.py         # archive the designer's Image/Video/Audio into the delivery folder
│   ├── verify_delivery.py        # QA gate: manifest language / layout / verbatim text / assets
│   ├── profile_store.py          # user data home: init / paths / check / migrate / import / export / stamp
│   ├── workflow.py               # fixed commands: init / status / gate / route (stdlib only)
│   └── package_skill.py          # maintainer tool: version-stamped zip, refuses to ship private data
└── examples/                     # format notes for new users (not used at runtime)
    └── README.md

# NO `data/` folder: the skill directory contains zero personal data. Everything the designer
# owns lives in <DATA_HOME> = ~/Documents/ai-music-workflow (see the workflow gate above), so
# upgrading, reinstalling or deleting the skill folder is always safe.
#
# The GitHub repository carries a `.gitignore` as a development guard, but every distributed
# package EXCLUDES it (`package_skill.py --public`): some Skill hubs reject dotfiles, and it is
# git-only metadata. Package consumers never need it and never have to delete anything by hand.
#
# Deliverables (Excel + archived assets + ASSETS.md) go to a self-contained folder in the USER'S
# WORKSPACE, named <YYYYMMDD>_<PROJECT>_<STUDIO>_<SCENE>_<SUBJECT>_music_order. See
# "Output location & naming" above.
```

## Excel layout guarantees (what the script handles for you)
`build_requirement.py` enforces these, so don't hand-patch the output:
- **Template heights are floors, never overwritten.** A row only grows when its wrapped text needs
  more room, so the designer's house layout (e.g. 60pt field rows) survives.
- **A template is a frame, not a fixed layout.** Excel hard-limits ONE row to 409.5pt, so a long
  requirement body cannot simply be given a taller row. By default the script **inserts rows below
  the oversized cell** and distributes the text across them (numbered sections stay together, text
  is never shortened or dropped), then re-locates the reference picture and re-fits every row.
  The column-A label is then **vertically merged across all of those rows**, so one field label
  spans its whole body instead of leaving a stack of empty, grid-lined label cells
  (`--no-merge-labels` disables it). Fonts, borders, column widths and field order are untouched.
  `--no-expand-long-cells` restores the old clamp-and-warn behaviour; `--col-width-b <n>` widens
  column B when a wider reading column is genuinely wanted. Never solve an over-long brief by
  cutting real requirements. A single cell that still exceeds the limit after expansion is clamped
  with a `[warn]`.
- **Long text reads as paragraphs, not a centred wall.** Multi-line / long values in column B are
  top-left aligned with a one-step indent, at 1.7x line pitch plus 12pt cell padding; short field
  values keep the template's centred look. The block splitter uses those same constants, so every
  produced block fits inside one Excel row.
- **Line-count estimates use each cell's real font size and column width**, counting CJK characters
  as double width.
- **Labels match whitespace-insensitively**, so a template label wrapped as `Reference\nPicture` is
  filled by the key `"Reference Picture"`.
- **Unmatched keys are reported as `[warn]`** (and appended with the template's styling) instead of
  silently vanishing.
- **Trailing blank rows get no inherited height**, so documents don't end in stretched empty rows.
- **`--clean-placeholders` shifts row heights along with deleted rows.** openpyxl's `delete_rows`
  moves cell values but leaves `row_dimensions` behind — a wrapper fixes this. Never call
  `delete_rows` directly on these templates.
- **`--clean-placeholders` never deletes a row this run filled in.** Real feedback can legitimately
  be written inside angle brackets ("<整体不错，但副歌太满>"); such a value would otherwise look
  like an unfilled `<...>` placeholder and be silently dropped.
- **Values don't have to be strings.** Numbers pass through, booleans become Yes/No, and a list
  becomes newline-separated lines (handy for multi-point requirements). Nothing raises.
- **Inherited date formats are neutralised.** Some template cells carry a `mm-dd-yy` number format
  from the original documents; writing `2026` into one would render as 1905-07-18. Any filled cell
  gets a General format unless the value really is a date object.
- **Missing/invalid inputs fail with a clear `[error]`**, not a traceback: absent template, absent
  or malformed data file, non-object JSON, unreadable image.

## Delivery quality gate (run before presenting)

```bash
python <skill>/scripts/verify_delivery.py --out-dir <DELIVERY_DIR> --values <values.json>
```
The gate exits 1 on any FAIL. WARN is not fatal, but it MUST be reported to the designer — never
say "everything is ready" while a WARN (typically reference audio still to be copied) is open.

| Check | How it is enforced |
|---|---|
| Manifest language matches the brief language | `collect_assets.py --lang en\|cn\|auto`; the gate compares the manifest language with the sheet name |
| Requirement text preserved verbatim | row splitting grows the layout; the gate compares every field against `values.json` |
| Label cells merged across split rows | `build_requirement.py` merges column A; the gate checks merged ranges |
| Long text readable (alignment, pitch, width) | top-left + indent + 1.7x pitch + reading column baseline 130; the gate checks alignment and width |
| Layout parameters applied to the templates | the baseline (templates + profile) carries them, not a single output file |
| No missing assets, invented deadline or stale placeholders | the gate lists missing relative asset paths, compares values, flags angle-bracket leftovers |

Hard behaviour rules:
- **When a defect is reported, apply the fix and update the baseline** (templates / profile) instead
  of re-proposing it as an option, so the next document cannot regress.
- **Re-open the generated workbook and read it back** before presenting: merged labels, alignment,
  row heights, verbatim body, image anchor, field order, blank `Submit Time`.
- **Excel/WPS locks a workbook it has open.** Generate into a temporary file, then overwrite; if the
  copy is refused, deliver a clearly named new file and tell the designer to reopen rather than save
  the stale window.
- **Never invent a deadline.** `Submit Time` stays blank until the designer gives a date.

## Versioning, packaging / sharing notes

**Version of record:** the `version:` field in this file's frontmatter. `CHANGELOG.md` holds the
history and the rules for when to bump MAJOR / MINOR / PATCH — read it before changing the version.
For this skill "breaking" means the designer must migrate something (their profile, or a delivery
folder layout), not an API change.

**Always package with the script, never by hand:**
```bash
python <skill>/scripts/package_skill.py            # -> dist/ai-music-workflow-<version>.zip
python <skill>/scripts/package_skill.py --check    # audit only, build nothing
```
It reads the version from frontmatter, stamps it into the filename so older releases remain
available to roll back to, and **re-opens the finished zip to verify** nothing private got in —
deleting the package and failing if anything did. Hand-rolled zips have already been observed to
include files that should have been excluded; the script exists so that cannot happen again.

**What never ships** (the skill folder no longer contains any of it; the script still checks as a
safety net):
- `<DATA_HOME>/profile*` — the distilled profile and its backups, learned from real documents; the
  one artefact that cannot be recreated.
- `<DATA_HOME>/inbox/*` — real requirement documents (often an entire project's commissions).
- `<DATA_HOME>/templates/*.xlsx` and `<DATA_HOME>/feedback/*` — private templates and tuning notes.
  They live outside the skill folder, so the packager never even sees them.
- `_user_meta.json` and friends — installer metadata local to one machine; the runtime never reads it.
- `__pycache__/`, `*.pyc`, editor/OS cruft.

`examples/README.md` documents the sample-brief format; real (non-anonymized) briefs never ship.
A user backing up or moving machines uses `profile_store.py export --to <backup.zip>`, which packs
the data home — not the skill folder.

**Other notes:**
- All commands resolve the skill's own folder at runtime — no hardcoded user paths. They need only
  Python 3 and a shell, so the same scripts run inside WorkBuddy, Google Antigravity, Claude Code,
  or any other Skill-capable Agent.
- Python deps are handled **for** the designer — see "Dependencies" above. `openpyxl` (Excel),
  `Pillow` (image embed), `python-docx` (Word distillation) are installed on demand by
  `scripts/ensure_deps.py`; `collect_assets.py`, `profile_store.py`, `workflow.py`, `ensure_deps.py`
  and `package_skill.py` are standard-library only. `verify_delivery.py` re-opens the finished
  workbook with that same `openpyxl` dependency and is pure standard library otherwise.
