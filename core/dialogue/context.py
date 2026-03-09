# -*- coding: utf-8 -*-
"""
对话上下文管理模块

维护对话历史和上下文信息
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from collections import deque


@dataclass
class DialogueTurn:
    """
    对话回合
    
    记录一轮对话的信息
    """
    speaker: str                    # 说话者
    content: str                    # 内容
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    intent: str = ""                # 意图（如果是玩家）
    emotion: str = ""               # 情绪（如果是NPC）
    
    def format(self) -> str:
        """格式化输出"""
        return f"{self.speaker}: {self.content}"


@dataclass
class DialogueContext:
    """
    对话上下文
    
    维护对话的完整上下文
    """
    npc_id: str
    player_name: str
    turns: deque[DialogueTurn] = field(default_factory=lambda: deque(maxlen=20))
    start_time: float = field(default_factory=lambda: datetime.now().timestamp())
    topics_discussed: set[str] = field(default_factory=set)
    player_goals: list[str] = field(default_factory=list)
    relationship_change: float = 0.0    # 关系值变化累积
    
    def add_turn(self, speaker: str, content: str, **kwargs):
        """
        添加对话回合
        
        Args:
            speaker: 说话者
            content: 内容
            **kwargs: 额外信息
        """
        turn = DialogueTurn(
            speaker=speaker,
            content=content,
            intent=kwargs.get("intent", ""),
            emotion=kwargs.get("emotion", "")
        )
        self.turns.append(turn)
    
    def get_recent(self, n: int = 5) -> list[DialogueTurn]:
        """
        获取最近的n轮对话
        
        Args:
            n: 数量
            
        Returns:
            对话回合列表
        """
        return list(self.turns)[-n:]
    
    def get_summary(self) -> str:
        """
        获取对话摘要
        
        Returns:
            摘要字符串
        """
        if not self.turns:
            return "对话刚开始"
        
        lines = ["【对话历史】"]
        for turn in list(self.turns)[-5:]:
            lines.append(turn.format())
        
        return "\n".join(lines)
    
    def get_player_turns(self) -> list[DialogueTurn]:
        """获取玩家说的所有内容"""
        return [t for t in self.turns if t.speaker == self.player_name]
    
    def get_npc_turns(self) -> list[DialogueTurn]:
        """获取NPC说的所有内容"""
        return [t for t in self.turns if t.speaker != self.player_name]
    
    def update_relationship(self, delta: float):
        """
        更新关系值
        
        Args:
            delta: 变化量
        """
        self.relationship_change += delta
    
    def add_topic(self, topic: str):
        """
        添加讨论过的话题
        
        Args:
            topic: 话题
        """
        self.topics_discussed.add(topic)
    
    def has_discussed(self, topic: str) -> bool:
        """
        检查是否讨论过某个话题
        
        Args:
            topic: 话题
            
        Returns:
            是否讨论过
        """
        return topic in self.topics_discussed
    
    def get_duration(self) -> float:
        """
        获取对话持续时间（秒）
        
        Returns:
            持续时间
        """
        from time import time
        return time() - self.start_time
    
    def is_stale(self, timeout: float = 300) -> bool:
        """
        检查对话是否超时
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            是否超时
        """
        return self.get_duration() > timeout
    
    def reset(self):
        """重置对话上下文"""
        self.turns.clear()
        self.topics_discussed.clear()
        self.player_goals.clear()
        self.relationship_change = 0.0
        self.start_time = datetime.now().timestamp()


class DialogueContextManager:
    """
    对话上下文管理器
    
    管理多个对话上下文
    """
    
    def __init__(self, max_contexts: int = 100):
        """
        Args:
            max_contexts: 最大上下文数量
        """
        self.contexts: dict[str, DialogueContext] = {}
        self.max_contexts = max_contexts
    
    def get_context(
        self,
        npc_id: str,
        player_name: str
    ) -> DialogueContext:
        """
        获取对话上下文（如果不存在则创建）
        
        Args:
            npc_id: NPC ID
            player_name: 玩家名称
            
        Returns:
            对话上下文
        """
        key = f"{npc_id}:{player_name}"
        
        if key not in self.contexts:
            # 检查是否超过限制
            if len(self.contexts) >= self.max_contexts:
                # 移除最旧的上下文
                oldest_key = min(
                    self.contexts.keys(),
                    key=lambda k: self.contexts[k].start_time
                )
                del self.contexts[oldest_key]
            
            self.contexts[key] = DialogueContext(
                npc_id=npc_id,
                player_name=player_name
            )
        
        return self.contexts[key]
    
    def remove_context(self, npc_id: str, player_name: str):
        """
        移除对话上下文
        
        Args:
            npc_id: NPC ID
            player_name: 玩家名称
        """
        key = f"{npc_id}:{player_name}"
        if key in self.contexts:
            del self.contexts[key]
    
    def cleanup_stale(self, timeout: float = 300):
        """
        清理超时的对话上下文
        
        Args:
            timeout: 超时时间（秒）
        """
        stale_keys = [
            key for key, ctx in self.contexts.items()
            if ctx.is_stale(timeout)
        ]
        
        for key in stale_keys:
            del self.contexts[key]
    
    def get_stats(self) -> dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "total_contexts": len(self.contexts),
            "max_contexts": self.max_contexts,
            "active_dialogues": [
                {
                    "key": key,
                    "turns": len(ctx.turns),
                    "duration": ctx.get_duration()
                }
                for key, ctx in self.contexts.items()
            ]
        }
