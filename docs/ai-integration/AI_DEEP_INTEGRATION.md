# 综武MUD AI深度集成方案

> 本文档详细描述如何将AI深度融入游戏，打造真正的智能武侠世界。
> 
> 最后更新：2026-03-08

---

## 1. 愿景

### 1.1 核心目标

让每一个NPC都成为有"灵魂"的角色，能够：
- **独立思考**：基于自己的性格、记忆做出决策
- **情感交流**：理解玩家话语的情感，给予恰当回应
- **关系演化**：与玩家和其他NPC建立复杂的关系网
- **故事创造**：主动创造有趣的故事和冲突

### 1.2 AI应用场景

```
┌─────────────────────────────────────────────────────────────┐
│                    AI应用场景全景                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ NPC大脑  │  │ 智能对话 │  │ 动态叙事 │  │ AI-GM    │   │
│  │          │  │          │  │          │  │          │   │
│  │ 认知架构 │  │ 情感理解 │  │ 任务生成 │  │ 世界事件 │   │
│  │ 决策系统 │  │ 意图识别 │  │ 剧情分支 │  │ 冲突仲裁 │   │
│  │ 记忆推理 │  │ 个性化回应│  │ 故事润色 │  │ 平衡调整 │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │ 内容生成 │  │ 玩家建模 │  │ 反作弊   │                  │
│  │          │  │          │  │          │                  │
│  │ NPC背景  │  │ 行为分析 │  │ 异常检测 │                  │
│  │ 地点描述 │  │ 偏好学习 │  │ 公平维护 │                  │
│  │ 武功招式 │  │ 流失预测 │  │          │                  │
│  └──────────┘  └──────────┘  └──────────┘                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. NPC大脑架构

### 2.1 认知系统

```python
# core/npc_brain/cognition.py
from dataclasses import dataclass, field
from typing import dict, list
from enum import Enum


class EmotionalState(Enum):
    """情绪状态"""
    CALM = "平静"
    HAPPY = "高兴"
    ANGRY = "愤怒"
    SAD = "悲伤"
    FEARFUL = "恐惧"
    EXCITED = "兴奋"
    BORED = "无聊"


@dataclass
class Belief:
    """信念 - NPC对世界的认知"""
    subject: str          # 信念对象
    predicate: str        # 信念内容
    confidence: float     # 确信度 0-1
    source: str           # 信息来源
    timestamp: float      # 形成时间
    
    # 例如: Belief(
    #   subject="张三",
    #   predicate="是个善良的人",
    #   confidence=0.8,
    #   source="亲眼所见",
    #   timestamp=1234567890
    # )


@dataclass
class Goal:
    """目标 - NPC的追求"""
    description: str
    priority: int         # 1-10
    deadline: float | None
    subgoals: list["Goal"] = field(default_factory=list)
    progress: float = 0.0  # 0-1


@dataclass
class Emotion:
    """情绪 - 当前情感状态"""
    state: EmotionalState
    intensity: float      # 0-1 强度
    trigger: str          # 触发事件
    decay_rate: float     # 衰减速度


