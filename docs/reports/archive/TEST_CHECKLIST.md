# 功能测试清单

## ✅ 已修复问题

### 1. NPC状态序列化
- **问题**: NPC状态从存档加载后不正确
- **修复**: 添加了 `_state_from_value()` 静态方法，正确从中文值反序列化
- **验证**:
  ```python
  npc.state = NPCState.TALKING
  data = npc.to_dict()  # -> "交谈"
  npc2 = NPC.from_dict(data)
  npc2.state == NPCState.TALKING  # ✓ True
  ```

### 2. F5/F6 快捷键
- **问题**: 使用错误的 `curses.KEY_F(5)` 语法
- **修复**: 改为正确的 `curses.KEY_F5` / `curses.KEY_F6`
- **验证**: 常量值 F5=269, F6=270

### 3. Help 多列显示
- **问题**: 命令列表太长，一列显示不下
- **修复**: 改为3列显示，带别名
- **效果**:
  ```
  【移动】
    go(goto) - 前往某地    look(l) - 观察环境    map(m) - 查看地图
  ```

### 4. 自动存档系统
- **功能**: 每5次命令自动保存
- **快捷键**: F5=快速存档, F6=快速读档
- **存档位置**: `saves/` 目录
- **存档格式**: 压缩JSON，只保存变化的数据

---

## 🎮 完整测试流程

### 测试1: 基本游戏流程
```bash
cd /Users/dray/Code/my/demo/综武MUD
uv run python3 main.py --simple
```

**预期行为**:
1. 显示欢迎信息
2. 输入玩家名字
3. 显示场景和状态
4. 输入 `help` 查看多列命令
5. 输入 `look` 查看环境
6. 输入 `go 京城` 移动
7. 每5次命令显示 `[自动存档]`

### 测试2: 对话系统
```
> talk 周行
【与周行对话】
周行看着你，表情冷淡。
你可以选择：
  1. 闲聊
  2. 询问

> 1
周行说道：「最近江湖上不太平啊。」
```

### 测试3: 存档/读档
```
> save
✓ 已保存到: saves/manual_xxx.json

> saves
【存档列表】
📁 自动存档: auto1_xxx
⚡ 快速存档: quick1_xxx
💾 手动存档: manual_xxx

> F5键
[F5快速存档] 已保存...

> F6键
[F6快速读档] 已加载存档: xxx
```

### 测试4: 中文输入
```
> 看
【七侠镇】...

> 走 京城
你前往了京城...
```

---

## ⚠️ 已知限制

1. **F5/F6 快捷键**: 某些终端（如 VS Code 集成终端）可能无法识别功能键
   - 解决方案: 使用 `save` 和 `load` 命令替代

2. **中文输入**: macOS 终端对 curses 中文输入支持有限
   - 推荐: 使用 iTerm2
   - 备选: 使用 `--simple` 模式

3. **终端大小**: TUI 模式需要至少 60x20 字符
   - 否则会切换到移动端布局

---

## 🔧 快速修复命令

```bash
# 测试存档系统
python3 -c "
import sys; sys.path.insert(0, '.')
from core.save_manager import SaveManager
from core.game_v2 import GameV2
print('✓ 所有模块导入成功')
"

# 测试 help 显示
python3 -c "
import sys; sys.path.insert(0, '.')
from core.commands import CommandParser
class MockGame:
    def save_game(self, **kw): return True, ''
    def load_game(self, **kw): return True, ''
    def list_saves(self): return []
parser = CommandParser(MockGame())
class P: name='test'; reputation={}
print(parser.cmd_help(P, [])[:500])
"
```
