# 综武世界 MUD 游戏

基于小说《综武：开局七侠镇，美酒换秘籍》构建的武侠MUD游戏。

## 小说资料来源

本项目数据来源于 `/Users/dray/Code/my/demo/综武：开局七侠镇，美酒换秘籍/docs/`：

- [地理方位大全.md](./docs/地理方位大全.md) - 上北下南左西右东的完整地理分析
- [角色大全.md](./docs/角色大全.md) - 小说角色信息
- [武功秘籍大全.md](./docs/武功秘籍大全.md) - 武功秘籍
- [门派组织大全.md](./docs/门派组织大全.md) - 门派组织
- [地点大全.md](./docs/地点大全.md) - 地点
- [物品大全.md](./docs/物品大全.md) - 物品

## 融合的武侠小说

本MUD世界融合了 **18部经典武侠小说**，共 **995+ NPC**：

### 金庸作品（7部）
- 天龙八部、射雕英雄传、神雕侠侣
- 倚天屠龙记、笑傲江湖、碧血剑、连城诀

### 古龙作品（7部）
- 绝代双骄、陆小凤传奇、多情剑客无情剑
- 楚留香传奇、萧十一郎、三少爷的剑、武林外史

### 其他作品（4部）
- 大唐双龙传（黄易）、四大名捕（温瑞安）
- 天下第一（电视剧）、武林外传（电视剧）

## 游戏特色

### 开放世界
- **9大国家/势力**：大明、大宋、大隋、蒙元、西夏、吐蕃、大理、大辽、大金
- **57个地点/门派**：从七侠镇到天山缥缈峰，从少林寺到明教光明顶
- **真实距离系统**：移动需要消耗真实时间和体力

### 鲜活NPC
- **995+ NPC**：来自18部武侠小说的完整角色库
- 每个NPC有自己的性格、日程和记忆
- NPC会自主移动、练功、社交
- 与NPC建立关系，拜师学艺
- **认知架构记忆系统 v2.0**：
  - 🧠 **感知层**：NPC只能感知范围内的事件（物理隔离）
  - 💾 **记忆层**：向量语义检索 + 关键词混合检索（基于 Ollama 嵌入）
  - 🗣️ **八卦层**：信息在NPC网络自然传播（衰减和扭曲）
  - 🤔 **反思层**：NPC从经验中学习，生成洞察和摘要

### 时间系统
- 游戏时间与现实时间同步流逝
- 不同时辰NPC有不同行为
- 季节变化影响环境

### 武功系统
- 内功心法、拳脚兵器、轻功身法
- 向NPC请教或阅读秘籍学习
- 自创武功

## 快速开始

```bash
# 进入项目目录
cd 综武MUD

# 启动游戏
python3 main.py
```

## 常用命令

### 移动
```
go <地点>     - 前往某地
look          - 观察周围环境
map           - 查看地图
```

### 交互
```
talk <NPC>    - 与NPC对话
ask <NPC> about <话题> - 询问
attack <目标> - 攻击
```

### 修炼
```
practice      - 练功
meditate      - 打坐
rest          - 休息
eat [食物]    - 进食
```

### 状态
```
status        - 查看状态
skills        - 查看武功
inventory     - 查看背包
reputation    - 查看声望
```

### 系统
```
help [命令]   - 查看帮助
save          - 保存游戏
load          - 加载游戏
saves         - 列出存档
quit          - 退出游戏
```

**快捷键**: F5=快速存档, F6=快速读档

## 游戏玩法

### 初入江湖
1. 出生在七侠镇，可以四处探索
2. 与周行、鸠摩智等NPC对话
3. 学习基础武功
4. 完成初始任务

### 提升实力
1. 拜访各大门派，拜师学艺
2. 修炼内功和武功
3. 行侠仗义或作恶多端
4. 收集装备和秘籍

### 闯荡世界
1. 游历九国大地
2. 参与武林大会
3. 结交江湖好友
4. 建立门派势力

## 项目结构

```
综武MUD/
├── core/                  # 核心代码
│   ├── game_v2.py        # 游戏主引擎(v2)
│   ├── memory/           # 记忆系统 v2.0 (新增)
│   │   ├── base.py       # 基础类型定义
│   │   ├── vector_store.py    # 向量存储
│   │   ├── perception.py      # 感知系统
│   │   ├── gossip_system.py   # 八卦传播
│   │   ├── reflection.py      # 反思摘要
│   │   └── memory_manager.py  # 统一管理
│   ├── world.py          # 世界管理
│   ├── npc.py            # NPC系统
│   ├── player.py         # 玩家系统
│   ├── combat.py         # 战斗系统
│   ├── commands.py       # 命令系统
│   ├── skills.py         # 技能系统
│   ├── quest.py          # 任务系统
│   ├── shop.py           # 商店系统
│   ├── item_manager.py   # 物品管理
│   ├── save_manager.py   # 存档管理
│   ├── ai_npc.py         # AI对话系统
│   ├── tui.py            # TUI界面
│   └── ...               # 其他模块
├── data/                  # 游戏数据
│   ├── locations/        # 地点数据
│   ├── npcs/             # NPC数据
│   ├── npc_memory/       # NPC记忆数据(向量存储)
│   ├── skills/           # 技能数据
│   ├── items/            # 物品数据
│   ├── quests/           # 任务数据
│   └── ...               # 其他配置
├── tests/                 # 单元测试
│   └── test_memory_system.py  # 记忆系统测试
├── docs/                  # 文档
│   └── 记忆系统优化规划书.md
├── main.py               # 启动脚本
├── README.md             # 说明文档
└── pyproject.toml        # 项目配置
```

## 开发计划

- [x] 基础地图系统 (50个地点)
- [x] NPC AI系统 (995个NPC)
- [x] 命令系统 (43个命令)
- [x] 战斗系统 (回合制+AI+22种特效)
- [x] 任务系统 (23个任务)
- [x] 经济系统 (商店+交易)
- [x] 门派系统 (多门派支持)
- [x] 存档系统 (自动/手动/快速)
- [x] TUI界面 (curses+分页显示)
- [x] LLM驱动NPC对话 (Ollama/OpenAI/DeepSeek)
- [x] **认知架构记忆系统 v2.0** - 向量语义检索、感知隔离、八卦传播、反思摘要

## 嵌入配置

记忆系统支持多后端嵌入模型：

### 本地 Ollama（默认）
```bash
# 安装嵌入模型
ollama pull nomic-embed-text
```

### API 站点（更高质量）
编辑 `data/config/embedding_config.json`：
```json
{
  "provider_priority": ["openai_compatible", "ollama", "hash_fallback"],
  "providers": {
    "openai_compatible": {
      "enabled": true,
      "base_url": "https://oh.ido.mom/v1",
      "model": "text-embedding-3-small",
      "api_key": "your-api-key"
    }
  }
}
```

或使用环境变量：
```bash
export EMBEDDING_API_KEY="sk-xxx"
export EMBEDDING_API_BASE="https://oh.ido.mom/v1"
python main.py
```

### 支持的嵌入模型
- **Ollama**: nomic-embed-text(768d), mxbai-embed-large(1024d)
- **API**: text-embedding-3-small(1536d), text-embedding-3-large(3072d)

## 参考

- 小说《综武：开局七侠镇，美酒换秘籍》作者：黑底白花
- 地图数据基于小说全文统计

## License

仅供学习和研究使用。
