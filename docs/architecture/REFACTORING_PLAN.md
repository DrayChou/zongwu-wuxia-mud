# 综武MUD 重构计划

> 本文档详细描述各项重构任务的具体实施方案。
> 
> 最后更新：2026-03-08

---

## 1. 拆分 commands.py

### 1.1 目标结构

```
core/commands/
├── __init__.py          # 导出 CommandParser
├── base.py              # 命令基类和装饰器
├── parser.py            # 命令解析逻辑
├── registry.py          # 命令注册表
├── movement.py          # 移动相关命令
├── combat.py            # 战斗相关命令
├── social.py            # 社交相关命令
├── item.py              # 物品相关命令
├── quest.py             # 任务相关命令
└── system.py            # 系统相关命令
```

### 1.2 实现方案

#### Step 1: 创建基类

```python
# core/commands/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from ..player import Player
    from ..game import Game


@dataclass
class CommandContext:
    """命令上下文"""
    game: "Game"
    player: "Player"
    args: list[str]


class Command(ABC):
    """命令基类"""
    
    name: str
    description: str = ""
    aliases: list[str] = []
    
    @abstractmethod
    def execute(self, ctx: CommandContext) -> str:
        """执行命令，返回结果"""
        pass


class StreamCommand(Command):
    """流式输出命令基类"""
    
    @abstractmethod
    def execute_stream(self, ctx: CommandContext):
        """生成器方式执行"""
        pass


def command(name: str, description: str = "", aliases: list[str] = None):
    """命令装饰器"""
    def decorator(func: Callable):
        func._is_command = True
        func._command_name = name
        func._description = description
        func._aliases = aliases or []
        return func
    return decorator
```

#### Step 2: 移动命令实现

```python
# core/commands/movement.py
from .base import Command, CommandContext, command


class LookCommand(Command):
    name = "look"
    description = "查看周围环境或目标"
    aliases = ["l", "看"]
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return self._look_room(ctx)
        return self._look_target(ctx, ctx.args[0])
    
    def _look_room(self, ctx: CommandContext) -> str:
        location = ctx.game.world.get_location(ctx.player.location)
        if not location:
            return "你不知道自己在哪里..."
        
        result = f"【{location.display_name}】\n"
        result += f"{location.description}\n"
        # ... 更多逻辑
        return result
    
    def _look_target(self, ctx: CommandContext, target: str) -> str:
        # 查看特定目标的逻辑
        pass


class GoCommand(Command):
    name = "go"
    description = "移动到指定方向或地点"
    aliases = ["move", "去"]
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "你要去哪里？"
        
        destination = ctx.args[0]
        # 移动逻辑
        pass


# 其他移动命令...
```

#### Step 3: 命令注册表

```python
# core/commands/registry.py
from typing import dict
from .base import Command


class CommandRegistry:
    """命令注册表 - 统一管理所有命令"""
    
    def __init__(self):
        self._commands: dict[str, Command] = {}
        self._aliases: dict[str, str] = {}
    
    def register(self, command: Command):
        """注册命令"""
        self._commands[command.name] = command
        
        # 注册别名
        for alias in command.aliases:
            self._aliases[alias] = command.name
    
    def get(self, name: str) -> Command | None:
        """获取命令"""
        # 先查主名
        if name in self._commands:
            return self._commands[name]
        
        # 再查别名
        if name in self._aliases:
            main_name = self._aliases[name]
            return self._commands.get(main_name)
        
        return None
    
    def list_commands(self) -> list[str]:
        """列出所有命令"""
        return list(self._commands.keys())


# 全局注册表
_registry = CommandRegistry()


def register_command(command: Command):
    """注册命令到全局注册表"""
    _registry.register(command)


def get_command(name: str) -> Command | None:
    """获取命令"""
    return _registry.get(name)
```

#### Step 4: 自动发现

```python
# core/commands/__init__.py
from .registry import get_command, register_command
from .parser import CommandParser

# 自动导入所有命令模块以触发注册
from . import movement
from . import combat
from . import social
from . import item
from . import quest
from . import system


def _auto_register():
    """自动注册所有命令类"""
    import importlib
    import inspect
    from .base import Command
    
    modules = [
        movement,
        combat,
        social,
        item,
        quest,
        system,
    ]
    
    for module in modules:
        for name, obj in inspect.getmembers(module):
            if (inspect.isclass(obj) and 
                issubclass(obj, Command) and 
                obj is not Command and
                hasattr(obj, 'name')):
                register_command(obj())


# 启动时自动注册
_auto_register()
```

### 1.3 迁移检查清单

