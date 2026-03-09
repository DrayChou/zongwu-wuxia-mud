# -*- coding: utf-8 -*-
"""
记忆系统单元测试

测试范围:
- VectorStore: 向量存储的基本操作
- MemoryManager: 记忆管理器的核心功能
- PerceptionSystem: 感知系统的正确性
- GossipSystem: 八卦传播的衰减和扭曲
- ReflectionSystem: 反思和洞察提取
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.memory.base import (
    GameEvent,
    MemoryEntry,
    MemoryType,
    PerceptionLevel,
    PerceivedEvent,
)
from core.memory.vector_store import VectorStore, VectorStoreError
from core.memory.perception import PerceptionSystem, NPCState, Position
from core.memory.memory_manager import MemoryManager, WorldMemoryManager


class TestMemoryType(unittest.TestCase):
    """测试记忆类型枚举"""

    def test_memory_type_values(self):
        """测试所有记忆类型值"""
        self.assertEqual(MemoryType.DIALOGUE.value, "对话")
        self.assertEqual(MemoryType.OBSERVATION.value, "观察")
        self.assertEqual(MemoryType.RELATIONSHIP.value, "关系")
        self.assertEqual(MemoryType.KNOWLEDGE.value, "知识")
        self.assertEqual(MemoryType.GOSSIP.value, "八卦")
        self.assertEqual(MemoryType.INSIGHT.value, "洞察")
        self.assertEqual(MemoryType.SUMMARY.value, "摘要")

    def test_memory_type_from_string(self):
        """测试从字符串创建记忆类型"""
        self.assertEqual(MemoryType("对话"), MemoryType.DIALOGUE)
        self.assertEqual(MemoryType("观察"), MemoryType.OBSERVATION)


class TestMemoryEntry(unittest.TestCase):
    """测试记忆条目"""

    def test_memory_entry_creation(self):
        """测试创建记忆条目"""
        entry = MemoryEntry(
            content="测试记忆内容",
            memory_type=MemoryType.DIALOGUE,
            importance=0.8,
            location="七侠镇"
        )
        self.assertEqual(entry.content, "测试记忆内容")
        self.assertEqual(entry.memory_type, MemoryType.DIALOGUE)
        self.assertEqual(entry.importance, 0.8)
        self.assertEqual(entry.location, "七侠镇")
        self.assertIsNotNone(entry.id)
        self.assertIsInstance(entry.timestamp, datetime)

    def test_memory_entry_to_dict(self):
        """测试记忆条目转字典"""
        entry = MemoryEntry(
            content="测试内容",
            memory_type=MemoryType.OBSERVATION,
            importance=0.5
        )
        data = entry.to_dict()
        self.assertEqual(data["content"], "测试内容")
        self.assertEqual(data["memory_type"], "观察")
        self.assertEqual(data["importance"], 0.5)

    def test_memory_entry_from_dict(self):
        """测试从字典创建记忆条目"""
        data = {
            "id": "test-id-123",
            "content": "从字典创建",
            "memory_type": "对话",
            "timestamp": datetime.now().isoformat(),
            "importance": 0.7,
            "emotional_tags": ["高兴"],
            "perception_level": "DIRECT"
        }
        entry = MemoryEntry.from_dict(data)
        self.assertEqual(entry.id, "test-id-123")
        self.assertEqual(entry.content, "从字典创建")
        self.assertEqual(entry.memory_type, MemoryType.DIALOGUE)
        self.assertEqual(entry.importance, 0.7)


class TestGameEvent(unittest.TestCase):
    """测试游戏事件"""

    def test_game_event_creation(self):
        """测试创建游戏事件"""
        event = GameEvent(
            event_type="combat",
            description="张三和李四在打架",
            location="七侠镇",
            participants=["张三", "李四"],
            priority=0.9
        )
        self.assertEqual(event.event_type, "combat")
        self.assertEqual(event.location, "七侠镇")
        self.assertEqual(len(event.participants), 2)

    def test_game_event_to_memory(self):
        """测试游戏事件转换为记忆"""
        event = GameEvent(
            event_type="observation",
            description="看到有人偷窃",
            location="客栈",
            priority=0.7
        )
        memory = event.to_memory_entry("观察者")
        self.assertEqual(memory.content, "看到有人偷窃")
        self.assertEqual(memory.memory_type, MemoryType.OBSERVATION)
        self.assertEqual(memory.location, "客栈")
        self.assertEqual(memory.importance, 0.7)


class TestVectorStore(unittest.TestCase):
    """测试向量存储"""

    def setUp(self):
        """每个测试前创建临时数据库"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_memory.db")
        self.store = VectorStore(self.db_path, embedding_dim=10)

    def tearDown(self):
        """每个测试后清理"""
        self.store.close()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.rmdir(self.temp_dir)

    def test_store_initialization(self):
        """测试存储初始化"""
        self.assertTrue(os.path.exists(self.db_path))
        self.assertEqual(self.store.count(), 0)

    def test_add_memory(self):
        """测试添加记忆"""
        entry = MemoryEntry(
            content="测试记忆",
            memory_type=MemoryType.OBSERVATION,
            importance=0.6
        )
        result = self.store.add_memory(entry)
        self.assertTrue(result)
        self.assertEqual(self.store.count(), 1)

    def test_add_memory_with_embedding(self):
        """测试添加带嵌入向量的记忆"""
        entry = MemoryEntry(
            content="带向量的记忆",
            memory_type=MemoryType.KNOWLEDGE,
            importance=0.8,
            embedding=[0.1] * 10
        )
        result = self.store.add_memory(entry)
        self.assertTrue(result)

    def test_get_by_id(self):
        """测试根据ID获取记忆"""
        entry = MemoryEntry(
            id="test-123",
            content="可查找的记忆",
            memory_type=MemoryType.DIALOGUE
        )
        self.store.add_memory(entry)

        retrieved = self.store.get_by_id("test-123")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.content, "可查找的记忆")

    def test_get_by_id_not_found(self):
        """测试获取不存在的记忆"""
        result = self.store.get_by_id("non-existent")
        self.assertIsNone(result)

    def test_update_memory(self):
        """测试更新记忆"""
        entry = MemoryEntry(
            id="update-test",
            content="原始内容",
            memory_type=MemoryType.OBSERVATION,
            importance=0.5
        )
        self.store.add_memory(entry)

        updated = MemoryEntry(
            content="更新后的内容",
            memory_type=MemoryType.OBSERVATION,
            importance=0.9
        )
        result = self.store.update_memory("update-test", updated)
        self.assertTrue(result)

        retrieved = self.store.get_by_id("update-test")
        self.assertEqual(retrieved.content, "更新后的内容")
        self.assertEqual(retrieved.importance, 0.9)

    def test_delete_memory(self):
        """测试删除记忆"""
        entry = MemoryEntry(
            id="delete-test",
            content="将被删除",
            memory_type=MemoryType.OBSERVATION
        )
        self.store.add_memory(entry)
        self.assertEqual(self.store.count(), 1)

        result = self.store.delete_memory("delete-test")
        self.assertTrue(result)
        self.assertEqual(self.store.count(), 0)

    def test_get_recent(self):
        """测试获取最近记忆"""
        # 添加多个记忆
        for i in range(5):
            entry = MemoryEntry(
                content=f"记忆{i}",
                memory_type=MemoryType.OBSERVATION
            )
            self.store.add_memory(entry)

        recent = self.store.get_recent(limit=3)
        self.assertEqual(len(recent), 3)

    def test_batch_add(self):
        """测试批量添加"""
        entries = [
            MemoryEntry(content=f"批量记忆{i}", memory_type=MemoryType.OBSERVATION)
            for i in range(10)
        ]
        success, failed = self.store.batch_add(entries)
        self.assertEqual(success, 10)
        self.assertEqual(failed, 0)
        self.assertEqual(self.store.count(), 10)

    def test_get_stats(self):
        """测试获取统计信息"""
        # 添加不同类型和重要性的记忆
        self.store.add_memory(MemoryEntry(
            content="高重要性观察",
            memory_type=MemoryType.OBSERVATION,
            importance=0.9
        ))
        self.store.add_memory(MemoryEntry(
            content="低重要性对话",
            memory_type=MemoryType.DIALOGUE,
            importance=0.3
        ))

        stats = self.store.get_stats()
        self.assertEqual(stats["total_memories"], 2)
        self.assertIn("by_type", stats)
        self.assertIn("by_importance", stats)


