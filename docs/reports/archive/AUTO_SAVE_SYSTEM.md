# 自动存档系统 v2.0

## 功能特性

### 1. 自动存档
- **触发条件**: 每输入 5 次命令后自动保存
- **存档槽位**: 3个轮换 (auto1, auto2, auto3)
- **显示提示**: 自动存档时会在消息区显示 `[自动存档]`

### 2. 快捷键存档

| 快捷键 | 功能 | 说明 |
|--------|------|------|
| **F5** | 快速存档 | 保存到 quick 槽位（轮换3个） |
| **F6** | 快速读档 | 读取最新的 quick 存档 |

### 3. 手动存档命令

```
> save              # 保存到 manual 槽位
> save slot1        # 保存到指定槽位
> load              # 加载存档（如果有多个会提示选择）
> load 张三         # 加载指定玩家的存档
> saves             # 列出所有存档
```

## 存档文件格式

### 文件名格式
```
saves/
├── auto1_玩家名.json    # 自动存档（最新）
├── auto2_玩家名.json    # 自动存档
├── auto3_玩家名.json    # 自动存档（最旧）
├── quick1_玩家名.json   # 快速存档（最新）
├── quick2_玩家名.json
├── quick3_玩家名.json
└── manual_玩家名.json   # 手动存档
```

### JSON 格式 (v2.0)

```json
{
  "version": "2.0",
  "format": "compressed",
  "saved_at": "2024-01-15T10:30:25.123456",
  "play_time_minutes": 120,

  "player": {
    "name": "张三",
    "location": "七侠镇",
    "hp": 100, "max_hp": 100,
    "skills": {"基础拳脚": 50, "基础轻功": 30},
    ...
  },

  "game_time": {
    "year": 1, "month": 2, "day": 15,
    "hour": 10, "minute": 30
  },

  "npcs": {
    "zhouxing": {
      "current_location": "七侠镇",
      "state": "空闲",
      "relationships": {"张三": 50}
    },
    ...
  },

  "world": {
    "locations": {
      "七侠镇": {
        "items": [{"name": "酒壶", "type": "item"}]
      }
    }
  },

  "meta": {
    "command_count": 42
  }
}
```

## 存档格式优化

### 1. 压缩存储
- 使用 `separators=(',', ':')` 去除空格
- 文件体积减少约 30%

### 2. 增量保存
- **NPC**: 只保存位置和关系（不保存完整模板数据）
- **地点**: 只保存有物品或NPC的地点
- **记忆**: 只保存最近10条

### 3. 安全写入
```python
# 先写入临时文件，再原子移动
temp_path = save_path + ".tmp"
with open(temp_path, 'w') as f:
    json.dump(data, f)
shutil.move(temp_path, save_path)  # 原子操作
```

### 4. 版本兼容
- 存档包含 `version` 字段
- 加载时检查版本，向后兼容 v1.0

## 使用示例

### 正常游戏流程
```
> look              # 第1次命令
> go 京城           # 第2次命令
> talk 周行         # 第3次命令
> 1                 # 第4次命令（选择对话）
> go 十八里铺       # 第5次命令 → 触发自动存档 [自动存档]
```

### 快速存/读档
```
# 在危险探索前按 F5 快速存档
[F5快速存档] 已保存到: saves/quick1_张三.json

# 如果死亡或想重试，按 F6 读档
[F6快速读档] 已加载存档: 张三 @ 京城
```

### 手动管理存档
```
> saves
【存档列表】
============================================================

📁 自动存档:
   [auto1] 张三 - 十八里铺
       第1年2月15日 | 2024-01-15 10:30:25

⚡ 快速存档 (F5/F6):
   [quick1] 张三 - 京城
       第1年2月10日 | 2024-01-15 10:15:30

💾 手动存档:
   [manual] 张三 (江湖小虾米)
       位置: 七侠镇 | 第1年1月1日

============================================================
💡 提示: F5=快速存档 | F6=快速读档 | 每5次命令自动存档
```

## 技术实现

### SaveManager 类
```python
# 核心方法
save(slot="auto", auto=False)      # 保存游戏
load(filepath/slot)                 # 加载游戏
auto_save()                         # 自动存档（每N次命令）
quick_save() / quick_load()         # F5/F6 快速存读档
list_saves()                        # 列出所有存档
```

### 存档轮换机制
```
保存 auto 时:
  auto3 → 删除
  auto2 → auto3
  auto1 → auto2
  新存档 → auto1
```

### 与 GameV2 集成
```python
# 每次命令后自动触发
result = process_command(command)
auto_msg = save_manager.auto_save()  # 每5次触发
```