- [ ] 创建 `core/commands/` 目录结构
- [ ] 实现 `base.py` 基类
- [ ] 实现 `registry.py` 注册表
- [ ] 逐个迁移命令（建议顺序）：
  - [ ] 移动命令 (go, look, map)
  - [ ] 社交命令 (talk, ask, give)
  - [ ] 物品命令 (get, drop, use, equip)
  - [ ] 战斗命令 (fight, skill, flee)
  - [ ] 任务命令 (quest)
  - [ ] 系统命令 (save, load, help, quit)
- [ ] 更新 `CommandParser` 使用新注册表
- [ ] 运行所有测试确保功能正常
- [ ] 删除旧的 `commands.py`

---

## 2. 引入事件总线

### 2.1 核心设计

```python
# core/event_bus.py
from typing import Callable, Any
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum, auto
import asyncio


class EventPriority(Enum):
    """事件优先级"""
    HIGH = auto()
    NORMAL = auto()
    LOW = auto()


@dataclass
class GameEvent:
    """游戏事件"""
    event_type: str
    data: dict[str, Any]
    source: str = ""  # 事件源
    timestamp: float = 0.0


class EventBus:
    """
    事件总线 - 解耦系统间通信
    
    使用示例:
        bus = EventBus()
        
        # 订阅事件
        @bus.subscribe("player.level_up")
        def on_level_up(event: GameEvent):
            print(f"玩家升级: {event.data}")
        
        # 发布事件
        bus.publish(GameEvent(
            event_type="player.level_up",
            data={"player": "张三", "new_level": 10}
        ))
    """
    
    def __init__(self):
        self._handlers: dict[
            str, 
            list[tuple[EventPriority, Callable]]
        ] = defaultdict(list)
        self._history: list[GameEvent] = []
        self._max_history = 1000
    
    def subscribe(
        self, 
        event_type: str, 
        priority: EventPriority = EventPriority.NORMAL
    ):
        """订阅事件装饰器"""
        def decorator(handler: Callable):
            self._handlers[event_type].append((priority, handler))
            # 按优先级排序
            self._handlers[event_type].sort(
                key=lambda x: x[0].value
            )
            return handler
        return decorator
    
    def publish(self, event: GameEvent):
        """发布事件（同步）"""
        import time
        event.timestamp = time.time()
        
        # 保存历史
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history.pop(0)
        
        # 调用处理器
        handlers = self._handlers.get(event.event_type, [])
        for priority, handler in handlers:
            try:
                handler(event)
            except Exception as e:
                print(f"事件处理失败 {event.event_type}: {e}")
    
    async def publish_async(self, event: GameEvent):
        """发布事件（异步）"""
        import time
        event.timestamp = time.time()
        
        handlers = self._handlers.get(event.event_type, [])
        tasks = [
            self._safe_call(handler, event)
            for _, handler in handlers
        ]
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _safe_call(self, handler: Callable, event: GameEvent):
        """安全调用处理器"""
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
        except Exception as e:
            print(f"异步事件处理失败: {e}")
    
    def get_history(
        self, 
        event_type: str = None, 
        limit: int = 100
    ) -> list[GameEvent]:
        """获取事件历史"""
        events = self._history
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        return events[-limit:]


# 全局事件总线
global_event_bus = EventBus()
```

### 2.2 事件类型定义

```python
# core/events.py
"""预定义的游戏事件类型"""

# 玩家事件
PLAYER_CREATED = "player.created"
PLAYER_LEVEL_UP = "player.level_up"
PLAYER_DIED = "player.died"
PLAYER_MOVED = "player.moved"
PLAYER_ITEM_GET = "player.item.get"
PLAYER_ITEM_USE = "player.item.use"

# 战斗事件
COMBAT_STARTED = "combat.started"
COMBAT_ENDED = "combat.ended"
COMBAT_VICTORY = "combat.victory"
COMBAT_DEFEAT = "combat.defeat"
COMBAT_FLED = "combat.fled"

# NPC事件
NPC_SPAWNED = "npc.spawned"
NPC_DIED = "npc.died"
NPC_MOVED = "npc.moved"
NPC_TALKED = "npc.talked"

# 世界事件
WORLD_TIME_CHANGED = "world.time_changed"
WORLD_WEATHER_CHANGED = "world.weather_changed"
LOCATION_ENTERED = "location.entered"
LOCATION_LEFT = "location.left"

# 任务事件
QUEST_ACCEPTED = "quest.accepted"
QUEST_COMPLETED = "quest.completed"
QUEST_FAILED = "quest.failed"
QUEST_OBJECTIVE_UPDATED = "quest.objective_updated"

# 社交事件
RELATIONSHIP_CHANGED = "relationship.changed"
FACTION_REPUTATION_CHANGED = "faction.reputation_changed"
```

