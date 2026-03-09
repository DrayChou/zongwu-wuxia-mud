# 游戏数据配置系统

## 概述

游戏数据已从硬编码Python文件迁移到JSON配置文件，支持热更新和按需加载。

## 目录结构

```
data/
├── README.md                      # 本文件
├── npcs/
│   └── npcs.json                 # NPC配置（11个NPC）
├── locations/
│   └── locations.json            # 地图配置（14地点+5国家）
├── skills/
│   └── skills.json               # 武功技能配置（17种）
├── items/
│   └── items.json                # 物品装备配置（22种）
├── quests/
│   └── quests.json               # 任务配置（12个任务）
├── shops/
│   └── shops.json                # 商店配置（5个商店）
└── dialogues/
    ├── dialogue_templates.json   # 通用对话模板
    └── npc_dialogues.json        # NPC个性化对话
```

## 核心模块

### DataLoader (`core/data_loader.py`)

统一的数据加载器，支持缓存和按需加载：

```python
from core.data_loader import DataLoader, load_npcs

# 方法1: 使用DataLoader类
loader = DataLoader("./data")
npcs = loader.load_npcs()           # 加载所有NPC
zhouxing = loader.load_npc_by_id("zhouxing")  # 加载单个NPC

# 方法2: 便捷函数
all_npcs = load_npcs()
all_locations = load_locations()
all_skills = load_skills()
```

## 配置文件格式

### NPC配置 (`npcs/npcs.json`)

```json
{
  "id": "zhouxing",
  "name": "周行",
  "title": "周神医",
  "age": 20,
  "gender": "男",
  "country": "大明",
  "sect": "",
  "position": "神医",
  "current_location": "七侠镇",
  "attributes": {
    "intelligence": 90,
    "charm": 70,
    "strength": 40,
    "agility": 50,
    "constitution": 60
  },
  "skills": {
    "医术": 95,
    "针灸": 90
  },
  "personality": {
    "正义": 80,
    "勇敢": 60,
    "贪婪": 20,
    "忠诚": 85,
    "智慧": 90,
    "社交": 75
  }
}
```

### 地点配置 (`locations/locations.json`)

```json
{
  "id": "qixiazhen",
  "name": "七侠镇",
  "description": "边陲小镇，同福客栈所在地",
  "location_type": "city",
  "country": "大明",
  "x": 100,
  "y": 100,
  "danger_level": 1,
  "connections": {
    "jingcheng": 300,
    "wudangshan": 200
  },
  "npcs": ["zhouxing", "tongxiangyu"]
}
```

### 技能配置 (`skills/skills.json`)

```json
{
  "id": "taijiquan",
  "name": "太极拳",
  "type": "quanzhang",
  "description": "以柔克刚，四两拨千斤",
  "power": 100,
  "difficulty": 95,
  "sect": "武当派",
  "effects": {
    "defense_bonus": 30,
    "counter_chance": 0.4
  }
}
```

### 物品配置 (`items/items.json`)

```json
{
  "id": "wine",
  "name": "女儿红",
  "type": "consumable",
  "quality": "uncommon",
  "description": "陈年佳酿，可增进与NPC的好感度",
  "effects": {
    "buff_attack": 0.1,
    "duration": 300
  },
  "price": 100,
  "stackable": true,
  "max_stack": 20
}
```

### 任务配置 (`quests/quests.json`)

```json
{
  "id": "wine_for_secret",
  "name": "美酒换秘籍",
  "type": "main",
  "description": "周神医喜欢美酒...",
  "level_requirement": 1,
  "objectives": [
    {
      "type": "collect",
      "item": "wine",
      "amount": 1
    },
    {
      "type": "deliver",
      "item": "wine",
      "target": "zhouxing"
    }
  ],
  "rewards": {
    "exp": 300,
    "skills": ["医术"],
    "relationships": {
      "zhouxing": 20
    }
  }
}
```

### 商店配置 (`shops/shops.json`)

```json
{
  "id": "zhouxing_clinic",
  "name": "周氏医馆",
  "owner": "zhouxing",
  "location": "qixiazhen",
  "type": "clinic",
  "services": [
    {
      "type": "heal",
      "name": "治疗",
      "price": 30
    }
  ],
  "items": [
    {
      "item_id": "health_potion_small",
      "price": 12,
      "stock": 30
    }
  ]
}
```

### 对话模板配置 (`dialogues/`)

**通用模板** (`dialogue_templates.json`):
```json
{
  "intent_patterns": {
    "greeting": {
      "patterns": ["你好", "您好", "在吗"],
      "weight": 1.0
    }
  },
  "templates": {
    "greeting": {
      "friendly": ["{npc_name}热情地说道..."],
      "neutral": ["{npc_name}点了点头..."]
    }
  }
}
```

**NPC个性化对话** (`npc_dialogues.json`):
```json
{
  "zhouxing": {
    "greeting": {
      "friendly": [
        "周行放下手中的医书，微笑道..."
      ]
    }
  }
}
```

## 使用示例

### 在游戏代码中加载

```python
from core.world import World
from core.npc import NPCManager

# 创建世界
world = World("./data")
world.load_from_data()

# 创建NPC管理器
npc_mgr = NPCManager("./data")
npc_mgr.load_npcs()

# 查询NPC
npc = npc_mgr.get_npc("zhouxing")
print(f"{npc.name} 在 {npc.current_location}")

# 查询地点
loc = world.get_location("qixiazhen")
print(f"{loc.name}: {loc.description}")
```

## 扩展NPC数据

只需编辑 `npcs/npcs.json`，添加新的NPC对象即可：

```json
{
  "npcs": [
    // ... 现有NPC
    {
      "id": "new_npc_id",
      "name": "新NPC名称",
      "title": "称号",
      "age": 25,
      // ... 其他属性
    }
  ]
}
```

## 热更新

```python
# 加载各种数据
npcs = loader.load_npcs()
locations = loader.load_locations()
skills = loader.load_skills()
items = loader.load_items()
quests = loader.load_quests()
shops = loader.load_shops()

# 加载对话配置
templates = loader.load_dialogue_templates()
npc_dialogues = loader.load_npc_dialogues()
zhouxing_greetings = loader.get_npc_dialogue("zhouxing", "greeting")

# 清除缓存并重新加载
loader.clear_cache()
loader.reload_all()
```

## 缓存机制

DataLoader默认启用缓存，第二次加载同一数据会返回缓存结果：

```python
# 首次加载 - 从文件读取
npcs1 = loader.load_npcs()  # 耗时 ~10ms

# 第二次加载 - 从缓存读取
npcs2 = loader.load_npcs()  # 耗时 ~0.01ms

# 禁用缓存
npcs3 = loader.load_npcs(use_cache=False)
```

## 与旧代码对比

| 特性 | 旧代码 | 新系统 |
|------|--------|--------|
| 数据位置 | 硬编码在Python文件 | JSON配置文件 |
| 添加NPC | 修改代码 → 重启游戏 | 编辑JSON → 重载 |
| 版本控制 | 代码变更 | 数据变更分离 |
| 热更新 | 不支持 | 支持 |
| 非程序员编辑 | 困难 | 容易 |

## 注意事项

1. JSON文件必须符合标准格式（特别是逗号和引号）
2. `id` 字段必须唯一，用于程序内部引用
3. 修改配置后需要调用 `reload_all()` 或重启游戏生效
4. 游戏存档仍会保存NPC当前状态（位置、HP、关系等）
