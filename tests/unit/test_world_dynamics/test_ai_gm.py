# -*- coding: utf-8 -*-
"""
AI Game Master测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.world_dynamics.ai_gm import (
    AIGameMaster,
    WorldMetrics,
    WorldStatus,
    GMEvent,
    EventPriority
)


class TestWorldMetrics:
    """测试世界指标"""
    
    def test_peaceful_status(self):
        """测试和平状态"""
        metrics = WorldMetrics(
            safety_index=70,
            economy_index=60,
            faction_balance=10
        )
        assert metrics.get_status() == WorldStatus.PEACEFUL
    
    def test_war_status(self):
        """测试战争状态"""
        metrics = WorldMetrics(safety_index=15)
        assert metrics.get_status() == WorldStatus.WAR
    
    def test_golden_age_status(self):
        """测试盛世状态"""
        metrics = WorldMetrics(
            safety_index=75,
            economy_index=80
        )
        assert metrics.get_status() == WorldStatus.GOLDEN_AGE


class TestAIGameMaster:
    """测试AI GM"""
    
    def test_gm_creation(self):
        """测试GM创建"""
        gm = AIGameMaster()
        assert gm is not None
        assert len(gm.active_events) == 0
    
    def test_update_world_state(self):
        """测试更新世界状态"""
        gm = AIGameMaster()
        metrics = WorldMetrics()
        
        gm.update_world_state(metrics)
        
        assert gm.current_state is not None
        assert gm.current_state.metrics == metrics
    
    def test_tick_generates_events(self):
        """测试tick可能生成事件"""
        gm = AIGameMaster()
        
        # 设置世界状态
        metrics = WorldMetrics(activity_level=60)
        gm.update_world_state(metrics)
        
        # 强制tick
        events = gm.tick(force=True)
        
        # 可能生成也可能不生成，但不应报错
        assert isinstance(events, list)
    
    def test_event_cleanup(self):
        """测试过期事件清理"""
        gm = AIGameMaster()
        
        # 创建一个过期事件
        old_event = GMEvent(
            id="old",
            name="旧事件",
            description="测试",
            priority=EventPriority.LOW,
            trigger_time=0,  # 很久以前
            duration=1  # 很短
        )
        gm.active_events.append(old_event)
        
        # 更新世界状态触发清理
        gm.update_world_state(WorldMetrics())
        gm.tick(force=True)
        
        # 过期事件应该被清理
        assert old_event not in gm.active_events
    
    def test_world_report(self):
        """测试世界报告"""
        gm = AIGameMaster()
        gm.update_world_state(WorldMetrics())
        
        report = gm.get_world_report()
        
        assert "status" in report
        assert "metrics" in report
    
    def test_respond_to_player_action(self):
        """测试响应玩家动作"""
        gm = AIGameMaster()
        
        # 多次尝试以增加概率
        event = None
        for _ in range(100):
            event = gm.respond_to_player_action(
                "player1",
                "defeat_boss",
                {"player_name": "测试玩家"}
            )
            if event:
                break
        
        # 可能生成也可能不生成（30%概率）
        if event:
            assert isinstance(event, GMEvent)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
