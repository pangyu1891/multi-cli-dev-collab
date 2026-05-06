---
name: multi-cli-dev-collab
description: |
  Use when the user wants to set up multi-CLI parallel development collaboration —
  initializing a project wiki workspace, onboarding a new CLI role into an existing
  collaboration project, performing task handoffs between CLI roles, or querying
  project status across roles. Triggered by phrases like 初始化项目、创建协作空间、
  设置开发团队、新建项目wiki、接手任务、开始工作、我是{角色名}、任务完成、交接给{角色}、
  状态同步、项目进度、谁在做什么、多CLI协作、并行开发、角色分配、协作空间、共享工作区、
  上手任务、工作交接.
---

# 多CLI并行开发协作框架

## 1. 概述

本框架是一个轻量级、基于文件系统的多CLI并行开发协作系统。核心理念是通过**角色隔离**、**共享工作区**和**手动编排**三个机制，让多个CLI角色在同一项目中高效协作而不产生冲突。

**框架定位**：
- 不依赖外部服务，纯文件系统驱动
- 人机协作模式：CLI角色完成工作 → 写入共享工作区 → 用户操作下一个CLI去读取执行
- 每个项目拥有独立的wiki空间，初始化时创建一套通用模板

**核心理念**：
- **角色隔离**：每个CLI角色拥有独立的wiki页面记录工作状态和上下文，避免信息混杂
- **共享工作区**：所有角色通过同一个`workspace.md`交换信息，作为唯一的协作通道
- **手动编排**：由用户控制流程流转，CLI角色不自动触发其他角色
- **并行不等待**：多个CLI可以同时工作，通过共享工作区异步交换信息

**硬性限制**：
- 单个项目最多支持 **4个CLI角色** 同时协作
- 所有CLI间通信必须通过 `workspace.md`，禁止私下传递信息

---

## 2. 使用场景路由

根据用户输入，按以下三种场景分流处理：

| 场景 | 用户意图 | 触发关键词 | 处理章节 |
|------|---------|-----------|---------|
| **场景A：项目初始化** | 用户想创建新的协作项目 | "初始化项目"、"创建协作空间"、"设置开发团队"、"新建项目wiki" | 第4节 |
| **场景B：新角色加入** | 用户开启新CLI，角色开始工作 | "接手任务"、"开始工作"、"我是{角色名}"、"新角色加入" | 第5节 |
| **场景C：任务交接** | 角色完成工作，需要交接 | "任务完成"、"交接给{角色}"、"移交工作"、"状态同步" | 第6节 |

**路由判断逻辑**：
1. 检查当前目录是否已存在 `wiki/project.md` —— 若不存在且用户意图匹配场景A,进入项目初始化
2. 若 `wiki/project.md` 存在且用户引入新角色 —— 进入场景B
3. 若 `wiki/project.md` 存在且角色汇报工作完成 —— 进入场景C
4. 若用户查询状态或进度 —— 读取 `wiki/status.md` 并汇报

---

## 3. 文件结构说明

所有协作元信息隔离在 `wiki/` 子目录,与项目代码并列。项目初始化后生成以下结构:

```
{PROJECT_ROOT}/                          # 项目根目录（由用户指定）
├── wiki/                                # 协作元信息空间(本框架管理的全部内容)
│   ├── project.md                       # 项目总览（所有人可读）
│   ├── status.md                        # 状态看板（所有人可读/写）
│   ├── workspace.md                     # 共享工作交流区（所有人可读/写）
│   ├── agents/                          # 角色上下文目录
│   │   ├── {agent_1_name}.md           # 角色1上下文卡
│   │   ├── {agent_2_name}.md           # 角色2上下文卡
│   │   └── ...                         # 更多角色上下文卡
│   └── handoffs/                        # 任务交接记录目录
│       ├── HF-001.md                    # 交接记录文件(HF-编号 递增)
│       └── ...                         # 历史交接记录
├── ...                                  # 项目源码、构建产物等(不归本框架管理)
└── .git/                                # Git版本控制(初始化脚本可创建)
```

