# -*- coding: utf-8 -*-
"""
记忆系统基础类型定义
"""
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any


class MemoryType(Enum):
    """记忆类型"""

    DIALOGUE = "对话"  # 与玩家或其他NPC的对话
    OBSERVATION = "观察"  # 观察到的事件
    RELATIONSHIP = "关系"  # 对某人的印象
    KNOWLEDGE = "知识"  # 学到的信息
    GOSSIP = "八卦"  # 道听途说
    INSIGHT = "洞察"  # 反思得出的结论
    SUMMARY = "摘要"  # 阶段性总结


class PerceptionLevel(Enum):
    """感知级别"""

    DIRECT = auto()  # 直接感知（亲身经历）
    WITNESS = auto()  # 目击（在场但非主角）
    HEARSAY = auto()  # 听说（八卦传播）
    RUMOR = auto()  # 传闻（多次传播后）


@dataclass
class MemoryEntry:
    """记忆条目 - 统一存储格式"""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content: str = ""  # 记忆内容
    memory_type: MemoryType = MemoryType.OBSERVATION
    embedding: list[float] | None = None  # 向量嵌入

    # 元数据
    timestamp: datetime = field(default_factory=datetime.now)
    game_time: str | None = None  # 游戏内时间
    location: str | None = None  # 发生地点
    importance: float = 0.5  # 重要性 0-1
    emotional_tags: list[str] = field(default_factory=list)

    # 感知信息
    perception_level: PerceptionLevel = PerceptionLevel.DIRECT
    confidence: float = 1.0  # 可信度（受距离/传播影响）

    # 关联
    related_memories: list[str] = field(default_factory=list)
    source: str | None = None  # 来源（谁告诉的）
    is_gossip: bool = False  # 是否道听途说

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "content": self.content,
            "memory_type": self.memory_type.value,
            "timestamp": self.timestamp.isoformat(),
            "game_time": self.game_time,
            "location": self.location,
            "importance": self.importance,
            "emotional_tags": self.emotional_tags,
            "perception_level": self.perception_level.name,
            "confidence": self.confidence,
            "related_memories": self.related_memories,
            "source": self.source,
            "is_gossip": self.is_gossip,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MemoryEntry":
        """从字典创建"""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            content=data.get("content", ""),
            memory_type=MemoryType(data.get("memory_type", "观察")),
            timestamp=datetime.fromisoformat(data.get("timestamp", datetime.now().isoformat())),
            game_time=data.get("game_time"),
            location=data.get("location"),
            importance=data.get("importance", 0.5),
            emotional_tags=data.get("emotional_tags", []),
            perception_level=PerceptionLevel[data.get("perception_level", "DIRECT")],
            confidence=data.get("confidence", 1.0),
            related_memories=data.get("related_memories", []),
            source=data.get("source"),
            is_gossip=data.get("is_gossip", False),
        )


@dataclass
class GameEvent:
    """游戏事件 - 可被NPC感知"""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = ""  # 事件类型
    description: str = ""  # 事件描述
    location: str | None = None  # 发生地点
    position: tuple | None = None  # 精确坐标

    # 参与者和优先级
    participants: list[str] = field(default_factory=list)
    priority: float = 0.5  # 事件优先级 0-1

    # 时间信息
    timestamp: datetime = field(default_factory=datetime.now)
    game_time: str | None = None

    def to_memory_entry(self, observer_id: str) -> MemoryEntry:
        """转换为记忆条目"""
        return MemoryEntry(
            content=self.description,
            memory_type=MemoryType.OBSERVATION,
            location=self.location,
            game_time=self.game_time,
            importance=self.priority,
            source=observer_id if observer_id in self.participants else None,
        )


@dataclass
class PerceivedEvent:
    """感知后的事件 - 包含认知扭曲"""

    original_event: GameEvent
    perceived_description: str
    confidence: float = 1.0  # 感知可信度
    distortion_type: str | None = None  # 扭曲类型


# 类型别名
MemoryFilter = Callable[[MemoryEntry], bool]
MemoryScoreFunc = Callable[[MemoryEntry, str, datetime], float]