class NPCBrain:
    """
    NPC认知架构 - 模拟人类思维过程
    """
    
    def __init__(self, npc, llm_client):
        self.npc = npc
        self.llm = llm_client
        
        # 认知组件
        self.beliefs: dict[str, list[Belief]] = {}  # 信念库
        self.goals: list[Goal] = []                  # 目标栈
        self.emotions: list[Emotion] = []            # 情绪状态
        self.memories: list[Memory] = []             # 工作记忆
        
        # 认知参数
        self.attention_span = 5      # 注意力范围
        self.planning_depth = 3      # 规划深度
        self.risk_tolerance = 0.5    # 风险容忍度
    
    async def think(self, context: WorldContext) -> Action:
        """
        NPC思考循环 - 每游戏时间 tick 调用
        """
        # 1. 感知过滤
        perceptions = self._perceive(context)
        
        # 2. 更新信念
        for p in perceptions:
            self._update_beliefs(p)
        
        # 3. 更新情绪
        self._update_emotions(perceptions)
        
        # 4. 评估目标
        self._evaluate_goals()
        
        # 5. 生成行动计划
        plan = await self._create_plan(context)
        
        # 6. 选择行动
        action = self._select_action(plan)
        
        return action
    
    async def _create_plan(self, context: WorldContext) -> Plan:
        """
        使用LLM进行深度规划
        """
        prompt = f"""
        你是{self.npc.name}，正在思考下一步行动。
        
        你的性格：{self._describe_personality()}
        当前情绪：{self._describe_emotions()}
        当前目标：{[g.description for g in self.goals[:3]]}
        
        重要信念：
        {self._format_top_beliefs(5)}
        
        近期记忆：
        {self._format_recent_memories(3)}
        
        当前情况：
        {context.describe()}
        
        基于以上，规划你接下来3个行动步骤。
        考虑：可行性、风险、收益、与目标的关联。
        
        返回JSON格式：
        {{
            "reasoning": "思考过程",
            "plan": [
                {{
                    "action": "行动描述",
                    "target": "目标对象",
                    "expected_outcome": "预期结果",
                    "risk": "风险评估"
                }},
                ...
            ]
        }}
        """
        
        response = await self.llm.generate(prompt)
        return Plan.from_json(response)
```

### 2.2 记忆推理系统

```python
# core/npc_brain/memory_reasoning.py
class MemoryReasoning:
    """
    基于记忆的推理系统
    """
    
    def __init__(self, brain: NPCBrain):
        self.brain = brain
    
    async def infer_intent(self, actor: str, action: str) -> str:
        """
        推断他人行为意图
        """
        # 检索与该演员相关的所有记忆
        relevant = self._retrieve_memories_about(actor)
        
        prompt = f"""
        基于对{actor}的了解，推断其行为意图。
        
        该演员历史行为：
        {self._format_memories(relevant)}
        
        当前行为：{action}
        
        你的性格：{self.brain.npc.personality}
        
        推断：
        1. 该行为的可能意图
        2. 对你目标的影响
        3. 你应该如何回应
        """
        
        return await self.brain.llm.generate(prompt)
    
    async def predict_behavior(self, actor: str, situation: str) -> Prediction:
        """
        预测他人在特定情境下的行为
        """
        # 检索类似情境下的历史行为
        similar = self._retrieve_similar_situations(situation)
        
        prompt = f"""
        预测{actor}在以下情境的行为：
        
        情境：{situation}
        
        该演员过去类似情境下的行为：
        {self._format_memories(similar)}
        
        预测：
        1. 最可能的行为
        2. 备选行为
        3. 置信度
        """
        
        response = await self.brain.llm.generate(prompt)
        return Prediction.from_json(response)
    
    def detect_contradiction(self, new_belief: Belief) -> list[Belief]:
        """
        检测新信念与现有信念的矛盾
        """
        contradictions = []
        
        for subject, beliefs in self.brain.beliefs.items():
            if subject == new_belief.subject:
                for belief in beliefs:
                    if self._is_contradictory(belief, new_belief):
                        contradictions.append(belief)
        
        return contradictions
