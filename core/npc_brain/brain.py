# -*- coding: utf-8 -*-
"""
NPC大脑主类

整合认知、情感、记忆、决策系统
"""
from dataclasses import dataclass
from typing import Any

from .cognition import CognitionSystem, Thought
from .emotion import EmotionSystem, EmotionalState, EmotionalProfile
from .memory_reasoning import MemoryReasoning


@dataclass
class Action:
    """
    NPC行动
    
    决策系统的输出
    """
    type: str                   # 行动类型
    target: str                 # 目标
    params: dict                # 参数
    reasoning: str              # 决策理由
    expected_outcome: str       # 预期结果
    priority: int = 5           # 优先级


class NPCBrain:
    """
    NPC大脑
    
    整合所有认知模块，实现完整的NPC智能
    
    使用示例:
        brain = NPCBrain(npc, llm_client)
        
        # 每游戏tick调用
        action = await brain.think(world_context)
        
        # 处理事件
        brain.process_event("player_talk", {"message": "你好"})
    """
    
    def __init__(self, npc, llm_client=None):
        """
        Args:
            npc: NPC实例
            llm_client: LLM客户端（可选，用于复杂决策）
        """
        self.npc = npc
        self.llm = llm_client
        
        # 初始化各子系统
        self.cognition = CognitionSystem(npc)
        self.emotion = EmotionSystem(
            npc, 
            EmotionalProfile(
                optimism=getattr(npc, 'personality', {}).get('optimism', 0),
                emotional_stability=getattr(npc, 'personality', {}).get('stability', 0),
            )
        )
        self.memory_reasoning = MemoryReasoning(self)
        
        # 决策参数
        self.decision_cooldown = 0
        self.last_decision_time = 0
        self.thinking_depth = 2  # 思考深度（规划步数）
        
        # 状态
        self.current_focus: str | None = None  # 当前关注点
        self.suspicion_level: float = 0.0      # 怀疑程度
    
    async def think(self, world_context: dict) -> Action | None:
        """
        NPC思考循环
        
        这是主要的决策入口
        
        Args:
            world_context: 世界上下文信息
            
        Returns:
            决策出的行动，或None表示不行动
        """
        from time import time
        
        # 检查决策冷却
        if time() - self.last_decision_time < self.decision_cooldown:
            return None
        
        self.last_decision_time = time()
        
        # 1. 感知阶段
        perceptions = self._perceive(world_context)
        
        # 2. 认知更新
        for perception in perceptions:
            self._update_cognition(perception)
        
        # 3. 情感更新
        for perception in perceptions:
            if perception.get("type") == "event":
                self.emotion.process_event(
                    perception.get("event_type", ""),
                    perception.get("context", {})
                )
        
        # 4. 决策
        action = await self._make_decision(world_context)
        
        # 5. 记录思考
        if action:
            self.cognition._add_thought(Thought(
                content=f"决定执行：{action.type} {action.target}",
                type="decision",
                confidence=0.7
            ))
        
        return action
    
    def process_event(self, event_type: str, context: dict = None):
        """
        处理外部事件
        
        用于响应游戏中的事件
        
        Args:
            event_type: 事件类型
            context: 事件上下文
        """
        context = context or {}
        
        # 更新情感
        self.emotion.process_event(event_type, context)
        
        # 更新信念
        if "player_name" in context:
            player = context["player_name"]
            
            # 根据事件更新对玩家的信念
            if event_type == "player_attack":
                from .cognition import Belief
                self.cognition.add_belief(Belief(
                    subject=player,
                    predicate="有攻击性",
                    confidence=0.7,
                    source=f"目睹攻击行为",
                    evidence=[f"{player}攻击了{context.get('target', '某人')}"]
                ))
            
            elif event_type == "player_help":
                from .cognition import Belief
                self.cognition.add_belief(Belief(
                    subject=player,
                    predicate="乐于助人",
                    confidence=0.6,
                    source=f"接受了帮助",
                    evidence=[context.get("description", "")]
                ))
        
        # 尝试学习模式
        if "player_name" in context and "behavior" in context:
            self.memory_reasoning.learn_pattern(
                context["player_name"],
                context["behavior"]
            )
    
    async def generate_dialogue(
        self,
        player_input: str,
        player_name: str,
        dialogue_history: list
    ) -> str:
        """
        生成对话回复
        
        Args:
            player_input: 玩家输入
            player_name: 玩家名称
            dialogue_history: 对话历史
            
        Returns:
            回复内容
        """
        # 获取相关记忆
        memories = self._get_relevant_memories(player_name, player_input)
        
        # 获取对玩家的认知
        beliefs = self.cognition.get_beliefs_about(player_name)
        
        # 获取当前情绪
        mood = self.emotion.get_mood_description()
        
        # 获取关系
        relationship = self.npc.relationships.get(player_name, 0)
        
        # 如果有LLM，使用它生成回复
        if self.llm:
            prompt = self._build_dialogue_prompt(
                player_name, player_input, memories, 
                beliefs, mood, relationship, dialogue_history
            )
            try:
                response = await self.llm.generate(prompt)
                return response
            except Exception:
                pass
        
        # 回退到模板回复
        return self._generate_template_response(
            player_name, player_input, relationship
        )
    
    def _perceive(self, world_context: dict) -> list[dict]:
        """
        感知阶段
        
        从世界中提取相关信息
        """
        perceptions = []
        
        # 感知附近玩家
        nearby_players = world_context.get("nearby_players", [])
        for player in nearby_players:
            perceptions.append({
                "type": "entity",
                "entity_type": "player",
                "name": player.get("name"),
                "distance": player.get("distance", 0),
            })
        
        # 感知事件
        recent_events = world_context.get("recent_events", [])
        for event in recent_events:
            perceptions.append({
                "type": "event",
                "event_type": event.get("type"),
                "description": event.get("description"),
                "context": event.get("context", {})
            })
        
        # 感知环境
        location = world_context.get("location", {})
        perceptions.append({
            "type": "environment",
            "location": location.get("name"),
            "time": world_context.get("time"),
            "weather": world_context.get("weather"),
        })
        
        return perceptions
    
    def _update_cognition(self, perception: dict):
        """更新认知"""
        if perception["type"] == "entity":
            # 记录实体信息
            name = perception.get("name")
            if name:
                # 更新或创建信念
                pass  # 具体实现在信念系统中
        
        elif perception["type"] == "event":
            # 记录事件
            pass
    
    async def _make_decision(self, world_context: dict) -> Action | None:
        """
        决策阶段
        
        选择要执行的行动
        """
        # 获取最高优先级目标
        top_goal = self.cognition.get_top_goal()
        
        if not top_goal:
            # 没有目标，执行默认行为
            return self._default_action(world_context)
        
        # 根据目标选择行动
        if "移动" in top_goal.description or "前往" in top_goal.description:
            # 解析目的地
            destination = self._extract_destination(top_goal.description)
            if destination:
                return Action(
                    type="move",
                    target=destination,
                    params={},
                    reasoning=f"为了实现目标：{top_goal.description}",
                    expected_outcome=f"到达{destination}",
                    priority=top_goal.priority
                )
        
        if "练习" in top_goal.description or "修炼" in top_goal.description:
            return Action(
                type="practice",
                target="",
                params={},
                reasoning="提升武功",
                expected_outcome="武功精进",
                priority=top_goal.priority
            )
        
        if "寻找" in top_goal.description:
            target = self._extract_target(top_goal.description)
            return Action(
                type="search",
                target=target,
                params={},
                reasoning=f"寻找{target}",
                expected_outcome=f"找到{target}",
                priority=top_goal.priority
            )
        
        # 默认行为
        return self._default_action(world_context)
    
    def _default_action(self, world_context: dict) -> Action | None:
        """生成默认行为"""
        import random
        
        # 随机选择日常行为
        actions = [
            Action("idle", "", {}, "休息片刻", "恢复体力", 1),
            Action("look_around", "", {}, "观察四周", "获取信息", 1),
            Action("wander", "", {}, "随意走走", "可能遇到有趣的事", 1),
        ]
        
        # 根据性格和情绪选择
        if self.emotion.get_dominant_emotion() == EmotionalState.CURIOUS:
            actions.append(Action("explore", "", {}, "探索周围", "满足好奇心", 3))
        
        if random.random() < 0.3:  # 30%概率执行行为
            return random.choice(actions)
        
        return None  # 什么都不做
    
    def _build_dialogue_prompt(
        self, player_name, player_input,
        memories, beliefs, mood, relationship, history
    ) -> str:
        """构建对话提示词"""
        return f"""你是{self.npc.name}，正在与{player_name}对话。

当前心情：{mood}
与{player_name}的关系：{relationship}（-100到+100）

关于{player_name}的记忆：
{self._format_list(memories[:3])}

关于{player_name}的信念：
{self._format_list([b.format() for b in beliefs[:3]])}

对话历史：
{self._format_list(history[-3:])}

{player_name}说："{player_input}"

请根据你的人设、心情和对{player_name}的了解，生成自然、口语化的回应。
回应要符合武侠世界观，80字以内。

{self.npc.name}的回应：
"""
    
    def _generate_template_response(self, player_name, player_input, relationship) -> str:
        """生成模板回复（LLM不可用时的回退）"""
        import random
        
        # 根据关系选择回应
        if relationship > 50:
            responses = [
                f"哈哈，{player_name}，见到你真高兴！",
                f"{player_name}，最近可好？",
                f"{player_name}，有什么事尽管说！",
            ]
        elif relationship > 0:
            responses = [
                f"哦，是{player_name}啊。",
                f"{player_name}，有什么事吗？",
                f"嗯，我在听。",
            ]
        elif relationship > -50:
            responses = [
                f"（淡淡地看了{player_name}一眼）",
                f"{player_name}，有事快说。",
                f"哼。",
            ]
        else:
            responses = [
                f"（对{player_name}怒目而视）",
                f"{player_name}，你来做什么！",
                f"我不想和你说话。",
            ]
        
        return random.choice(responses)
    
    def _get_relevant_memories(self, player_name: str, query: str) -> list[str]:
        """获取相关记忆"""
        if hasattr(self.npc, 'memories'):
            return [
                str(m) for m in self.npc.memories 
                if player_name in str(m) or any(q in str(m) for q in query.split())
            ]
        return []
    
    def _extract_destination(self, description: str) -> str:
        """从描述中提取目的地"""
        # 简化实现
        keywords = ["前往", "去", "到"]
        for kw in keywords:
            if kw in description:
                parts = description.split(kw)
                if len(parts) > 1:
                    return parts[1].strip()[:10]
        return ""
    
    def _extract_target(self, description: str) -> str:
        """从描述中提取目标"""
        if "寻找" in description:
            return description.split("寻找")[1].strip()[:10]
        return ""
    
    def _format_list(self, items: list) -> str:
        """格式化列表"""
        if not items:
            return "  （无）"
        return "\n".join(f"  - {item}" for item in items)
    
    def get_status_report(self) -> str:
        """获取状态报告"""
        lines = [
            f"【{self.npc.name}的大脑状态】",
            "",
            self.emotion.format_status(),
            "",
            self.cognition.format_goals(),
            "",
            self.cognition.format_beliefs(5),
            "",
            self.memory_reasoning.format_patterns(),
        ]
        return "\n".join(lines)
