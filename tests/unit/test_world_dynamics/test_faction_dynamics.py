# -*- coding: utf-8 -*-
"""
势力动态系统测试
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.world_dynamics.faction_dynamics import (
    FactionDynamics,
    Faction,
    FactionRelation,
    FactionType,
    RelationType
)


class TestFactionRelation:
    """测试势力关系"""
    
    def test_relation_creation(self):
        """测试创建关系"""
        rel = FactionRelation("faction_a", "faction_b")
        assert rel.faction_a == "faction_a"
        assert rel.relation_type == RelationType.NEUTRAL
        assert rel.value == 0
    
    def test_update_relation(self):
        """测试更新关系"""
        rel = FactionRelation("a", "b")
        
        changed = rel.update(40)
        
        assert rel.value == 40
        assert rel.relation_type == RelationType.FRIENDLY
        assert changed is True
    
    def test_relation_limits(self):
        """测试关系值限制"""
        rel = FactionRelation("a", "b")
        
        rel.update(200)  # 超过上限
        assert rel.value == 100
        
        rel.update(-300)  # 超过下限
        assert rel.value == -100
    
    def test_war_relation(self):
        """测试战争关系"""
        rel = FactionRelation("a", "b")
        rel.update(-95)
        
        assert rel.relation_type == RelationType.WAR


class TestFaction:
    """测试势力"""
    
    def test_faction_creation(self):
        """测试创建势力"""
        faction = Faction(
            id="test",
            name="测试门派",
            faction_type=FactionType.SECT
        )
        
        assert faction.id == "test"
        assert faction.name == "测试门派"
        assert faction.power == 50.0
    
    def test_total_strength(self):
        """测试总体实力"""
        faction = Faction(
            id="test",
            name="测试",
            faction_type=FactionType.SECT,
            power=80,
            wealth=60,
            influence=70,
            reputation=50
        )
        
        assert faction.get_total_strength() == 65.0  # (80+60+70+50)/4
    
    def test_can_declare_war(self):
        """测试是否能宣战"""
        weak_faction = Faction(
            id="weak",
            name="弱派",
            faction_type=FactionType.SECT,
            power=20
        )
        
        strong_faction = Faction(
            id="strong",
            name="强派",
            faction_type=FactionType.SECT,
            power=60
        )
        
        assert weak_faction.can_declare_war() is False
        assert strong_faction.can_declare_war() is True


class TestFactionDynamics:
    """测试势力动态系统"""
    
    def test_system_creation(self):
        """测试系统创建"""
        dynamics = FactionDynamics()
        assert dynamics is not None
    
    def test_add_faction(self):
        """测试添加势力"""
        dynamics = FactionDynamics()
        faction = Faction(id="test", name="测试", faction_type=FactionType.SECT)
        
        dynamics.add_faction(faction)
        
        assert dynamics.get_faction("test") == faction
    
    def test_update_relation(self):
        """测试更新关系"""
        dynamics = FactionDynamics()
        
        dynamics.update_relation("a", "b", 50, "测试")
        
        rel = dynamics.get_relation("a", "b")
        assert rel.value == 50
    
    def test_declare_war(self):
        """测试宣战"""
        dynamics = FactionDynamics()
        
        # 添加两个势力
        dynamics.add_faction(Faction(id="a", name="A", faction_type=FactionType.SECT, power=60))
        dynamics.add_faction(Faction(id="b", name="B", faction_type=FactionType.SECT, power=60))
        
        result = dynamics.declare_war("a", "b", "测试战争")
        
        assert result is True
        rel = dynamics.get_relation("a", "b")
        # 宣战后关系值-50，应该是UNFRIENDLY
        assert rel.value == -50
        assert rel.relation_type == RelationType.UNFRIENDLY
    
    def test_form_alliance(self):
        """测试结盟"""
        dynamics = FactionDynamics()
        
        # 添加势力
        dynamics.add_faction(Faction(id="a", name="A", faction_type=FactionType.SECT, reputation=60))
        dynamics.add_faction(Faction(id="b", name="B", faction_type=FactionType.SECT, reputation=60))
        
        # 先建立友好关系
        dynamics.update_relation("a", "b", 40)
        
        result = dynamics.form_alliance("a", "b")
        
        assert result is True
        rel = dynamics.get_relation("a", "b")
        assert rel.relation_type == RelationType.ALLY
    
    def test_world_summary(self):
        """测试世界概览"""
        dynamics = FactionDynamics()
        
        dynamics.add_faction(Faction(id="a", name="A", faction_type=FactionType.SECT, power=70))
        dynamics.add_faction(Faction(id="b", name="B", faction_type=FactionType.SECT, power=50))
        
        summary = dynamics.get_world_summary()
        
        assert summary["total_factions"] == 2
        assert summary["strongest_faction"] == "A"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
