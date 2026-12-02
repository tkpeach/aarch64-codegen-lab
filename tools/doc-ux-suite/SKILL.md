---
name: doc-ux-enhancer
description: "将技术文档、实验课件或设计文档升级为高可读性、高易用性、具备现代化视觉设计与轻量交互的学习/技术页面。"
---

# Doc-UX 增强技能规约 (Doc-UX Enhancer Skill)

本规约旨在指导大模型（无论是高级商用模型还是轻量开源小模型）按照工业级标准，将原始技术资料（Markdown、代码、实验 IR、测试输出等）转换为符合 **Doc-UX 规范**的现代化交互式技术页面。

---

## 🎨 一、 视觉设计规范 (Visual Design Standards)

任何生成的文档**不得**直接采用裸 HTML 或单调黑白排版，必须严格应用以下视觉规范：

### 1. 设计令牌与深浅色模式 (Design Tokens & Color Scheme)
- **色彩空间**：根节点必须声明 `color-scheme: light dark;`，使用基于 `Canvas` 与 `CanvasText` 的 `color-mix` 动态衍生变量：
  - `--bg`: `Canvas`（自适应画布底色）
  - `--text`: `CanvasText`（自适应主文本）
  - `--card-bg`: `color-mix(in srgb, CanvasText 2.5%, Canvas)`（卡片微凸底色）
  - `--border`: `color-mix(in srgb, CanvasText 14%, transparent)`（极简细边框）
  - `--accent`: `#2563eb`（主品牌交互蓝），浅蓝强调背景用 `color-mix(in srgb, var(--accent) 10%, Canvas)`
  - `--success`: `#16a34a`（通过/验证绿）
  - `--warning`: `#d97706`（边界警告黄）
- **圆角与阴影**：
  - 按钮/输入框：`border-radius: 0.375rem` (6px)
  - 卡片/代码块：`border-radius: 0.55rem` (9px)
  - 大图表/作答卡片：`border-radius: 0.75rem` (12px)
  - 阴影：统一使用微投影 `box-shadow: 0 1px 3px rgba(0,0,0,0.04);`，聚焦时采用外发光环 `box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 20%, transparent);`

### 2. 文本与排版层级 (Typography Hierarchy)
- **主标题 H1**：`1.85rem ~ 1.95rem`，加粗，紧跟包含耗时估算、先修条件与单元类型的 `.meta-bar`。
- **模块标题 H2**：`1.35rem`，顶部留白 `2.4rem`，底部带 1px 分割线，建立清晰的章节视觉节奏。
- **正文与行距**：字号 `16px`，行高 `1.75`，避免大段致密文字，每 3~5 行通过加粗关键词建立扫读锚点。

### 3. 代码展示美化 (Code Blocks)
- 必须将 `<pre><code>` 包裹在 `<div class="code-wrapper">` 中；
- 顶部配置 `.code-header`，标明语言类型（如 `A64 Assembly`、`LLVM IR`、`C++`）及复制按钮；
- 字体优先使用 `ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace`。

### 4. 架构图解视觉规范 (SVG Diagrams)
- 凡涉及**数据流中继、流水线阶段演进、寄存器位宽切分**的章节，必须配置内联 SVG；
- SVG 必须采用 `viewBox` 保持矢量自适应缩放，文字填充使用 `currentColor` 或与主题自适应的混色；
- 图表下方必须提供居中的 `<div class="diagram-caption">` 补充图解说明。

---

## 🧭 二、 易用性设计工程 (Usability Design)

易用性设计的核心是**降低读者的认知负荷，消除操作歧义**：

### 1. 导航与阅读指引
- **顶部全局单元栏 (`.nav-units`)**：提供门户主页回退、单元快速切换（高亮 `.active` 当前模块）。
- **小节快捷跳转 (`.section-nav`)**：在文档头部提供本页核心小节锚点链接，方便快速跳转。
- **底部进退导航 (`.page-footer-nav`)**：在文末提供“← 上一单元”与“下一单元 →”无缝流转。
- **阅读进度实时反馈**：页面最顶端配置自适应阅读进度条 `#reading-progress`。
- **平滑返回顶部**：右下角提供浮现式返回顶部按钮 `#back-to-top`。

### 2. 信息分块与对比组件
- **多阶段演进**：采用网格排列的 `STEP 01 / STEP 02 / STEP 03` 步骤卡片。
- **方案比对**：采用双列卡片对比（例如 `SelectionDAG` vs `GlobalISel`），用蓝绿色彩区隔特性。
- **微横幅提示**：对于陷阱提示使用 `.callout.callout-warn`，达成条件使用 `.callout.callout-success`。

### 3. 结构化作答区与启发式思考线索 (Scaffolded Exercise UX)
每一道作答题必须是一个独立的 `.exercise-card`，必须包含以下要素：
1. **题目编号与状态徽章**：包含 `<label for="field">` 与状态指示徽章 `<span class="exercise-status">未填写</span>`。
2. **任务与输入上下文**：清晰说明依据的数据源、涉及的寄存器/变量与预期交付格式。
3. **强制思维线索 (`<details class="hint">`)**：折叠设计，展开后必须覆盖：
   - **初始状态**：明确基地址、初始计数值或输入操作数；
   - **关键执行/分支判据**：指明状态标志（NZCV）如何生成并传导至控制流；
   - **反例与易错点**：说明若忽略某处位宽或符号扩展会导致何种逻辑偏差；
   - **实测验证线索**：指出可在哪些反汇编指令或日志中取得铁证。
4. **自适应输入框**：`<textarea>` 具有舒适的最小高度与聚焦外发光环。

---

## ⚡ 三、 交互优化 (Lightweight Interaction)

保持交互极简、非侵入式，由 `runtime/answers.js` 驱动：

1. **一键复制代码 (Clipboard Copy)**：
   - 自动为所有代码块挂载复制按钮，点击呈现 `✓ 已复制` 绿色动效反馈。
2. **即时填写统计**：
   - 自动检测所有已作答的文本框，在顶部状态栏展示 `X/Y 已填写`，并点亮题目标题右侧的绿色 `已填写` 徽章。
3. **显式点击保存**：
   - 表单顶部配备明确的 `[💾 保存作答]` 按钮，点击后向本地服务提交保存，并呈现结果状态。无需复杂后台防抖轮询与断网容灾。

---

## 🛠️ 四、 大模型生成管线与自我验证闭环

大模型在处理文档生成任务时，必须遵循以下执行流水线：

```text
[原始输入] ──> 步骤1: 机制提炼与对照反例梳理
          ──> 步骤2: 挑选或绘制 SVG 架构拓扑
          ──> 步骤3: 编写 3~4 道递进式题目与 4 维 Hint 线索
          ──> 步骤4: 灌装 templates/skeleton.html 骨架模板
          ──> 步骤5: 运行 lint_doc_ux.py 执行静态质量门禁
          ──> [校验通过交付]
```

### 质量门禁执行命令：
```bash
python3 tools/doc-ux-suite/tools/lint_doc_ux.py <generated_file.html> --strict
```
- 若校验器报告错误或警告，必须**靶向修复 HTML 结构**，直至终端输出 `✅ Validation PASSED.`。
