# -*- coding: utf-8 -*-
"""
综武MUD核心模块
"""

__version__ = "2.0.0"
__author__ = "综武MUD开发团队"

# 导出主要类
from .combat import CombatAction, CombatManager
from .commands import Command, CommandParser
from .npc import NPC, NPCManager
from .player import Player, PlayerState
from .world import Location, LocationType, World

__all__ = [
    "Player",
    "PlayerState",
    "World",
    "Location",
    "LocationType",
    "NPC",
    "NPCManager",
    "CombatManager",
    "CombatAction",
    "CommandParser",
    "Command",
]
