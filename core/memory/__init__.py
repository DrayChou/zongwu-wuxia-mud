# -*- coding: utf-8 -*-
"""
综武MUD 记忆系统 v2.0
基于认知架构的沉浸式NPC记忆系统

核心模块:
- base: 基础类型定义
- vector_store: 向量存储（语义检索）
- perception: 感知系统（记忆隔离）
- gossip_system: 八卦传播
- reflection: 反思与摘要
- memory_manager: 统一入口

使用方法:
    from core.memory import MemoryManager, WorldMemoryManager

    # 单个NPC
    manager = MemoryManager(npc_id="npc_001")
    memory = MemoryEntry(content="玩家向我道谢", memory_type=MemoryType.DIALOGUE)
    manager.add_memory(memory)

    # 检索相关记忆
    related = manager.retrieve_memories("玩家", top_k=5)

    # 整个世界
    world_memory = WorldMemoryManager()
    world_memory.register_npc("npc_001")
    world_memory.broadcast_event(event, all_npcs)
"""

from .base import (
    GameEvent,
    MemoryEntry,
    MemoryFilter,
    MemoryScoreFunc,
    MemoryType,
    PerceivedEvent,
    PerceptionLevel,
)
from .embeddings import (
    configure_provider,
    create_embedding_function,
    generate_embedding,
    get_active_provider,
    get_embedding_dimension,
    get_provider_config,
    get_status,
    init_config,
    list_models,
    preload,
)
from .gossip_system import GossipEvent, GossipSystem
from .memory_manager import MemoryManager, WorldMemoryManager
from .perception import (
    NPCState,
    PerceptionManager,
    PerceptionSystem,
    Position,
)
from .reflection import (
    Insight,
    MemoryCompression,
    NPCProfile,
    ReflectionSystem,
)
from .vector_store import VectorStore, VectorStoreError

__version__ = "2.0.0"
__all__ = [
    # 基础类型
    "MemoryEntry",
    "MemoryType",
    "GameEvent",
    "PerceivedEvent",
    "PerceptionLevel",
    "MemoryFilter",
    "MemoryScoreFunc",
    # 嵌入模型
    "generate_embedding",
    "create_embedding_function",
    "get_embedding_dimension",
    "get_active_provider",
    "get_provider_config",
    "get_status",
    "configure_provider",
    "init_config",
    "list_models",
    "preload",
    # 向量存储
    "VectorStore",
    "VectorStoreError",
    # 感知系统
    "PerceptionSystem",
    "PerceptionManager",
    "NPCState",
    "Position",
    # 八卦系统
    "GossipSystem",
    "GossipEvent",
    # 反思系统
    "ReflectionSystem",
    "MemoryCompression",
    "Insight",
    "NPCProfile",
    # 管理器
    "MemoryManager",
    "WorldMemoryManager",
]
