# -*- coding: utf-8 -*-
"""
AI 驱动的 NPC 系统
支持自然语言对话、记忆管理和 AI 生成回复
支持接入Ollama等大语言模型
"""

import json
import logging
import random
import sqlite3
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

# 配置日志
logger = logging.getLogger("ai_npc")
logger.setLevel(logging.INFO)

# 导入LLM客户端
try:
    from .llm_client import get_dialogue_generator, get_llm_client

    HAS_LLM = True
except ImportError:
    HAS_LLM = False

# 从新的记忆系统导入 MemoryType
try:
    from .memory.base import MemoryType
except ImportError:
    # 回退：定义基础 MemoryType
    class MemoryType(Enum):
        """记忆类型"""

        DIALOGUE = "对话"
        OBSERVATION = "观察"
        RELATIONSHIP = "关系"
        KNOWLEDGE = "知识"
        GOSSIP = "八卦"
        INSIGHT = "洞察"
        SUMMARY = "摘要"


@dataclass
class NPCMemory:
    """NPC 记忆条目"""

    id: str
    content: str
    memory_type: MemoryType
    source: str
    timestamp: datetime
    importance: float
    tags: list[str]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "content": self.content,
            "memory_type": self.memory_type.value,
            "source": self.source,
            "timestamp": self.timestamp.isoformat(),
            "importance": self.importance,
            "tags": self.tags,
        }


