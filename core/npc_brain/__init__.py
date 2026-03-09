# -*- coding: utf-8 -*-
"""
NPC大脑系统

实现基于认知架构的NPC智能系统，包括：
- 认知系统：信念、目标、推理
- 情感系统：情绪、心情、性格影响
- 记忆系统：工作记忆、长期记忆检索
- 决策系统：规划、行动选择

使用示例:
    from core.npc_brain import NPCBrain
    
    brain = NPCBrain(npc, llm_client)
    action = await brain.think(world_context)
"""

from .brain import NPCBrain
from .cognition import Belief, Goal, Thought
from .emotion import EmotionalState, Emotion
from .memory_reasoning import MemoryReasoning

__all__ = [
    "NPCBrain",
    "Belief",
    "Goal",
    "Thought",
    "EmotionalState",
    "Emotion",
    "MemoryReasoning",
]
