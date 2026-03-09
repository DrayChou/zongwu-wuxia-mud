# -*- coding: utf-8 -*-
"""
故事讲述者

润色游戏文本，提供沉浸式的叙事体验
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..player import Player


class Storyteller:
    """
    故事讲述者
    
    使用AI润色游戏事件，提供武侠小说风格的叙事
    """
    
    # 不同风格的提示词模板
    STYLE_PROMPTS = {
        "金庸": """
金庸风格特点：
- 大气磅礴，格局宏大
- 人物刻画细腻，心理描写丰富
- 融合历史文化，有文化底蕴
- 武功描写富有诗意，招式名称优雅
- 情感细腻，儿女情长
""",
        "古龙": """
古龙风格特点：
- 简洁有力，留白多，意味深长
- 悬疑感强，情节紧凑
- 对话机智，充满机锋
- 意境大于描写，氛围感强
- 短句为主，节奏快
""",
        "温瑞安": """
温瑞安风格特点：
- 快节奏，动作感强
- 视觉冲击力强，画面感鲜明
- 情感激烈，爱憎分明
- 打斗场面热血澎湃
- 多用感官描写
""",
        "梁羽生": """
梁羽生风格特点：
- 文雅优美，诗词典故多
- 历史感强，融入真实历史
- 人物正直侠义
- 武功描写注重内功心法
- 情感含蓄典雅
""",
    }
    
    def __init__(self, llm_client=None):
        """
        Args:
            llm_client: LLM客户端
        """
        self.llm = llm_client
    
    async def narrate_event(
        self,
        event_description: str,
        participants: list[str],
        location: str,
        style: str = "金庸",
        player: "Player" = None
    ) -> str:
        """
        润色事件描述
        
        Args:
            event_description: 事件描述
            participants: 参与者列表
            location: 地点
            style: 叙事风格
            player: 玩家对象（可选）
            
        Returns:
            润色后的文本
        """
        style_prompt = self.STYLE_PROMPTS.get(style, self.STYLE_PROMPTS["金庸"])
        
        player_context = ""
        if player:
            player_context = f"\n主角：{player.name}，{player.title}"
        
        prompt = f"""{style_prompt}

将以下游戏事件改写成{style}风格的武侠小说段落。

事件：{event_description}
地点：{location}
参与者：{', '.join(participants)}{player_context}

要求：
1. 100-200字
2. 突出武侠意境和画面感
3. 有环境描写烘托氛围
4. 符合{style}的风格特点
5. 保持事件的客观描述，不要添加不存在的情节

改写：
"""
        
        if self.llm:
            try:
                return await self.llm.generate(prompt)
            except Exception:
                pass
        
        # 回退：返回原文
        return event_description
    
    async def narrate_combat_turn(
        self,
        attacker_name: str,
        defender_name: str,
        skill_used: str,
        damage: int,
        is_critical: bool,
        attacker_hp: int,
        attacker_max_hp: int,
        defender_hp: int,
        defender_max_hp: int,
        style: str = "金庸"
    ) -> str:
        """
        润色战斗回合
        
        Args:
            attacker_name: 攻击者名称
            defender_name: 防御者名称
            skill_used: 使用的武功
            damage: 伤害值
            is_critical: 是否暴击
            attacker_hp: 攻击者当前气血
            attacker_max_hp: 攻击者最大气血
            defender_hp: 防御者当前气血
            defender_max_hp: 防御者最大气血
            style: 叙事风格
            
        Returns:
            润色后的战斗描述
        """
        style_prompt = self.STYLE_PROMPTS.get(style, self.STYLE_PROMPTS["金庸"])
        
        prompt = f"""{style_prompt}

将以下战斗动作改写成武侠小说风格的描写。

战斗信息：
- 攻击者：{attacker_name}（气血：{attacker_hp}/{attacker_max_hp}）
- 防御者：{defender_name}（气血：{defender_hp}/{defender_max_hp}）
- 使用武功：{skill_used}
- 造成伤害：{damage}
- {'暴击！' if is_critical else '普通攻击'}