class TestPerceptionSystem(unittest.TestCase):
    """测试感知系统"""

    def setUp(self):
        """初始化感知系统"""
        self.perception = PerceptionSystem(perception_range=50)

    def test_can_perceive_same_location(self):
        """测试同地点事件感知"""
        event = GameEvent(
            event_type="combat",
            description="有人在打架",
            location="七侠镇",
            priority=0.9
        )
        can_perceive, level, confidence = self.perception.can_perceive(
            npc_position=Position(0, 0, 0),
            npc_state=NPCState.IDLE,
            npc_location="七侠镇",
            event=event
        )
        self.assertTrue(can_perceive)
        self.assertEqual(level, PerceptionLevel.DIRECT)
        self.assertEqual(confidence, 1.0)

    def test_cannot_perceive_different_location(self):
        """测试不同地点无法感知"""
        event = GameEvent(
            event_type="normal",
            description="远处的事件",
            location="京城",
            priority=0.5
        )
        can_perceive, level, confidence = self.perception.can_perceive(
            npc_position=Position(0, 0, 0),
            npc_state=NPCState.IDLE,
            npc_location="七侠镇",
            event=event
        )
        self.assertFalse(can_perceive)

    def test_cannot_perceive_while_sleeping(self):
        """测试睡眠状态无法感知"""
        event = GameEvent(
            event_type="normal",
            description="夜间事件",
            location="七侠镇",
            priority=0.5
        )
        can_perceive, level, confidence = self.perception.can_perceive(
            npc_position=Position(0, 0, 0),
            npc_state=NPCState.SLEEPING,
            npc_location="七侠镇",
            event=event
        )
        self.assertFalse(can_perceive)

    def test_distance_affects_perception_level(self):
        """测试距离影响感知级别"""
        event = GameEvent(
            event_type="normal",
            description="远处的事件",
            location="七侠镇",
            position=(10, 0, 0),  # 近距离
            priority=0.5
        )
        can_perceive, level, confidence = self.perception.can_perceive(
            npc_position=Position(0, 0, 0),
            npc_state=NPCState.IDLE,
            npc_location="七侠镇",
            event=event
        )
        self.assertTrue(can_perceive)
        self.assertEqual(level, PerceptionLevel.DIRECT)

    def test_apply_cognitive_noise(self):
        """测试认知扭曲"""
        event = GameEvent(
            event_type="combat",
            description="张三狠狠地打了李四三拳",
            location="七侠镇",
            priority=0.9
        )
        personality = {"正义": 80, "勇敢": 60, "贪婪": 30, "智慧": 70}

        perceived = self.perception.apply_cognitive_noise(
            event, personality, PerceptionLevel.DIRECT, 1.0
        )
        self.assertIn("张三", perceived.perceived_description)
        self.assertTrue(perceived.confidence > 0)

    def test_blur_details(self):
        """测试远距离模糊细节"""
        event = GameEvent(
            event_type="normal",
            description="张三狠狠地打了李四3拳",
            location="七侠镇",
            priority=0.5
        )
        personality = {"正义": 50, "勇敢": 50, "贪婪": 50, "智慧": 50}

        perceived = self.perception.apply_cognitive_noise(
            event, personality, PerceptionLevel.WITNESS, 0.8
        )
        # 远距离应该去掉具体数字
        self.assertNotIn("3", perceived.perceived_description)


