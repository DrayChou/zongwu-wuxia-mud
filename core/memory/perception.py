# -*- coding: utf-8 -*-
"""
感知系统 - 实现记忆的物理隔离
NPC只能感知范围内的事件
"""
import logging
import math
from dataclasses import dataclass
from enum import Enum

from .base import GameEvent, PerceivedEvent, PerceptionLevel

logger = logging.getLogger("memory.perception")


class NPCState(Enum):
    """NPC状态"""

    IDLE = "空闲"
    MOVING = "移动中"
    WORKING = "工作中"
    SLEEPING = "睡觉"
    DEAD = "死亡"
    COMBAT = "战斗中"


@dataclass
class Position:
    """位置坐标"""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def distance_to(self, other: "Position") -> float:
        """计算到另一位置的距离"""
        return math.sqrt(
            (self.x - other.x) ** 2 + (self.y - other.y) ** 2 + (self.z - other.z) ** 2
        )


class PerceptionSystem:
    """感知系统 - 决定NPC能否感知到事件"""

    # 感知范围配置（米）
    PERCEPTION_RANGES = {
        "visual": 50,  # 视觉范围
        "auditory": 30,  # 听觉范围
        "olfactory": 10,  # 嗅觉范围
    }

    # 注意力阈值
    ATTENTION_THRESHOLDS = {
        "combat": 0.9,  # 战斗总是引起注意
        "death": 1.0,  # 死亡事件最高优先级
        "theft": 0.7,
        "greeting": 0.2,
        "normal": 0.3,
    }

    def __init__(self, perception_range: int = 50):
        """
        初始化感知系统

        Args:
            perception_range: 默认感知范围（米）
        """
        self.perception_range = perception_range
        self.attention_threshold = 0.3

    def can_perceive(
        self, npc_position: Position, npc_state: NPCState, npc_location: str, event: GameEvent
    ) -> tuple[bool, PerceptionLevel, float]:
        """
        判断NPC是否能感知到事件

        Returns:
            Tuple[bool, PerceptionLevel, float]: (能否感知, 感知级别, 置信度)
        """
        # 1. 状态检查
        if npc_state in [NPCState.SLEEPING, NPCState.DEAD]:
            return False, PerceptionLevel.RUMOR, 0.0

        # 2. 地点检查（简化版：同地点视为可见）
        if event.location != npc_location:
            # 跨地点需要传播机制
            return False, PerceptionLevel.RUMOR, 0.0

        # 3. 距离检查
        distance = 0.0  # 默认零距离（同地点）
        if event.position:
            distance = npc_position.distance_to(Position(*event.position))
            if distance > self.perception_range:
                return False, PerceptionLevel.HEARSAY, 0.0

        # 4. 注意力检查
        event_priority = self._get_event_priority(event)
        if event_priority < self.attention_threshold:
            return False, PerceptionLevel.HEARSAY, 0.3

        # 5. 确定感知级别（基于距离）
        if event.position is None:
            # 无位置信息的事件，默认为直接感知（同地点）
            level = PerceptionLevel.DIRECT
            confidence = 1.0
        elif distance < self.perception_range * 0.3:
            level = PerceptionLevel.DIRECT
            confidence = 1.0
        elif distance < self.perception_range * 0.7:
            level = PerceptionLevel.WITNESS
            confidence = 0.8
        else:
            level = PerceptionLevel.HEARSAY
            confidence = 0.5

        return True, level, confidence

    def _get_event_priority(self, event: GameEvent) -> float:
        """获取事件优先级"""
        # 从事件类型映射
        priority = self.ATTENTION_THRESHOLDS.get(event.event_type, 0.3)

        # 根据参与者调整
        if len(event.participants) > 2:
            priority += 0.1  # 多人事件更引人注意

        return min(priority, 1.0)

    def apply_cognitive_noise(
        self,
        event: GameEvent,
        npc_personality: dict[str, int],
        perception_level: PerceptionLevel,
        confidence: float,
    ) -> PerceivedEvent:
        """
        应用认知扭曲 - 模拟"不可靠叙述者"

        扭曲类型：
        - 距离远：细节丢失
        - 注意力低：部分内容遗忘
        - 性格影响：正义NPC看到"打斗"，邪恶NPC看到"机会"
        """
        base_description = event.description

        # 距离扭曲：远距离丢失细节
        if perception_level == PerceptionLevel.WITNESS:
            base_description = self._blur_details(base_description)
        elif perception_level == PerceptionLevel.HEARSAY:
            base_description = self._severely_distort(base_description)

        # 性格扭曲
        base_description = self._apply_personality_distortion(
            base_description, event, npc_personality
        )

        # 可信度修正
        final_confidence = confidence * (0.5 + npc_personality.get("智慧", 50) / 200)

        return PerceivedEvent(
            original_event=event,
            perceived_description=base_description,
            confidence=final_confidence,
            distortion_type=perception_level.name,
        )

    def _blur_details(self, description: str) -> str:
        """模糊细节"""
        # 简化描述，去掉具体细节
        import re

        # 去掉具体数字
        description = re.sub(r"\d+", "几", description)
        # 简化修饰词
        description = description.replace("狠狠地", "").replace("轻轻地", "")
        return description

    def _severely_distort(self, description: str) -> str:
        """严重扭曲（多次传播后）"""
        # 只保留核心动作
        parts = description.split("，")
        if len(parts) > 1:
            return parts[0] + "...（详情不详）"
        return description

    def _apply_personality_distortion(
        self, description: str, event: GameEvent, personality: dict[str, int]
    ) -> str:
        """应用性格扭曲"""
        righteous = personality.get("正义", 50)
        brave = personality.get("勇敢", 50)
        greedy = personality.get("贪婪", 50)

        # 战斗事件的性格解读
        if event.event_type == "combat" or "打" in description:
            if righteous > 70:
                description += "（感觉需要制止这恶行）"
            elif brave > 70:
                description += "（跃跃欲试想要介入）"
            elif greedy > 70 and "宝物" in description:
                description += "（暗中观察，寻找机会）"

        # 财物相关
        if "钱" in description or "宝" in description:
            if greedy > 70:
                description += "（心生贪念）"
            elif righteous > 70:
                description += "（提醒自己要廉洁）"

        return description

    def filter_perceivable_events(
        self,
        npc_position: Position,
        npc_state: NPCState,
        npc_location: str,
        events: list[GameEvent],
    ) -> list[tuple[GameEvent, PerceptionLevel, float]]:
        """批量筛选可感知事件"""
        results = []
        for event in events:
            can_perceive, level, confidence = self.can_perceive(
                npc_position, npc_state, npc_location, event
            )
            if can_perceive:
                results.append((event, level, confidence))
        return results


