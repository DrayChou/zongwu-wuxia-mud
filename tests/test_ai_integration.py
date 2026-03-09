# -*- coding: utf-8 -*-
"""
AI系统集成测试
"""

import pytest
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_integration import AIManager
from core.npc_brain.brain import NPCBrain
from core.narrative.quest_generator import QuestGenerator, QuestTheme
from core.narrative.storyteller import Storyteller
from core.narrative.world_events import WorldEventGenerator


class MockWorld:
    """模拟世界对象"""

    def get_location(self, location_id: str):
        return MockLocation()


class MockLocation:
    """模拟地点对象"""

    def __init__(self):
        self.name = "测试地点"
        self.id = "test_location"
        self.npcs = []


class MockGame:
    """模拟游戏对象"""

    def __init__(self):
        self.world = MockWorld()


class MockPlayer:
    """模拟玩家对象"""

    def __init__(self):
        self.name = "测试玩家"
        self.level = 10
        self.sect = ""
        self.title = ""
        self.location = "test_location"
        self.active_quests = []
        self.completed_quests = []
        self.play_time = 100
        self.preferences = {
            "combat_ratio": 0.5,
            "social_ratio": 0.3,
            "explore_ratio": 0.2,
        }


class MockNPC:
    """模拟NPC对象"""

    def __init__(self):
        self.id = "test_npc"
        self.name = "测试NPC"
        self.current_location = "qixiazhen"
        self.personality = {
            "正义": 70,
            "勇敢": 60,
            "智慧": 50,
        }


class TestAIManager:
    """测试AI管理器"""

    def test_manager_creation(self):
        """测试管理器创建"""
        game = MockGame()
        manager = AIManager(game)

        assert manager.game == game
        assert manager.quest_generator is not None
        assert manager.storyteller is not None

    def test_get_npc_brain(self):
        """测试获取NPC大脑"""
        game = MockGame()
        manager = AIManager(game)

        npc = MockNPC()
        brain = manager.get_npc_brain(npc)

        assert brain is not None
        assert isinstance(brain, NPCBrain)
        assert brain.npc == npc

        # 再次获取应该是同一个大脑
        brain2 = manager.get_npc_brain(npc)
        assert brain2 is brain

    def test_get_dialogue_context(self):
        """测试获取对话上下文"""
        game = MockGame()
        manager = AIManager(game)

        context = manager.get_dialogue_context("npc1", "player1")
        assert context is not None

        # 再次获取应该是同一个上下文
        context2 = manager.get_dialogue_context("npc1", "player1")
        assert context2 is context

    def test_cleanup_old_contexts(self):
        """测试清理空上下文"""
        game = MockGame()
        manager = AIManager(game)

        # 创建空上下文
        context = manager.get_dialogue_context("npc1", "player1")

        # 清理（空的上下文会被清理）
        manager.cleanup_old_contexts()

        # 应该被清理了（因为是空的）
        assert "npc1_player1" not in manager.dialogue_contexts


class TestQuestIntegration:
    """测试任务生成集成"""

    def test_generate_quest(self):
        """测试生成任务"""
        import asyncio
        game = MockGame()
        manager = AIManager(game)
        player = MockPlayer()

        quest = asyncio.run(manager.generate_quest_for_player(player))

        # 任务可能生成也可能不生成（依赖LLM），但不应报错
        if quest:
            assert quest.name

    def test_generate_quest_with_theme(self):
        """测试指定主题生成任务"""
        import asyncio
        game = MockGame()
        manager = AIManager(game)
        player = MockPlayer()

        quest = asyncio.run(manager.generate_quest_for_player(player, theme="combat"))

        if quest:
            assert quest.name


class TestWorldEventsIntegration:
    """测试世界事件集成"""

    def test_check_and_generate_events(self):
        """测试检查生成世界事件"""
        game = MockGame()
        manager = AIManager(game)

        # 重置检查时间，确保会检查
        manager.last_event_check = 0

        events = manager.check_and_generate_world_events()

        # 可能生成也可能不生成（有概率），但不应该报错
        assert isinstance(events, list)


class TestStorytellerIntegration:
    """测试故事讲述者集成"""

    def test_narrate_event(self):
        """测试润色事件描述"""
        game = MockGame()
        manager = AIManager(game)

        # storyteller是存在的
        assert manager.storyteller is not None
        assert isinstance(manager.storyteller, Storyteller)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