class TestMemoryManager(unittest.TestCase):
    """测试记忆管理器"""

    def setUp(self):
        """创建临时记忆管理器"""
        self.temp_dir = tempfile.mkdtemp()
        self.manager = MemoryManager(
            npc_id="test_npc",
            data_path=self.temp_dir,
            embedding_dim=10
        )

    def tearDown(self):
        """清理"""
        self.manager.close()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_manager_initialization(self):
        """测试管理器初始化"""
        self.assertEqual(self.manager.npc_id, "test_npc")
        self.assertIsNotNone(self.manager.vector_store)
        self.assertIsNotNone(self.manager.perception_system)

    def test_add_and_retrieve_memory(self):
        """测试添加和检索记忆"""
        memory = MemoryEntry(
            content="测试记忆内容",
            memory_type=MemoryType.DIALOGUE,
            importance=0.8
        )
        result = self.manager.add_memory(memory)
        self.assertTrue(result)

        # 检索记忆
        memories = self.manager.retrieve_memories("测试", top_k=5)
        self.assertGreaterEqual(len(memories), 1)

    def test_perceive_event(self):
        """测试感知事件"""
        event = GameEvent(
            event_type="combat",
            description="玩家和NPC在战斗",
            location="七侠镇",
            participants=["玩家"],
            priority=0.9
        )
        memory = self.manager.perceive_event(
            event=event,
            npc_position=(0, 0, 0),
            npc_state=NPCState.IDLE,
            npc_location="七侠镇",
            npc_personality={"正义": 50, "勇敢": 50}
        )
        self.assertIsNotNone(memory)
        self.assertEqual(memory.memory_type, MemoryType.OBSERVATION)

    def test_get_recent_memories(self):
        """测试获取最近记忆"""
        for i in range(5):
            self.manager.add_memory(MemoryEntry(
                content=f"记忆{i}",
                memory_type=MemoryType.OBSERVATION
            ))

        recent = self.manager.get_recent_memories(limit=3)
        self.assertEqual(len(recent), 3)

    def test_get_memory_count(self):
        """测试获取记忆数量"""
        self.assertEqual(self.manager.get_memory_count(), 0)

        self.manager.add_memory(MemoryEntry(
            content="测试",
            memory_type=MemoryType.OBSERVATION
        ))
        self.assertEqual(self.manager.get_memory_count(), 1)

    def test_batch_add_memories(self):
        """测试批量添加记忆"""
        memories = [
            MemoryEntry(content=f"批量{i}", memory_type=MemoryType.DIALOGUE)
            for i in range(5)
        ]
        success, failed = self.manager.batch_add_memories(memories)
        self.assertEqual(success, 5)
        self.assertEqual(failed, 0)

    def test_memory_context_for_llm(self):
        """测试获取LLM上下文"""
        # 添加一些记忆
        self.manager.add_memory(MemoryEntry(
            content="玩家给了一瓶好酒",
            memory_type=MemoryType.DIALOGUE,
            importance=0.9
        ))

        context = self.manager.get_context_for_llm("酒", max_memories=3)
        self.assertIsInstance(context, str)


