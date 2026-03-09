# -*- coding: utf-8 -*-
"""
记忆管理器 - 记忆系统的统一入口
整合向量存储、感知系统、八卦传播和反思系统
"""
import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from .base import GameEvent, MemoryEntry, MemoryType, PerceptionLevel
from .embeddings import create_embedding_function, get_embedding_dimension
from .gossip_system import GossipSystem
from .perception import NPCState, PerceptionManager, PerceptionSystem
from .reflection import MemoryCompression, ReflectionSystem
from .vector_store import VectorStore

logger = logging.getLogger("memory.manager")


class MemoryManager:
    """记忆管理器 - NPC记忆系统的统一接口"""

    def __init__(
        self,
        npc_id: str,
        data_path: str = "./data",
        embedding_dim: int = 768,  # 默认使用 Ollama nomic-embed-text 维度
        llm_client: Any | None = None,
    ):
        """
        初始化记忆管理器

        Args:
            npc_id: NPC唯一标识
            data_path: 数据存储路径
            embedding_dim: 嵌入向量维度
            llm_client: LLM客户端（可选）
        """
        self.npc_id = npc_id
        self.data_path = Path(data_path)

        # 自动检测嵌入维度
        actual_dim = embedding_dim
        try:
            detected_dim = get_embedding_dimension()
            if detected_dim:
                actual_dim = detected_dim
                logger.info(f"检测到嵌入模型维度: {actual_dim}")
        except Exception:
            pass

        # 初始化各子系统
        db_path = self.data_path / f"npc_memory/{npc_id}_vec.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)

        self.vector_store = VectorStore(str(db_path), actual_dim)
        self.perception_system = PerceptionSystem()
        self.reflection_system = None  # 需要npc对象初始化
        self.llm_client = llm_client

        # 自动配置嵌入函数
        self._setup_embedding_function()

        # 统计数据
        self.stats = {"memories_added": 0, "memories_retrieved": 0, "last_reflection": None}

        logger.info(f"记忆管理器初始化完成: {npc_id} (嵌入维度: {actual_dim})")

    def set_embedding_function(self, func: Callable[[str], list[float]]):
        """设置嵌入生成函数"""
        self.vector_store.set_embedding_function(func)

    def _setup_embedding_function(self):
        """自动配置嵌入函数（按优先级：Ollama -> OpenAI API -> 哈希回退）"""
        try:
            from .embeddings import get_active_provider

            embed_func = create_embedding_function()
            self.vector_store.set_embedding_function(embed_func)
            provider = get_active_provider()
            logger.debug(f"{self.npc_id}: 已配置 {provider} 嵌入")
        except Exception as e:
            logger.warning(f"{self.npc_id}: 配置嵌入模型失败，将使用哈希回退: {e}")

    def initialize_reflection(self, npc):
        """初始化反思系统（需要完整的npc对象）"""
        self.reflection_system = ReflectionSystem(npc, self.llm_client)

    # ========== 核心API ==========

    def perceive_event(
        self,
        event: GameEvent,
        npc_position: tuple,
        npc_state: NPCState,
        npc_location: str,
        npc_personality: dict[str, int],
    ) -> MemoryEntry | None:
        """
        感知事件并转换为记忆

        Args:
            event: 游戏事件
            npc_position: NPC位置坐标
            npc_state: NPC状态
            npc_location: NPC所在地点
            npc_personality: NPC性格

        Returns:
            Optional[MemoryEntry]: 如果感知成功返回记忆，否则None
        """
        from .perception import Position

        can_perceive, level, confidence = self.perception_system.can_perceive(
            Position(*npc_position) if npc_position else Position(), npc_state, npc_location, event
        )

        if not can_perceive:
            return None

        # 应用认知扭曲
        perceived = self.perception_system.apply_cognitive_noise(
            event, npc_personality, level, confidence
        )

        # 创建记忆条目
        memory = MemoryEntry(
            content=perceived.perceived_description,
            memory_type=MemoryType.OBSERVATION,
            location=event.location,
            game_time=event.game_time,
            importance=event.priority * confidence,
            perception_level=level,
            confidence=confidence,
            is_gossip=(level == PerceptionLevel.HEARSAY),
            source=event.participants[0] if event.participants else None,
        )

        return memory

    def add_memory(self, memory: MemoryEntry) -> bool:
        """
        添加记忆

        Args:
            memory: 记忆条目

        Returns:
            bool: 是否成功
        """
        success = self.vector_store.add_memory(memory)
        if success:
            self.stats["memories_added"] += 1
        return success

    def retrieve_memories(
        self,
        query: str,
        top_k: int = 5,
        memory_type: MemoryType | None = None,
        min_importance: float = 0.0,
    ) -> list[MemoryEntry]:
        """
        检索记忆（语义搜索）

        Args:
            query: 查询文本
            top_k: 返回数量
            memory_type: 筛选类型
            min_importance: 最小重要性

        Returns:
            List[MemoryEntry]: 记忆列表
        """
        results = self.vector_store.search_similar(query, top_k, memory_type, min_importance)
        self.stats["memories_retrieved"] += len(results)
        return [entry for entry, score in results]

    def get_recent_memories(self, limit: int = 10) -> list[MemoryEntry]:
        """获取最近记忆"""
        return self.vector_store.get_recent(limit)

    def get_context_for_llm(
        self, current_topic: str, max_memories: int = 5, max_tokens: int = 1500
    ) -> str:
        """
        获取用于LLM的记忆上下文

        Args:
            current_topic: 当前话题
            max_memories: 最大记忆数
            max_tokens: 最大Token数

        Returns:
            str: 格式化的记忆文本
        """
        # 1. 检索相关记忆
        relevant = self.retrieve_memories(current_topic, max_memories)

        # 2. 如果没有相关记忆，获取最近的
        if not relevant:
            relevant = self.get_recent_memories(max_memories)

        # 3. 压缩为文本
        context = MemoryCompression.compress_memories(relevant, max_tokens)

        return context

    def check_and_reflect(self) -> list | None:
        """
        检查并执行反思

        Returns:
            Optional[List]: 如果执行了反思返回洞察列表
        """
        if not self.reflection_system:
            return None

        if self.reflection_system.should_reflect():
            insights = self.reflection_system.perform_reflection()
            self.stats["last_reflection"] = datetime.now()
            return insights

        return None

    def get_memory_summary(self) -> str:
        """获取记忆摘要"""
        lines = [f"=== {self.npc_id} 的记忆摘要 ==="]

        # 统计数据
        lines.append(f"\n总记忆数: {self.stats['memories_added']}")
        lines.append(f"检索次数: {self.stats['memories_retrieved']}")

        # 最近记忆
        recent = self.get_recent_memories(3)
        if recent:
            lines.append("\n最近记忆:")
            for m in recent:
                lines.append(f"  - [{m.memory_type.value}] {m.content[:40]}...")

        # 反思状态
        if self.reflection_system and self.reflection_system.last_reflection_time:
            lines.append(
                f"\n上次反思: {self.reflection_system.last_reflection_time.strftime('%Y-%m-%d %H:%M')}"
            )

        return "\n".join(lines)

    def close(self):
        """关闭资源"""
        self.vector_store.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    # ==================== 新增方法 ====================

    def get_memory_count(self) -> int:
        """
        获取记忆总数

        Returns:
            int: 记忆数量
        """
        return self.vector_store.count()

    def get_memory_stats(self) -> dict[str, Any]:
        """
        获取记忆统计信息

        Returns:
            Dict: 统计信息
        """
        return self.vector_store.get_stats()

    def batch_add_memories(self, memories: list[MemoryEntry]) -> tuple[int, int]:
        """
        批量添加记忆

        Args:
            memories: 记忆列表

        Returns:
            Tuple[int, int]: (成功数, 失败数)
        """
        return self.vector_store.batch_add(memories)

    def update_memory(self, memory_id: str, memory: MemoryEntry) -> bool:
        """
        更新记忆

        Args:
            memory_id: 记忆ID
            memory: 新记忆内容

        Returns:
            bool: 是否成功
        """
        return self.vector_store.update_memory(memory_id, memory)

    def delete_memory(self, memory_id: str) -> bool:
        """
        删除记忆

        Args:
            memory_id: 记忆ID

        Returns:
            bool: 是否成功
        """
        return self.vector_store.delete_memory(memory_id)

    def cleanup_old_memories(self, days: int = 30) -> int:
        """
        清理旧记忆

        Args:
            days: 保留天数

        Returns:
            int: 删除的记忆数量
        """
        from datetime import timedelta

        cutoff = datetime.now() - timedelta(days=days)
        return self.vector_store.delete_old_memories(cutoff)