### 文件操作矩阵

所有路径相对于 `{PROJECT_ROOT}/wiki/`。

| 文件 | 用途 | 读取者 | 写入者 | 何时操作 |
|------|------|-------|-------|---------|
| `project.md` | 项目总览：目标、技术栈、架构决策、目录结构 | 所有角色 | 架构师/产品经理 | 初始化时创建；架构变更时更新 |
| `status.md` | 状态看板：当前阶段、活跃角色、阻塞项、完成百分比 | 所有角色 | 所有角色 | 每次工作会话结束更新；任务状态变化时更新 |
| `workspace.md` | 共享工作交流区：工作记录、交接任务、问题讨论 | 所有角色 | 所有角色 | 产生可共享的工作成果时写入；交接任务时写入 |
| `agents/{name}.md` | 角色上下文卡：角色职责、当前任务、工作日志、个人笔记 | 该角色自身 | 该角色自身 | 角色上手时初始化；每次工作会话结束更新 |
| `handoffs/HF-NNN.md` | 任务交接记录：交接详情、输入输出、依赖关系、注意事项 | 接收角色 | 移交角色 | 任务交接时创建 |

---

## 4. 场景A：项目初始化工作流

**入口条件**：用户表达创建新协作项目的意图,且当前目录不存在 `wiki/project.md`。

**出口条件**：`wiki/` 目录结构创建完毕,模板文件填充完成,用户已收到汇报并知道下一步操作。

### 步骤

#### 步骤1：收集项目信息

向用户询问以下信息（必须回答的标*，可选的标○）：

| 信息项 | 必填 | 说明 | 示例 |
|--------|------|------|------|
| *项目名称 | 是 | 简短英文或中文名称 | "电商订单系统"、"blog-platform" |
| *项目根目录 | 是 | 绝对路径 | `/home/user/projects/ecommerce` |
| *协作角色列表 | 是 | 2-4个角色名称 | 产品经理、架构师、前端工程师、后端工程师 |
| *技术栈 | 是 | 主要技术框架和语言 | React + Node.js + PostgreSQL |
| ○项目描述 | 否 | 一句话描述项目目标 | 一个支持多商户的在线订单管理平台 |
| ○Git初始化 | 否 | 是否自动执行git init | 是（默认） |

**角色命名规范**：
- 使用简短、易识别的名称，如 `product-manager`、`architect`、`frontend-dev`、`backend-dev`
- 避免使用空格，使用连字符或下划线分隔
- 每个角色名称不超过20个字符

#### 步骤2：运行初始化脚本

执行 `scripts/init_project.py` 创建目录和文件。脚本参数（与实际实现一致）：

```bash
python {SKILL_DIR}/scripts/init_project.py \
  --name "{PROJECT_NAME}" \
  --roles "{ROLE1,ROLE2,ROLE3,ROLE4}" \
  --description "{DESCRIPTION}" \
  --tech-stack "{TECH_STACK}" \
  --output "{PROJECT_ROOT}" \
  [--git-init]
```

**参数说明**：

| 参数 | 必填 | 说明 |
|------|------|------|
| `--name` / `-n` | 是 | 项目名称 |
| `--roles` / `-r` | 是 | 角色列表(逗号分隔,2-4个),支持中文如"架构师,后端工程师" |
| `--description` / `-d` | 否 | 项目描述,默认"（待补充）" |
| `--tech-stack` / `-t` | 否 | 技术栈,默认"（待补充）" |
| `--output` / `-o` | 否 | 项目根目录,默认当前目录;脚本会在其下创建 `wiki/` |
| `--git-init` | 否 | 在项目根目录执行 `git init` 并提交初始 wiki |

