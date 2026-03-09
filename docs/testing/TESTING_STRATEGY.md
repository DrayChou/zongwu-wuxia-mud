# 综武MUD 测试策略

> 本文档定义项目的测试方法、测试类型和测试标准。
> 
> 最后更新：2026-03-08

---

## 1. 测试目标

### 1.1 质量目标

| 指标 | 当前 | 目标 | 达成标准 |
|------|------|------|----------|
| 代码覆盖率 | ~15% | 80%+ | 行覆盖率 |
| 单元测试通过率 | 100% | 100% | 无失败测试 |
| 集成测试 | 0 | 20+ | 核心系统集成 |
| 性能回归 | 无 | 有 | 每次提交检测 |
| 文档覆盖率 | 低 | 高 | 公共API全文档 |

### 1.2 测试原则

1. **测试驱动**: 新功能先写测试，后写实现
2. **自动化**: 所有测试可自动运行
3. **快速反馈**: 单元测试 < 5秒，全量测试 < 5分钟
4. **可维护**: 测试代码与生产代码同等质量要求

---

## 2. 测试金字塔

```
                    ┌─────────────┐
                    │   E2E测试   │  <- 5% 数量少，覆盖核心流程
                    │  (slow)     │
                    ├─────────────┤
                    │  集成测试   │  <- 15% 系统间交互
                    │  (medium)   │
                    ├─────────────┤
                    │  单元测试   │  <- 80% 快速、独立
                    │   (fast)    │
                    └─────────────┘
```

---

## 3. 测试目录结构

```
tests/
├── conftest.py                      # pytest配置和fixtures
├── unit/                            # 单元测试
│   ├── __init__.py
│   ├── test_player.py               # 玩家系统
│   ├── test_combat.py               # 战斗系统
│   ├── test_world.py                # 世界系统
│   ├── test_quest.py                # 任务系统
│   ├── test_items.py                # 物品系统
│   ├── test_npc.py                  # NPC基础
│   ├── test_commands/               # 命令测试
│   │   ├── __init__.py
│   │   ├── test_movement.py
│   │   ├── test_combat.py
│   │   └── test_social.py
│   └── test_memory/                 # 记忆系统测试
│       ├── __init__.py
│       ├── test_vector_store.py
│       ├── test_perception.py
│       └── test_reflection.py
├── integration/                     # 集成测试
│   ├── __init__.py
│   ├── test_npc_ai.py               # NPC AI行为
│   ├── test_memory_integration.py   # 记忆系统集成
│   ├── test_save_load.py            # 存档系统集成
│   ├── test_event_system.py         # 事件系统集成
│   └── test_game_loop.py            # 游戏主循环
├── e2e/                            # 端到端测试
│   ├── __init__.py
│   ├── test_new_player_journey.py   # 新玩家旅程
│   ├── test_combat_flow.py          # 战斗流程
│   └── test_quest_flow.py           # 任务流程
├── performance/                    # 性能测试
│   ├── __init__.py
│   ├── test_memory_perf.py          # 记忆系统性能
│   ├── test_combat_perf.py          # 战斗性能
│   └── benchmark_report.py          # 性能报告
└── fixtures/                       # 测试数据
    ├── __init__.py
    ├── players.py                   # 玩家fixture
    ├── npcs.py                      # NPC fixture
    ├── worlds.py                    # 世界fixture
    └── data/                        # JSON测试数据
```

---

## 4. 单元测试规范

### 4.1 测试类结构

```python
# tests/unit/test_player.py
import pytest
from core.player import Player, PlayerState


class TestPlayer:
    """Player类测试套件"""
    
    # ========== 初始化测试 ==========
    
    def test_player_creation(self):
        """测试玩家创建"""
        player = Player(name="测试玩家")
        
        assert player.name == "测试玩家"
        assert player.hp == 100
        assert player.state == PlayerState.NORMAL
        assert player.level == 1
    
    def test_player_default_skills(self):
        """测试默认武功"""
        player = Player(name="测试")
        
        assert "基础拳脚" in player.skills
        assert "基础轻功" in player.skills
        assert player.skills["基础拳脚"] == 10
    
    # ========== 属性测试 ==========
    
    def test_hp_cannot_exceed_max(self):
        """测试HP不能超过上限"""
        player = Player(name="测试", hp=100, max_hp=100)
        
        player.hp += 50
        
        assert player.hp == 100
    
    def test_hp_cannot_go_negative(self):
        """测试HP不能为负"""
        player = Player(name="测试", hp=10)
        
        player.hp -= 100
        
        assert player.hp == 0


class TestPlayerLeveling:
    """玩家升级测试"""
    
    def test_gain_exp(self):
        """测试获得经验"""
        player = Player(name="测试")
        initial_exp = player.exp
        
        player.gain_exp(100)
        
        assert player.exp == initial_exp + 100
    
    def test_level_up(self):
        """测试升级"""
        player = Player(name="测试", level=1, exp=0)
        player.exp_to_next_level = 100
        
        player.gain_exp(150)
        
        assert player.level == 2
        assert player.exp == 50  # 溢出经验保留


class TestPlayerInventory:
    """玩家背包测试"""
    
    def test_add_item(self):
        """测试添加物品"""
        player = Player(name="测试")
        item = {"name": "测试物品", "type": "consumable"}
        
        player.add_item(item)
        
        assert len(player.inventory) == 1
        assert player.inventory[0]["name"] == "测试物品"
    
    def test_remove_item(self):
        """测试移除物品"""
        player = Player(name="测试")
        player.inventory = [{"name": "物品1"}, {"name": "物品2"}]
        
        player.remove_item("物品1")
        
        assert len(player.inventory) == 1
        assert player.inventory[0]["name"] == "物品2"
```