class WorldMemoryManager:
    """世界记忆管理器 - 管理所有NPC的记忆系统"""

    def __init__(self, data_path: str = "./data"):
        """
        初始化世界记忆管理器

        Args:
            data_path: 数据存储路径
        """
        self.data_path = Path(data_path)
        self.npc_managers: dict[str, MemoryManager] = {}
        self.perception_manager = PerceptionManager()
        self.gossip_system: GossipSystem | None = None

    def register_npc(self, npc_id: str, llm_client: Any | None = None) -> MemoryManager:
        """
        注册NPC到记忆系统

        Args:
            npc_id: NPC标识
            llm_client: LLM客户端

        Returns:
            MemoryManager: 该NPC的记忆管理器
        """
        if npc_id not in self.npc_managers:
            manager = MemoryManager(npc_id, str(self.data_path), llm_client=llm_client)
            self.npc_managers[npc_id] = manager
            logger.info(f"NPC注册到记忆系统: {npc_id}")
        return self.npc_managers[npc_id]

    def get_manager(self, npc_id: str) -> MemoryManager | None:
        """获取NPC的记忆管理器"""
        return self.npc_managers.get(npc_id)

    def initialize_gossip(self, world):
        """初始化八卦系统"""
        self.gossip_system = GossipSystem(world)
        logger.info("八卦系统初始化完成")

    def simulate_gossip_tick(self, npcs: list):
        """执行一轮八卦传播"""
        if self.gossip_system:
            self.gossip_system.simulate_world_gossip(npcs)

    def broadcast_event(self, event: GameEvent, npcs: list):
        """
        广播事件到所有相关NPC

        Args:
            event: 游戏事件
            npcs: 所有NPC列表
        """
        self.perception_manager.publish_event(event)

        for npc in npcs:
            if not hasattr(npc, "id"):
                continue

            manager = self.get_manager(npc.id)
            if not manager:
                continue

            # 获取NPC状态
            position = getattr(npc, "position", (0, 0, 0))
            state = getattr(npc, "state", NPCState.IDLE)
            location = getattr(npc, "current_location", "")
            personality = getattr(npc, "personality", {})

            # 尝试感知
            memory = manager.perceive_event(event, position, state, location, personality)

            if memory:
                manager.add_memory(memory)
                logger.debug(f"{npc.name} 感知到事件: {memory.content[:30]}...")

    def get_global_stats(self) -> dict:
        """获取全局统计"""
        total_memories = sum(m.stats["memories_added"] for m in self.npc_managers.values())

        return {
            "registered_npcs": len(self.npc_managers),
            "total_memories": total_memories,
            "gossip_enabled": self.gossip_system is not None,
        }

    def close_all(self):
        """关闭所有管理器"""
        for manager in self.npc_managers.values():
            manager.close()
        self.npc_managers.clear()
