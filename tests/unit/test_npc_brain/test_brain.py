# -*- coding: utf-8 -*-
"""
测试NPC大脑
"""
import pytest
from core.npc_brain import NPCBrain, Belief, Goal
from core.npc_brain.cognition import CognitionSystem, Thought
from core.npc_brain.emotion import EmotionSystem, EmotionalProfile, EmotionalState
from core.npc_brain.memory_reasoning import MemoryReasoning


class MockNPC:
    """模拟NPC"""
    def __init__(self):
        self.name = "测试NPC"
        self.personality = {"optimism": 0.5, "stability": 0.3}
        self.relationships = {"玩家": 30}
        self.memories = ["记忆1", "记忆2"]


class TestBelief:
    """测试信念系统"""
    
    def test_belief_creation(self):
        """测试创建信念"""
        belief = Belief(
            subject="张三",
            predicate="是个好人",
            confidence=0.8,
            source="亲眼所见"
        )
        
        assert belief.subject == "张三"
        assert belief.predicate == "是个好人"
        assert belief.confidence == 0.8
    
    def test_belief_format(self):
        """测试信念格式化"""
        belief = Belief(
            subject="张三",
            predicate="是个好人",
            confidence=0.8
        )
        
        formatted = belief.format()
        assert "张三" in formatted
        assert "好人" in formatted
    
    def test_belief_contradiction(self):
        """测试信念矛盾检测"""
        belief1 = Belief("张三", "是个好人", 0.8)
        belief2 = Belief("张三", "不是个好人", 0.7)
        
        assert belief1.is_contradicted_by(belief2)


class TestGoal:
    """测试目标系统"""
    
    def test_goal_creation(self):
        """测试创建目标"""
        goal = Goal(
            description="前往洛阳",
            priority=8
        )
        
        assert goal.description == "前往洛阳"
        assert goal.priority == 8
        assert goal.progress == 0.0
    
    def test_goal_progress(self):
        """测试目标进度更新"""
        goal = Goal("测试目标", priority=5)
        
        goal.update_progress(0.3)
        assert goal.progress == 0.3
        
        goal.update_progress(0.5)
        assert goal.progress == 0.8
        assert not goal.is_completed()
        
        goal.update_progress(0.3)
        assert goal.is_completed()
    
    def test_goal_effective_priority(self):
        """测试有效优先级"""
        from time import time
        
        goal = Goal(
            description="紧急目标",
            priority=8,
            deadline=time() + 100  # 很近的截止时间
        )
        
        effective = goal.get_effective_priority()
        assert effective > 8  # 紧急目标优先级提升


class TestCognitionSystem:
    """测试认知系统"""
    
    @pytest.fixture
    def cognition(self):
        npc = MockNPC()
        return CognitionSystem(npc)
    
    def test_add_belief(self, cognition):
        """测试添加信念"""
        belief = Belief("张三", "是个好人", 0.7)
        result = cognition.add_belief(belief)
        
        assert result is True
        assert len(cognition.get_beliefs_about("张三")) == 1
    
    def test_add_goal(self, cognition):
        """测试添加目标"""
        goal = Goal("测试目标", priority=8)
        cognition.add_goal(goal)
        
        top_goal = cognition.get_top_goal()
        assert top_goal is not None
        assert top_goal.description == "测试目标"
    
    def test_get_belief(self, cognition):
        """测试获取信念"""
        belief = Belief("张三", "武功高强", 0.8)
        cognition.add_belief(belief)
        
        found = cognition.get_belief("张三")
        assert found is not None
        assert "武功" in found.predicate


class TestEmotionSystem:
    """测试情感系统"""
    
    @pytest.fixture
    def emotion(self):
        npc = MockNPC()
        profile = EmotionalProfile(optimism=0.5)
        return EmotionSystem(npc, profile)
    
    def test_process_event(self, emotion):
        """测试处理事件"""
        emotion.process_event("receiving_gift", {
            "player_name": "张三",
            "description": "收到礼物"
        })
        
        dominant = emotion.get_dominant_emotion()
        assert dominant == EmotionalState.HAPPY
    
    def test_mood_description(self, emotion):
        """测试心情描述"""
        emotion.process_event("receiving_gift", {})
        
        description = emotion.get_mood_description()
        assert len(description) > 0
        # 可能是多种描述之一
        assert any(word in description for word in ["微笑", "心情", "愉快", "高兴", "看起来"])


class TestMemoryReasoning:
    """测试记忆推理"""
    
    @pytest.fixture
    def reasoning(self):
        npc = MockNPC()
        from core.npc_brain.brain import NPCBrain
        brain = NPCBrain(npc)
        return MemoryReasoning(brain)
    
    def test_infer_intent(self, reasoning):
        """测试意图推断"""
        intent = reasoning.infer_intent("张三", "给了我一本书")
        
        assert isinstance(intent, str)
        assert len(intent) > 0


class TestNPCBrain:
    """测试NPC大脑"""
    
    @pytest.fixture
    def brain(self):
        npc = MockNPC()
        return NPCBrain(npc)
    
    def test_brain_creation(self, brain):
        """测试大脑创建"""
        assert brain is not None
        assert brain.cognition is not None
        assert brain.emotion is not None
        assert brain.memory_reasoning is not None
    
    def test_process_event(self, brain):
        """测试处理事件"""
        # 使用一个会产生情绪变化的事件
        brain.process_event("receiving_gift", {
            "player_name": "玩家",
            "description": "收到礼物"
        })
        
        # 应该更新了情感状态
        dominant = brain.emotion.get_dominant_emotion()
        # 收到礼物应该产生积极情绪
        assert dominant is not None
    
    def test_generate_dialogue(self, brain):
        """测试生成对话"""
        import asyncio
        
        response = asyncio.run(brain.generate_dialogue(
            player_input="你好",
            player_name="玩家",
            dialogue_history=[]
        ))
        
        assert isinstance(response, str)
        assert len(response) > 0
    
    def test_get_status_report(self, brain):
        """测试获取状态报告"""
        report = brain.get_status_report()
        
        assert isinstance(report, str)
        assert brain.npc.name in report