### 2.3 使用示例

```python
# 在 Player 类中发布事件
class Player:
    def gain_exp(self, amount: int):
        old_level = self.level
        self.exp += amount
        
        # 检查升级
        while self.exp >= self.exp_to_next_level:
            self.level_up()
        
        # 发布事件
        if self.level > old_level:
            from .event_bus import global_event_bus, GameEvent
            from . import events
            
            global_event_bus.publish(GameEvent(
                event_type=events.PLAYER_LEVEL_UP,
                data={
                    "player_name": self.name,
                    "old_level": old_level,
                    "new_level": self.level,
                    "location": self.location
                },
                source="player.gain_exp"
            ))


# 在NPC系统中订阅事件
class NPCManager:
    def __init__(self):
        self._setup_event_handlers()
    
    def _setup_event_handlers(self):
        from .event_bus import global_event_bus
        from . import events
        
        @global_event_bus.subscribe(events.PLAYER_LEVEL_UP)
        def on_player_level_up(event):
            """玩家升级时，相关NPC可能会祝贺或嫉妒"""
            player_name = event.data["player_name"]
            new_level = event.data["new_level"]
            location = event.data["location"]
            
            # 找到同地点的NPC
            nearby_npcs = self.get_npcs_at(location)
            for npc in nearby_npcs:
                if npc.knows_player(player_name):
                    npc.react_to_player_level_up(player_name, new_level)
```

---

## 3. 依赖注入容器

### 3.1 简单DI容器

```python
# core/container.py
from typing import TypeVar, Type, Callable, Any

T = TypeVar('T')


class Container:
    """
    简单的依赖注入容器
    
    使用示例:
        container = Container()
        
        # 注册服务
        container.register(Database, lambda: SQLiteDatabase("game.db"))
        container.register(World, lambda c: World(c.get(Database)))
        
        # 获取服务
        world = container.get(World)
    """
    
    def __init__(self):
        self._registrations: dict[Type, Callable] = {}
        self._singletons: dict[Type, Any] = {}
    
    def register(
        self, 
        interface: Type[T], 
        factory: Callable[..., T],
        singleton: bool = False
    ):
        """注册服务"""
        if singleton:
            self._registrations[interface] = lambda: self._get_or_create(
                interface, factory
            )
        else:
            self._registrations[interface] = lambda: factory(self)
    
    def _get_or_create(self, interface: Type, factory: Callable):
        """获取或创建单例"""
        if interface not in self._singletons:
            self._singletons[interface] = factory(self)
        return self._singletons[interface]
    
    def get(self, interface: Type[T]) -> T:
        """获取服务"""
        if interface not in self._registrations:
            raise KeyError(f"未注册的服务: {interface}")
        return self._registrations[interface]()
    
    def has(self, interface: Type) -> bool:
        """检查是否已注册"""
        return interface in self._registrations


# 全局容器
_container = Container()


def register(interface: Type[T], factory: Callable[..., T], singleton: bool = False):
    """全局注册"""
    _container.register(interface, factory, singleton)


def get(interface: Type[T]) -> T:
    """全局获取"""
    return _container.get(interface)
```

### 3.2 游戏服务注册

```python
# core/bootstrap.py
"""应用程序启动和依赖注册"""

from .container import register
from .world import World
from .player import Player
from .npc import NPCManager
from .combat import CombatManager
from .save_manager import SaveManager
from .event_bus import EventBus, global_event_bus


def bootstrap(data_path: str = "./data"):
    """启动应用，注册所有服务"""
    
    # 注册事件总线（单例）
    register(EventBus, lambda c: global_event_bus, singleton=True)
    
    # 注册世界管理器
    register(World, lambda c: World(data_path=data_path), singleton=True)
    
    # 注册NPC管理器
    register(NPCManager, lambda c: NPCManager(
        data_path=data_path,
        event_bus=c.get(EventBus)
    ), singleton=True)
    
    # 注册战斗管理器
    register(CombatManager, lambda c: CombatManager(
        event_bus=c.get(EventBus)
    ), singleton=True)
    
    # 注册存档管理器
    register(SaveManager, lambda c: SaveManager(
        save_path=f"{data_path}/saves",
        event_bus=c.get(EventBus)
    ), singleton=True)


# 在 game.py 中使用
class Game:
    def __init__(self):
        from . import bootstrap, container
        bootstrap()
        
        self.world = container.get(World)
        self.npc_manager = container.get(NPCManager)
        self.combat_manager = container.get(CombatManager)
        self.save_manager = container.get(SaveManager)
        self.event_bus = container.get(EventBus)
```

