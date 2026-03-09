# -*- coding: utf-8 -*-
"""
AI任务生成器

根据玩家特征和世界状态生成个性化任务
"""
from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING
from enum import Enum
import json
import random

if TYPE_CHECKING:
    from ..player import Player
    from ..world import World


class QuestTheme(Enum):
    """任务主题"""
    COMBAT = "战斗"           # 战斗挑战
    EXPLORATION = "探索"      # 探索发现
    SOCIAL = "社交"           # 人际关系
    MYSTERY = " mystery"      # 解谜调查
    MORAL = "道德"            # 道德抉择
    GROWTH = "成长"           # 个人成长


class QuestDifficulty(Enum):
    """任务难度"""
    EASY = 1
    NORMAL = 2
    HARD = 3
    EXPERT = 4
    MASTER = 5


@dataclass
class QuestObjective:
    """任务目标"""
    description: str
    type: str                   # kill, fetch, talk, explore, etc.
    target: str                 # 目标对象
    amount: int = 1
    location: str = ""
    optional: bool = False
    hidden: bool = False        # 隐藏目标（剧情 reveal）


@dataclass
class QuestReward:
    """任务奖励"""
    exp: int = 0
    money: int = 0
    items: list[str] = field(default_factory=list)
    reputation: dict[str, int] = field(default_factory=dict)  # 势力: 变化
    skills: list[str] = field(default_factory=list)  # 可能学会的武功
    title: str = ""             # 可能获得的称号


@dataclass
class QuestChoice:
    """任务抉择点"""
    description: str            # 情境描述
    options: list[dict]         # 选项列表
    consequence_hint: str = ""  # 后果提示（模糊）


@dataclass
class GeneratedQuest:
    """
    生成的任务
    
    包含完整的任务定义
    """
    id: str
    name: str
    description: str
    theme: QuestTheme
    difficulty: QuestDifficulty
    
    # 任务结构
    objectives: list[QuestObjective]
    choices: list[QuestChoice]      # 道德/剧情抉择点
    
    # 奖励
    rewards: QuestReward
    
    # 剧情
    intro: str                      # 任务开场
    climax: str                     # 高潮剧情
    ending_variants: list[str]      # 不同结局
    
    # 元数据
    estimated_time: int             # 预计完成时间（分钟）
    related_npcs: list[str]         # 相关NPC
    locations: list[str]            # 涉及地点
    prerequisites: dict             # 前置条件
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "theme": self.theme.value,
            "difficulty": self.difficulty.name,
            "objectives": [
                {
                    "description": o.description,
                    "type": o.type,
                    "target": o.target,
                    "amount": o.amount,
                }
                for o in self.objectives
            ],
            "rewards": {
                "exp": self.rewards.exp,
                "money": self.rewards.money,
                "items": self.rewards.items,
            },
            "estimated_time": self.estimated_time,
        }