### 4.2 使用 Fixtures

```python
# tests/conftest.py
import pytest
from core.player import Player
from core.npc import NPC
from core.world import World


@pytest.fixture
def sample_player():
    """标准测试玩家"""
    return Player(
        name="测试侠客",
        level=10,
        hp=100,
        max_hp=100,
        strength=50,
        agility=50,
        skills={"基础拳脚": 50, "基础轻功": 50}
    )


@pytest.fixture
def weak_player():
    """弱小玩家（用于测试危险情况）"""
    return Player(
        name="弱小虾米",
        level=1,
        hp=10,
        max_hp=10,
        strength=10,
        skills={"基础拳脚": 5}
    )


@pytest.fixture
def strong_player():
    """强力玩家（用于测试简单战斗）"""
    return Player(
        name="武林高手",
        level=50,
        hp=500,
        max_hp=500,
        strength=100,
        skills={"降龙十八掌": 500}
    )


@pytest.fixture
def mock_world(tmp_path):
    """临时世界（每个测试独立）"""
    return World(data_path=str(tmp_path), auto_load=False)


@pytest.fixture
def populated_world(mock_world):
    """预填充数据的世界"""
    # 添加测试地点
    from core.world import Location, LocationType
    loc = Location(
        id="test_town",
        name="测试镇",
        description="一个测试用的城镇",
        location_type=LocationType.CITY,
        country="测试国",
        x=0, y=0
    )
    mock_world.locations["test_town"] = loc
    return mock_world
```

### 4.3 参数化测试

```python
# 测试多种情况
import pytest


@pytest.mark.parametrize("damage,expected_hp", [
    (10, 90),   # 正常伤害
    (50, 50),   # 大量伤害
    (100, 0),   # 致命伤害
    (150, 0),   # 溢出伤害
])
def test_take_damage(sample_player, damage, expected_hp):
    """测试受到伤害"""
    sample_player.take_damage(damage)
    
    assert sample_player.hp == expected_hp


@pytest.mark.parametrize("skill_name,initial_level,exp_gain,expected_level", [
    ("基础拳脚", 10, 100, 20),   # 正常升级
    ("基础拳脚", 10, 0, 10),     # 无经验
    ("新武功", 0, 50, 1),        # 新武功
])
def test_practice_skill(sample_player, skill_name, initial_level, exp_gain, expected_level):
    """测试练习武功"""
    if initial_level > 0:
        sample_player.skills[skill_name] = initial_level
    
    sample_player.practice_skill(skill_name, exp_gain)
    
    assert sample_player.skills[skill_name] == expected_level
```

---

## 5. 集成测试

### 5.1 NPC AI 集成测试

```python
# tests/integration/test_npc_ai.py
import pytest
import asyncio
from core.npc import NPC, NPCState
from core.world import World


class TestNPCAIIntegration:
    """NPC AI 集成测试"""
    
    @pytest.fixture
    async def npc_world(self, tmp_path):
        """带NPC的测试世界"""
        world = World(data_path=str(tmp_path), auto_load=False)
        
        # 创建测试NPC
        npc = NPC(
            id="test_npc_001",
            name="测试NPC",
            current_location="test_town"
        )
        world.npcs[npc.id] = npc
        
        return world, npc
    
    async def test_npc_daily_schedule(self, npc_world):
        """测试NPC按日程活动"""
        world, npc = await npc_world
        
        # 设置时间为工作时间
        world.current_time.hour = 10  # 巳时
        
        # 触发NPC决策
        result = npc.make_decision(world, player=None)
        
        # 验证NPC应该在工作/练功
        assert npc.state in [NPCState.IDLE, NPCState.PRACTICING]
    
    async def test_npc_remembers_player(self, npc_world):
        """测试NPC记住与玩家的互动"""
        world, npc = await npc_world
        
        from core.player import Player
        player = Player(name="测试玩家")
        
        # 模拟对话
        npc.record_interaction(player.name, "greet", "玩家向NPC打招呼")
        
        # 验证记忆形成
        memories = npc.get_memories_about(player.name)
        assert len(memories) > 0
        assert any("打招呼" in m.content for m in memories)
    
    async def test_npc_relationship_evolution(self, npc_world):
        """测试NPC关系随时间演变"""
        world, npc1 = await npc_world
        
        npc2 = NPC(id="test_npc_002", name="另一个NPC")
        world.npcs[npc2.id] = npc2
        
        initial_relation = npc1.get_relationship(npc2.id)
        
        # 模拟多次积极互动
        for _ in range(5):
            npc1.improve_relationship(npc2.id, 5)
        
        final_relation = npc1.get_relationship(npc2.id)
        assert final_relation > initial_relation
```

