# -*- coding: utf-8 -*-
"""
学习档案测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.tutorial.learning_profile import (
    LearningProfile,
    LearningStyle,
    PlayerBehavior,
    LearningProfileManager
)


class TestLearningProfile:
    """测试学习档案"""
    
    def test_profile_creation(self):
        """测试档案创建"""
        profile = LearningProfile(player_id="test_player")
        
        assert profile.player_id == "test_player"
        assert profile.dominant_style == LearningStyle.EXPLORER
        assert len(profile.style_scores) == len(LearningStyle)
    
    def test_record_behavior_explorer(self):
        """测试探索型行为记录"""
        profile = LearningProfile(player_id="test")
        
        # 多次记录探索型行为（快速、不求助）
        for _ in range(10):
            behavior = PlayerBehavior(
                action_type="move",
                timestamp=0,
                success=True,
                help_requested=False,
                time_spent=1.5
            )
            profile.record_behavior(behavior)
        
        # 探索型应该成为主导风格
        assert profile.dominant_style == LearningStyle.EXPLORER
    
    def test_record_behavior_guided(self):
        """测试引导型行为记录"""
        profile = LearningProfile(player_id="test")
        
        # 多次记录求助行为
        for _ in range(10):
            behavior = PlayerBehavior(
                action_type="ask",
                timestamp=0,
                success=True,
                help_requested=True,
                time_spent=5.0
            )
            profile.record_behavior(behavior)
        
        # 引导型应该成为主导风格
        assert profile.dominant_style == LearningStyle.GUIDED
    
    def test_dominant_style_update(self):
        """测试主导风格更新"""
        profile = LearningProfile(player_id="test")
        
        # 多次记录社交行为
        for _ in range(5):
            behavior = PlayerBehavior(
                action_type="talk",
                timestamp=0,
                success=True
            )
            profile.record_behavior(behavior)
        
        # 主导风格应该变为社交型
        assert profile.dominant_style == LearningStyle.SOCIAL
    
    def test_explicit_style(self):
        """测试显式设置风格"""
        profile = LearningProfile(player_id="test")
        profile.explicit_style = LearningStyle.ANALYTICAL
        profile._update_dominant_style()
        
        assert profile.dominant_style == LearningStyle.ANALYTICAL
    
    def test_success_rate(self):
        """测试成功率计算"""
        profile = LearningProfile(player_id="test")
        
        # 5次成功，3次失败
        for i in range(8):
            behavior = PlayerBehavior(
                action_type="test",
                timestamp=0,
                success=(i < 5)
            )
            profile.record_behavior(behavior)
        
        assert profile.get_success_rate() == 5 / 8
    
    def test_serialization(self):
        """测试序列化"""
        profile = LearningProfile(player_id="test")
        profile.explicit_style = LearningStyle.SPEEDRUN
        
        data = profile.to_dict()
        restored = LearningProfile.from_dict(data)
        
        assert restored.player_id == profile.player_id
        assert restored.explicit_style == LearningStyle.SPEEDRUN


class TestLearningProfileManager:
    """测试档案管理器"""
    
    def test_get_profile(self):
        """测试获取档案"""
        manager = LearningProfileManager()
        
        profile = manager.get_profile("player1")
        assert profile.player_id == "player1"
        
        # 再次获取应该是同一个
        profile2 = manager.get_profile("player1")
        assert profile2 is profile
    
    def test_record_action(self):
        """测试记录动作"""
        manager = LearningProfileManager()
        
        manager.record_action(
            "player1",
            "combat",
            success=True,
            help_requested=False,
            time_spent=3.0
        )
        
        profile = manager.get_profile("player1")
        assert profile.total_actions == 1
        assert profile.successful_actions == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
