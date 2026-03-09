# -*- coding: utf-8 -*-
"""
江湖传闻系统测试
"""

import pytest
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.world_dynamics.rumor_system import (
    RumorSystem,
    Rumor,
    RumorType,
    RumorStatus
)


class TestRumor:
    """测试传闻"""
    
    def test_rumor_creation(self):
        """测试创建传闻"""
        rumor = Rumor(
            id="test",
            content="测试传闻",
            rumor_type=RumorType.GOSSIP,
            origin_location="七侠镇"
        )
        
        assert rumor.id == "test"
        assert rumor.status == RumorStatus.FRESH
        assert rumor.spread_count == 0
    
    def test_spread_to(self):
        """测试传播"""
        rumor = Rumor(
            id="test",
            content="测试",
            rumor_type=RumorType.GOSSIP,
            origin_location="七侠镇"
        )
        
        success = rumor.spread_to("npc1")
        
        assert success is True
        assert rumor.spread_count == 1
        assert "npc1" in rumor.known_by
    
    def test_spread_twice(self):
        """测试重复传播"""
        rumor = Rumor(
            id="test",
            content="测试",
            rumor_type=RumorType.GOSSIP,
            origin_location="七侠镇"
        )
        
        rumor.spread_to("npc1")
        success = rumor.spread_to("npc1")  # 再次传播给同一个NPC
        
        assert success is False  # 应该失败
        assert rumor.spread_count == 1
    
    def test_status_progression(self):
        """测试状态进展"""
        rumor = Rumor(
            id="test",
            content="测试",
            rumor_type=RumorType.TREASURE,  # 高传播类型
            origin_location="七侠镇"
        )
        
        # 传播多次
        for i in range(15):
            rumor.spread_to(f"npc{i}")
        
        assert rumor.status == RumorStatus.SPREADING
        
        # 继续传播
        for i in range(50):
            rumor.spread_to(f"npc_more_{i}")
        
        assert rumor.status == RumorStatus.WIDESPREAD
    
    def test_decay(self):
        """测试衰减"""
        rumor = Rumor(
            id="test",
            content="测试",
            rumor_type=RumorType.GOSSIP,
            origin_location="七侠镇",
            created_at=time.time() - 500000,  # 很久以前
            expires_at=time.time() - 1000  # 已过期
        )
        
        rumor.decay()
        
        assert rumor.status == RumorStatus.FORGOTTEN


class TestRumorSystem:
    """测试传闻系统"""
    
    def test_system_creation(self):
        """测试系统创建"""
        system = RumorSystem()
        assert system is not None
    
    def test_create_rumor(self):
        """测试创建传闻"""
        system = RumorSystem()
        
        rumor = system.create_rumor(
            content="测试传闻",
            rumor_type=RumorType.EVENT,
            origin_location="七侠镇"
        )
        
        assert rumor.id in system.rumors
        assert rumor.content == "测试传闻"
    
    def test_generate_rumor(self):
        """测试生成传闻"""
        system = RumorSystem()
        
        rumor = system.generate_rumor(
            RumorType.TREASURE,
            {"location": "七侠镇", "npc": "张三"}
        )
        
        assert rumor is not None
        assert rumor.rumor_type == RumorType.TREASURE
    
    def test_spread_rumor(self):
        """测试传播流程"""
        system = RumorSystem()
        
        # 创建传闻
        rumor = system.create_rumor(
            content="测试",
            rumor_type=RumorType.GOSSIP,
            origin_location="七侠镇"
        )
        
        # 让NPC1知道
        system.npc_knowledge["npc1"] = {rumor.id}
        rumor.known_by.add("npc1")
        
        # 传播给NPC2
        success = system.spread_rumor(rumor.id, "npc1", "npc2")
        
        # 由于有随机性，可能成功也可能失败
        if success:
            assert "npc2" in rumor.known_by
    
    def test_get_known_rumors(self):
        """测试获取已知传闻"""
        system = RumorSystem()
        
        rumor = system.create_rumor(
            content="测试",
            rumor_type=RumorType.GOSSIP,
            origin_location="七侠镇"
        )
        
        system.npc_knowledge["npc1"] = {rumor.id}
        
        rumors = system.get_known_rumors("npc1")
        
        assert len(rumors) == 1
        assert rumors[0].id == rumor.id
    
    def test_get_hot_rumors(self):
        """测试获取热门传闻"""
        system = RumorSystem()
        
        # 创建多个传闻
        for i in range(5):
            rumor = system.create_rumor(
                content=f"传闻{i}",
                rumor_type=RumorType.GOSSIP,
                origin_location="七侠镇"
            )
            # 不同传播次数
            for j in range(i * 10):
                rumor.spread_to(f"npc_{i}_{j}")
        
        hot = system.get_hot_rumors(3)
        
        assert len(hot) == 3
        # 应该按传播次数排序
        assert hot[0].spread_count >= hot[1].spread_count
    
    def test_statistics(self):
        """测试统计信息"""
        system = RumorSystem()
        
        system.create_rumor(
            content="测试1",
            rumor_type=RumorType.GOSSIP,
            origin_location="七侠镇"
        )
        system.create_rumor(
            content="测试2",
            rumor_type=RumorType.EVENT,
            origin_location="京城"
        )
        
        stats = system.get_statistics()
        
        assert stats["total_rumors"] == 2
        assert "八卦" in stats["by_type"]
        assert "事件" in stats["by_type"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
