# -*- coding: utf-8 -*-
"""
测试对话上下文
"""
import pytest
from core.dialogue.context import (
    DialogueContext, DialogueTurn, DialogueContextManager
)


class TestDialogueTurn:
    """测试对话回合"""
    
    def test_turn_creation(self):
        """测试创建回合"""
        turn = DialogueTurn(
            speaker="张三",
            content="你好"
        )
        
        assert turn.speaker == "张三"
        assert turn.content == "你好"
        assert turn.timestamp > 0
    
    def test_turn_format(self):
        """测试格式化"""
        turn = DialogueTurn("李四", "你好啊")
        formatted = turn.format()
        
        assert "李四" in formatted
        assert "你好啊" in formatted


class TestDialogueContext:
    """测试对话上下文"""
    
    @pytest.fixture
    def context(self):
        return DialogueContext(
            npc_id="npc_001",
            player_name="张三"
        )
    
    def test_context_creation(self, context):
        """测试创建上下文"""
        assert context.npc_id == "npc_001"
        assert context.player_name == "张三"
        assert len(context.turns) == 0
    
    def test_add_turn(self, context):
        """测试添加回合"""
        context.add_turn("张三", "你好")
        context.add_turn("李四", "你好啊")
        
        assert len(context.turns) == 2
        assert context.turns[0].speaker == "张三"
    
    def test_get_recent(self, context):
        """测试获取最近回合"""
        for i in range(10):
            context.add_turn("张三", f"消息{i}")
        
        recent = context.get_recent(3)
        assert len(recent) == 3
    
    def test_topics(self, context):
        """测试话题管理"""
        context.add_topic("武功")
        context.add_topic("任务")
        
        assert context.has_discussed("武功")
        assert context.has_discussed("任务")
        assert not context.has_discussed("物品")
    
    def test_relationship_change(self, context):
        """测试关系值更新"""
        context.update_relationship(5)
        context.update_relationship(-2)
        
        assert context.relationship_change == 3


class TestDialogueContextManager:
    """测试上下文管理器"""
    
    @pytest.fixture
    def manager(self):
        return DialogueContextManager(max_contexts=10)
    
    def test_get_context(self, manager):
        """测试获取上下文"""
        ctx = manager.get_context("npc_001", "张三")
        
        assert ctx is not None
        assert ctx.npc_id == "npc_001"
        assert ctx.player_name == "张三"
    
    def test_context_reuse(self, manager):
        """测试上下文复用"""
        ctx1 = manager.get_context("npc_001", "张三")
        ctx1.add_turn("张三", "你好")
        
        ctx2 = manager.get_context("npc_001", "张三")
        
        assert ctx1 is ctx2
        assert len(ctx2.turns) == 1
    
    def test_remove_context(self, manager):
        """测试移除上下文"""
        manager.get_context("npc_001", "张三")
        manager.remove_context("npc_001", "张三")
        
        stats = manager.get_stats()
        assert stats["total_contexts"] == 0
    
    def test_get_stats(self, manager):
        """测试获取统计"""
        manager.get_context("npc_001", "张三")
        manager.get_context("npc_002", "李四")
        
        stats = manager.get_stats()
        assert stats["total_contexts"] == 2
        assert stats["max_contexts"] == 10
