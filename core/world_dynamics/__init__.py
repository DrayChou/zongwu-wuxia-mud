# -*- coding: utf-8 -*-
"""
世界动态系统

AI Game Master、势力动态、江湖传闻
"""

from .ai_gm import AIGameMaster, WorldState, WorldMetrics
from .faction_dynamics import FactionDynamics, Faction, FactionRelation
from .rumor_system import RumorSystem, Rumor

__all__ = [
    "AIGameMaster",
    "WorldState",
    "WorldMetrics",
    "FactionDynamics",
    "Faction",
    "FactionRelation",
    "RumorSystem",
    "Rumor",
]