```

### 2.3 情感系统

```python
# core/npc_brain/emotion.py
class EmotionSystem:
    """
    NPC情感系统
    """
    
    EMOTION_RULES = {
        # 事件 -> 情绪变化规则
        "being_attacked": {
            EmotionalState.CALM: EmotionalState.ANGRY,
            EmotionalState.HAPPY: EmotionalState.ANGRY,
            EmotionalState.FEARFUL: EmotionalState.FEARFUL,  # 加剧
        },
        "receiving_gift": {
            EmotionalState.CALM: EmotionalState.HAPPY,
            EmotionalState.ANGRY: EmotionalState.CALM,
            EmotionalState.SAD: EmotionalState.CALM,
        },
        "witnessing_injustice": {
            EmotionalState.CALM: EmotionalState.ANGRY,
            # 正义型NPC更愤怒
        },
    }
    
    def __init__(self, brain: NPCBrain):
        self.brain = brain
        self.current_emotion = Emotion(
            state=EmotionalState.CALM,
            intensity=0.5,
            trigger="初始状态",
            decay_rate=0.1
        )
    
    def process_event(self, event: GameEvent):
        """
        处理事件，更新情绪
        """
        # 基础规则
        if event.event_type in self.EMOTION_RULES:
            rule = self.EMOTION_RULES[event.event_type]
            if self.current_emotion.state in rule:
                new_state = rule[self.current_emotion.state]
                self._transition_to(new_state, event.description)
        
        # 性格修正
        self._apply_personality_modifiers(event)
        
        # 衰减旧情绪
        self._decay_emotions()
    
    def _apply_personality_modifiers(self, event: GameEvent):
        """
        根据性格调整情绪反应
        """
        personality = self.brain.npc.personality
        
        # 易怒型NPC更容易愤怒
        if event.event_type == "being_insulted":
            if personality.get("temper", 50) > 70:
                self._intensify_emotion(0.3)
        
        # 冷静型NPC更快平复
        if personality.get("calmness", 50) > 70:
            self.current_emotion.decay_rate *= 1.5
    
    def get_mood_description(self) -> str:
        """
        获取当前心情描述（用于对话）
        """
        intensity_desc = {
            (0, 0.3): "略微",
            (0.3, 0.6): "",
            (0.6, 0.8): "非常",
            (0.8, 1.0): "极度"
        }
        
        for (low, high), desc in intensity_desc.items():
            if low <= self.current_emotion.intensity < high:
                return f"{desc}{self.current_emotion.state.value}"
        
        return self.current_emotion.state.value
