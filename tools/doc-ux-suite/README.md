# Doc-UX Suite

**可移植的现代化技术文档与交互式实验套件 (Portable Interactive Doc-UX Suite)**

让任何代码仓库、任何大模型（无论云端顶尖模型还是本地轻量开源模型）都能稳定复刻高可读性、现代化视觉设计、完备易用性与轻量交互的技术文档与课程实验页面。

---

## 🌟 核心特性全景

### 🎨 1. 现代化视觉设计 (Visual Design)
- **深浅主题自适应**：基于系统 `Canvas` 与 `color-mix` 规范的现代色彩空间，支持无缝 Light/Dark 模式。
- **微微投影与层次感**：使用统一的设计令牌（Design Tokens），卡片微凸底色（`--card-bg`）、呼吸发光聚焦环与极简细边框。
- **代码块沉浸美化**：配备语言标签栏（Language Badge）与一键复制代码按钮。
- **参数化矢量图解**：开箱即用 3 套现代化 SVG 图表（流水线阶段演进、双流标志依赖图、32/64 位指令字段切分图）。

### 🧭 2. 完备的易用性工程 (Usability Design)
- **认知减负脚手架**：多阶段步骤卡片（Step Cards）、双列方案对比卡片（Diff Cards）、三级提示微横幅（Info / Warning / Success）。
- **启发式思维线索 (`<details class="hint">`)**：折叠式设计，覆盖初始状态、分支判据、反例陷阱与实测核对 4 维线索。
- **全方位导航系统**：
  - 顶部页面阅读进度条（`#reading-progress`）；
  - 全局单元导航切换（`.nav-units`）；
  - 小节快捷跳转目录（`.section-nav`）；
  - 底部模块流转（`.page-footer-nav`）；
  - 平滑返回顶部按钮（`#back-to-top`）。

### ⚡ 3. 极简轻量交互 (Lightweight Interaction)
- **代码一键复制**：所有代码块自动挂载复制按钮，点击呈现 `✓ 已复制` 绿色动效反馈。
- **即时填写统计**：顶部状态栏实时计算 `X/Y 已填写` 题数，题目标题右侧动态点亮绿色 `已填写` 徽章。
- **显式点击保存**：表单提供清晰的 `[💾 保存作答]` 按钮，点击即可保存至本地原文件，轻量可靠，不搞复杂的后台防抖轮询与断网缓存。

---

## 📂 目录结构

```text
tools/doc-ux-suite/
├── SKILL.md                 # 🤖 跨模型 Agent Skill 规约（视觉与易用性全流程标准）
├── README.md                # 📖 套件说明与迁移指南
├── templates/
│   ├── skeleton.html        # 📐 页面骨架模板（深浅色变量、阅读进度条、作答卡片、返回顶部）
│   ├── components.html      # 🧩 常用原子组件库（代码卡片、步骤卡、对比卡、带 Hint 的答题卡）
│   └── diagrams.svg         # 📊 预置参数化 SVG 图表骨架（流水线图、双流依赖图、编码切分图）
├── runtime/
│   ├── serve.py             # 🚀 零依赖 Python HTTP 本地门户与保存服务
│   └── answers.js           # ⚡ 前端交互脚本：代码复制、阅读进度、填写统计与点击保存
└── tools/
    ├── lint_doc_ux.py       # 🛡️ 静态质量守卫：校验表单对应性、Hint 完整性与可访问性
    └── sync_markdown.py     # 🔄 HTML 作答内容与 Markdown 双向同步抽取器
```

---

## 🚀 跨仓库快速迁移指南（3 步完成）

### 第一步：将套件复制到新项目根目录
```bash
# 在新仓库的根目录下执行：
cp -r /path/to/doc-ux-suite ./doc-ux-suite
```

### 第二步：向大模型下发改写/出题任务
向任意大模型（Gemini CLI、Cursor、Claude Code、Aider、本地 Ollama 等）输入如下提示词：

> **提示词示例**：
> “请阅读 `doc-ux-suite/SKILL.md` 的规范，将 `docs/my-module.md` 改写为符合规范的交互式文档 `docs/my-module.html`。
> 要求：
> 1. 套用 `doc-ux-suite/templates/skeleton.html` 骨架；
> 2. 从 `doc-ux-suite/templates/components.html` 中选取步骤卡片或代码块包裹核心代码；
> 3. 从 `doc-ux-suite/templates/diagrams.svg` 中挑选适配的 SVG 依赖图；
> 4. 为文末思考题配置包含 4 维思考维度的 `<details class="hint">` 折叠线索；
> 5. 生成完毕后运行 `python3 doc-ux-suite/tools/lint_doc_ux.py docs/my-module.html --strict` 确保校验通过。”

### 第三步：启动本地交互门户
```bash
python3 doc-ux-suite/runtime/serve.py
```
- 打开终端提示的 `http://127.0.0.1:8765/`，即可看到模块卡片门户。
- 点击进入文档即可享受代码复制、阅读进度、作答填写统计与点击保存等极简交互体验。

---

## 🛠️ 工具速查

### 1. 静态质量校验 (Linter)
在提交代码或审查模型输出前执行：
```bash
# 校验指定 HTML 文件
python3 doc-ux-suite/tools/lint_doc_ux.py docs/my-module.html

# 严格模式校验（警告亦视为失败）
python3 doc-ux-suite/tools/lint_doc_ux.py docs/*.html --strict
```

### 2. 答题内容同步 (Markdown Sync)
若需要将 HTML 中填写的答案同步到同名 Markdown 文件中：
```bash
python3 doc-ux-suite/tools/sync_markdown.py --dir docs/
```