---

## 4. 性能优化

### 4.1 数据库连接池

```python
# core/memory/connection_pool.py
import sqlite3
from contextlib import contextmanager
from queue import Queue


class ConnectionPool:
    """SQLite连接池"""
    
    def __init__(self, db_path: str, pool_size: int = 5):
        self.db_path = db_path
        self.pool_size = pool_size
        self._pool: Queue[sqlite3.Connection] = Queue(maxsize=pool_size)
        
        # 初始化连接
        for _ in range(pool_size):
            conn = sqlite3.connect(db_path, check_same_thread=False)
            self._pool.put(conn)
    
    @contextmanager
    def get_connection(self):
        """获取连接上下文"""
        conn = self._pool.get()
        try:
            yield conn
        finally:
            self._pool.put(conn)
    
    def close_all(self):
        """关闭所有连接"""
        while not self._pool.empty():
            conn = self._pool.get()
            conn.close()
```

### 4.2 向量搜索缓存

```python
# core/memory/cache.py
from functools import lru_cache
from typing import Callable
import hashlib


class VectorSearchCache:
    """向量搜索结果缓存"""
    
    def __init__(self, maxsize: int = 1000):
        self._cache: dict[str, Any] = {}
        self._maxsize = maxsize
        self._access_order: list[str] = []
    
    def _make_key(self, query: str, k: int, filters: dict = None) -> str:
        """生成缓存键"""
        key_data = f"{query}:{k}:{sorted(filters.items()) if filters else ''}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get(self, query: str, k: int, filters: dict = None) -> list | None:
        """获取缓存结果"""
        key = self._make_key(query, k, filters)
        if key in self._cache:
            # 更新访问顺序
            self._access_order.remove(key)
            self._access_order.append(key)
            return self._cache[key]
        return None
    
    def put(self, query: str, k: int, results: list, filters: dict = None):
        """存入缓存"""
        key = self._make_key(query, k, filters)
        
        # 淘汰旧缓存
        if len(self._cache) >= self._maxsize:
            oldest = self._access_order.pop(0)
            del self._cache[oldest]
        
        self._cache[key] = results
        self._access_order.append(key)
    
    def invalidate(self, pattern: str = None):
        """使缓存失效"""
        if pattern:
            keys_to_remove = [
                k for k in self._cache.keys() 
                if pattern in str(self._cache[k])
            ]
            for k in keys_to_remove:
                del self._cache[k]
                self._access_order.remove(k)
        else:
            self._cache.clear()
            self._access_order.clear()
```

---

## 5. 重构实施顺序

### 阶段1: 基础设施 (Week 1)

1. **Day 1-2**: 创建事件总线
   - 实现 `core/event_bus.py`
   - 定义 `core/events.py`
   - 添加基础测试

2. **Day 3-4**: 创建DI容器
   - 实现 `core/container.py`
   - 实现 `core/bootstrap.py`
   - 重构 `Game` 类使用DI

3. **Day 5**: 性能优化准备
   - 实现连接池
   - 实现缓存系统

### 阶段2: 拆分 Commands (Week 2)

1. **Day 1**: 创建命令框架
   - 创建目录结构
   - 实现 `base.py`
   - 实现 `registry.py`

2. **Day 2-3**: 迁移命令
   - 移动命令（分批进行）
   - 每批运行测试

3. **Day 4**: 更新 Game 类
   - 使用新 CommandParser
   - 确保向后兼容

4. **Day 5**: 清理与测试
   - 删除旧 `commands.py`
   - 完整测试套件
   - 性能基准测试

---

## 6. 测试策略

### 6.1 重构期间的测试

```python
# 每次重构步骤后运行
def test_refactor_step():
    """重构步骤测试"""
    # 1. 单元测试
    pytest tests/unit/ -v
    
    # 2. 集成测试
    pytest tests/integration/ -v
    
    # 3. 性能回归
    pytest tests/performance/ -v
    
    # 4. 游戏流程测试
    python -m tests.e2e.smoke_test
```

### 6.2 兼容性保证

- 保持命令接口不变
- 保持存档格式兼容
- 添加弃用警告而非直接删除

---

## 7. 相关文档

- [系统分析](./SYSTEM_ANALYSIS.md) - 架构问题分析
- [开发路线图](../roadmap/DEVELOPMENT_ROADMAP.md) - 整体计划