### 5.2 记忆系统集成测试

```python
# tests/integration/test_memory_integration.py
import pytest
from core.memory.memory_manager import MemoryManager
from core.memory.base import GameEvent, MemoryType


class TestMemoryIntegration:
    """记忆系统集成测试"""
    
    @pytest.fixture
    def memory_manager(self, tmp_path):
        """测试记忆管理器"""
        return MemoryManager(
            npc_id="test_npc",
            data_path=str(tmp_path)
        )
    
    def test_full_memory_lifecycle(self, memory_manager):
        """测试记忆的完整生命周期"""
        
        # 1. 感知事件
        event = GameEvent(
            event_type="player_talk",
            description="玩家张三向我打招呼",
            location="七侠镇",
            priority=5
        )
        
        memory = memory_manager.perceive_event(
            event,
            npc_position=(100, 200),
            npc_state="idle",
            npc_location="七侠镇",
            npc_personality={"social": 80}
        )
        
        assert memory is not None
        
        # 2. 存储记忆
        success = memory_manager.add_memory(memory)
        assert success
        
        # 3. 检索记忆
        retrieved = memory_manager.get_recent_memories(1)
        assert len(retrieved) == 1
        assert "张三" in retrieved[0].content
        
        # 4. 语义搜索
        similar = memory_manager.search_memories("玩家问候", k=5)
        assert len(similar) > 0
    
    def test_memory_persistence(self, tmp_path):
        """测试记忆持久化"""
        
        # 创建并添加记忆
        mm1 = MemoryManager(npc_id="persist_test", data_path=str(tmp_path))
        event = GameEvent(
            event_type="test",
            description="这是一个测试记忆",
            location="测试地点"
        )
        memory = mm1.perceive_event(
            event, (0, 0), "idle", "测试地点", {}
        )
        if memory:
            mm1.add_memory(memory)
        
        # 重新创建管理器，验证持久化
        mm2 = MemoryManager(npc_id="persist_test", data_path=str(tmp_path))
        memories = mm2.get_recent_memories(10)
        
        assert len(memories) == 1
        assert "测试记忆" in memories[0].content
```

---

## 6. 端到端测试

```python
# tests/e2e/test_new_player_journey.py
import pytest


class TestNewPlayerJourney:
    """新玩家完整旅程测试"""
    
    @pytest.fixture
    def game(self):
        """创建测试游戏实例"""
        from core.game_v2 import GameV2
        return GameV2(use_tui=False, data_path="./test_data")
    
    def test_complete_new_player_flow(self, game):
        """测试新玩家完整流程"""
        
        # 1. 创建角色
        result = game.create_player("令狐冲", gender="男")
        assert "创建成功" in result or "欢迎" in result
        
        player = game.player
        assert player.name == "令狐冲"
        assert player.location is not None
        
        # 2. 查看环境
        result = game.execute_command("look")
        assert len(result) > 0  # 应该有场景描述
        
        # 3. 查看状态
        result = game.execute_command("status")
        assert player.name in result
        assert str(player.hp) in result
        
        # 4. 移动
        initial_location = player.location
        result = game.execute_command("go 东")
        # 移动可能成功或失败，但不应该报错
        assert isinstance(result, str)
        
        # 5. 与NPC对话（如果有NPC）
        location = game.world.get_location(player.location)
        if location and location.npcs:
            npc_name = location.npcs[0]
            result = game.execute_command(f"talk {npc_name}")
            assert isinstance(result, str)
            assert len(result) > 0
        
        # 6. 查看武功
        result = game.execute_command("skills")
        assert len(result) > 0
        
        # 7. 保存游戏
        result = game.execute_command("save")
        assert "保存" in result or "成功" in result
        
        # 8. 加载验证
        game2 = GameV2(use_tui=False, data_path="./test_data")
        result = game2.load_player("令狐冲")
        assert game2.player.name == "令狐冲"
```

---

## 7. 性能测试

