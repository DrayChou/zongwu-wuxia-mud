# -*- coding: utf-8 -*-
"""
智能对话系统

实现基于LLM的深度对话能力：
- 意图识别：理解玩家真实意图
- 上下文管理：维护对话历史
- 情感感知：根据NPC情绪调整回复
- 记忆检索：关联相关记忆

使用示例:
    from core.dialogue import DialogueEngine
    
    engine = DialogueEngine(llm_client)
    response = await engine.dialogue(npc, player, "你好", history)
"""

from .engine import DialogueEngine, DialogueResponse
from .intent import IntentRecognizer, IntentAnalysis
from .context import DialogueContext, DialogueTurn

__all__ = [
    "DialogueEngine",
    "DialogueResponse",
    "IntentRecognizer",
    "IntentAnalysis",
    "DialogueContext",
    "DialogueTurn",
]