```

---

## 3. 智能对话系统

### 3.1 对话引擎

```python
# core/dialogue/engine.py
class DialogueEngine:
    """
    智能对话引擎
    """
    
    def __init__(self, llm_client):
        self.llm = llm_client
        self.context_window = 10  # 保留最近10轮对话
    
    async def dialogue(
        self,
        npc: NPC,
        player: Player,
        player_input: str,
        dialogue_history: list[DialogueTurn]
    ) -> DialogueResponse:
        """
        生成对话回应
        """
        
        # 1. 分析玩家输入
        analysis = await self._analyze_input(player_input)
        
        # 2. 检索相关记忆
        relevant_memories = await self._retrieve_context(
            npc, 
            query=player_input,
            player_name=player.name
        )
        
        # 3. 评估当前关系
        relationship = npc.get_relationship_with(player.name)
        
        # 4. 生成回应
        prompt = self._build_dialogue_prompt(
            npc=npc,
            player=player,
            player_input=player_input,
            analysis=analysis,
            memories=relevant_memories,
            relationship=relationship,
            history=dialogue_history[-self.context_window:]
        )
        
        response_text = await self.llm.generate(prompt)
        
        # 5. 提取元信息
        metadata = await self._extract_metadata(response_text)
        
        # 6. 更新关系
        relationship.change(metadata.relationship_delta)
        
        # 7. 记录对话
        npc.remember_dialogue(player.name, player_input, response_text)
        
        return DialogueResponse(
            text=response_text,
            emotion=metadata.emotion,
            relationship_change=metadata.relationship_delta,
            revealed_information=metadata.revealed_info,
            triggered_quest=metadata.triggered_quest
        )
    
    def _build_dialogue_prompt(
        self,
        npc: NPC,
        player: Player,
        player_input: str,
        analysis: InputAnalysis,
        memories: list[Memory],
        relationship: Relationship,
        history: list[DialogueTurn]
    ) -> str:
        """
        构建对话提示词
        """
        return f"""
=== 角色设定 ===
你是{npc.name}，{npc.age}岁，{npc.sect}的{npc.position}。
性格：{self._describe_personality(npc.personality)}
当前情绪：{npc.brain.emotion_system.get_mood_description()}

=== 对玩家的认知 ===
玩家名字：{player.name}
玩家称号：{player.title}
与你的关系：{relationship.describe()}

重要记忆：
{self._format_memories(memories, max_items=5)}

=== 对话历史 ===
{self._format_history(history)}

=== 当前情况 ===
玩家说："{player_input}"
玩家意图：{analysis.intent}
情绪分析：{analysis.emotion}
可能的潜台词：{analysis.subtext}

=== 回应要求 ===
1. 严格符合角色设定和性格
2. 体现你对玩家的态度和记忆
3. 回应要自然口语化，避免说教
4. 可以透露信息、请求帮助、表达情感
5. 80字以内
6. 如果是问句，要有信息量地回应

你的回应：
"""
```

### 3.2 意图识别

```python
# core/dialogue/intent.py
class IntentRecognizer:
    """
    玩家意图识别
    """
    
    INTENT_CATEGORIES = [
        "greet",          # 问候
        "ask_info",       # 询问信息
        "ask_help",       # 请求帮助
        "threaten",       # 威胁
        "flatter",        # 奉承
        "insult",         # 侮辱
        "trade",          # 交易
        "inquire_quest",  # 询问任务
        "social_chat",    # 闲聊
        "goodbye",        # 告别
        "confess",        # 表白/坦白
        "challenge",      # 挑战
    ]
    
    async def recognize(
        self, 
        text: str, 
        context: DialogueContext
    ) -> IntentAnalysis:
        """
        识别玩家意图
        """
        # 使用LLM进行意图分类
        prompt = f"""
        分析玩家话语的意图和情感。
        
        玩家说："{text}"
        对话上下文：{context.summary}
        
        分析：
        1. 主要意图（从预定义类别中选择）
        2. 置信度
        3. 隐含意图（如果有）
        4. 情感极性（正面/负面/中性）
        5. 急迫程度
        
        返回JSON格式。
        """
        
        response = await self.llm.generate(prompt)
        return IntentAnalysis.from_json(response)
    
    def quick_recognize(self, text: str) -> str:
        """
        快速意图识别（规则-based，无LLM延迟）
        """
        text = text.lower()
        
        # 规则匹配
        patterns = {
            "greet": ["你好", "您好", "哈喽", "在吗", "嗨"],
            "ask_info": ["请问", "你知道", "告诉我", "在哪", "是谁"],
            "ask_help": ["帮我", "求助", "救我", "能不能帮我"],
            "threaten": ["杀了你", "不想活了", "给我小心", "走着瞧"],
            "flatter": ["你真美", "好厉害", "佩服", "敬仰"],
            "insult": ["混蛋", "废物", "垃圾", "去死"],
            "trade": ["买", "卖", "多少钱", "交易"],
            "goodbye": ["再见", "拜拜", "告辞", "走了"],
        }
        
        for intent, keywords in patterns.items():
            if any(kw in text for kw in keywords):
                return intent
        
        return "unknown"
```

---

## 4. 动态叙事系统

### 4.1 任务生成器

```python
# core/narrative/quest_generator.py
class QuestGenerator:
    """
    AI驱动的动态任务生成
    """
    
    async def generate_personal_quest(
        self,
        player: Player,
        context: WorldContext
    ) -> Quest:
        """
        为玩家生成个性化任务
        """
        
        # 分析玩家特征
        player_profile = self._analyze_player(player)
        
        prompt = f"""
        为以下玩家生成一个武侠任务。
        
        玩家画像：
        - 名字：{player.name}
        - 等级：{player.level}
        - 门派：{player.sect}
        - 称号：{player.title}
        - 偏好玩法：{player_profile.play_style}
        - 近期行为：{player_profile.recent_actions}
        - 当前地点：{player.location}
        
        世界状态：
        - 当前时间：{context.current_time}
        - 地点氛围：{context.location_atmosphere}
        - 活跃势力：{context.active_factions}
        
        任务要求：
        1. 任务目标与玩家行为模式相关
        2. 有道德抉择点
        3. 涉及至少2个NPC
        4. 有多种完成方式
        5. 结果会影响世界
        6. 任务描述要有武侠意境
        
        返回JSON格式任务定义。
        """
        
        quest_data = await self.llm.generate(prompt)
        return self._parse_quest(quest_data)
    
    async def generate_quest_chain(
        self,
        player: Player,
        theme: str,
        length: int = 3
    ) -> list[Quest]:
        """
        生成任务链
        """
        quests = []
        
        for i in range(length):
            quest = await self.generate_personal_quest(player, context)
            quest.chain_position = i + 1
            quest.chain_total = length
            
            if i > 0:
                quest.prerequisites = [quests[-1].quest_id]
            
            quests.append(quest)
        
        return quests