class AIMemoryStore:
    """AI NPC 记忆存储"""

    def __init__(self, npc_id: str, config: dict, base_path: str = "./data/npc_memory"):
        self.npc_id = npc_id
        self.config = config
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.db_path = self.base_path / f"{npc_id}.db"
        self._init_db()

    def _init_db(self):
        """初始化数据库"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    memory_type TEXT,
                    source TEXT,
                    timestamp TEXT,
                    importance REAL,
                    tags TEXT
                )
            """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_memories_source
                ON memories(source)
            """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_memories_type
                ON memories(memory_type)
            """
            )

    def add_memory(self, memory: NPCMemory) -> None:
        """添加记忆"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO memories
                (id, content, memory_type, source, timestamp, importance, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    memory.id,
                    memory.content,
                    memory.memory_type.value,
                    memory.source,
                    memory.timestamp.isoformat(),
                    memory.importance,
                    json.dumps(memory.tags),
                ),
            )

    def get_memories_about(self, target: str, limit: int = 5) -> list[NPCMemory]:
        """获取关于某个目标的记忆"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT * FROM memories
                WHERE source = ? OR content LIKE ?
                ORDER BY importance DESC, timestamp DESC
                LIMIT ?
            """,
                (target, f"%{target}%", limit),
            )

            return self._rows_to_memories(cursor.fetchall())

    def get_recent_memories(self, limit: int = 10) -> list[NPCMemory]:
        """获取最近记忆"""
        max_ltm = self.config.get("max_long_term", 100)

        # 先执行记忆衰减清理
        self._decay_old_memories()

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT * FROM memories
                ORDER BY importance DESC, timestamp DESC
                LIMIT ?
            """,
                (min(limit, max_ltm),),
            )

            return self._rows_to_memories(cursor.fetchall())

    def _decay_old_memories(self) -> None:
        """衰减旧记忆的重要度，删除过期记忆

        根据 memory_decay_days 配置，超过天数的记忆重要度会随时间降低，
        低于阈值时会被删除。
        """
        decay_days = self.config.get("memory_decay_days", 30)
        threshold = self.config.get("importance_threshold", 5)

        with sqlite3.connect(self.db_path) as conn:
            # 删除超过衰减期且重要度低于阈值的记忆
            conn.execute(
                """
                DELETE FROM memories
                WHERE datetime(timestamp) < datetime('now', ?)
                AND importance < ?
            """,
                (f"-{decay_days} days", threshold / 10),
            )

            # 降低超过半衰期的记忆重要度（每天降低 0.05）
            conn.execute(
                """
                UPDATE memories
                SET importance = MAX(0, importance - 0.05 * (
                    CAST(julianday('now') - julianday(timestamp) AS INTEGER) / ?
                ))
                WHERE datetime(timestamp) < datetime('now', ?)
                AND importance > 0
            """,
                (decay_days // 2, f"-{decay_days // 2} days"),
            )

    def _rows_to_memories(self, rows: Any) -> list[NPCMemory]:
        """将数据库行转换为记忆对象

        Args:
            rows: sqlite3.Row 对象列表

        Returns:
            List[NPCMemory]: 记忆对象列表
        """
        memories = []
        for row in rows:
            memories.append(
                NPCMemory(
                    id=row["id"],
                    content=row["content"],
                    memory_type=MemoryType(row["memory_type"]),
                    source=row["source"],
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    importance=row["importance"],
                    tags=json.loads(row["tags"] or "[]"),
                )
            )
        return memories


class AIConversationEngine:
    """AI 对话引擎 - 完全使用配置文件"""

    def __init__(self, npc: Any, data_path: str = "./data"):
        """初始化对话引擎

        Args:
            npc: NPC 对象，需要包含 id, name, personality 等属性
            data_path: 数据文件路径
        """
        self.npc = npc
        self.data_path = data_path
        self.dialogue_history: list[dict[str, str]] = []

        # 从配置加载
        from .data_loader import DataLoader

        self.loader = DataLoader(data_path)

        # 加载AI对话配置
        self.ai_config = self.loader.load_ai_dialogues()
        self.intent_patterns = self._load_intent_patterns()
        self.response_templates = self._load_response_templates()
        self.memory_config = self.loader.get_memory_config()

        # 初始化记忆存储
        self.memory_store = AIMemoryStore(npc.id, self.memory_config)

        # 限制历史长度
        self.max_history = self.memory_config.get("max_short_term", 10)

    def _load_intent_patterns(self) -> dict[str, list[str]]:
        """加载意图识别模式"""
        return self.ai_config.get("intent_patterns", {})

    def _load_response_templates(self) -> dict:
        """加载回复模板"""
        return self.ai_config.get("response_templates", {})

    def parse_intent(self, player_input: str) -> str:
        """解析玩家输入意图"""
        input_lower = player_input.lower().strip()

        # 检查数字选择 (支持 1-9)
        if input_lower in [str(i) for i in range(1, 10)]:
            return f"option_{input_lower}"

        # 检查意图模式 (从配置加载)
        for intent_name, intent_config in self.intent_patterns.items():
            patterns = (
                intent_config.get("patterns", [])
                if isinstance(intent_config, dict)
                else intent_config
            )
            for pattern in patterns:
                if pattern in input_lower:
                    return intent_name

        # 默认意图
        return "free_talk"

    def generate_response(self, player_name: str, player_input: str, game_world=None) -> str:
        """生成 NPC 回复 - 优先使用LLM，回退到模板"""

        # 获取相关记忆
        memories = self.memory_store.get_memories_about(player_name, limit=3)

        # 尝试使用LLM生成回复
        if HAS_LLM:
            try:
                llm_response = self._generate_with_llm(player_name, player_input, memories)
                if llm_response:
                    # 记录对话
                    self._record_dialogue(player_name, player_input, llm_response)
                    return llm_response
            except Exception as e:
                logger.warning(f"LLM生成失败: {e}，回退到模板")

        # 回退到模板匹配
        intent = self.parse_intent(player_input)
        response = self._generate_by_intent(intent, player_name, player_input, memories)

        # 记录对话
        self._record_dialogue(player_name, player_input, response)

        return response

    def stream_generate_response(self, player_name: str, player_input: str, game_world=None) -> Any:
        """流式生成 NPC 回复 - 优先使用LLM流式，回退到模板

        Yields:
            str: 每次返回一小段文本
        """
        # 获取相关记忆
        memories = self.memory_store.get_memories_about(player_name, limit=3)

        # 尝试流式使用LLM生成回复
        if HAS_LLM:
            try:
                full_response = ""
                for chunk in self._stream_generate_with_llm(player_name, player_input, memories):
                    if chunk:
                        full_response += chunk
                        yield chunk

                if full_response:
                    # 记录对话
                    self._record_dialogue(player_name, player_input, full_response)
                    return
            except Exception as e:
                logger.warning(f"LLM流式生成失败: {e}，回退到模板")

        # 回退到模板匹配
        intent = self.parse_intent(player_input)
        response = self._generate_by_intent(intent, player_name, player_input, memories)

        # 模拟流式输出
        yield from response

        # 记录对话
        self._record_dialogue(player_name, player_input, response)

    def _stream_generate_with_llm(
        self, player_name: str, player_input: str, memories: list[NPCMemory]
    ):
        """流式使用LLM生成回复"""
        if not HAS_LLM:
            return

        # 检查LLM是否可用
        llm_client = get_llm_client()
        if not llm_client.is_available():
            return

        # 准备记忆内容
        memory_texts = [mem.content for mem in memories] if memories else []

        # 调用LLM流式生成
        try:
            generator = get_dialogue_generator()
            yield from generator.stream_generate_response(
                npc=self.npc,
                player_name=player_name,
                player_input=player_input,
                dialogue_history=self.dialogue_history,
                memories=memory_texts,
            )
        except Exception as e:
            logger.error(f"LLM流式调用异常: {e}")

    def _generate_with_llm(
        self, player_name: str, player_input: str, memories: list[NPCMemory]
    ) -> str | None:
        """使用LLM生成回复"""
        if not HAS_LLM:
            return None

        # 检查LLM是否可用
        llm_client = get_llm_client()
        if not llm_client.is_available():
            return None

        # 准备记忆内容
        memory_texts = [mem.content for mem in memories] if memories else []

        # 调用LLM生成
        try:
            generator = get_dialogue_generator()
            response = generator.generate_response(
                npc=self.npc,
                player_name=player_name,
                player_input=player_input,
                dialogue_history=self.dialogue_history,
                memories=memory_texts,
            )
            return response if response else None
        except Exception as e:
            logger.error(f"LLM调用异常: {e}")
            return None

    def _generate_by_intent(
        self, intent: str, player_name: str, player_input: str, memories: list[NPCMemory]
    ) -> str:
        """根据意图生成回复"""
        npc = self.npc
        npc_id = getattr(npc, "id", "")
        relationship = getattr(npc, "relationships", {}).get(player_name, 0)

        # 数字选项处理
        if intent.startswith("option_"):
            return self._handle_dialogue_option(intent.split("_")[1], player_name, relationship)

        # 获取模板变量
        template_vars = self._get_template_vars(player_name)

        # 获取特殊NPC对话配置
        special_dialogues = self.ai_config.get("special_npc_dialogues", {}).get(npc_id, {})

        # 1. 优先使用NPC特殊对话
        if intent in special_dialogues:
            return random.choice(special_dialogues[intent]).format(**template_vars)

        # 2. 应用性格和关系修饰符
        templates = self._apply_modifiers(intent, relationship, template_vars)

        # 3. 如果找不到合适的模板，使用默认模板
        if not templates:
            templates = self.response_templates.get("default", {}).get(intent, [])

        # 4. 生成回复
        if templates:
            return random.choice(templates).format(**template_vars)

        # 5. 自由对话回退
        return self._generate_free_talk(player_name, player_input, template_vars)

    def _get_personality_value(self, personality: dict, trait_name: str, default: int = 50) -> int:
        """获取性格值，支持枚举和字符串键

        Args:
            personality: 性格字典
            trait_name: 性格特质名称（字符串）
            default: 默认值

        Returns:
            int: 性格值
        """
        # 先尝试字符串键
        if trait_name in personality:
            return personality[trait_name]
        # 再尝试查找对应的枚举键
        for key, value in personality.items():
            if hasattr(key, "value") and key.value == trait_name:
                return value
        return default

    def _apply_modifiers(self, intent: str, relationship: int, template_vars: dict) -> list[str]:
        """应用性格和关系修饰符获取模板"""
        npc = self.npc
        templates = []
        default_templates = self.response_templates.get("default", {}).get(intent, [])

        # 获取NPC性格
        personality = getattr(npc, "personality", {})

        # 应用性格修饰符
        personality_mods = self.response_templates.get("personality_modifiers", {})

        # 高正义
        if (
            self._get_personality_value(personality, "正义") > 70
            and "high_righteous" in personality_mods
            and intent in personality_mods["high_righteous"]
        ):
            templates.extend(personality_mods["high_righteous"][intent])

        # 低正义
        if (
            self._get_personality_value(personality, "正义") < 30
            and "low_righteous" in personality_mods
            and intent in personality_mods["low_righteous"]
        ):
            templates.extend(personality_mods["low_righteous"][intent])

        # 高社交
        if (
            self._get_personality_value(personality, "社交") > 70
            and "high_social" in personality_mods
            and intent in personality_mods["high_social"]
        ):
            templates.extend(personality_mods["high_social"][intent])

        # 低社交
        if (
            self._get_personality_value(personality, "社交") < 30
            and "low_social" in personality_mods
            and intent in personality_mods["low_social"]
        ):
            templates.extend(personality_mods["low_social"][intent])

        # 应用关系修饰符
        relationship_mods = self.response_templates.get("relationship_modifiers", {})

        if relationship > 30 and "friendly" in relationship_mods and intent in relationship_mods["friendly"]:
            templates.extend(relationship_mods["friendly"][intent])

        if relationship < -30 and "hostile" in relationship_mods and intent in relationship_mods["hostile"]:
            templates.extend(relationship_mods["hostile"][intent])

        # 如果没有找到修饰模板，使用默认模板
        if not templates and isinstance(default_templates, list):
            templates = default_templates

        return templates

    def _get_template_vars(self, player_name: str) -> dict[str, str]:
        """获取模板变量"""
        npc = self.npc
        return {
            "name": npc.name,
            "npc_name": npc.name,
            "title": npc.title if hasattr(npc, "title") and npc.title else "",
            "npc_title": npc.title if hasattr(npc, "title") and npc.title else "",
            "sect": npc.sect if hasattr(npc, "sect") and npc.sect else "散人",
            "npc_sect": npc.sect if hasattr(npc, "sect") and npc.sect else "散人",
            "position": getattr(npc, "position", "江湖人士"),
            "player_name": player_name,
            "location": getattr(npc, "current_location", "此处"),
            "current_location": getattr(npc, "current_location", "此处"),
        }

    def _handle_dialogue_option(self, option_num: str, player_name: str, relationship: int) -> str:
        """处理数字选项选择"""
        options_config = self.ai_config.get("dialogue_options", {})

        # 根据关系确定选项集
        if relationship > 50:
            options = options_config.get("master", options_config.get("friendly", []))
        elif relationship > 10:
            options = options_config.get("friendly", options_config.get("neutral", []))
        else:
            options = options_config.get("neutral", [])

        # 构建选项映射
        option_map = {str(i + 1): opt for i, opt in enumerate(options)}
        selected = option_map.get(option_num)

        if not selected:
            return f"{self.npc.name}疑惑地看着你。"

        intent = selected.get("intent", "free_talk")

        # 根据选项的 intent 生成回复
        return self._generate_by_intent(intent, player_name, "", [])

    def _generate_free_talk(self, player_name: str, player_input: str, template_vars: dict) -> str:
        """生成自由对话回复"""
        npc_name = self.npc.name

        # 默认回复模板
        default_responses = [
            f"{npc_name}若有所思地点点头。",
            f"{npc_name}看着{player_name}，没有说话。",
            f"{npc_name}说道：「你说的这些，我不太明白。」",
            f"{npc_name}笑了笑：「有趣的说法。」",
            f"{npc_name}沉吟片刻，没有回答。",
        ]

        return random.choice(default_responses)

    def _record_dialogue(self, player_name: str, player_input: str, response: str):
        """记录对话到历史和记忆"""
        threshold = self.memory_config.get("importance_threshold", 5)

        # 添加到历史
        self.dialogue_history.append(
            {
                "role": "player",
                "name": player_name,
                "content": player_input,
                "timestamp": datetime.now().isoformat(),
            }
        )
        self.dialogue_history.append(
            {
                "role": "npc",
                "name": self.npc.name,
                "content": response,
                "timestamp": datetime.now().isoformat(),
            }
        )

        # 限制历史长度
        if len(self.dialogue_history) > self.max_history * 2:
            self.dialogue_history = self.dialogue_history[-self.max_history * 2 :]

        # 保存到长期记忆
        importance = 0.6
        if importance * 10 >= threshold:
            memory = NPCMemory(
                id=str(uuid.uuid4()),
                content=f"与{player_name}对话：{player_input}",
                memory_type=MemoryType.DIALOGUE,
                source=player_name,
                timestamp=datetime.now(),
                importance=importance,
                tags=["dialogue", player_name],
            )
            self.memory_store.add_memory(memory)

    def get_dialogue_options(self, player: Any) -> list[tuple[str, str]]:
        """获取对话选项

        Args:
            player: 玩家对象，需要包含 name 属性

        Returns:
            List[Tuple[str, str]]: 对话选项列表，每项为 (选项文本, 意图)
        """
        options_config = self.ai_config.get("dialogue_options", {})
        relationship = getattr(self.npc, "relationships", {}).get(player.name, 0)

        # 根据关系确定选项集
        if relationship > 50:
            options = options_config.get("master", options_config.get("friendly", []))
        elif relationship > 10:
            options = options_config.get("friendly", options_config.get("neutral", []))
        else:
            options = options_config.get("neutral", [])

        # 构建选项列表
        available_options = []
        for i, opt in enumerate(options, 1):
            text = opt.get("text", "")
            intent = opt.get("intent", "free_talk")
            available_options.append((f"{i}. {text}", intent))

        return available_options

    def get_context_for_llm(self) -> str:
        """获取用于外部LLM的上下文"""
        recent_memories = self.memory_store.get_recent_memories(limit=5)

        context = f"NPC: {self.npc.name}\n"
        context += f"性格: {getattr(self.npc, 'personality', {})}\n"
        context += "最近记忆:\n"

        for mem in recent_memories:
            context += f"  - [{mem.memory_type.value}] {mem.content}\n"

        context += "\n最近对话:\n"
        for entry in self.dialogue_history[-6:]:
            name = entry["name"]
            content = entry["content"]
            context += f"  {name}: {content}\n"

        return context


# 全局NPC AI引擎缓存（带LRU清理）

_ai_engines: dict[str, AIConversationEngine] = {}
_ai_engine_access_time: dict[str, float] = {}
_max_ai_engines = 100  # 最大缓存引擎数量


def get_ai_engine(npc, data_path: str = "./data") -> AIConversationEngine:
    """获取或创建NPC的AI引擎（带LRU缓存）"""
    global _ai_engines, _ai_engine_access_time

    npc_id = npc.id if hasattr(npc, "id") else str(id(npc))
    current_time = time.time()

    # 如果引擎不存在，创建新引擎
    if npc_id not in _ai_engines:
        # 检查是否超过最大数量
        if len(_ai_engines) >= _max_ai_engines:
            # 清理最久未使用的引擎
            oldest_id = min(_ai_engine_access_time, key=_ai_engine_access_time.get)
            del _ai_engines[oldest_id]
            del _ai_engine_access_time[oldest_id]
            logger.debug(f"清理AI引擎缓存: {oldest_id}")

        _ai_engines[npc_id] = AIConversationEngine(npc, data_path)

    # 更新访问时间
    _ai_engine_access_time[npc_id] = current_time
    return _ai_engines[npc_id]


def talk_to_npc(npc, player, player_input: str, game_world=None) -> str:
    """与NPC对话的主入口"""
    engine = get_ai_engine(npc)
    response = engine.generate_response(player.name, player_input, game_world)
    return response


def stream_talk_to_npc(npc, player, player_input: str, game_world=None) -> Any:
    """流式与NPC对话的主入口

    Yields:
        str: 每次返回一小段文本
    """
    engine = get_ai_engine(npc)
    yield from engine.stream_generate_response(player.name, player_input, game_world)


def get_dialogue_options(npc: Any, player: Any) -> list[tuple[str, str]]:
    """获取对话选项

    Args:
        npc: NPC 对象
        player: 玩家对象

    Returns:
        List[Tuple[str, str]]: 对话选项列表
    """
    engine = get_ai_engine(npc)
    return engine.get_dialogue_options(player)
