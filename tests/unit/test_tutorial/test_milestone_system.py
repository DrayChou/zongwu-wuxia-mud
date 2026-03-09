# -*- coding: utf-8 -*-
"""
里程碑系统测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.tutorial.milestone_system import (
    MilestoneSystem,
    Milestone,
    MilestoneType,
    MilestoneRarity,
    DEFAULT_MILESTONES
)


class TestMilestone:
    """测试里程碑"""
    
    def test_milestone_creation(self):
        """测试创建里程碑"""
        milestone = Milestone(
            id="test",
            name="测试里程碑",
            description="测试描述",
            milestone_type=MilestoneType.LEVEL_UP,
            rarity=MilestoneRarity.COMMON,
            condition={"level": 10},
            exp_reward=100
        )
        
        assert milestone.id == "test"
        assert milestone.check_unlocked({"level": 10}) is True
        assert milestone.check_unlocked({"level": 5}) is False
    
    def test_check_unlocked_missing_key(self):
        """测试缺少键的情况"""
        milestone = Milestone(
            id="test",
            name="测试",
            description="测试",
            milestone_type=MilestoneType.LEVEL_UP,
            rarity=MilestoneRarity.COMMON,
            condition={"level": 10}
        )
        
        # 缺少level键
        assert milestone.check_unlocked({}) is False


class TestMilestoneSystem:
    """测试里程碑系统"""
    
    def test_system_creation(self):
        """测试系统创建"""
        system = MilestoneSystem()
        
        # 应该有预定义的里程碑
        assert len(system.milestones) > 0
        assert "first_steps" in system.milestones
    
    def test_check_milestones(self):
        """测试检查里程碑"""
        system = MilestoneSystem()
        
        player_stats = {"level": 5}
        unlocked = system.check_milestones("player1", player_stats)
        
        # 应该解锁level_5里程碑
        assert any(m.id == "level_5" for m in unlocked)
    
    def test_no_duplicate_unlock(self):
        """测试不会重复解锁"""
        system = MilestoneSystem()
        
        player_stats = {"level": 5}
        
        # 第一次检查
        unlocked1 = system.check_milestones("player1", player_stats)
        
        # 第二次检查
        unlocked2 = system.check_milestones("player1", player_stats)
        
        assert len(unlocked2) == 0  # 没有新的解锁
    
    def test_get_unlocked_milestones(self):
        """测试获取已解锁里程碑"""
        system = MilestoneSystem()
        
        player_stats = {"level": 5}
        system.check_milestones("player1", player_stats)
        
        unlocked = system.get_unlocked_milestones("player1")
        assert len(unlocked) > 0
    
    def test_get_progress(self):
        """测试获取进度"""
        system = MilestoneSystem()
        
        player_stats = {"level": 5}
        system.check_milestones("player1", player_stats)
        
        progress = system.get_progress("player1")
        assert progress["unlocked"] > 0
        assert progress["percentage"] > 0
    
    def test_celebration_text(self):
        """测试庆祝文本生成"""
        system = MilestoneSystem()
        
        milestone = Milestone(
            id="test",
            name="测试成就",
            description="测试描述",
            milestone_type=MilestoneType.LEVEL_UP,
            rarity=MilestoneRarity.RARE,
            exp_reward=100,
            title_reward="测试称号"
        )
        
        text = system.generate_celebration_text(milestone)
        
        assert "测试成就" in text
        assert "经验 +100" in text
        assert "测试称号" in text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
