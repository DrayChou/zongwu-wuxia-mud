# 综武MUD 项目文档

> 本文档目录包含项目完整的开发规划、架构设计、技术方案和体验设计。
> 
> 最后更新：2026-03-08

---

## 📚 文档导航

### 🗺️ 项目规划

| 文档 | 说明 | 适用读者 |
|------|------|----------|
| [roadmap/DEVELOPMENT_ROADMAP.md](./roadmap/DEVELOPMENT_ROADMAP.md) | 四阶段开发路线图 | 全团队必读 |
| [architecture/SYSTEM_ANALYSIS.md](./architecture/SYSTEM_ANALYSIS.md) | 代码架构分析 | 技术负责人 |
| [architecture/REFACTORING_PLAN.md](./architecture/REFACTORING_PLAN.md) | 重构实施方案 | 开发团队 |

### 🧪 测试与质量

| 文档 | 说明 | 适用读者 |
|------|------|----------|
| [testing/TESTING_STRATEGY.md](./testing/TESTING_STRATEGY.md) | 测试策略与规范 | QA、开发 |

### 🤖 AI 集成

| 文档 | 说明 | 适用读者 |
|------|------|----------|
| [ai-integration/AI_DEEP_INTEGRATION.md](./ai-integration/AI_DEEP_INTEGRATION.md) | AI深度参与方案 | AI工程师、策划 |
| [记忆系统优化规划书.md](./记忆系统优化规划书.md) | NPC记忆系统详细设计 | 技术团队 |

### 🎮 玩家体验

| 文档 | 说明 | 适用读者 |
|------|------|----------|
| [player-experience/PLAYER_EXPERIENCE_DESIGN.md](./player-experience/PLAYER_EXPERIENCE_DESIGN.md) | 玩家体验设计 | 策划、设计 |

### 📊 历史报告

| 文档 | 说明 |
|------|------|
| [reports/archive/](./reports/archive/) | 历史审核报告归档 |

---

## 🎯 项目概况

### 核心数据

| 指标 | 数值 |
|------|------|
| 代码量 | 12,083 行 Python |
| 测试覆盖 | 35 个测试 → 目标 80%+ |
| ruff警告 | 0 ✅ |
| NPC数量 | 995+ |
| 地点数量 | 57+ |

### 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        交互层 (TUI/Web)                      │
├─────────────────────────────────────────────────────────────┤
│                     命令解析系统                             │
├─────────────────────────────────────────────────────────────┤
│                     游戏逻辑层                               │
│  ├─ 玩家系统 (player.py)    ├─ NPC系统 (npc.py)             │
│  ├─ 世界系统 (world.py)     ├─ 战斗系统 (combat.py)         │
│  ├─ 任务系统 (quest.py)     ├─ 商店系统 (shop.py)           │
├─────────────────────────────────────────────────────────────┤
│                     AI与记忆系统                             │
│  ├─ 记忆管理器 (memory/)    ├─ LLM客户端 (llm_client)       │
│  └─ AI NPC (ai_npc.py)                                     │
├─────────────────────────────────────────────────────────────┤
│                        数据层                                │
└─────────────────────────────────────────────────────────────┘
```

---

## 🗓️ 四阶段开发路线图

### 阶段一：基础优化 (Week 1-2)
- 拆分 commands.py 为8个模块
- 引入事件总线
- 测试框架完善 (60%覆盖率)
- CI/CD 配置

### 阶段二：AI深化 (Week 3-6)
- NPC大脑认知架构
- 智能对话系统
- 动态叙事生成
- AI内容生成管道

### 阶段三：体验优化 (Week 7-10)
- 自适应新手引导
- 师徒/侠侣系统
- 反枯燥机制
- 心流体验设计

### 阶段四：世界活力 (Week 11-14)
- AI Game Master
- 世界动态事件
- 玩家创作工具
- 内测准备

---

## 🚀 快速开始

### 开发环境

```bash
# 1. 克隆项目
cd /Users/dray/Code/my/demo/综武MUD

# 2. 安装依赖
pip install uv
uv sync

# 3. 运行测试
python -m pytest tests/ -v

# 4. 启动游戏
python main.py
```

### 代码规范

```bash
# 代码检查
ruff check core/

# 格式化
ruff format core/

# 类型检查
pyright core/
```

---

## 📁 项目结构

```
综武MUD/
├── core/                      # 核心代码
│   ├── __init__.py
│   ├── player.py              # 玩家系统
│   ├── npc.py                 # NPC系统
│   ├── world.py               # 世界管理
│   ├── combat.py              # 战斗系统
│   ├── quest.py               # 任务系统
│   ├── commands.py            # 命令系统 (待拆分)
│   ├── memory/                # 记忆系统
│   │   ├── base.py
│   │   ├── vector_store.py
│   │   ├── perception.py
│   │   ├── gossip_system.py
│   │   ├── reflection.py
│   │   └── memory_manager.py
│   └── ...
├── data/                      # 游戏数据
│   ├── npcs/                  # NPC数据
│   ├── locations/             # 地点数据
│   ├── npc_memory/            # NPC记忆存储
│   └── ...
├── tests/                     # 测试代码
│   ├── unit/                  # 单元测试
│   ├── integration/           # 集成测试
│   └── e2e/                   # 端到端测试
├── docs/                      # 项目文档
│   ├── roadmap/               # 路线图
│   ├── architecture/          # 架构文档
│   ├── testing/               # 测试文档
│   ├── ai-integration/        # AI方案
│   └── player-experience/     # 体验设计
└── ...
```

---

## 👥 团队分工

| 角色 | 职责 | 参考文档 |
|------|------|----------|
| **技术负责人** | 架构设计、代码审查 | [架构分析](./architecture/SYSTEM_ANALYSIS.md) |
| **后端开发** | 核心系统实现 | [重构计划](./architecture/REFACTORING_PLAN.md) |
| **AI工程师** | LLM集成、NPC AI | [AI深度集成](./ai-integration/AI_DEEP_INTEGRATION.md) |
| **游戏策划** | 数值、体验设计 | [玩家体验设计](./player-experience/PLAYER_EXPERIENCE_DESIGN.md) |
| **QA工程师** | 测试、质量保证 | [测试策略](./testing/TESTING_STRATEGY.md) |

---

## 📊 关键里程碑

- [x] 代码清理，ruff零警告
- [x] 文档体系建立
- [ ] 阶段一完成 (2026-03-22)
- [ ] 阶段二完成 (2026-04-19)
- [ ] 阶段三完成 (2026-05-17)
- [ ] 阶段四完成 (2026-06-14)
- [ ] 内测版本 (2026-06-21)
- [ ] 公开测试 (2026-07-05)

---

## 🔗 相关链接

- [项目架构](../../ARCHITECTURE.md) - 顶层架构设计
- [项目清单](../../PROJECT_CHECKLIST.md) - 功能检查清单
- [主README](../../README.md) - 项目介绍

---

**开始阅读**: [开发路线图](./roadmap/DEVELOPMENT_ROADMAP.md)
