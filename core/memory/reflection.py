# -*- coding: utf-8 -*-
"""
反思系统 - 记忆压缩与洞察提取
NPC从经验中学习成长
"""
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from .base import MemoryEntry, MemoryType

logger = logging.getLogger("memory.reflection")


@dataclass
class Insight:
    """洞察 - 从记忆中提取的结论"""

    content: str
    source_memories: list[str]  # 相关记忆ID
    confidence: float  # 置信度
    timestamp: datetime


@dataclass
class NPCProfile:
    """NPC画像 - 长期积累的人格特征"""

    npc_id: str

    # 对他人的印象
    impressions: dict[str, dict[str, Any]]  # name -> {trait: value}

    # 价值观
    values: dict[str, float]  # 如 {'justice': 0.8, 'wealth': 0.3}

    # 行为习惯
    behavior_patterns: list[str]

    # 重要经历
    life_events: list[dict]

    last_updated: datetime = datetime.now()


class ReflectionSystem:
    """反思系统 - 定期整理记忆"""

    # 反思触发阈值
    MEMORY_COUNT_THRESHOLD = 50  # 记忆数量超过此值触发反思
    REFLECTION_INTERVAL = 3600  # 反思间隔（秒）

    def __init__(self, npc, llm_client: Any | None = None):
        """
        初始化反思系统

        Args:
            npc: NPC对象
            llm_client: LLM客户端（可选，用于智能反思）
        """
        self.npc = npc
        self.llm_client = llm_client
        self.last_reflection_time: datetime | None = None
        self.profile: NPCProfile | None = None

    def should_reflect(self) -> bool:
        """判断是否需要反思"""
        # 检查记忆数量
        if hasattr(self.npc, "memory_store"):
            memory_count = (
                self.npc.memory_store.count() if hasattr(self.npc.memory_store, "count") else 0
            )
            if memory_count < self.MEMORY_COUNT_THRESHOLD:
                return False

        # 检查时间间隔
        if self.last_reflection_time:
            time_since = (datetime.now() - self.last_reflection_time).total_seconds()
            if time_since < self.REFLECTION_INTERVAL:
                return False

        return True

    def perform_reflection(self) -> list[Insight]:
        """
        执行反思

        Returns:
            List[Insight]: 提取的洞察列表
        """
        logger.info(f"{self.npc.name} 开始反思...")

        if not hasattr(self.npc, "memory_store"):
            return []

        # 1. 获取近期记忆
        recent_memories = self.npc.memory_store.get_recent(30)

        # 2. 提取洞察
        insights = self._extract_insights(recent_memories)

        # 3. 更新NPC画像
        self._update_profile(recent_memories)

        # 4. 生成摘要
        summary = self._generate_summary(recent_memories)

        # 5. 归档旧记忆
        archived_count = self._archive_old_memories()

        # 6. 存储洞察和摘要
        for insight in insights:
            self._store_insight(insight)

        if summary:
            self._store_summary(summary)

        self.last_reflection_time = datetime.now()

        logger.info(f"反思完成: {len(insights)} 个洞察, {archived_count} 条记忆归档")

        return insights

    def _extract_insights(self, memories: list[MemoryEntry]) -> list[Insight]:
        """从记忆中提取洞察"""
        if self.llm_client:
            return self._llm_based_insights(memories)
        else:
            return self._rule_based_insights(memories)

    def _llm_based_insights(self, memories: list[MemoryEntry]) -> list[Insight]:
        """使用LLM提取洞察"""
        insights = []

        # 格式化记忆
        memory_text = self._format_memories(memories)

        prompt = f"""
作为{self.npc.name}，回顾以下经历，提取关键洞察：

{memory_text}

请总结：
1. 对每个人的印象变化
2. 重要事件的影响
3. 未来的注意事项

请用第一人称，简洁明了。"""

        try:
            response = self.llm_client.generate(prompt)
            # 解析响应，提取洞察
            for line in response.split("\n"):
                line = line.strip()
                if line and len(line) > 10:
                    insight = Insight(
                        content=line,
                        source_memories=[m.id for m in memories],
                        confidence=0.8,
                        timestamp=datetime.now(),
                    )
                    insights.append(insight)
        except Exception as e:
            logger.error(f"LLM洞察提取失败: {e}")
            # 回退到规则方法
            return self._rule_based_insights(memories)

        return insights

    def _rule_based_insights(self, memories: list[MemoryEntry]) -> list[Insight]:
        """基于规则的洞察提取（无需LLM）"""
        insights = []

        # 统计与每个人的互动
        player_interactions = defaultdict(list)
        for m in memories:
            if m.source:
                player_interactions[m.source].append(m)

        # 分析每个人
        for target, mems in player_interactions.items():
            if len(mems) < 2:
                continue

            positive = sum(
                1 for m in mems if any(tag in m.emotional_tags for tag in ["good", "happy", "感激"])
            )
            negative = sum(
                1 for m in mems if any(tag in m.emotional_tags for tag in ["bad", "angry", "仇恨"])
            )

            if positive > negative * 2:
                insights.append(
                    Insight(
                        content=f"{target}是个值得信赖的朋友",
                        source_memories=[m.id for m in mems],
                        confidence=0.7,
                        timestamp=datetime.now(),
                    )
                )
            elif negative > positive * 2:
                insights.append(
                    Insight(
                        content=f"需要提防{target}",
                        source_memories=[m.id for m in mems],
                        confidence=0.7,
                        timestamp=datetime.now(),
                    )
                )

        # 分析事件类型
        combat_memories = [
            m for m in memories if m.memory_type == MemoryType.OBSERVATION and "战斗" in m.content
        ]
        if len(combat_memories) >= 3:
            insights.append(
                Insight(
                    content="最近江湖不太平，需要提高警惕",
                    source_memories=[m.id for m in combat_memories],
                    confidence=0.8,
                    timestamp=datetime.now(),
                )
            )

        return insights

    def _update_profile(self, memories: list[MemoryEntry]):
        """更新NPC画像"""
        if not self.profile:
            self.profile = NPCProfile(
                npc_id=self.npc.id, impressions={}, values={}, behavior_patterns=[], life_events=[]
            )

        # 更新对他人的印象
        for memory in memories:
            if memory.source and memory.source not in self.profile.impressions:
                self.profile.impressions[memory.source] = {
                    "first_met": memory.timestamp,
                    "interaction_count": 0,
                    "trust": 0.5,
                    "liking": 0.5,
                }

            if memory.source:
                impression = self.profile.impressions[memory.source]
                impression["interaction_count"] += 1

                # 根据记忆情感标签更新印象
                if any(tag in memory.emotional_tags for tag in ["good", "感激"]):
                    impression["trust"] = min(1.0, impression["trust"] + 0.1)
                    impression["liking"] = min(1.0, impression["liking"] + 0.1)
                elif any(tag in memory.emotional_tags for tag in ["bad", "欺骗"]):
                    impression["trust"] = max(0.0, impression["trust"] - 0.15)
                    impression["liking"] = max(0.0, impression["liking"] - 0.1)

        # 记录重要事件
        important_memories = [m for m in memories if m.importance > 0.7]
        for memory in important_memories:
            self.profile.life_events.append(
                {
                    "time": memory.timestamp.isoformat(),
                    "content": memory.content[:100],
                    "importance": memory.importance,
                }
            )

        self.profile.last_updated = datetime.now()

    def _generate_summary(self, memories: list[MemoryEntry]) -> str | None:
        """生成阶段性总结"""
        if len(memories) < 10:
            return None

        # 按天分组
        daily_events = defaultdict(list)
        for m in memories:
            day = m.timestamp.strftime("%Y-%m-%d")
            daily_events[day].append(m)

        # 生成每日摘要
        summaries = []
        for day, day_memories in sorted(daily_events.items()):
            key_events = [m.content[:50] for m in day_memories if m.importance > 0.6]
            if key_events:
                summaries.append(f"{day}: {'; '.join(key_events[:3])}")

        return "\n".join(summaries) if summaries else None

    def _archive_old_memories(self) -> int:
        """归档旧记忆"""
        cutoff = datetime.now() - timedelta(days=7)

        # 获取旧记忆
        old_memories = []
        if hasattr(self.npc.memory_store, "get_before"):
            old_memories = self.npc.memory_store.get_before(cutoff)

        archived_count = 0
        for memory in old_memories:
            # 只保留高重要性记忆
            if memory.importance < 0.5:
                # 归档（在实际实现中可以移动到归档表）
                archived_count += 1

        return archived_count

    def _store_insight(self, insight: Insight):
        """存储洞察到记忆库"""
        if hasattr(self.npc, "memory_store"):
            memory = MemoryEntry(
                content=insight.content,
                memory_type=MemoryType.INSIGHT,
                importance=0.9,
                emotional_tags=["insight", "反思"],
            )
            self.npc.memory_store.add_memory(memory)

    def _store_summary(self, summary: str):
        """存储摘要到记忆库"""
        if hasattr(self.npc, "memory_store"):
            memory = MemoryEntry(
                content=f"【阶段性总结】\n{summary}",
                memory_type=MemoryType.SUMMARY,
                importance=0.8,
                emotional_tags=["summary", "总结"],
            )
            self.npc.memory_store.add_memory(memory)

    def _format_memories(self, memories: list[MemoryEntry]) -> str:
        """格式化记忆用于LLM输入"""
        lines = []
        for m in memories:
            time_str = m.timestamp.strftime("%m-%d %H:%M")
            lines.append(f"[{time_str}] {m.content}")
        return "\n".join(lines)

    def get_profile_summary(self) -> str:
        """获取画像摘要"""
        if not self.profile:
            return "暂无画像信息"

        lines = [f"=== {self.npc.name} 的人物画像 ==="]

        # 重要关系
        if self.profile.impressions:
            lines.append("\n重要关系:")
            for name, impression in self.profile.impressions.items():
                trust = impression["trust"]
                if trust > 0.7:
                    relation = "信任"
                elif trust < 0.3:
                    relation = "警惕"
                else:
                    relation = "一般"
                lines.append(f"  - {name}: {relation} (互动{impression['interaction_count']}次)")

        # 重要经历
        if self.profile.life_events:
            lines.append("\n重要经历:")
            for event in self.profile.life_events[-5:]:
                lines.append(f"  - [{event['time'][:10]}] {event['content'][:40]}...")

        return "\n".join(lines)

    def save_profile(self, filepath: str) -> bool:
        """
        保存NPC画像到文件

        Args:
            filepath: 保存路径

        Returns:
            bool: 是否成功
        """
        if not self.profile:
            logger.warning(f"{self.npc.name} 没有画像可保存")
            return False

        import json

        try:
            data = {
                "npc_id": self.profile.npc_id,
                "impressions": self.profile.impressions,
                "values": self.profile.values,
                "behavior_patterns": self.profile.behavior_patterns,
                "life_events": self.profile.life_events,
                "last_updated": self.profile.last_updated.isoformat(),
            }
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"画像已保存: {filepath}")
            return True
        except Exception as e:
            logger.error(f"保存画像失败: {e}")
            return False

    def load_profile(self, filepath: str) -> bool:
        """
        从文件加载NPC画像

        Args:
            filepath: 文件路径

        Returns:
            bool: 是否成功
        """
        import json
        import os

        if not os.path.exists(filepath):
            logger.warning(f"画像文件不存在: {filepath}")
            return False

        try:
            with open(filepath, encoding="utf-8") as f:
                data = json.load(f)

            self.profile = NPCProfile(
                npc_id=data.get("npc_id", self.npc.id),
                impressions=data.get("impressions", {}),
                values=data.get("values", {}),
                behavior_patterns=data.get("behavior_patterns", []),
                life_events=data.get("life_events", []),
                last_updated=datetime.fromisoformat(
                    data.get("last_updated", datetime.now().isoformat())
                ),
            )
            logger.info(f"画像已加载: {filepath}")
            return True
        except Exception as e:
            logger.error(f"加载画像失败: {e}")
            return False

    def get_reflection_stats(self) -> dict[str, Any]:
        """
        获取反思系统统计信息

        Returns:
            Dict: 统计信息
        """
        memory_count = 0
        if hasattr(self.npc, "memory_store") and hasattr(self.npc.memory_store, "count"):
            memory_count = self.npc.memory_store.count()

        return {
            "npc_id": self.npc.id,
            "npc_name": getattr(self.npc, "name", "Unknown"),
            "memory_count": memory_count,
            "should_reflect": self.should_reflect(),
            "last_reflection": (
                self.last_reflection_time.isoformat() if self.last_reflection_time else None
            ),
            "profile_exists": self.profile is not None,
            "impression_count": len(self.profile.impressions) if self.profile else 0,
            "life_event_count": len(self.profile.life_events) if self.profile else 0,
        }