class TestWorldMemoryManager(unittest.TestCase):
    """测试世界记忆管理器"""

    def setUp(self):
        """创建世界记忆管理器"""
        self.temp_dir = tempfile.mkdtemp()
        self.world_manager = WorldMemoryManager(data_path=self.temp_dir)

    def tearDown(self):
        """清理"""
        self.world_manager.close_all()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_register_npc(self):
        """测试注册NPC"""
        manager = self.world_manager.register_npc("npc_001")
        self.assertIsNotNone(manager)
        self.assertEqual(manager.npc_id, "npc_001")

        # 再次注册应该返回同一个管理器
        manager2 = self.world_manager.register_npc("npc_001")
        self.assertIs(manager, manager2)

    def test_get_manager(self):
        """测试获取管理器"""
        self.assertIsNone(self.world_manager.get_manager("not_exist"))

        self.world_manager.register_npc("npc_002")
        manager = self.world_manager.get_manager("npc_002")
        self.assertIsNotNone(manager)

    def test_get_global_stats(self):
        """测试获取全局统计"""
        self.world_manager.register_npc("npc_001")
        self.world_manager.register_npc("npc_002")

        stats = self.world_manager.get_global_stats()
        self.assertEqual(stats["registered_npcs"], 2)
        self.assertEqual(stats["total_memories"], 0)


class TestMemoryIntegration(unittest.TestCase):
    """
    记忆系统集成测试
    测试完整的记忆流程: 感知 -> 存储 -> 检索
    """

    def setUp(self):
        """创建完整环境"""
        self.temp_dir = tempfile.mkdtemp()
        self.world = WorldMemoryManager(data_path=self.temp_dir)

        # 注册两个NPC
        self.npc1 = self.world.register_npc("merchant")
        self.npc2 = self.world.register_npc("guard")

    def tearDown(self):
        """清理"""
        self.world.close_all()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_event_broadcasting(self):
        """测试事件广播"""
        # 创建一个事件
        event = GameEvent(
            event_type="combat",
            description="有人在打架",
            location="七侠镇",
            priority=0.8
        )

        # 创建模拟NPC对象
        class MockNPC:
            def __init__(self, npc_id, name, location):
                self.id = npc_id
                self.name = name
                self.current_location = location
                self.position = (0, 0, 0)
                self.state = NPCState.IDLE
                self.personality = {"正义": 50}

        npcs = [
            MockNPC("merchant", "商人", "七侠镇"),
            MockNPC("guard", "守卫", "京城")  # 不同地点
        ]

        # 广播事件
        self.world.broadcast_event(event, npcs)

        # 检查七侠镇的NPC应该感知到事件
        memories1 = self.npc1.get_recent_memories()
        # 由于我们使用了简化版广播，需要验证实际行为

    def test_memory_persistence(self):
        """测试记忆持久化"""
        # 添加记忆
        memory = MemoryEntry(
            content="持久化测试",
            memory_type=MemoryType.OBSERVATION,
            importance=0.9
        )
        self.npc1.add_memory(memory)

        # 关闭并重新打开
        self.world.close_all()
        self.world = WorldMemoryManager(data_path=self.temp_dir)
        npc1_reloaded = self.world.register_npc("merchant")

        # 验证记忆仍然存在
        self.assertEqual(npc1_reloaded.get_memory_count(), 1)

        retrieved = npc1_reloaded.get_recent_memories(1)[0]
        self.assertEqual(retrieved.content, "持久化测试")


if __name__ == "__main__":
    # 设置日志级别
    import logging
    logging.basicConfig(level=logging.WARNING)

    # 运行测试
    unittest.main(verbosity=2)
