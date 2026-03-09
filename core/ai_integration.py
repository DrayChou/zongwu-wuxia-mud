# -*- coding: utf-8 -*-
"""
AI系统集成模块
将NPC大脑、对话系统、任务生成器、世界事件集成到游戏中
"""

import logging
import random
import time
from typing import Any

from core.event_bus import get_event_bus
from core.llm_client import LLMClient, get_llm_client
from core.narrative.quest_generator import QuestGenerator
from core.narrative.storyteller import Storyteller
from core.narrative.world_events import WorldEventGenerator, WorldEvent
from core.npc_brain.brain import NPCBrain
from core.npc_brain.emotion import EmotionalState, Emotion
from core.dialogue.context import DialogueContext
from core.dialogue.intent import IntentRecognizer, IntentType

logger = logging.getLogger("ai_integration")


class AIManager:
    """AI管理器 - 统筹所有AI系统的集成"""

    def __init__(self, game: Any, llm_client: LLMClient | None = None):
        self.game = game
        self.llm = llm_client or get_llm_client()
        self.event_bus = get_event_bus()

        # 初始化各AI子系统
        self.quest_generator = QuestGenerator(llm_client=self.llm)
        self.storyteller = Storyteller(llm_client=self.llm)
        self.world_event_generator = None  # 延迟初始化，需要world对象

        # 对话管理
        self.dialogue_contexts: dict[str, DialogueContext] = {}  # npc_id -> context
        self.intent_recognizer = IntentRecognizer()

        # NPC大脑缓存
        self.npc_brains: dict[str, NPCBrain] = {}

        # 事件生成状态
        self.last_event_check = 0
        self.event_check_interval = 300  # 5分钟检查一次

    def _on_combat_event(self, event):
        """处理战斗事件"""
        npc_id = event.data.get("target_id", "") if hasattr(event, 'data') else ""

        # 获取NPC大脑，更新其情绪
        if npc_id in self.npc_brains:
            brain = self.npc_brains[npc_id]
            event_type = event.type if hasattr(event, 'type') else ""

            if "player_attack" in event_type:
                brain.emotion.add_emotion(Emotion(
                    state=EmotionalState.ANGRY, intensity=0.4, trigger=event_type
                ))
                brain.emotion.add_emotion(Emotion(
                    state=EmotionalState.FEARFUL, intensity=0.2, trigger=event_type
                ))
            elif "player_victory" in event_type:
                brain.emotion.add_emotion(Emotion(
                    state=EmotionalState.FEARFUL, intensity=0.5, trigger=event_type
                ))

    def _on_dialogue_event(self, event):
        """处理对话事件"""
        npc_id = event.data.get("npc_id", "") if hasattr(event, 'data') else ""
        if npc_id in self.npc_brains:
            brain = self.npc_brains[npc_id]
            event_type = event.type if hasattr(event, 'type') else ""

            if "insult" in event_type:
                brain.emotion.add_emotion(Emotion(
                    state=EmotionalState.ANGRY, intensity=0.3, trigger=event_type
                ))
            elif "greet" in event_type:
                brain.emotion.add_emotion(Emotion(
                    state=EmotionalState.HAPPY, intensity=0.1, trigger=event_type
                ))

    def get_npc_brain(self, npc) -> NPCBrain:
        """获取或创建NPC大脑"""
        npc_id = getattr(npc, 'id', str(id(npc)))

        if npc_id not in self.npc_brains:
            self.npc_brains[npc_id] = NPCBrain(npc, self.llm)
            logger.debug(f"为NPC {npc_id} 创建了大脑")

        return self.npc_brains[npc_id]

    def update_all_npc_brains(self):
        """更新所有NPC大脑状态"""
        for npc_id, brain in self.npc_brains.items():
            try:
                context = {
                    "location": getattr(brain.npc, 'current_location', 'unknown'),
                    "nearby_npcs": [],
                    "world_state": self._get_world_state(),
                }
                brain.think(context)
            except Exception as e:
                logger.debug(f"更新NPC大脑 {npc_id} 失败: {e}")

    def _get_world_state(self) -> dict:
        """获取世界状态摘要"""
        if not self.game or not hasattr(self.game, 'world'):
            return {}

        world = self.game.world
        return {
            "hour": getattr(world, 'current_time', None),
            "weather": getattr(world, 'weather', 'unknown'),
        }

    def get_dialogue_context(self, npc_id: str, player_name: str) -> DialogueContext:
        """获取或创建对话上下文"""
        key = f"{npc_id}_{player_name}"

        if key not in self.dialogue_contexts:
            self.dialogue_contexts[key] = DialogueContext(npc_id=npc_id, player_name=player_name)
            logger.debug(f"为 {npc_id} 和 {player_name} 创建对话上下文")

        return self.dialogue_contexts[key]

    async def process_dialogue(
        self,
        npc,
        player_name: str,
        player_input: str,
        use_intent: bool = True
    ) -> dict:
        """
        处理玩家与NPC的对话

        Returns:
            {
                "response": str,  # NPC回复
                "intent": RecognizedIntent,  # 识别的意图
                "mood": str,  # NPC当前情绪
                "brain_state": dict,  # 大脑状态
            }
        """
        npc_id = getattr(npc, 'id', str(id(npc)))
        brain = self.get_npc_brain(npc)
        context = self.get_dialogue_context(npc_id, player_name)

        # 识别意图
        intent = None
        if use_intent:
            intent = self.intent_recognizer.recognize(player_input)
            context.add_turn(player_name, player_input, intent=intent)

        # 让大脑处理事件
        brain.process_event({
            "type": "player_talk",
            "player_name": player_name,
            "content": player_input,
            "intent": intent.intent_type.value if intent else None,
        })

        # 生成回复
        try:
            response = await brain.generate_dialogue(
                player_input,
                player_name,
                context.get_recent(5)
            )

            # 更新对话上下文
            context.add_turn(npc_id, response)

            # 获取大脑状态
            brain_state = brain.get_status_report()

            return {
                "response": response,
                "intent": intent,
                "mood": brain.emotion.get_dominant_emotion(),
                "brain_state": brain_state,
            }

        except Exception as e:
            logger.error(f"生成对话失败: {e}")
            return {
                "response": f"{npc.name}看着你，没有说话。",
                "intent": intent,
                "mood": "neutral",
                "brain_state": {},
            }

    async def generate_quest_for_player(self, player, theme: str | None = None) -> Any:
        """
        为玩家生成任务

        Args:
            player: 玩家对象
            theme: 任务主题，None时自动推荐

        Returns:
            DynamicQuest对象
        """
        from core.narrative.quest_generator import QuestTheme

        # 默认主题
        if theme is None:
            theme = QuestTheme.EXPLORATION
        else:
            try:
                theme = QuestTheme(theme)
            except ValueError:
                theme = QuestTheme.EXPLORATION

        # 使用生成链来生成任务（length=1表示只生成一个任务）
        quest_chain = await self.quest_generator.generate_quest_chain(
            player=player,
            world=self.game.world if self.game else None,
            theme=theme,
            length=1
        )

        if quest_chain and len(quest_chain) > 0:
            return quest_chain[0]
        return None

    def check_and_generate_world_events(self) -> list:
        """
        检查并生成世界事件

        Returns:
            新生成的事件列表
        """
        current_time = time.time()

        if current_time - self.last_event_check < self.event_check_interval:
            return []

        self.last_event_check = current_time

        # 如果没有world对象，不生成事件
        if not self.game or not self.game.world:
            return []

        # 延迟初始化world_event_generator
        if self.world_event_generator is None:
            try:
                self.world_event_generator = WorldEventGenerator(
                    world=self.game.world,
                    llm_client=self.llm
                )
            except Exception as e:
                logger.debug(f"初始化世界事件生成器失败: {e}")
                return []

        # 生成随机事件
        try:
            events = self.world_event_generator.generate_random_events(
                self.game.world,
                count=1
            )

            # 发布事件到事件总线
            for event in events:
                self.event_bus.publish("world.event", {
                    "event_id": event.id,
                    "event_type": event.event_type.name.lower(),
                    "title": event.name,
                    "description": event.description,
                    "affected_locations": event.affected_locations,
                })

            return events
        except Exception as e:
            logger.debug(f"生成世界事件失败: {e}")
            return []

    async def narrate_event(
        self,
        event_description: str,
        participants: list[str],
        location: str,
        style: str = "金庸",
        player=None
    ) -> str:
        """
        润色事件描述

        Args:
            event_description: 事件描述
            participants: 参与者列表
            location: 地点
            style: 叙事风格（金庸/古龙/温瑞安/梁羽生）
            player: 玩家对象

        Returns:
            润色后的文本
        """
        return await self.storyteller.narrate_event(
            event_description, participants, location, style, player
        )

    def cleanup_old_contexts(self, max_turns: int = 20):
        """清理对话轮数过多的上下文（以节省内存）"""
        for key, context in list(self.dialogue_contexts.items()):
            # DialogueContext使用deque(maxlen=20)自动限制大小
            # 这里只清理空的或长期未使用的上下文
            if len(context.turns) == 0:
                del self.dialogue_contexts[key]
                logger.debug(f"清理了空对话上下文: {key}")


# 全局AI管理器实例
_ai_manager: AIManager | None = None


def get_ai_manager(game: Any = None) -> AIManager:
    """获取全局AI管理器"""
    global _ai_manager
    if _ai_manager is None and game is not None:
        _ai_manager = AIManager(game)
    return _ai_manager


def reset_ai_manager():
    """重置AI管理器（用于测试）"""
    global _ai_manager
    _ai_manager = None