```

### 4.2 剧情润色

```python
# core/narrative/storyteller.py
class Storyteller:
    """
    AI故事讲述者 - 润色游戏事件
    """
    
    STYLE_PROMPTS = {
        "金庸": """
            金庸风格特点：
            - 大气磅礴，格局宏大
            - 人物刻画细腻
            - 融合历史文化
            - 武功描写富有诗意
        """,
        "古龙": """
            古龙风格特点：
            - 简洁有力，留白多
            - 悬疑感强
            - 对话机智
            - 意境大于描写
        """,
        "温瑞安": """
            温瑞安风格特点：
            - 快节奏，动作感强
            - 视觉冲击力强
            - 情感激烈
        """,
    }
    
    async def narrate_event(
        self,
        event: GameEvent,
        style: str = "金庸",
        player: Player = None
    ) -> str:
        """
        润色事件描述
        """
        style_prompt = self.STYLE_PROMPTS.get(style, "")
        
        prompt = f"""
        {style_prompt}
        
        将以下游戏事件改写成{style}风格的武侠小说段落。
        
        事件类型：{event.event_type}
        事件描述：{event.description}
        地点：{event.location}
        参与者：{event.participants}
        
        要求：
        1. 100-200字
        2. 突出武侠意境
        3. 有画面感和代入感
        4. 符合{style}的风格特点
        
        改写：
        """
        
        return await self.llm.generate(prompt)
    
    async def narrate_combat_turn(
        self,
        combat: CombatInstance,
        turn_result: TurnResult,
        style: str = "金庸"
    ) -> str:
        """
        润色战斗回合
        """
        prompt = f"""
        将以下战斗动作改写成武侠小说风格的描写。
        
        攻击者：{turn_result.attacker.name}
        防御者：{turn_result.defender.name}
        使用武功：{turn_result.skill_used}
        伤害：{turn_result.damage}
        是否暴击：{turn_result.is_critical}
        特殊效果：{turn_result.special_effects}
        
        当前气血：
        - {turn_result.attacker.name}: {turn_result.attacker.hp}/{turn_result.attacker.max_hp}
        - {turn_result.defender.name}: {turn_result.defender.hp}/{turn_result.defender.max_hp}
        
        要求：
        1. 突出武功特点
        2. 描写动作细节
        3. 体现双方状态
        4. 50-100字
        
        描写：
        """
        
        return await self.llm.generate(prompt)