```python
# tests/performance/test_memory_perf.py
import pytest
import time
from core.memory.memory_manager import MemoryManager


class TestMemoryPerformance:
    """记忆系统性能测试"""
    
    @pytest.fixture
    def populated_memory(self, tmp_path):
        """预填充大量记忆的管理器"""
        mm = MemoryManager(npc_id="perf_test", data_path=str(tmp_path))
        
        # 添加1000条记忆
        from core.memory.base import MemoryEntry, MemoryType
        for i in range(1000):
            memory = MemoryEntry(
                content=f"这是第{i}条测试记忆",
                memory_type=MemoryType.OBSERVATION,
                location="测试地点",
                importance=0.5
            )
            mm.add_memory(memory)
        
        return mm
    
    def test_search_performance(self, populated_memory):
        """测试搜索性能（应该<100ms）"""
        start = time.time()
        results = populated_memory.search_memories("测试记忆", k=10)
        elapsed = time.time() - start
        
        assert elapsed < 0.1, f"搜索耗时{elapsed}s，超过100ms限制"
        assert len(results) == 10
    
    def test_add_memory_performance(self, tmp_path):
        """测试添加记忆性能"""
        mm = MemoryManager(npc_id="perf_test2", data_path=str(tmp_path))
        
        from core.memory.base import MemoryEntry, MemoryType
        
        start = time.time()
        for i in range(100):
            memory = MemoryEntry(
                content=f"快速添加测试{i}",
                memory_type=MemoryType.OBSERVATION,
                location="测试地点"
            )
            mm.add_memory(memory)
        elapsed = time.time() - start
        
        avg_time = elapsed / 100
        assert avg_time < 0.01, f"平均添加时间{avg_time}s，超过10ms限制"


# tests/performance/benchmark_report.py
import pytest
import time
import statistics


def benchmark(func, iterations=10):
    """基准测试装饰器"""
    times = []
    for _ in range(iterations):
        start = time.time()
        func()
        times.append(time.time() - start)
    
    return {
        "mean": statistics.mean(times),
        "median": statistics.median(times),
        "min": min(times),
        "max": max(times),
        "stdev": statistics.stdev(times) if len(times) > 1 else 0
    }


class TestCombatBenchmark:
    """战斗系统性能基准"""
    
    def test_simple_combat_speed(self, sample_player):
        """测试简单战斗处理速度"""
        from core.combat import CombatManager
        
        manager = CombatManager()
        enemy = {"name": "测试敌人", "hp": 50, "strength": 30}
        
        def run_combat():
            manager.start_combat(sample_player, enemy)
            # 模拟几个回合
            for _ in range(5):
                manager.process_turn(sample_player.name)
        
        stats = benchmark(run_combat, iterations=100)
        
        # 断言性能标准
        assert stats["mean"] < 0.01, f"战斗平均耗时{stats['mean']}s"
        
        print(f"\n战斗性能报告:")
        print(f"  平均: {stats['mean']*1000:.2f}ms")
        print(f"  中位数: {stats['median']*1000:.2f}ms")
        print(f"  最小: {stats['min']*1000:.2f}ms")
        print(f"  最大: {stats['max']*1000:.2f}ms")
```

---

## 8. CI/CD 集成

### 8.1 GitHub Actions 配置

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
      
      - name: Install uv
        run: pip install uv
      
      - name: Install dependencies
        run: uv sync
      
      - name: Run linting
        run: |
          ruff check .
          ruff format --check .
      
      - name: Run type checking
        run: pyright core/ --outputjson || true
      
      - name: Run tests
        run: |
          pytest tests/unit -v --cov=core --cov-report=xml
          pytest tests/integration -v
      
      - name: Run performance tests
        run: pytest tests/performance -v --benchmark-only
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          fail_ci_if_error: false
```

---

## 9. 测试数据管理

### 9.1 Fixture 工厂

```python
# tests/fixtures/factories.py
"""测试数据工厂"""

import factory
from core.player import Player
from core.npc import NPC


class PlayerFactory(factory.Factory):
    """玩家工厂"""
    class Meta:
        model = Player
    
    name = factory.Sequence(lambda n: f"测试玩家{n}")
    level = factory.Faker("random_int", min=1, max=100)
    hp = factory.Faker("random_int", min=50, max=500)
    max_hp = factory.SelfAttribute("hp")
    strength = factory.Faker("random_int", min=10, max=100)


class NPCFactory(factory.Factory):
    """NPC工厂"""
    class Meta:
        model = NPC
    
    id = factory.Sequence(lambda n: f"npc_{n}")
    name = factory.Faker("name")
    age = factory.Faker("random_int", min=18, max=80)
```

---

## 10. 相关文档

- [开发路线图](../roadmap/DEVELOPMENT_ROADMAP.md) - 整体开发计划
- [重构计划](../architecture/REFACTORING_PLAN.md) - 重构实施方案