class QuestGenerator:
    """
    AI任务生成器
    
    根据玩家特征生成个性化任务
    """
    
    # 任务模板（用于LLM不可用时的回退）
    QUEST_TEMPLATES = {
        QuestTheme.COMBAT: [
            {
                "name": "清除{location}的{enemy}",
                "description": "{location}附近出现了{enemy}，危害百姓，需要有人去清理。",
                "objective_type": "kill",
            },
            {
                "name": "挑战{npc}",
                "description": "{npc}在寻找对手比武，听说你的武功不错，想要切磋一下。",
                "objective_type": "defeat",
            },
        ],
        QuestTheme.EXPLORATION: [
            {
                "name": "探索{location}",
                "description": "有传言说{location}藏着秘密，去调查一下。",
                "objective_type": "explore",
            },
            {
                "name": "寻找{item}",
                "description": "有人需要{item}，听说在{location}附近可以找到。",
                "objective_type": "fetch",
            },
        ],
        QuestTheme.SOCIAL: [
            {
                "name": "调解纠纷",
                "description": "{npc1}和{npc2}之间产生了矛盾，需要有人调解。",
                "objective_type": "talk",
            },
            {
                "name": "传递消息",
                "description": "帮{npc}带个口信给{target}。",
                "objective_type": "deliver",
            },
        ],
        QuestTheme.MYSTERY: [
            {
                "name": "调查{event}",
                "description": "{location}发生了奇怪的{event}，需要调查真相。",
                "objective_type": "investigate",
            },
        ],
    }
    
    def __init__(self, llm_client=None):
        """
        Args:
            llm_client: LLM客户端
        """
        self.llm = llm_client
    
    async def generate_personal_quest(
        self,
        player: "Player",
        world: "World",
        context: dict = None
    ) -> GeneratedQuest | None:
        """
        为玩家生成个性化任务
        
        Args:
            player: 玩家对象
            world: 世界对象
            context: 额外上下文
            
        Returns:
            生成的任务，或None
        """
        context = context or {}
        
        # 1. 分析玩家特征
        player_profile = self._analyze_player(player)
        
        # 2. 确定任务主题
        theme = self._select_theme(player_profile)
        
        # 3. 确定难度
        difficulty = self._calculate_difficulty(player)
        
        # 4. 使用LLM生成任务
        if self.llm:
            try:
                quest = await self._generate_with_llm(
                    player, player_profile, theme, difficulty, world
                )
                if quest:
                    return quest
            except Exception as e:
                print(f"LLM任务生成失败: {e}")
        
        # 5. 回退到模板生成
        return self._generate_from_template(
            player, theme, difficulty, world
        )
    
    async def generate_quest_chain(
        self,
        player: "Player",
        world: "World",
        theme: QuestTheme,
        length: int = 3
    ) -> list[GeneratedQuest]:
        """
        生成任务链
        
        Args:
            player: 玩家对象
            world: 世界对象
            theme: 任务主题
            length: 任务链长度
            
        Returns:
            任务列表
        """
        quests = []
        
        for i in range(length):
            quest = await self.generate_personal_quest(player, world, {
                "chain_position": i + 1,
                "chain_total": length,
                "theme": theme,
                "previous_quests": [q.id for q in quests]
            })
            
            if quest:
                quest.chain_position = i + 1
                quest.chain_total = length
                
                # 设置前置条件
                if i > 0:
                    quest.prerequisites["completed_quest"] = quests[-1].id
                
                quests.append(quest)
        
        return quests
    
    def _analyze_player(self, player: "Player") -> dict:
        """
        分析玩家特征
        
        Args:
            player: 玩家对象
            
        Returns:
            玩家画像
        """
        # 计算战斗偏好
        combat_preference = 0.5
        if hasattr(player, 'kill_count'):
            combat_preference = min(1.0, player.kill_count / 10)
        
        # 计算社交偏好
        social_preference = 0.5
        if hasattr(player, 'friends'):
            social_preference = min(1.0, len(player.friends) / 5)
        
        # 计算探索偏好（基于去过的地方数）
        exploration_preference = 0.3
        
        # 确定玩家类型
        if combat_preference > 0.7:
            player_type = "战斗狂"
        elif social_preference > 0.7:
            player_type = "社交家"
        elif exploration_preference > 0.7:
            player_type = "探险家"
        else:
            player_type = "均衡型"
        
        return {
            "type": player_type,
            "combat_preference": combat_preference,
            "social_preference": social_preference,
            "exploration_preference": exploration_preference,
            "level": player.level,
            "sect": player.sect,
            "title": player.title,
            "recent_actions": getattr(player, 'recent_actions', []),
        }
    
    def _select_theme(self, player_profile: dict) -> QuestTheme:
        """根据玩家画像选择任务主题"""
        preferences = {
            QuestTheme.COMBAT: player_profile["combat_preference"],
            QuestTheme.SOCIAL: player_profile["social_preference"],
            QuestTheme.EXPLORATION: player_profile["exploration_preference"],
        }
        
        # 添加一些随机性
        for theme in preferences:
            preferences[theme] += random.uniform(-0.1, 0.1)
        
        # 选择最高分的主题
        return max(preferences, key=preferences.get)
    
    def _calculate_difficulty(self, player: "Player") -> QuestDifficulty:
        """计算适合玩家的难度"""
        level = player.level
        
        if level < 10:
            return QuestDifficulty.EASY
        elif level < 30:
            return QuestDifficulty.NORMAL
        elif level < 50:
            return QuestDifficulty.HARD
        elif level < 80:
            return QuestDifficulty.EXPERT
        else:
            return QuestDifficulty.MASTER
    
    async def _generate_with_llm(
        self,
        player: "Player",
        player_profile: dict,
        theme: QuestTheme,
        difficulty: QuestDifficulty,
        world: "World"
    ) -> GeneratedQuest | None:
        """使用LLM生成任务"""
        
        # 获取世界信息
        current_location = world.get_location(player.location)
        nearby_npcs = self._get_nearby_npcs(world, player.location)
        
        prompt = f"""为以下玩家生成一个武侠风格的任务。

玩家信息：
- 名字：{player.name}
- 等级：{player.level}
- 类型：{player_profile['type']}
- 门派：{player.sect or '无门无派'}
- 称号：{player.title}
- 当前地点：{current_location.name if current_location else '未知'}

玩家偏好：
- 战斗偏好：{player_profile['combat_preference']:.0%}
- 社交偏好：{player_profile['social_preference']:.0%}
- 探索偏好：{player_profile['exploration_preference']:.0%}

任务要求：
- 主题：{theme.value}
- 难度：{difficulty.name}（适合{player.level}级玩家）
- 必须有道德抉择点
- 涉及NPC：{', '.join(random.sample(nearby_npcs, min(2, len(nearby_npcs)))) if nearby_npcs else '随机NPC'}
- 预计完成时间：10-30分钟
- 任务描述要有武侠意境

生成内容要求：
1. 任务名称（简洁有力）
2. 任务描述（100字以内，有画面感）
3. 主要目标（2-3个步骤）
4. 道德抉择点（至少1个）
5. 奖励设计
6. 剧情分支（至少2种结局）

返回JSON格式。
"""
        
        response = await self.llm.generate(prompt)
        
        # 解析JSON
        try:
            data = json.loads(response)
            
            return GeneratedQuest(
                id=f"gen_quest_{random.randint(1000, 9999)}",
                name=data["name"],
                description=data["description"],
                theme=theme,
                difficulty=difficulty,
                objectives=[
                    QuestObjective(
                        description=o["description"],
                        type=o.get("type", "talk"),
                        target=o.get("target", ""),
                        amount=o.get("amount", 1)
                    )
                    for o in data.get("objectives", [])
                ],
                choices=[
                    QuestChoice(
                        description=c["description"],
                        options=c.get("options", [])
                    )
                    for c in data.get("choices", [])
                ],
                rewards=QuestReward(
                    exp=data.get("rewards", {}).get("exp", 100),
                    money=data.get("rewards", {}).get("money", 50),
                    items=data.get("rewards", {}).get("items", []),
                ),
                intro=data.get("intro", ""),
                climax=data.get("climax", ""),
                ending_variants=data.get("endings", []),
                estimated_time=data.get("estimated_time", 20),
                related_npcs=data.get("related_npcs", []),
                locations=data.get("locations", []),
                prerequisites={}
            )
        
        except (json.JSONDecodeError, KeyError) as e:
            print(f"解析LLM响应失败: {e}")
            return None
    
    def _generate_from_template(
        self,
        player: "Player",
        theme: QuestTheme,
        difficulty: QuestDifficulty,
        world: "World"
    ) -> GeneratedQuest:
        """从模板生成任务"""
        templates = self.QUEST_TEMPLATES.get(theme, [])
        if not templates:
            templates = self.QUEST_TEMPLATES[QuestTheme.COMBAT]
        
        template = random.choice(templates)
        
        # 获取地点和NPC
        location = world.get_location(player.location)
        location_name = location.name if location else "某地"
        
        # 填充模板
        name = template["name"].format(
            location=location_name,
            enemy="山贼",
            npc="神秘人",
            item="珍贵药材",
            npc1="张三",
            npc2="李四",
            target="王五",
            event="怪事"
        )
        
        description = template["description"].format(
            location=location_name,
            enemy="山贼",
            npc="神秘人",
            item="珍贵药材",
            npc1="张三",
            npc2="李四",
            target="王五",
            event="怪事"
        )
        
        # 根据难度设置奖励
        base_exp = 100 * difficulty.value
        base_money = 50 * difficulty.value
        
        return GeneratedQuest(
            id=f"tpl_quest_{random.randint(1000, 9999)}",
            name=name,
            description=description,
            theme=theme,
            difficulty=difficulty,
            objectives=[
                QuestObjective(
                    description=f"完成{template['objective_type']}目标",
                    type=template["objective_type"],
                    target="目标",
                    amount=difficulty.value
                )
            ],
            choices=[],
            rewards=QuestReward(
                exp=base_exp,
                money=base_money
            ),
            intro=description,
            climax="",
            ending_variants=["完成任务"],
            estimated_time=15 * difficulty.value,
            related_npcs=[],
            locations=[location_name],
            prerequisites={}
        )
    
    def _get_nearby_npcs(self, world: "World", location_id: str) -> list[str]:
        """获取附近的NPC"""
        location = world.get_location(location_id)
        if not location:
            return []
        
        return [npc_id for npc_id in location.npcs if not npc_id.startswith("player_")]


# 便捷函数
async def generate_quest_for_player(
    player: "Player",
    world: "World",
    llm_client=None
) -> GeneratedQuest | None:
    """
    为玩家生成任务的便捷函数
    
    Args:
        player: 玩家对象
        world: 世界对象
        llm_client: LLM客户端
        
    Returns:
        生成的任务
    """
    generator = QuestGenerator(llm_client)
    return await generator.generate_personal_quest(player, world)
