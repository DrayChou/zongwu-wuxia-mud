# -*- coding: utf-8 -*-
"""
反刷级系统测试
"""

import pytest
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.gameplay.anti_grind import (
    AntiGrindSystem,
    ActivityTracker,
    ActivityType,
    ActivitySession
)


class TestActivitySession:
    """测试活动会话"""
    
    def test_session_duration(self):
        """测试会话持续时间"""
        start = time.time()
        session = ActivitySession(
            activity_type=ActivityType.COMBAT,
            start_time=start
        )
        
        # 模拟时间流逝
        session.end_time = start + 60
        
        assert session.duration() == 60


class TestActivityTracker:
    """测试活动追踪器"""
    
    def test_start_activity(self):
        """测试开始活动"""
        tracker = ActivityTracker(player_id="test")
        
        tracker.start_activity(ActivityType.COMBAT)
        
        assert tracker.current_session is not None
        assert tracker.current_session.activity_type == ActivityType.COMBAT
        assert tracker.consecutive_same_activity == 1
    
    def test_consecutive_activity(self):
        """测试连续相同活动"""
        tracker = ActivityTracker(player_id="test")
        
        tracker.start_activity(ActivityType.COMBAT)
        tracker.end_current_activity()
        tracker.start_activity(ActivityType.COMBAT)
        
        assert tracker.consecutive_same_activity == 2
    
    def test_get_recent_activity_time(self):
        """测试获取近期活动时间"""
        tracker = ActivityTracker(player_id="test")
        
        # 开始并结束一个活动
        tracker.start_activity(ActivityType.COMBAT)
        time.sleep(0.1)  # 短暂等待
        tracker.end_current_activity()
        
        # 获取时间应该大于0
        activity_time = tracker.get_recent_activity_time(ActivityType.COMBAT)
        assert activity_time > 0


class TestAntiGrindSystem:
    """测试反刷级系统"""
    
    def test_system_creation(self):
        """测试系统创建"""
        system = AntiGrindSystem()
        assert system is not None
    
    def test_get_tracker(self):
        """测试获取追踪器"""
        system = AntiGrindSystem()
        
        tracker = system.get_tracker("player1")
        assert tracker.player_id == "player1"
        
        # 再次获取应该是同一个
        tracker2 = system.get_tracker("player1")
        assert tracker2 is tracker
    
    def test_calculate_exp_multiplier_normal(self):
        """测试正常经验倍数"""
        system = AntiGrindSystem()
        
        # 没有活动时应该是1.0
        multiplier = system.calculate_exp_multiplier("player1", ActivityType.COMBAT)
        assert multiplier == 1.0
    
    def test_calculate_exp_multiplier_diminishing(self):
        """测试递减经验倍数"""
        system = AntiGrindSystem()
        
        # 模拟长时间战斗（超过1小时）
        tracker = system.get_tracker("player1")
        session = ActivitySession(
            activity_type=ActivityType.COMBAT,
            start_time=time.time() - 7200,  # 2小时前
            end_time=time.time()
        )
        tracker.recent_activities.append(session)
        
        multiplier = system.calculate_exp_multiplier("player1", ActivityType.COMBAT)
        assert multiplier < 1.0  # 应该递减
    
    def test_diversity_bonus(self):
        """测试多样化奖励"""
        system = AntiGrindSystem()
        tracker = system.get_tracker("player1")
        
        # 添加3种不同活动
        for activity_type in [ActivityType.COMBAT, ActivityType.QUEST, ActivityType.EXPLORATION]:
            session = ActivitySession(
                activity_type=activity_type,
                start_time=time.time() - 300,
                end_time=time.time() - 200
            )
            tracker.recent_activities.append(session)
        
        multiplier = system.calculate_exp_multiplier("player1", ActivityType.COMBAT)
        assert multiplier > 1.0  # 应该有奖励
    
    def test_get_status_message(self):
        """测试获取状态消息"""
        system = AntiGrindSystem()
        tracker = system.get_tracker("player1")
        
        # 长时间战斗
        tracker.start_activity(ActivityType.COMBAT)
        tracker.current_session.start_time = time.time() - 4000  # 超过1小时
        
        message = system.get_status_message("player1")
        assert message is not None
        assert "经验收益已降低" in message


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