class PerceptionManager:
    """感知管理器 - 统一处理所有NPC的感知"""

    def __init__(self):
        self.perception_system = PerceptionSystem()
        self.event_queue: list[GameEvent] = []
        self.npc_positions: dict[str, Position] = {}
        self.npc_states: dict[str, NPCState] = {}

    def register_npc(self, npc_id: str, position: Position, state: NPCState = NPCState.IDLE):
        """注册NPC位置"""
        self.npc_positions[npc_id] = position
        self.npc_states[npc_id] = state

    def update_npc_position(self, npc_id: str, position: Position):
        """更新NPC位置"""
        self.npc_positions[npc_id] = position

    def update_npc_state(self, npc_id: str, state: NPCState):
        """更新NPC状态"""
        self.npc_states[npc_id] = state

    def publish_event(self, event: GameEvent):
        """发布事件到系统"""
        self.event_queue.append(event)

    def get_perceived_events(
        self, npc_id: str, npc_location: str, npc_personality: dict[str, int]
    ) -> list[PerceivedEvent]:
        """
        获取NPC感知到的事件（处理后）

        Returns:
            List[PerceivedEvent]: 感知后的事件列表
        """
        position = self.npc_positions.get(npc_id, Position())
        state = self.npc_states.get(npc_id, NPCState.IDLE)

        # 筛选可感知事件
        perceivable = self.perception_system.filter_perceivable_events(
            position, state, npc_location, self.event_queue
        )

        # 应用认知扭曲
        results = []
        for event, level, confidence in perceivable:
            perceived = self.perception_system.apply_cognitive_noise(
                event, npc_personality, level, confidence
            )
            results.append(perceived)

        return results

    def clear_old_events(self, max_age_seconds: float = 3600):
        """清理旧事件"""
        from datetime import datetime, timedelta

        cutoff = datetime.now() - timedelta(seconds=max_age_seconds)
        self.event_queue = [e for e in self.event_queue if e.timestamp > cutoff]