脚本执行以下操作：
1. 在 `{PROJECT_ROOT}/` 下创建 `wiki/` 子目录
2. 创建 `wiki/agents/` 和 `wiki/handoffs/` 子目录
3. 从 `assets/*.template` 复制模板文件到 `wiki/` 对应位置
4. 替换模板中的 `{VARIABLE}` 占位符为实际值(如 `{PROJECT_NAME}`、`{CLI_A}~{CLI_D}` 等)
5. 自动将中文角色名转为CLI标识(如"后端工程师" → `backend-dev`)
6. 若指定 `--git-init`,在项目根目录执行 `git init` 并提交 wiki/ 初始内容

#### 步骤3：填充模板内容

脚本运行后，检查并确保以下模板变量已被正确替换：

| 模板文件 | 替换变量 | 示例值 |
|----------|---------|--------|
| `project.md` | `{PROJECT_NAME}`、`{TECH_STACK}`、`{DESCRIPTION}`、`{AGENT_LIST}` | 电商订单系统、React+Node.js、... |
| `status.md` | `{PROJECT_NAME}`、`{CURRENT_DATE}`、`{AGENT_LIST}` | 电商订单系统、2025-01-15、... |
| `agents/{name}.md` | `{AGENT_NAME}`、`{PROJECT_NAME}`、`{ROLE_DESCRIPTION}` | backend-dev、电商订单系统、... |
| `workspace.md` | `{PROJECT_NAME}`、`{CURRENT_DATE}` | 电商订单系统、2025-01-15 |

**角色描述模板**（根据角色类型自动填充）：

| 角色类型 | 默认职责描述 |
|---------|-------------|
| 产品经理 (product-manager) | 负责需求分析、功能规划、用户故事编写、验收标准制定 |
| 架构师 (architect) | 负责系统架构设计、技术选型、接口定义、技术决策记录 |
| 前端工程师 (frontend-dev) | 负责用户界面实现、交互逻辑、前端状态管理、API对接 |
| 后端工程师 (backend-dev) | 负责服务端开发、数据库设计、API实现、业务逻辑 |
| 测试工程师 (qa-engineer) | 负责测试用例编写、自动化测试、Bug追踪、质量报告 |
| DevOps工程师 (devops-engineer) | 负责CI/CD配置、部署脚本、基础设施、监控告警 |

#### 步骤4：Git提交初始文件

若用户在步骤2中传入 `--git-init`,脚本会自动完成 `git init` + 初始 commit。如需手动操作:

```bash
cd {PROJECT_ROOT}
git init  # 如尚未初始化
git add wiki/
git commit -m "init: 创建 {PROJECT_NAME} 协作项目wiki

- 初始化 wiki/ 目录结构
- 添加项目总览、状态看板、共享工作区
- 创建 {N} 个角色上下文卡: {AGENT_LIST}
- 添加任务交接记录目录"
```

#### 步骤5：向用户汇报

汇报初始化结果,格式如下：

```
✅ 项目 "{PROJECT_NAME}" 协作空间已创建完成

📁 项目根目录: {PROJECT_ROOT}
📂 Wiki空间: {PROJECT_ROOT}/wiki/
👥 协作角色: {AGENT_LIST}
📊 状态看板: {PROJECT_ROOT}/wiki/status.md
💬 共享工作区: {PROJECT_ROOT}/wiki/workspace.md

📋 下一步操作：
1. 开启第一个CLI角色,告知其项目根目录路径
2. 角色将自动读取 wiki/project.md 了解项目概况
3. 角色从自己的 wiki/agents/{name}.md 获取任务并开始工作
```

---

## 5. 场景B：新角色上手工作流

**入口条件**：用户开启新CLI会话，告知角色名称和项目根目录路径。

**出口条件**：角色已读取所有必要的上下文文件，明确当前任务，开始执行工作。

### 步骤

#### 步骤1：读取项目总览

读取 `{PROJECT_ROOT}/wiki/project.md`，获取以下信息：
- 项目名称和目标描述
- 技术栈和架构决策
- 项目目录结构
- 协作角色列表

#### 步骤2：读取角色上下文卡

