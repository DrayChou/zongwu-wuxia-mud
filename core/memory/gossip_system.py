# -*- coding: utf-8 -*-
"""
八卦传播系统 - 信息在NPC网络中自然传播
"""
import logging
import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from .base import MemoryEntry, MemoryType, PerceptionLevel

logger = logging.getLogger("memory.gossip")


@dataclass
class GossipEvent:
    """八卦事件"""

    id: str
    content: str
    original_source: str  # 原始信息源
    current_source: str  # 当前传播者
    target: str  # 接收者
    importance: float
    hop_count: int = 0  # 传播跳数
    timestamp: datetime = datetime.now()


class GossipSystem:
    """八卦传播系统"""

    # 传播衰减系数
    DECAY_FACTOR = 0.8  # 每传播一次重要性衰减
    MAX_HOPS = 5  # 最大传播跳数
    GOSSIP_COOLDOWN = 300  # 八卦冷却时间（秒）

    def __init__(self, world):
        """
        初始化八卦系统

        Args:
            world: 游戏世界对象，用于获取NPC和地点信息
        """
        self.world = world
        self.gossip_queue: list[GossipEvent] = []
        self.last_gossip_time: dict[tuple[str, str], datetime] = {}  # (source, target) -> time
        self.spread_history: dict[str, set[str]] = {}  # 记录谁告诉过谁什么

    def try_spread_gossip(self, source_npc, target_npc) -> GossipEvent | None:
        """
        尝试在两个NPC之间传播八卦

        Args:
            source_npc: 信息源NPC
            target_npc: 目标NPC

        Returns:
            Optional[GossipEvent]: 如果传播成功返回事件，否则None
        """
        # 检查条件
        if not self._can_gossip(source_npc, target_npc):
            return None

        # 选择要分享的记忆
        memory = self._select_gossip_memory(source_npc, target_npc)
        if not memory:
            return None

        # 执行传播
        return self._spread_gossip(source_npc, target_npc, memory)

    def _can_gossip(self, source, target) -> bool:
        """检查是否可以八卦"""
        # 1. 必须在同一地点
        if source.current_location != target.current_location:
            return False

        # 2. 必须都处于空闲状态
        if hasattr(source, "state") and hasattr(target, "state"):
            from .perception import NPCState

            if source.state not in [NPCState.IDLE, NPCState.WORKING]:
                return False
            if target.state not in [NPCState.IDLE, NPCState.WORKING]:
                return False

        # 3. 检查冷却时间
        key = (source.id, target.id)
        last_time = self.last_gossip_time.get(key)
        if last_time and datetime.now() - last_time < timedelta(seconds=self.GOSSIP_COOLDOWN):
            return False

        # 4. 社交意愿检查
        social_source = source.personality.get("社交", 50) if hasattr(source, "personality") else 50
        social_target = target.personality.get("社交", 50) if hasattr(target, "personality") else 50

        # 双方都需要有一定社交意愿
        if social_source < 30 or social_target < 30:
            return False

        # 高社交NPC更可能八卦
        gossip_chance = (social_source + social_target) / 200
        return not random.random() > gossip_chance

    def _select_gossip_memory(self, source, target) -> MemoryEntry | None:
        """选择适合八卦的记忆"""
        if not hasattr(source, "memory_store"):
            return None

        # 获取近期记忆
        recent_memories = source.memory_store.get_recent(20)

        # 筛选候选记忆
        candidates = []
        for memory in recent_memories:
            # 重要性要足够高
            if memory.importance < 0.5:
                continue

            # 避免循环传播（不要告诉target他从别人那里听来的事）
            if memory.is_gossip and memory.source == target.name:
                continue

            # 避免重复分享同一条记忆
            if self._already_shared(source.id, target.id, memory.id):
                continue

            candidates.append(memory)

        if not candidates:
            return None

        # 按重要性加权随机选择
        weights = [m.importance for m in candidates]
        return random.choices(candidates, weights=weights, k=1)[0]

    def _already_shared(self, source_id: str, target_id: str, memory_id: str) -> bool:
        """检查是否已经分享过这条记忆"""
        key = f"{source_id}:{target_id}"
        if key not in self.spread_history:
            self.spread_history[key] = set()
        return memory_id in self.spread_history[key]

    def _spread_gossip(self, source, target, memory: MemoryEntry) -> GossipEvent:
        """执行八卦传播"""
        # 信息衰减
        decayed_importance = memory.importance * (
            self.DECAY_FACTOR**memory.hop_count
            if hasattr(memory, "hop_count")
            else self.DECAY_FACTOR
        )

        # 应用八卦扭曲（添油加醋）
        distorted_content = self._apply_gossip_distortion(memory.content, source, target)

        # 创建新记忆
        gossip_memory = MemoryEntry(
            content=f"听{source.name}说：{distorted_content}",
            memory_type=MemoryType.GOSSIP,
            importance=decayed_importance,
            perception_level=PerceptionLevel.HEARSAY,
            is_gossip=True,
            source=source.name,
            location=target.current_location,
        )

        # 添加到目标的记忆库
        if hasattr(target, "memory_store"):
            target.memory_store.add_memory(gossip_memory)

        # 记录传播历史
        key = f"{source.id}:{target.id}"
        self.spread_history[key].add(memory.id)
        self.last_gossip_time[(source.id, target.id)] = datetime.now()

        # 更新关系（分享秘密增进关系）
        relationship_delta = 2 if memory.importance > 0.8 else 1
        if hasattr(target, "update_relationship"):
            target.update_relationship(source.name, relationship_delta)

        logger.debug(f"八卦传播: {source.name} -> {target.name}: {distorted_content[:30]}...")

        return GossipEvent(
            id=gossip_memory.id,
            content=distorted_content,
            original_source=memory.source or source.name,
            current_source=source.name,
            target=target.name,
            importance=decayed_importance,
            hop_count=getattr(memory, "hop_count", 0) + 1,
        )

    def _apply_gossip_distortion(self, content: str, source, target) -> str:
        """应用八卦扭曲（模拟传话失真）"""
        # 根据传播跳数增加扭曲
        hop_count = getattr(source, "gossip_hop_count", 0)

        # 轻微扭曲：省略细节
        if hop_count >= 1:
            # 去掉具体数字
            import re

            content = re.sub(r"\d+", "几", content)

        # 中度扭曲：改变措辞
        if hop_count >= 2:
            replacements = {
                "打了一拳": "出手伤人",
                "小声说": "大声宣布",
                "悄悄": "明目张胆",
            }
            for old, new in replacements.items():
                content = content.replace(old, new)

        # 严重扭曲：面目全非
        if hop_count >= 3:
            # 只保留核心动作
            parts = content.split("，")
            if len(parts) > 2:
                content = parts[0] + "..." + parts[-1]

        # 性格扭曲：添加主观解读
        righteous = source.personality.get("正义", 50) if hasattr(source, "personality") else 50
        if "偷" in content and righteous > 70:
            content += "（真是道德败坏）"
        elif "宝" in content and source.personality.get("贪婪", 50) > 70:
            content += "（要是能得到就好了）"

        return content

    def simulate_world_gossip(self, npcs: list, tick_interval: int = 3600):
        """
        模拟世界范围的八卦传播

        Args:
            npcs: 所有NPC列表
            tick_interval: 检查间隔（秒）
        """
        # 按地点分组
        location_groups: dict[str, list] = {}
        for npc in npcs:
            loc = npc.current_location
            if loc not in location_groups:
                location_groups[loc] = []
            location_groups[loc].append(npc)

        # 在每个地点内尝试传播
        for _location, location_npcs in location_groups.items():
            if len(location_npcs) < 2:
                continue

            # 随机配对尝试八卦
            random.shuffle(location_npcs)
            for i in range(0, len(location_npcs) - 1, 2):
                source = location_npcs[i]
                target = location_npcs[i + 1]
                self.try_spread_gossip(source, target)

    def get_gossip_network(self, npc_id: str, depth: int = 2) -> dict:
        """
        获取NPC的八卦网络

        Returns:
            Dict: 八卦网络结构
        """
        network = {
            "npc_id": npc_id,
            "heard_from": [],
            "told_to": [],
        }

        for key, _memories in self.spread_history.items():
            source, target = key.split(":")
            if source == npc_id:
                network["told_to"].append(target)
            if target == npc_id:
                network["heard_from"].append(source)

        return network