要求：
1. 50-100字
2. 描写动作细节，突出武功特点
3. 体现双方状态变化
4. 有画面感
5. 符合{style}的风格

描写：
"""
        
        if self.llm:
            try:
                return await self.llm.generate(prompt)
            except Exception:
                pass
        
        # 回退：简单描述
        crit_text = "会心一击，" if is_critical else ""
        return f"{attacker_name}使出{skill_used}，{crit_text}对{defender_name}造成{damage}点伤害！"
    
    async def narrate_level_up(
        self,
        player: "Player",
        old_level: int,
        new_level: int,
        style: str = "金庸"
    ) -> str:
        """
        润色升级描述
        
        Args:
            player: 玩家对象
            old_level: 旧等级
            new_level: 新等级
            style: 叙事风格
            
        Returns:
            润色后的升级描述
        """
        style_prompt = self.STYLE_PROMPTS.get(style, self.STYLE_PROMPTS["金庸"])
        
        prompt = f"""{style_prompt}

为以下升级时刻创作一段武侠小说风格的描述。

玩家：{player.name}
境界突破：从{old_level}级提升到{new_level}级
门派：{player.sect or '无门无派'}
称号：{player.title}

要求：
1. 80-150字
2. 突出突破的意境
3. 有环境或身体感受的描写
4. 体现武学精进的感觉
5. 符合{style}的风格

描述：
"""
        
        if self.llm:
            try:
                return await self.llm.generate(prompt)
            except Exception:
                pass
        
        # 回退
        return f"恭喜{player.name}突破到{new_level}级！武学修为更上一层楼！"
    
    async def narrate_discovery(
        self,
        player: "Player",
        discovery_type: str,  # item, location, secret
        discovery_name: str,
        description: str,
        style: str = "金庸"
    ) -> str:
        """
        润色发现物品/地点的描述
        
        Args:
            player: 玩家对象
            discovery_type: 发现类型
            discovery_name: 发现物名称
            description: 基础描述
            style: 叙事风格
            
        Returns:
            润色后的描述
        """
        type_names = {
            "item": "物品",
            "location": "地点",
            "secret": "秘密",
            "npc": "人物",
        }
        
        style_prompt = self.STYLE_PROMPTS.get(style, self.STYLE_PROMPTS["金庸"])
        
        prompt = f"""{style_prompt}

将以下发现改写成武侠小说风格的描述。

发现{type_names.get(discovery_type, discovery_type)}：{discovery_name}
基础描述：{description}
发现者：{player.name}

要求：
1. 60-120字
2. 突出发现的惊喜感
3. 有感官描写（视觉、听觉等）
4. 符合{style}的风格

描述：
"""
        
        if self.llm:
            try:
                return await self.llm.generate(prompt)
            except Exception:
                pass
        
        return description
    
    async def generate_quest_intro(
        self,
        quest_name: str,
        quest_description: str,
        giver_name: str,
        style: str = "金庸"
    ) -> str:
        """
        生成任务开场白
        
        Args:
            quest_name: 任务名称
            quest_description: 任务描述
            giver_name: 任务发布者
            style: 叙事风格
            
        Returns:
            开场白文本
        """
        style_prompt = self.STYLE_PROMPTS.get(style, self.STYLE_PROMPTS["金庸"])
        
        prompt = f"""{style_prompt}

为以下任务创作一段引人入胜的开场白。

任务：{quest_name}
简介：{quest_description}
发布者：{giver_name}

要求：
1. 100-180字
2. 营造武侠氛围
3. 突出任务的神秘感或重要性
4. 体现发布者的性格
5. 符合{style}的风格

开场白：
"""
        
        if self.llm:
            try:
                return await self.llm.generate(prompt)
            except Exception:
                pass
        
        return f"{giver_name}说道：\"{quest_description}\""