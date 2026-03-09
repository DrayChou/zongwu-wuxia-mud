# -*- coding: utf-8 -*-
"""
势力动态系统

模拟江湖各势力的关系演变
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any
import random
import time


class FactionType(Enum):
    """势力类型"""
    SECT = "门派"           # 武林门派
    GUILD = "帮会"         # 江湖帮会
    COURT = "朝廷"         # 官方势力
    MERCHANT = "商会"       # 商业势力
    HERETICAL = "邪派"      # 邪派势力
    NEUTRAL = "中立"        # 中立组织


class RelationType(Enum):
    """关系类型"""
    ALLY = "盟友"           # 同盟
    FRIENDLY = "友好"       # 友好
    NEUTRAL = "中立"        # 中立
    UNFRIENDLY = "不友好"   # 不友好
    HOSTILE = "敌对"        # 敌对
    WAR = "战争"           # 战争状态


@dataclass
class FactionRelation:
    """势力关系"""
    faction_a: str
    faction_b: str
    relation_type: RelationType = RelationType.NEUTRAL
    value: int = 0  # -100到+100
    
    # 关系历史
    last_change: float = field(default_factory=time.time)
    change_history: list[dict] = field(default_factory=list)
    
    def update(self, delta: int, reason: str = ""):
        """更新关系"""
        old_type = self.relation_type
        
        self.value = max(-100, min(100, self.value + delta))
        self.last_change = time.time()
        
        # 记录历史
        self.change_history.append({
            "delta": delta,
            "reason": reason,
            "timestamp": time.time()
        })
        
        # 只保留最近20条
        self.change_history = self.change_history[-20:]
        
        # 更新关系类型
        self._update_relation_type()
        
        return self.relation_type != old_type
    
    def _update_relation_type(self):
        """根据数值更新关系类型"""
        if self.value >= 70:
            self.relation_type = RelationType.ALLY
        elif self.value >= 30:
            self.relation_type = RelationType.FRIENDLY
        elif self.value > -30:
            self.relation_type = RelationType.NEUTRAL
        elif self.value > -70:
            self.relation_type = RelationType.UNFRIENDLY
        elif self.value > -90:
            self.relation_type = RelationType.HOSTILE
        else:
            self.relation_type = RelationType.WAR


@dataclass
class Faction:
    """势力"""
    id: str
    name: str
    faction_type: FactionType
    
    # 势力属性
    power: float = 50.0          # 势力值 0-100
    wealth: float = 50.0         # 财富
    influence: float = 50.0      # 影响力
    reputation: float = 50.0     # 声望
    
    # 成员
    member_count: int = 100
    elite_members: int = 10
    
    # 领地
    territories: list[str] = field(default_factory=list)
    headquarters: str = ""
    
    # 特性
    traits: list[str] = field(default_factory=list)
    
    # 状态
    is_active: bool = True
    founded_at: float = field(default_factory=time.time)
    
    def get_total_strength(self) -> float:
        """获取总体实力"""
        return (self.power + self.wealth + self.influence + self.reputation) / 4
    
    def can_declare_war(self) -> bool:
        """是否能宣战"""
        return self.power > 30 and self.is_active
    
    def can_form_alliance(self) -> bool:
        """是否能结盟"""
        return self.reputation > 20 and self.is_active


class FactionDynamics:
    """
    势力动态系统
    
    模拟势力间的互动和关系演变
    """
    
    def __init__(self):
        self.factions: dict[str, Faction] = {}
        self.relations: dict[str, FactionRelation] = {}
        
        # 事件历史
        self.event_history: list[dict] = []
        
        # 势力变化回调
        self._callbacks: list = []
    
    def _get_relation_key(self, faction_a: str, faction_b: str) -> str:
        """获取关系键"""
        ids = sorted([faction_a, faction_b])
        return f"{ids[0]}_{ids[1]}"
    
    def add_faction(self, faction: Faction):
        """添加势力"""
        self.factions[faction.id] = faction
    
    def get_faction(self, faction_id: str) -> Faction | None:
        """获取势力"""
        return self.factions.get(faction_id)
    
    def get_relation(self, faction_a: str, faction_b: str) -> FactionRelation:
        """获取或创建关系"""
        key = self._get_relation_key(faction_a, faction_b)
        
        if key not in self.relations:
            self.relations[key] = FactionRelation(
                faction_a=faction_a,
                faction_b=faction_b
            )
        
        return self.relations[key]
    
    def update_relation(
        self,
        faction_a: str,
        faction_b: str,
        delta: int,
        reason: str = ""
    ) -> bool:
        """
        更新势力关系
        
        Returns:
            关系类型是否发生变化
        """
        relation = self.get_relation(faction_a, faction_b)
        changed = relation.update(delta, reason)
        
        if changed:
            self._record_event(
                "relation_change",
                f"{faction_a}与{faction_b}的关系变为{relation.relation_type.value}",
                {"faction_a": faction_a, "faction_b": faction_b, "new_type": relation.relation_type.name}
            )
        
        return changed
    
    def tick(self):
        """势力系统心跳"""
        # 模拟势力间的自然互动
        self._simulate_natural_interactions()
        
        # 检查并处理冲突
        self._process_conflicts()
        
        # 势力兴衰
        self._simulate_rise_and_fall()
    
    def _simulate_natural_interactions(self):
        """模拟自然互动"""
        faction_list = list(self.factions.values())
        
        for i, faction_a in enumerate(faction_list):
            for faction_b in faction_list[i+1:]:
                if not faction_a.is_active or not faction_b.is_active:
                    continue
                
                relation = self.get_relation(faction_a.id, faction_b.id)
                
                # 根据关系类型产生自然变化
                if relation.relation_type == RelationType.ALLY:
                    # 盟友关系趋于稳定
                    if random.random() < 0.1:
                        relation.update(1, "盟友互助")
                
                elif relation.relation_type == RelationType.HOSTILE:
                    # 敌对关系可能恶化或缓解
                    if random.random() < 0.2:
                        if random.random() < 0.7:
                            relation.update(-2, "边境摩擦")
                        else:
                            relation.update(3, "外交缓和")
                
                elif relation.relation_type == RelationType.WAR:
                    # 战争状态
                    self._simulate_war(faction_a, faction_b, relation)
    
    def _simulate_war(self, faction_a: Faction, faction_b: Faction, relation: FactionRelation):
        """模拟战争"""
        # 计算实力差距
        strength_a = faction_a.get_total_strength()
        strength_b = faction_b.get_total_strength()
        
        # 消耗资源
        faction_a.power -= 1
        faction_b.power -= 1
        faction_a.wealth -= 0.5
        faction_b.wealth -= 0.5
        
        # 战争结果
        if random.random() < 0.1:  # 10%概率结束战争
            if abs(strength_a - strength_b) > 20:
                # 一方明显胜利
                winner = faction_a if strength_a > strength_b else faction_b
                loser = faction_b if strength_a > strength_b else faction_a
                
                winner.power += 5
                winner.wealth += 3
                loser.power -= 5
                
                relation.update(20, "战争结束")
                
                self._record_event(
                    "war_end",
                    f"{winner.name}在与{loser.name}的战争中获胜",
                    {"winner": winner.id, "loser": loser.id}
                )
            else:
                # 僵持，和平谈判
                relation.update(10, "和平谈判")
                
                self._record_event(
                    "peace_treaty",
                    f"{faction_a.name}与{faction_b.name}签订和平协议",
                    {"faction_a": faction_a.id, "faction_b": faction_b.id}
                )
    
    def _process_conflicts(self):
        """处理冲突"""
        for relation in self.relations.values():
            if relation.relation_type == RelationType.WAR:
                # 寻找调停者
                mediators = self._find_mediators(relation.faction_a, relation.faction_b)
                
                if mediators and random.random() < 0.05:
                    # 调停成功
                    relation.update(15, "第三方调停")
                    self._record_event(
                        "mediation",
                        f"{random.choice(mediators)}调停了{relation.faction_a}与{relation.faction_b}的冲突",
                        {"mediator": random.choice(mediators)}
                    )
    
    def _find_mediators(self, faction_a: str, faction_b: str) -> list[str]:
        """寻找潜在调停者"""
        mediators = []
        
        for faction_id, faction in self.factions.items():
            if faction_id in [faction_a, faction_b]:
                continue
            
            # 与双方关系都不错的势力
            rel_a = self.get_relation(faction_id, faction_a)
            rel_b = self.get_relation(faction_id, faction_b)
            
            if rel_a.value > 20 and rel_b.value > 20:
                mediators.append(faction.name)
        
        return mediators
    
    def _simulate_rise_and_fall(self):
        """模拟势力兴衰"""
        for faction in self.factions.values():
            if not faction.is_active:
                continue
            
            # 随机波动
            faction.power += random.uniform(-1, 1)
            faction.wealth += random.uniform(-0.5, 0.5)
            faction.influence += random.uniform(-0.5, 0.5)
            
            # 确保数值在范围内
            faction.power = max(0, min(100, faction.power))
            faction.wealth = max(0, min(100, faction.wealth))
            faction.influence = max(0, min(100, faction.influence))
    
    def declare_war(self, attacker_id: str, defender_id: str, reason: str = "") -> bool:
        """宣战"""
        attacker = self.get_faction(attacker_id)
        defender = self.get_faction(defender_id)
        
        if not attacker or not defender:
            return False
        
        if not attacker.can_declare_war():
            return False
        
        relation = self.get_relation(attacker_id, defender_id)
        relation.update(-50, reason or "宣战")
        
        self._record_event(
            "war_declared",
            f"{attacker.name}向{defender.name}宣战",
            {"attacker": attacker_id, "defender": defender_id, "reason": reason}
        )
        
        return True
    
    def form_alliance(self, faction_a_id: str, faction_b_id: str) -> bool:
        """结盟"""
        faction_a = self.get_faction(faction_a_id)
        faction_b = self.get_faction(faction_b_id)
        
        if not faction_a or not faction_b:
            return False
        
        if not faction_a.can_form_alliance() or not faction_b.can_form_alliance():
            return False
        
        relation = self.get_relation(faction_a_id, faction_b_id)
        
        # 检查当前关系
        if relation.value < 20:
            return False
        
        relation.update(30, "正式结盟")
        
        self._record_event(
            "alliance_formed",
            f"{faction_a.name}与{faction_b.name}结成同盟",
            {"faction_a": faction_a_id, "faction_b": faction_b_id}
        )
        
        return True
    
    def break_alliance(self, faction_a_id: str, faction_b_id: str, reason: str = ""):
        """解除盟约"""
        relation = self.get_relation(faction_a_id, faction_b_id)
        
        if relation.relation_type == RelationType.ALLY:
            relation.update(-40, reason or "解除盟约")
            
            faction_a = self.get_faction(faction_a_id)
            faction_b = self.get_faction(faction_b_id)
            
            if faction_a and faction_b:
                self._record_event(
                    "alliance_broken",
                    f"{faction_a.name}与{faction_b.name}解除盟约",
                    {"faction_a": faction_a_id, "faction_b": faction_b_id, "reason": reason}
                )
    
    def _record_event(self, event_type: str, description: str, data: dict):
        """记录事件"""
        self.event_history.append({
            "type": event_type,
            "description": description,
            "data": data,
            "timestamp": time.time()
        })
    
    def get_faction_report(self, faction_id: str) -> dict:
        """获取势力报告"""
        faction = self.get_faction(faction_id)
        if not faction:
            return {"error": "Faction not found"}
        
        # 获取关系
        relations = []
        for other_id, other_faction in self.factions.items():
            if other_id == faction_id:
                continue
            
            relation = self.get_relation(faction_id, other_id)
            relations.append({
                "faction": other_faction.name,
                "relation": relation.relation_type.value,
                "value": relation.value
            })
        
        # 按关系值排序
        relations.sort(key=lambda x: abs(x["value"]), reverse=True)
        
        return {
            "name": faction.name,
            "type": faction.faction_type.value,
            "power": round(faction.power, 1),
            "wealth": round(faction.wealth, 1),
            "influence": round(faction.influence, 1),
            "reputation": round(faction.reputation, 1),
            "members": faction.member_count,
            "territories": len(faction.territories),
            "top_relations": relations[:5],
        }
    
    def get_world_summary(self) -> dict:
        """获取世界概览"""
        active_factions = [f for f in self.factions.values() if f.is_active]
        
        if not active_factions:
            return {"error": "No active factions"}
        
        # 计算势力分布
        total_power = sum(f.power for f in active_factions)
        avg_power = total_power / len(active_factions)
        
        # 战争数量
        war_count = sum(
            1 for r in self.relations.values()
            if r.relation_type == RelationType.WAR
        ) // 2  # 每对势力只算一次
        
        # 盟友数量
        alliance_count = sum(
            1 for r in self.relations.values()
            if r.relation_type == RelationType.ALLY
        ) // 2
        
        return {
            "total_factions": len(active_factions),
            "average_power": round(avg_power, 1),
            "strongest_faction": max(active_factions, key=lambda f: f.power).name,
            "war_count": war_count,
            "alliance_count": alliance_count,
            "recent_events": len([e for e in self.event_history if e["timestamp"] > time.time() - 86400])
        }
