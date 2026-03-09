# -*- coding: utf-8 -*-
"""
动态叙事系统

AI驱动的任务和剧情生成：
- 个性化任务生成
- 动态剧情分支
- 故事润色
- 世界事件生成

使用示例:
    from core.narrative import QuestGenerator
    
    generator = QuestGenerator(llm_client)
    quest = await generator.generate_personal_quest(player, world_context)
"""

from .quest_generator import QuestGenerator, GeneratedQuest
from .storyteller import Storyteller
from .world_events import WorldEventGenerator

__all__ = [
    "QuestGenerator",
    "GeneratedQuest",
    "Storyteller",
    "WorldEventGenerator",
]