```

---

## 5. AI Game Master

### 5.1 世界事件生成

```python
# core/gm/world_events.py
class AIGameMaster:
    """
    AI游戏主持人
    """
    
    def __init__(self, world: World, llm_client):
        self.world = world
        self.llm = llm_client
        self.event_history = []
        self.intervention_cooldown = 0
    
    async def world_tick(self):
        """
        每个游戏tick，评估是否生成世界事件
        """
        # 收集世界状态
        world_state = self._gather_world_state()
        
        # 决策是否需要干预
        if self._should_intervene(world_state):
            event = await self._generate_world_event(world_state)
            if event:
                await self._execute_event(event)
    
    async def _generate_world_event(
        self,
        world_state: WorldState
    ) -> WorldEvent | None:
        """
        AI生成世界事件
        """
        prompt = f"""
        作为武侠世界的幕后推手，评估当前世界状态。
        
        世界概况：
        {world_state.summary}
        
        活跃玩家：
        {world_state.active_players}
        
        各势力状态：
        {world_state.faction_status}
        
        近期事件：
        {world_state.recent_events}
        
        判断：
        1. 是否有NPC应该产生冲突？
        2. 是否有势力应该采取行动？
        3. 是否有隐藏剧情应该触发？
        4. 世界平衡是否需要调整？
        
        如果有值得生成的事件，返回事件JSON。
        否则返回null。
        """
        
        response = await self.llm.generate(prompt)
        
        if response and response != "null":
            return WorldEvent.from_json(response)
        return None
    
    async def arbitrate_conflict(self, conflict: Conflict) -> Resolution:
        """
        AI仲裁复杂冲突
        """
        prompt = f"""
        仲裁江湖冲突。
        
        冲突双方：{conflict.parties}
        冲突原因：{conflict.cause}
        当前局势：{conflict.situation}
        双方实力对比：{conflict.power_comparison}
        
        基于武侠小说的逻辑，决定：
        1. 冲突如何发展？
        2. 各方得失？
        3. 对江湖格局的影响？
        4. 玩家可能介入的方式？
        
        生成冲突解决叙事。
        """
        
        return await self.llm.generate(prompt)
```

---

## 6. 内容生成管道

### 6.1 NPC生成器

```python
# core/content/npc_generator.py
class NPCGenerator:
    """
    AI NPC生成器
    """
    
    async def generate_complete_npc(
        self,
        template: dict
    ) -> NPC:
        """
        生成完整的NPC
        """
        prompt = f"""
        为以下NPC生成完整的武侠背景。
        
        基础信息：
        姓名：{template['name']}
        性别：{template.get('gender', '男')}
        年龄：{template.get('age', '随机')}
        门派：{template['sect']}
        身份：{template['position']}
        地点：{template.get('location', '随机')}
        
        生成内容：
        1. 外貌描写（50字）
        2. 生平经历（200字）
        3. 武功特点（招式名称、风格）
        4. 性格特质（6个维度的数值）
        5. 人际关系（与其他NPC的关系）
        6. 秘密/动机（隐藏信息）
        7. 典型台词（3句）
        8. 日程安排（一天的活动）
        
        返回结构化JSON。
        """
        
        background = await self.llm.generate(prompt)
        return self._create_npc_from_background(template, background)
    
    async def generate_npc_relationships(
        self,
        npcs: list[NPC]
    ) -> list[Relationship]:
        """
        为一批NPC生成合理的关系网
        """
        prompt = f"""
        为以下NPC群体设计关系网络。
        
        NPC列表：
        {self._format_npc_list(npcs)}
        
        要求：
        1. 考虑门派、年龄、性格
        2. 包含师徒、兄弟、仇敌、恋人
        3. 有合理的矛盾冲突
        4. 部分关系对玩家隐藏
        
        返回关系列表JSON。
        """
        
        return await self.llm.generate(prompt)
```

---

## 7. 实施路线

### 阶段1: NPC大脑 (Week 1-2)
- [ ] 实现认知架构
- [ ] 实现情感系统
- [ ] 集成到现有NPC
- [ ] 基础测试

### 阶段2: 对话系统 (Week 3-4)
- [ ] 意图识别
- [ ] 对话引擎
- [ ] 关系追踪
- [ ] A/B测试

### 阶段3: 叙事系统 (Week 5-6)
- [ ] 任务生成器
- [ ] 剧情润色
- [ ] 玩家测试

### 阶段4: AI-GM (Week 7-8)
- [ ] 世界事件生成
- [ ] 冲突仲裁
- [ ] 完整测试

---

## 8. 相关文档

- [开发路线图](../roadmap/DEVELOPMENT_ROADMAP.md) - 整体开发计划
- [玩家体验设计](../player-experience/PLAYER_EXPERIENCE_DESIGN.md) - 体验优化