读取 `{PROJECT_ROOT}/wiki/agents/{AGENT_NAME}.md`，获取：
- 角色职责和权限范围
- 当前分配的任务
- 历史工作日志
- 个人笔记和待办事项

若该角色的上下文卡不存在，检查是否在项目定义的角色列表中。若在，则创建新的上下文卡；若不在，向用户确认角色名称是否正确。

#### 步骤3：读取共享工作区

读取 `{PROJECT_ROOT}/wiki/workspace.md`，获取：
- 最近的工作记录（按时间倒序）
- 是否有交接给自己的任务
- 当前阻塞项和待讨论问题
- 其他角色的工作进展

**交接任务识别**：在 `workspace.md` 中查找 `@{AGENT_NAME}` 提及或标记为 `[TO: {AGENT_NAME}]` 的任务项。

#### 步骤4：同步状态看板

读取 `{PROJECT_ROOT}/wiki/status.md`，确认：
- 当前项目阶段
- 自己的状态是否准确
- 是否有需要关注的阻塞项

#### 步骤5：开始执行工作

将上述信息整合为角色当前工作上下文摘要，格式如下：

```
📋 {AGENT_NAME} 工作上下文摘要
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📁 项目: {PROJECT_NAME}
🎯 当前阶段: {CURRENT_PHASE}
📌 我的任务:
   - {TASK_1}
   - {TASK_2}
📥 待接收交接: {HANDOFF_COUNT} 项
⚠️ 阻塞项: {BLOCKERS}
💡 建议优先处理: {PRIORITY_TASK}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

向用户展示此摘要，然后开始执行任务。若发现交接任务，优先处理交接任务。

---

## 6. 场景C：任务交接工作流

**入口条件**：当前CLI角色完成一项可交付的工作，需要将工作成果移交给另一个角色。

**出口条件**：交接记录已创建，共享工作区已更新，接收角色可以在其下一个会话中看到交接任务。

### 步骤

#### 步骤1：记录已完成工作

在 `{PROJECT_ROOT}/wiki/workspace.md` 的工作记录区域追加条目：

```markdown
## {TIMESTAMP} - {AGENT_NAME}

**完成工作**: {WORK_SUMMARY}
**输出文件**: `{FILE_PATH_1}`, `{FILE_PATH_2}`
**状态**: ✅ 完成
```

#### 步骤2：创建交接任务

在 `{PROJECT_ROOT}/wiki/workspace.md` 的交接区域追加条目：

```markdown
### 🔀 待交接: {TASK_TITLE}
- **移交方**: {FROM_AGENT}
- **接收方**: {TO_AGENT}
- **创建时间**: {TIMESTAMP}
- **任务描述**: {TASK_DESCRIPTION}
- **输入文件**:
  - `{INPUT_FILE_1}` — {文件说明}
  - `{INPUT_FILE_2}` — {文件说明}
- **输出期望**: {EXPECTED_OUTPUT}
- **依赖关系**: {DEPENDENCIES}
- **优先级**: {high/medium/low}
- **备注**: {NOTES}
```

#### 步骤3：创建交接记录文件

创建 `{PROJECT_ROOT}/wiki/handoffs/HF-{NNN}.md`(`NNN` 为3位递增编号,扫描 `wiki/handoffs/` 目录现有最大编号 +1),内容模板:

```markdown
# 交接记录: {TASK_TITLE}

- **时间**: {TIMESTAMP}
- **移交方**: {FROM_AGENT}
- **接收方**: {TO_AGENT}

## 已完成工作

{WORK_SUMMARY}

## 交付物清单

| 文件路径 | 说明 | 状态 |
|----------|------|------|
| `{FILE_1}` | {DESC_1} | ✅ 已完成 |
| `{FILE_2}` | {DESC_2} | ✅ 已完成 |

## 上下文信息

{CONTEXT_FOR_RECEIVER}

## 已知问题/注意事项

- {ISSUE_1}
- {ISSUE_2}

## 建议下一步

