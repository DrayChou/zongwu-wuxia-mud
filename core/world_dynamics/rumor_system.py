# -*- coding: utf-8 -*-
"""
江湖传闻系统

模拟信息的产生、传播和演变
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any
import random
import time


class RumorType(Enum):
    """传闻类型"""
    GOSSIP = "八卦"          # 闲聊八卦
    EVENT = "事件"           # 事件传闻
    TREASURE = "宝藏"        # 宝藏传闻
    THREAT = "威胁"          # 威胁警告
    OPPORTUNITY = "机遇"      # 机会传闻
    SECRET = "秘密"          # 秘密信息


class RumorStatus(Enum):
    """传闻状态"""
    FRESH = "新鲜"           # 刚产生
    SPREADING = "传播中"      # 正在传播
    WIDESPREAD = "广为人知"   # 广泛传播
    FADING = "消退"          # 逐渐消退
    FORGOTTEN = "遗忘"       # 已被遗忘


@dataclass
class Rumor:
    """传闻"""
    id: str
    content: str
    rumor_type: RumorType
    
    # 来源
    origin_location: str
    origin_npc: str = ""
    
    # 传播状态
    status: RumorStatus = RumorStatus.FRESH
    spread_count: int = 0
    known_by: set[str] = field(default_factory=set)  # NPC IDs
    
    # 可信度 (0-1)
    credibility: float = 0.5
    
    # 时效
    created_at: float = field(default_factory=time.time)
    last_spread: float = field(default_factory=time.time)
    expires_at: float = 0.0
    
    # 关联事件
    related_event: str = ""
    
    def __post_init__(self):
        if self.expires_at == 0.0:
            # 默认7天后过期
            self.expires_at = time.time() + 604800
    
    def spread_to(self, npc_id: str) -> bool:
        """传播给NPC"""
        if npc_id in self.known_by:
            return False
        
        self.known_by.add(npc_id)
        self.spread_count += 1
        self.last_spread = time.time()
        
        # 更新状态
        if self.spread_count > 50:
            self.status = RumorStatus.WIDESPREAD
        elif self.spread_count > 10:
            self.status = RumorStatus.SPREADING
        
        return True
    
    def decay(self, current_time: float = None):
        """随时间衰减"""
        current_time = current_time or time.time()
        
        # 检查是否过期
        if current_time > self.expires_at:
            self.status = RumorStatus.FORGOTTEN
            return
        
        # 根据传播程度衰减
        age = current_time - self.created_at
        
        if age > 432000:  # 5天
            self.status = RumorStatus.FADING
        elif age > 172800:  # 2天
            if self.spread_count < 5:
                self.status = RumorStatus.FADING
    
    def get_spread_potential(self) -> float:
        """获取传播潜力"""
        if self.status == RumorStatus.FORGOTTEN:
            return 0.0
        
        base = 0.5
        
        # 类型影响
        type_multipliers = {
            RumorType.TREASURE: 1.5,
            RumorType.THREAT: 1.3,
            RumorType.SECRET: 1.2,
            RumorType.EVENT: 1.0,
            RumorType.OPPORTUNITY: 0.9,
            RumorType.GOSSIP: 0.7,
        }
        base *= type_multipliers.get(self.rumor_type, 1.0)
        
        # 可信度影响
        base *= (0.5 + self.credibility)
        
        # 状态影响
        status_multipliers = {
            RumorStatus.FRESH: 1.2,
            RumorStatus.SPREADING: 1.0,
            RumorStatus.WIDESPREAD: 0.8,
            RumorStatus.FADING: 0.5,
        }
        base *= status_multipliers.get(self.status, 0.3)
        
        return min(1.0, base)
    
    def to_dict(self) -> dict:
        """序列化"""
        return {
            "id": self.id,
            "content": self.content[:50] + "..." if len(self.content) > 50 else self.content,
            "type": self.rumor_type.value,
            "status": self.status.value,
            "spread_count": self.spread_count,
            "credibility": round(self.credibility, 2),
        }


class RumorSystem:
    """
    传闻系统
    
    管理江湖传闻的生命周期和传播
    """
    
    def __init__(self):
        self.rumors: dict[str, Rumor] = {}
        self.npc_knowledge: dict[str, set[str]] = {}  # npc_id -> set of rumor_ids
        
        # 传闻模板
        self.rumor_templates = {
            RumorType.GOSSIP: [
                "听说{faction}最近收了个天才弟子",
                "{npc}好像对某人有好感",
                "{location}最近来了不少外乡人",
            ],
            RumorType.EVENT: [
                "{faction}和{target_faction}最近关系紧张",
                "有人在{location}看到神秘人物",
                "{npc}最近武功大有长进",
            ],
            RumorType.TREASURE: [
                "传言{location}藏着绝世武功秘籍",
                "有人看到{location}有宝物光芒",
                "{npc}知道宝藏的线索",
            ],
            RumorType.THREAT: [
                "{faction}的人最近在附近活动，小心",
                "{location}不太安全，最好绕道",
                "听说有人在找你的麻烦",
            ],
            RumorType.OPPORTUNITY: [
                "{faction}正在招人，待遇不错",
                "{npc}在找人帮忙，报酬丰厚",
                "{location}最近有商机",
            ],
            RumorType.SECRET: [
                "{npc}好像知道什么秘密",
                "{faction}在暗中策划什么",
                "{location}藏着不为人知的秘密",
            ],
        }
    
    def create_rumor(
        self,
        content: str,
        rumor_type: RumorType,
        origin_location: str,
        origin_npc: str = "",
        credibility: float = 0.5,
        related_event: str = ""
    ) -> Rumor:
        """创建新传闻"""
        rumor_id = f"rumor_{int(time.time())}_{random.randint(1000, 9999)}"
        
        rumor = Rumor(
            id=rumor_id,
            content=content,
            rumor_type=rumor_type,
            origin_location=origin_location,
            origin_npc=origin_npc,
            credibility=credibility,
            related_event=related_event
        )
        
        self.rumors[rumor_id] = rumor
        
        # 起源NPC自动知道
        if origin_npc:
            rumor.spread_to(origin_npc)
            if origin_npc not in self.npc_knowledge:
                self.npc_knowledge[origin_npc] = set()
            self.npc_knowledge[origin_npc].add(rumor_id)
        
        return rumor
    
    def generate_rumor(
        self,
        rumor_type: RumorType,
        context: dict
    ) -> Rumor | None:
        """从模板生成传闻"""
        templates = self.rumor_templates.get(rumor_type, [])
        if not templates:
            return None
        
        template = random.choice(templates)
        
        try:
            content = template.format(**context)
        except KeyError:
            # 缺少变量，使用通用内容
            content = f"听说{context.get('location', '某地')}发生了什么事"
        
        return self.create_rumor(
            content=content,
            rumor_type=rumor_type,
            origin_location=context.get("location", "unknown"),
            origin_npc=context.get("npc", ""),
            credibility=context.get("credibility", 0.5)
        )
    
    def spread_rumor(self, rumor_id: str, from_npc: str, to_npc: str) -> bool:
        """
        传播传闻
        
        Returns:
            是否成功传播
        """
        if rumor_id not in self.rumors:
            return False
        
        rumor = self.rumors[rumor_id]
        
        # 检查传播者是否知道
        if from_npc not in self.npc_knowledge:
            return False
        if rumor_id not in self.npc_knowledge[from_npc]:
            return False
        
        # 传播概率
        spread_chance = rumor.get_spread_potential()
        
        # 传播过程中可信度可能变化
        if random.random() < spread_chance:
            # 信息可能失真
            if random.random() < 0.2:
                rumor.credibility *= 0.9
            
            # 传播给目标
            success = rumor.spread_to(to_npc)
            
            if success:
                if to_npc not in self.npc_knowledge:
                    self.npc_knowledge[to_npc] = set()
                self.npc_knowledge[to_npc].add(rumor_id)
            
            return success
        
        return False
    
    def get_known_rumors(self, npc_id: str) -> list[Rumor]:
        """获取NPC知道的所有传闻"""
        if npc_id not in self.npc_knowledge:
            return []
        
        rumors = []
        for rumor_id in self.npc_knowledge[npc_id]:
            if rumor_id in self.rumors:
                rumor = self.rumors[rumor_id]
                if rumor.status != RumorStatus.FORGOTTEN:
                    rumors.append(rumor)
        
        return rumors
    
    def get_rumors_at_location(
        self,
        location: str,
        min_status: RumorStatus = RumorStatus.FRESH
    ) -> list[Rumor]:
        """获取某地的传闻"""
        status_order = [
            RumorStatus.FRESH,
            RumorStatus.SPREADING,
            RumorStatus.WIDESPREAD,
            RumorStatus.FADING,
            RumorStatus.FORGOTTEN
        ]
        
        min_index = status_order.index(min_status)
        
        rumors = []
        for rumor in self.rumors.values():
            if rumor.origin_location == location:
                if status_order.index(rumor.status) <= min_index:
                    rumors.append(rumor)
        
        return rumors
    
    def tick(self):
        """系统心跳"""
        current_time = time.time()
        
        # 衰减所有传闻
        for rumor in self.rumors.values():
            rumor.decay(current_time)
        
        # 清理被遗忘的传闻
        forgotten = [
            rid for rid, rumor in self.rumors.items()
            if rumor.status == RumorStatus.FORGOTTEN
        ]
        for rid in forgotten:
            del self.rumors[rid]
        
        # 清理NPC知识中的无效引用
        for npc_id in self.npc_knowledge:
            self.npc_knowledge[npc_id] = {
                rid for rid in self.npc_knowledge[npc_id]
                if rid in self.rumors
            }
    
    def get_hot_rumors(self, limit: int = 5) -> list[Rumor]:
        """获取最热门的传闻"""
        sorted_rumors = sorted(
            self.rumors.values(),
            key=lambda r: r.spread_count,
            reverse=True
        )
        return sorted_rumors[:limit]
    
    def get_statistics(self) -> dict:
        """获取统计信息"""
        total = len(self.rumors)
        
        by_type = {}
        by_status = {}
        
        for rumor in self.rumors.values():
            t = rumor.rumor_type.value
            s = rumor.status.value
            
            by_type[t] = by_type.get(t, 0) + 1
            by_status[s] = by_status.get(s, 0) + 1
        
        total_known = sum(len(k) for k in self.npc_knowledge.values())
        avg_spread = sum(r.spread_count for r in self.rumors.values()) / total if total > 0 else 0
        
        return {
            "total_rumors": total,
            "by_type": by_type,
            "by_status": by_status,
            "total_knowledge_instances": total_known,
            "average_spread": round(avg_spread, 1),
            "hot_topics": [r.content[:30] + "..." for r in self.get_hot_rumors(3)]
        }
