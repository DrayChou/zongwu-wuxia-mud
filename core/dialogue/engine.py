# -*- coding: utf-8 -*-
"""
对话引擎主类

整合意图识别、上下文管理、情感感知，生成智能回复
"""
from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

from .intent import IntentRecognizer, IntentType, Sentiment
from .context import DialogueContextManager, DialogueTurn

if TYPE_CHECKING:
    from ..npc import NPC
    from ..player import Player


@dataclass
class DialogueResponse:
    """
    对话回复
    
    包含回复内容和元信息
    """
    text: str                       # 回复文本
    emotion: str = ""               # 表达的情绪
    relationship_change: float = 0.0  # 关系值变化
    revealed_info: list[str] = field(default_factory=list)  # 透露的信息
    triggered_quest: str | None = None  # 触发的任务
    suggested_actions: list[str] = field(default_factory=list)  # 建议的行动


class DialogueEngine:
    """
    对话引擎
    
    负责生成NPC的智能回复
    """
    
    def __init__(self, llm_client=None):
        """
        Args:
            llm_client: LLM客户端
        """
        self.llm = llm_client
        self.intent_recognizer = IntentRecognizer(llm_client)
        self.context_manager = DialogueContextManager()
        
        # 配置
        self.max_context_length = 10
        self.enable_emotion_response = True
    
    async def dialogue(
        self,
        npc: "NPC",
        player: "Player",
        player_input: str,
        use_stream: bool = False
    ) -> DialogueResponse:
        """
        进行对话
        
        Args:
            npc: NPC对象
            player: 玩家对象
            player_input: 玩家输入
            use_stream: 是否使用流式输出
            
        Returns:
            对话回复
        """
        # 1. 获取或创建对话上下文
        context = self.context_manager.get_context(npc.id, player.name)
        
        # 2. 识别意图
        intent_analysis = await self.intent_recognizer.recognize(
            player_input,
            {"summary": context.get_summary()}
        )
        
        # 3. 记录玩家输入到上下文
        context.add_turn(
            player.name,
            player_input,
            intent=intent_analysis.intent.value
        )
        
        # 4. 更新话题
        for topic in intent_analysis.topics:
            context.add_topic(topic)
        
        # 5. 检索相关记忆
        relevant_memories = await self._retrieve_memories(
            npc, player.name, player_input
        )
        
        # 6. 评估当前关系
        relationship = npc.relationships.get(player.name, 0)
        
        # 7. 根据意图处理
        if intent_analysis.intent == IntentType.GREET:
            response = await self._handle_greet(
                npc, player, context, intent_analysis
            )
        elif intent_analysis.intent == IntentType.ASK_INFO:
            response = await self._handle_ask_info(
                npc, player, context, intent_analysis, relevant_memories
            )
        elif intent_analysis.intent == IntentType.ASK_HELP:
            response = await self._handle_ask_help(
                npc, player, context, intent_analysis
            )
        elif intent_analysis.intent == IntentType.THREATEN:
            response = await self._handle_threaten(
                npc, player, context, intent_analysis
            )
        elif intent_analysis.intent == IntentType.FLATTER:
            response = await self._handle_flatter(
                npc, player, context, intent_analysis
            )
        elif intent_analysis.intent == IntentType.INSULT:
            response = await self._handle_insult(
                npc, player, context, intent_analysis
            )
        elif intent_analysis.intent == IntentType.TRADE:
            response = await self._handle_trade(
                npc, player, context, intent_analysis
            )
        elif intent_analysis.intent == IntentType.GOODBYE:
            response = await self._handle_goodbye(
                npc, player, context, intent_analysis
            )
        else:
            # 通用回复
            response = await self._generate_generic_response(
                npc, player, context, intent_analysis, relevant_memories
            )
        
        # 8. 记录NPC回复到上下文
        context.add_turn(
            npc.name,
            response.text,
            emotion=response.emotion
        )
        
        # 9. 更新关系
        relationship_delta = self._calculate_relationship_change(
            intent_analysis, response
        )
        response.relationship_change = relationship_delta
        npc.relationships[player.name] = relationship + relationship_delta
        context.update_relationship(relationship_delta)
        
        # 10. 让NPC记住这次对话
        npc.remember_dialogue(
            player.name,
            player_input,
            response.text
        )
        
        return response
    
    async def _handle_greet(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent
    ) -> DialogueResponse:
        """处理问候"""
        relationship = npc.relationships.get(player.name, 0)
        
        # 根据关系选择问候语
        if relationship > 50:
            greetings = [
                f"哈哈，{player.name}！好久不见，近来可好？",
                f"{player.name}，见到你真高兴！快进来坐。",
                f"哟，{player.name}来了！正好，我刚泡了茶。",
            ]
        elif relationship > 0:
            greetings = [
                f"哦，是{player.name}啊。你好。",
                f"{player.name}，有什么我可以帮你的吗？",
                f"你好，{player.name}。",
            ]
        else:
            greetings = [
                f"（淡淡地看了你一眼）{player.name}。",
                f"有什么事吗，{player.name}？",
                f"嗯。",
            ]
        
        import random
        return DialogueResponse(
            text=random.choice(greetings),
            emotion="友好" if relationship > 0 else "冷淡"
        )
    
    async def _handle_ask_info(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent,
        memories
    ) -> DialogueResponse:
        """处理询问信息"""
        # 使用LLM生成信息回复
        if self.llm:
            prompt = self._build_info_prompt(npc, player, intent, memories)
            try:
                response_text = await self.llm.generate(prompt)
                return DialogueResponse(
                    text=response_text,
                    emotion="思考中"
                )
            except Exception:
                pass
        
        # 回退回复
        return DialogueResponse(
            text="这个嘛...我也不太清楚。你可以去问问别人。",
            emotion="困惑"
        )
    
    async def _handle_ask_help(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent
    ) -> DialogueResponse:
        """处理请求帮助"""
        relationship = npc.relationships.get(player.name, 0)
        
        # 根据关系决定是否帮助
        if relationship > 30:
            return DialogueResponse(
                text=f"{player.name}的事就是我的事！说吧，需要我帮什么忙？",
                emotion="热心",
                triggered_quest=self._check_available_quest(npc, player)
            )
        elif relationship > -20:
            return DialogueResponse(
                text="嗯...说来听听，如果不太麻烦的话我可以帮忙。",
                emotion="犹豫"
            )
        else:
            return DialogueResponse(
                text="哼，我为什么要帮你？",
                emotion="冷漠"
            )
    
    async def _handle_threaten(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent
    ) -> DialogueResponse:
        """处理威胁"""
        # 大幅降低关系
        return DialogueResponse(
            text="（脸色一沉）你这是在威胁我吗？好大的胆子！",
            emotion="愤怒",
            relationship_change=-20
        )
    
    async def _handle_flatter(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent
    ) -> DialogueResponse:
        """处理奉承"""
        import random
        
        # 根据NPC性格反应不同
        responses = [
            "哈哈，过奖了过奖了！",
            "（微微一笑）你这小嘴倒是挺甜的。",
            "哪里哪里，江湖上比我强的人多了去了。",
        ]
        
        return DialogueResponse(
            text=random.choice(responses),
            emotion="高兴",
            relationship_change=+3
        )
    
    async def _handle_insult(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent
    ) -> DialogueResponse:
        """处理侮辱"""
        return DialogueResponse(
            text="（怒目而视）你说什么？！有种再说一遍！",
            emotion="愤怒",
            relationship_change=-15
        )
    
    async def _handle_trade(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent
    ) -> DialogueResponse:
        """处理交易"""
        return DialogueResponse(
            text="想要买东西？我这里确实有一些...不过价格可不便宜。",
            emotion="精明",
            suggested_actions=["查看商品", "讨价还价"]
        )
    
    async def _handle_goodbye(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent
    ) -> DialogueResponse:
        """处理告别"""
        relationship = npc.relationships.get(player.name, 0)
        
        if relationship > 50:
            text = f"这就走了？{player.name}，有空常来啊！"
        elif relationship > 0:
            text = "慢走，有需要随时来找我。"
        else:
            text = "不送。"
        
        return DialogueResponse(
            text=text,
            emotion="不舍" if relationship > 50 else "平静"
        )
    
    async def _generate_generic_response(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent,
        memories
    ) -> DialogueResponse:
        """生成通用回复"""
        # 使用LLM生成回复
        if self.llm:
            prompt = self._build_generic_prompt(npc, player, context, intent, memories)
            try:
                response_text = await self.llm.generate(prompt)
                return DialogueResponse(
                    text=response_text,
                    emotion="平静"
                )
            except Exception:
                pass
        
        # 回退到模板回复
        import random
        generic_responses = [
            "嗯，我听着呢。",
            "（点点头）",
            "有意思，继续说。",
            "这样啊...",
        ]
        
        return DialogueResponse(
            text=random.choice(generic_responses),
            emotion="平静"
        )
    
    async def _retrieve_memories(
        self,
        npc: "NPC",
        player_name: str,
        query: str
    ) -> list[str]:
        """检索相关记忆"""
        if not hasattr(npc, 'memories'):
            return []
        
        # 简化实现：返回包含玩家名或关键词的记忆
        memories = []
        keywords = set(query.split())
        
        for memory in npc.memories:
            mem_str = str(memory)
            if player_name in mem_str:
                memories.append(mem_str)
            elif keywords & set(mem_str.split()):
                memories.append(mem_str)
        
        return memories[:5]
    
    def _calculate_relationship_change(
        self,
        intent,
        response: DialogueResponse
    ) -> float:
        """计算关系值变化"""
        base_change = 0.0
        
        # 基于意图
        if intent.sentiment == Sentiment.POSITIVE:
            base_change += 1
        elif intent.sentiment == Sentiment.NEGATIVE:
            base_change -= 1
        
        # 特定意图
        if intent.intent == IntentType.INSULT:
            base_change -= 5
        elif intent.intent == IntentType.THREATEN:
            base_change -= 10
        elif intent.intent == IntentType.FLATTER:
            base_change += 2
        elif intent.intent == IntentType.ASK_HELP:
            base_change += 1  # 愿意帮助会增加好感
        
        # 响应的情绪
        if response.emotion == "愤怒":
            base_change -= 3
        elif response.emotion == "高兴":
            base_change += 1
        
        return base_change
    
    def _check_available_quest(
        self,
        npc: "NPC",
        player: "Player"
    ) -> str | None:
        """检查是否有可用任务"""
        # 简化实现
        return None
    
    def _build_info_prompt(
        self,
        npc: "NPC",
        player: "Player",
        intent,
        memories
    ) -> str:
        """构建信息查询的prompt"""
        return f"""你是{npc.name}，正在回答{player.name}的问题。

问题：{intent.entities}

相关记忆：
{self._format_list(memories[:3])}

请根据你的知识和记忆回答。如果不确定，可以说"我不太清楚"。
回答要简洁，50字以内。
"""
    
    def _build_generic_prompt(
        self,
        npc: "NPC",
        player: "Player",
        context,
        intent,
        memories
    ) -> str:
        """构建通用回复的prompt"""
        recent_turns = context.get_recent(3)
        
        return f"""你是{npc.name}，正在与{player.name}对话。

你的性格：{getattr(npc, 'personality', {})}
对{player.name}的关系：{npc.relationships.get(player.name, 0)}（-100到+100）

最近对话：
{self._format_turns(recent_turns)}

相关记忆：
{self._format_list(memories[:3])}

{player.name}说："{context.turns[-1].content if context.turns else ''}"
意图：{intent.intent.value}

请生成自然、口语化的回应，符合你的人设和情绪。
80字以内。
"""
    
    def _format_list(self, items: list) -> str:
        """格式化列表"""
        if not items:
            return "  （无）"
        return "\n".join(f"  - {item[:50]}" for item in items)
    
    def _format_turns(self, turns: list[DialogueTurn]) -> str:
        """格式化对话回合"""
        if not turns:
            return "  （对话刚开始）"
        return "\n".join(f"  {t.speaker}: {t.content[:30]}" for t in turns)