{NEXT_STEPS}
```

#### 步骤4：更新角色状态

在 `{PROJECT_ROOT}/wiki/agents/{AGENT_NAME}.md` 中更新：
- 当前任务状态标记为"已完成"
- 追加工作日志条目
- 更新待办事项列表

#### 步骤5：更新状态看板

在 `{PROJECT_ROOT}/wiki/status.md` 中更新：
- 标记已完成的任务
- 添加新创建的交接任务
- 更新整体进度百分比

#### 步骤6：Git提交

```bash
cd {PROJECT_ROOT}
git add wiki/workspace.md wiki/agents/{AGENT_NAME}.md wiki/status.md wiki/handoffs/
git commit -m "handoff: {FROM_AGENT} → {TO_AGENT} — {TASK_TITLE}

- 完成并交接任务: {TASK_TITLE}
- 更新 wiki/workspace.md、wiki/status.md、wiki/agents/{AGENT_NAME}.md
- 创建交接记录: wiki/handoffs/HF-{NNN}.md"
```

#### 步骤7：汇报交接完成

向用户汇报交接结果,格式如下：

```
✅ 任务交接完成: {TASK_TITLE}

📤 移交方: {FROM_AGENT}
📥 接收方: {TO_AGENT}
📄 交接记录: wiki/handoffs/HF-{NNN}.md

📋 接收方下次上手时将自动看到：
   1. wiki/workspace.md 中的交接任务条目
   2. 专用的交接记录文件
   3. 相关交付物的文件路径

👉 请开启 {TO_AGENT} 的CLI会话,告知其项目根目录路径
```

---

## 7. 状态维护规则

### status.md 维护规则

**读取时机**：
- 每次新角色上手时（步骤4.4）
- 用户查询项目状态时
- 每次完成重要任务后（更新前）

**写入时机**：
- 任务状态变更（完成/阻塞/取消）
- 新增交接任务
- 项目阶段推进
- 每次工作会话结束时

**更新格式**：

```markdown
## 当前阶段: {PHASE_NAME}
- 开始时间: {START_DATE}
- 预计结束: {END_DATE}

## 角色状态
| 角色 | 当前任务 | 状态 | 进度 |
|------|---------|------|------|
| {AGENT_1} | {TASK} | 🟢 进行中 | 60% |
| {AGENT_2} | {TASK} | 🟡 等待交接 | — |

## 活跃交接
| 任务 | 移交方 | 接收方 | 创建时间 | 状态 |
|------|--------|--------|----------|------|
| {TASK} | {FROM} | {TO} | {DATE} | ⏳ 待接收 |

## 阻塞项
- [{DATE}] {BLOCKER_DESCRIPTION} (@相关角色)

## 完成百分比: {XX}%
```

### agent.md 维护规则

**读取时机**：
- 角色每次上手时（步骤5.2）
- 用户询问该角色工作状态时

**写入时机**：
- 角色首次上手时（初始化）
- 任务状态变更
- 产生重要工作成果
- 每次工作会话结束时

**更新格式**：

```markdown
## 角色信息
- **名称**: {AGENT_NAME}
- **项目**: {PROJECT_NAME}
- **职责**: {ROLE_DESCRIPTION}

## 当前任务
- [x] {COMPLETED_TASK}
- [ ] {IN_PROGRESS_TASK} (🟢 进行中)
- [ ] {PENDING_TASK}

## 工作日志
### {DATE}
- {TIME}: 开始工作
- {TIME}: 完成 {WORK_ITEM}
- {TIME}: 提交交接 {HANDOFF_TITLE}

## 个人笔记
{PRIVATE_NOTES}
```

### workspace.md 维护规则

**读取时机**：
- 角色每次上手时（步骤5.3）
- 用户查询工作区时
- 准备创建交接任务前

**写入时机**：
- 产生可共享的工作成果
- 创建交接任务
- 提出问题或讨论
- 发现需要其他角色关注的信息

**文件结构**：

```markdown
# {PROJECT_NAME} — 共享工作区