class MemoryCompression:
    """记忆压缩 - 控制Token成本"""

    @staticmethod
    def compress_memories(memories: list[MemoryEntry], max_tokens: int = 2000) -> str:
        """
        压缩记忆列表为文本

        Args:
            memories: 记忆列表
            max_tokens: 最大Token数（估算）

        Returns:
            str: 压缩后的文本
        """
        if not memories:
            return ""

        # 按重要性排序
        sorted_memories = sorted(memories, key=lambda m: m.importance, reverse=True)

        result = []
        current_length = 0

        for memory in sorted_memories:
            text = f"- {memory.content}\n"

            # 粗略估算：1 token ≈ 0.75 字符
            estimated_tokens = len(text) / 0.75

            if current_length + estimated_tokens > max_tokens:
                break

            result.append(text)
            current_length += estimated_tokens

        return "".join(result)

    @staticmethod
    def create_memory_hierarchy(memories: list[MemoryEntry]) -> dict[str, list[MemoryEntry]]:
        """
        创建记忆层级结构

        Returns:
            Dict: 按层级组织的记忆
        """
        now = datetime.now()

        hierarchy = {
            "raw": [],  # 24小时内
            "daily": [],  # 1-7天
            "weekly": [],  # 7-30天
            "archived": [],  # 30天以上
        }

        for memory in memories:
            age_days = (now - memory.timestamp).days

            if age_days < 1:
                hierarchy["raw"].append(memory)
            elif age_days < 7:
                hierarchy["daily"].append(memory)
            elif age_days < 30:
                hierarchy["weekly"].append(memory)
            else:
                hierarchy["archived"].append(memory)

        return hierarchy
