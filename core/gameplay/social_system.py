# -*- coding: utf-8 -*-
"""
社交系统

管理玩家与NPC、玩家与玩家之间的关系
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any
import time


class RelationshipType(Enum):
    """关系类型"""
    STRANGER = "陌生人"
    ACQUAINTANCE = "相识"
    FRIEND = "朋友"
    CLOSE_FRIEND = "挚友"
    MASTER = "师父"
    APPRENTICE = "徒弟"
    RIVAL = "对手"
    ENEMY = "仇敌"
    LOVER = "恋人"
    SPOUSE = "伴侣"


class RelationshipEvent(Enum):
    """关系事件"""
    MET = auto()           # 初次见面
    TALKED = auto()        # 交谈
    HELPED = auto()        # 帮助
    BETRAYED = auto()      # 背叛
    FOUGHT_TOGETHER = auto()  # 并肩作战
    DUEL = auto()          # 决斗
    GIFT = auto()          # 赠送礼物
    TRAINING = auto()      # 共同练功


@dataclass
class Relationship:
    """关系数据"""
    # 双方ID
    player_id: str
    target_id: str
    target_name: str = ""
    
    # 关系类型
    relationship_type: RelationshipType = RelationshipType.STRANGER
    
    # 关系值 (-100到+100)
    value: int = 0
    
    # 互动历史
    interaction_count: int = 0
    last_interaction: float = 0
    
    # 记忆
    memories: list[dict] = field(default_factory=list)
    
    # 特殊标记
    is_mentor: bool = False      # 是否是师徒关系
    is_married: bool = False     # 是否已婚
    sworn_brothers: bool = False # 是否结拜
    
    def get_type_from_value(self) -> RelationshipType:
        """根据关系值获取类型"""
        if self.value >= 80:
            return RelationshipType.CLOSE_FRIEND
        elif self.value >= 50:
            return RelationshipType.FRIEND
        elif self.value >= 10:
            return RelationshipType.ACQUAINTANCE
        elif self.value <= -80:
            return RelationshipType.ENEMY
        elif self.value <= -50:
            return RelationshipType.RIVAL
        else:
            return RelationshipType.STRANGER
    
    def update_relationship(self, delta: int, event: str = ""):
        """更新关系值"""
        old_type = self.get_type_from_value()
        
        self.value = max(-100, min(100, self.value + delta))
        self.interaction_count += 1
        self.last_interaction = time.time()
        
        # 记录记忆
        if event:
            self.memories.append({
                "event": event,
                "delta": delta,
                "timestamp": time.time(),
            })
            # 只保留最近10条记忆
            self.memories = self.memories[-10:]
        
        # 检查关系类型变化
        new_type = self.get_type_from_value()
        if new_type != old_type:
            self.relationship_type = new_type
            return new_type
        
        return None
    
    def get_status_description(self) -> str:
        """获取关系状态描述"""
        descriptions = {
            RelationshipType.STRANGER: "素不相识",
            RelationshipType.ACQUAINTANCE: "略有耳闻",
            RelationshipType.FRIEND: "交情不错",
            RelationshipType.CLOSE_FRIEND: "生死之交",
            RelationshipType.MASTER: "师徒之谊",
            RelationshipType.APPRENTICE: "师徒之谊",
            RelationshipType.RIVAL: "竞争对手",
            RelationshipType.ENEMY: "不共戴天",
            RelationshipType.LOVER: "情投意合",
            RelationshipType.SPOUSE: "琴瑟和鸣",
        }
        return descriptions.get(self.relationship_type, "未知")


class SocialSystem:
    """社交系统"""
    
    # 关系变化值
    RELATIONSHIP_CHANGES = {
        RelationshipEvent.MET: 5,
        RelationshipEvent.TALKED: 3,
        RelationshipEvent.HELPED: 15,
        RelationshipEvent.BETRAYED: -30,
        RelationshipEvent.FOUGHT_TOGETHER: 10,
        RelationshipEvent.DUEL: -5,
        RelationshipEvent.GIFT: 8,
        RelationshipEvent.TRAINING: 5,
    }
    
    def __init__(self):
        self.relationships: dict[str, Relationship] = {}
    
    def _get_relationship_key(self, player_id: str, target_id: str) -> str:
        """获取关系键"""
        # 确保顺序一致
        ids = sorted([player_id, target_id])
        return f"{ids[0]}_{ids[1]}"
    
    def get_relationship(
        self,
        player_id: str,
        target_id: str,
        target_name: str = ""
    ) -> Relationship:
        """获取或创建关系"""
        key = self._get_relationship_key(player_id, target_id)
        
        if key not in self.relationships:
            self.relationships[key] = Relationship(
                player_id=player_id,
                target_id=target_id,
                target_name=target_name
            )
        
        return self.relationships[key]
    
    def record_interaction(
        self,
        player_id: str,
        target_id: str,
        event: RelationshipEvent,
        target_name: str = "",
        custom_delta: int | None = None
    ) -> tuple[int, RelationshipType | None]:
        """
        记录互动
        
        Returns:
            (变化值, 新关系类型) 如果关系类型变化
        """
        relationship = self.get_relationship(player_id, target_id, target_name)
        
        # 计算变化值
        delta = custom_delta if custom_delta is not None else self.RELATIONSHIP_CHANGES.get(event, 0)
        
        # 更新关系
        new_type = relationship.update_relationship(delta, event.name)
        
        return delta, new_type
    
    def get_relationships_by_type(
        self,
        player_id: str,
        rel_type: RelationshipType
    ) -> list[Relationship]:
        """获取特定类型的所有关系"""
        result = []
        for key, rel in self.relationships.items():
            if player_id in key and rel.relationship_type == rel_type:
                result.append(rel)
        return result
    
    def get_all_relationships(self, player_id: str) -> list[Relationship]:
        """获取玩家的所有关系"""
        result = []
        for key, rel in self.relationships.items():
            if player_id in key:
                result.append(rel)
        return result
    
    def establish_master_apprentice(
        self,
        master_id: str,
        apprentice_id: str,
        master_name: str = "",
        apprentice_name: str = ""
    ) -> bool:
        """建立师徒关系"""
        # 师父对徒弟的关系
        master_rel = self.get_relationship(master_id, apprentice_id, apprentice_name)
        master_rel.relationship_type = RelationshipType.MASTER
        master_rel.is_mentor = True
        master_rel.value = 60
        
        # 徒弟对师父的关系
        apprentice_rel = self.get_relationship(apprentice_id, master_id, master_name)
        apprentice_rel.relationship_type = RelationshipType.APPRENTICE
        apprentice_rel.is_mentor = True
        apprentice_rel.value = 70
        
        return True
    
    def break_master_apprentice(self, master_id: str, apprentice_id: str):
        """解除师徒关系"""
        key = self._get_relationship_key(master_id, apprentice_id)
        if key in self.relationships:
            rel = self.relationships[key]
            rel.is_mentor = False
            rel.relationship_type = RelationshipType.STRANGER
            rel.value = max(-50, rel.value - 40)  # 关系大幅下降
    
    def form_sworn_brotherhood(self, player1_id: str, player2_id: str) -> bool:
        """结拜"""
        rel = self.get_relationship(player1_id, player2_id)
        
        if rel.value < 50:
            return False  # 关系不够
        
        rel.sworn_brothers = True
        rel.relationship_type = RelationshipType.CLOSE_FRIEND
        rel.value = 90
        
        return True
    
    def get_social_report(self, player_id: str) -> dict:
        """获取社交报告"""
        relationships = self.get_all_relationships(player_id)
        
        report = {
            "total_relationships": len(relationships),
            "by_type": {},
            "closest_friends": [],
            "enemies": [],
            "mentors": [],
        }
        
        # 按类型统计
        for rel in relationships:
            rel_type = rel.relationship_type.name
            if rel_type not in report["by_type"]:
                report["by_type"][rel_type] = 0
            report["by_type"][rel_type] += 1
            
            # 挚友
            if rel.value >= 70 and not rel.is_mentor:
                report["closest_friends"].append({
                    "name": rel.target_name,
                    "value": rel.value,
                })
            
            # 仇敌
            if rel.value <= -50:
                report["enemies"].append({
                    "name": rel.target_name,
                    "value": rel.value,
                })
            
            # 师徒
            if rel.is_mentor:
                report["mentors"].append({
                    "name": rel.target_name,
                    "type": "师父" if rel.relationship_type == RelationshipType.MASTER else "徒弟",
                    "value": rel.value,
                })
        
        # 排序
        report["closest_friends"].sort(key=lambda x: x["value"], reverse=True)
        report["enemies"].sort(key=lambda x: x["value"])
        
        return report
    
    def get_interaction_suggestions(self, player_id: str) -> list[str]:
        """获取互动建议"""
        suggestions = []
        relationships = self.get_all_relationships(player_id)
        
        # 寻找可以提升关系的机会
        for rel in relationships:
            if 40 <= rel.value < 50:
                suggestions.append(
                    f"与{rel.target_name}的关系即将达到好友，"
                    f"再做一次任务或赠送礼物即可提升！"
                )
            
            if rel.is_mentor and rel.value < 60:
                suggestions.append(
                    f"师父{rel.target_name}对你的好感度下降了，"
                    f"建议多去请安或完成师门任务。"
                )
        
        # 关系少的建议
        if len(relationships) < 5:
            suggestions.append(
                "你在江湖中认识的人还不多，"
                "多与其他NPC交流可以建立更多关系！"
            )
        
        return suggestions[:3]  # 最多返回3条建议