> 最后更新: {TIMESTAMP} by {AGENT_NAME}

## 最新动态（按时间倒序，保留最近20条）

### {DATE} {TIME} — {AGENT_NAME}
{CONTENT}

## 待处理交接任务
{PENDING_HANDOFFS}

## 讨论区
{DISCUSSION_ITEMS}

## 归档（超过7天的条目）
{ARCHIVED_ENTRIES}
```

### Git提交规范

**提交时机**：
- 每次工作会话结束时
- 重要状态变更后
- 交接任务创建后

**提交信息格式**：

```
{type}: {description}

- {change_detail_1}
- {change_detail_2}

type列表:
  init:   项目初始化
  feat:   新功能/新任务
  handoff: 任务交接
  status: 状态更新
  docs:   文档更新
  fix:    问题修复
```

---

## 8. 硬规则

以下规则必须严格遵守，无例外：

| 编号 | 规则 | 违反后果 |
|------|------|---------|
| R1 | 单个项目最多4个CLI角色同时协作 | 超出时拒绝添加新角色，提示用户替换或移除现有角色 |
| R2 | 所有CLI间通信必须通过 `workspace.md` | 禁止通过其他文件、环境变量、或内存传递信息；确保所有协作痕迹可追溯 |
| R3 | 每个角色必须维护自己的 `agents/{name}.md` | 保证角色上下文持久化，换会话后可恢复 |
| R4 | 交接任务必须包含：任务描述、输入文件、输出期望、依赖关系 | 接收角色凭此信息即可独立继续工作 |
| R5 | 每次工作会话结束必须更新状态文件 | 至少更新 `agents/{name}.md`；如有共享成果则更新 `workspace.md` |
| R6 | 交接记录文件一旦创建不可修改 | 确保交接历史的完整性和可追溯性 |
| R7 | 文件路径使用绝对路径或相对于项目根目录的路径 | 避免路径歧义 |
| R8 | 所有模板变量使用 `{VARIABLE}` 格式 | 统一占位符风格，便于脚本处理 |

---

## 9. 参考资源

| 文件 | 何时读取 | 内容 |
|------|---------|------|
| `SKILL.md` | 每次被调用时 | 本文件，框架主文档 |
| `assets/status.md.template` | 项目初始化时 | 状态看板模板,用于生成 `wiki/status.md` |
| `assets/project.md.template` | 项目初始化时 | 项目总览模板,用于生成 `wiki/project.md` |
| `assets/agent.md.template` | 项目初始化时 | 角色上下文卡模板,用于生成 `wiki/agents/{name}.md` |
| `assets/workspace.md.template` | 项目初始化时 | 共享工作区模板,用于生成 `wiki/workspace.md` |
| `assets/handoff.md.template` | 创建交接记录时 | 交接记录模板,用于生成 `wiki/handoffs/HF-{NNN}.md` |
| `references/workflow-guide.md` | 需要深入理解方法论时 | 完整方法论指南,包含协作模式详解和最佳实践 |
| `scripts/init_project.py` | 项目初始化时 | 项目初始化脚本,自动创建目录结构和填充模板 |

### 快速决策参考

| 情境 | 操作 |
|------|------|
| 用户要创建新项目 | 执行第4节（场景A） |
| 用户开启新CLI角色 | 执行第5节（场景B） |
| 角色说工作完成了 | 执行第6节（场景C） |
| 用户问"进度如何" | 读取 `wiki/status.md` 并汇报 |
| 用户问"谁在做什么" | 读取 `wiki/status.md` 中的角色状态表格 |
| 工作区文件太大 | 将旧条目归档到 `wiki/workspace.md` 的归档区域 |
| 交接记录找不到 | 在 `wiki/handoffs/` 目录按 HF-NNN 编号搜索 |
| 角色名称冲突 | 拒绝创建,提示用户更换名称 |
| 项目根目录不存在 | 询问用户是否创建,或确认路径是否正确 |
