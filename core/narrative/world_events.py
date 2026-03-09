# -*- coding: utf-8 -*-
"""
世界事件生成器

AI驱动的动态世界事件
"""
from dataclasses import dataclass, field
from typing import Any
from enum import Enum, auto
import random


class EventType(Enum):
    """世界事件类型"""
    NPC_CONFLICT = auto()       # NPC间冲突
    DISCOVERY = auto()          # 发现
    DISASTER = auto()           # 灾难
    CELEBRATION = auto()        # 庆典
    OPPORTUNITY = auto()        # 机遇
    THREAT = auto()             # 威胁
    POLITICAL = auto()          # 政治事件


@dataclass
class WorldEvent:
    """
    世界事件
    """
    id: str
    name: str
    description: str
    event_type: EventType
    
    # 影响范围
    affected_locations: list[str]
    affected_npcs: list[str]
    
    # 时机
    start_time: float
    duration: float             # 持续时间（游戏时间）
    
    # 效果
    consequences: list[dict]    # 可能的影响
    
    # 玩家参与
    player_involvement: str     # 玩家参与方式
    rewards: dict               # 参与奖励
    
    # 状态
    is_active: bool = True
    is_resolved: bool = False


class WorldEventGenerator:
    """
    世界事件生成器
    
    生成影响世界的动态事件
    """
    
    # 事件模板
    EVENT_TEMPLATES = {
        EventType.NPC_CONFLICT: [
            {
                "name": "{npc1}与{npc2}的恩怨",
                "description": "两位江湖人士因旧怨发生冲突，局势紧张。",
                "consequences": ["局部战斗", "关系网变化"],
            },
            {
                "name": "门派纷争",
                "description": "两个门派因资源争夺产生摩擦。",
                "consequences": ["区域紧张", "任务机会"],
            },
        ],
        EventType.DISCOVERY: [
            {
                "name": "古遗迹现世",
                "description": "有人在{location}附近发现了古代遗迹的入口。",
                "consequences": ["探索机会", "宝物争夺"],
            },
            {
                "name": "秘籍出土",
                "description": "传说中的武功秘籍重现江湖。",
                "consequences": ["争夺大战", "实力提升机会"],
            },
        ],
        EventType.DISASTER: [
            {
                "name": "{location}遭遇天灾",
                "description": "自然灾害袭击了该地区，百姓需要援助。",
                "consequences": ["救援任务", "物资短缺"],
            },
            {
                "name": "瘟疫蔓延",
                "description": "奇怪的疫病在某些地区传播。",
                "consequences": ["医疗需求", "恐慌蔓延"],
            },
        ],
        EventType.CELEBRATION: [
            {
                "name": "武林大会",
                "description": "各大门派将在{location}举办比武大会。",
                "consequences": ["比武机会", "社交场合"],
            },
            {
                "name": "节日庆典",
                "description": "{location}正在举行传统节庆活动。",
                "consequences": ["特殊物品", "社交机会"],
            },
        ],
        EventType.OPPORTUNITY: [
            {
                "name": "商队招募护卫",
                "description": "一支商队正在招募武者护送货物。",
                "consequences": ["赚钱机会", "旅途遭遇"],
            },
            {
                "name": "神秘人悬赏",
                "description": "有人发布了高额悬赏任务。",
                "consequences": ["丰厚奖励", "未知风险"],
            },
        ],
        EventType.THREAT: [
            {
                "name": "山贼横行",
                "description": "{location}附近山贼活动频繁。",
                "consequences": ["道路危险", "清剿任务"],
            },
            {
                "name": "野兽出没",
                "description": "凶猛野兽在{location}周边出现。",
                "consequences": ["狩猎机会", "行人危险"],
            },
        ],
    }
    
    def __init__(self, world, llm_client=None):
        """
        Args:
            world: 世界对象
            llm_client: LLM客户端
        """
        self.world = world
        self.llm = llm_client
        self.active_events: list[WorldEvent] = []
        self.event_history: list[WorldEvent] = []
        self.max_active_events = 5
    
    async def generate_event(self, context: dict = None) -> WorldEvent | None:
        """
        生成一个新事件
        
        Args:
            context: 生成上下文
            
        Returns:
            生成的事件，或None
        """
        context = context or {}
        
        # 检查是否已达上限
        if len(self.active_events) >= self.max_active_events:
            return None
        
        # 选择事件类型
        event_type = self._select_event_type()
        
        # 使用LLM生成
        if self.llm:
            try:
                event = await self._generate_with_llm(event_type, context)
                if event:
                    self.active_events.append(event)
                    return event
            except Exception as e:
                print(f"LLM事件生成失败: {e}")
        
        # 回退到模板
        event = self._generate_from_template(event_type)
        if event:
            self.active_events.append(event)
        
        return event
    
    async def tick(self, game_time: float):
        """
        游戏时间tick
        
        Args:
            game_time: 当前游戏时间
        """
        # 检查事件是否过期
        expired_events = [
            e for e in self.active_events
            if game_time > e.start_time + e.duration
        ]
        
        for event in expired_events:
            event.is_active = False
            self.active_events.remove(event)
            self.event_history.append(event)
        
        # 随机生成新事件
        if len(self.active_events) < self.max_active_events:
            if random.random() < 0.1:  # 10%概率
                await self.generate_event()
    
    def _select_event_type(self) -> EventType:
        """选择事件类型"""
        # 根据当前活跃事件调整概率
        type_counts = {}
        for e in self.active_events:
            type_counts[e.event_type] = type_counts.get(e.event_type, 0) + 1
        
        # 减少已有类型的概率
        weights = {}
        for et in EventType:
            count = type_counts.get(et, 0)
            weights[et] = max(0.1, 1.0 - count * 0.3)
        
        # 加权随机选择
        total = sum(weights.values())
        r = random.uniform(0, total)
        
        cumulative = 0
        for et, w in weights.items():
            cumulative += w
            if r <= cumulative:
                return et
        
        return random.choice(list(EventType))
    
    async def _generate_with_llm(
        self,
        event_type: EventType,
        context: dict
    ) -> WorldEvent | None:
        """使用LLM生成事件"""
        
        # 获取世界状态
        world_state = self._get_world_state()
        
        prompt = f"""为武侠世界生成一个动态事件。

世界状态：
{world_state}

事件类型：{event_type.name}

要求：
1. 事件名称（简洁有力）
2. 事件描述（100字以内）
3. 影响范围（地点和NPC）
4. 可能的后果
5. 玩家参与方式
6. 持续时间（游戏天数）

返回JSON格式。
"""
        
        try:
            response = await self.llm.generate(prompt)
            data = json.loads(response)
            
            from time import time
            return WorldEvent(
                id=f"evt_{random.randint(1000, 9999)}",
                name=data["name"],
                description=data["description"],
                event_type=event_type,
                affected_locations=data.get("locations", []),
                affected_npcs=data.get("npcs", []),
                start_time=time(),
                duration=data.get("duration", 7) * 86400,  # 转为秒
                consequences=data.get("consequences", []),
                player_involvement=data.get("player_role", "optional"),
                rewards=data.get("rewards", {})
            )
        
        except Exception:
            return None
    
    def _generate_from_template(self, event_type: EventType) -> WorldEvent | None:
        """从模板生成事件"""
        templates = self.EVENT_TEMPLATES.get(event_type, [])
        if not templates:
            return None
        
        template = random.choice(templates)
        
        # 选择地点和NPC
        location = self._select_location()
        npcs = self._select_npcs(2)
        
        # 填充模板
        name = template["name"].format(
            location=location,
            npc1=npcs[0] if len(npcs) > 0 else "某人",
            npc2=npcs[1] if len(npcs) > 1 else "另一人"
        )
        
        description = template["description"].format(
            location=location,
            npc1=npcs[0] if len(npcs) > 0 else "某人",
            npc2=npcs[1] if len(npcs) > 1 else "另一人"
        )
        
        from time import time
        return WorldEvent(
            id=f"evt_{random.randint(1000, 9999)}",
            name=name,
            description=description,
            event_type=event_type,
            affected_locations=[location] if location else [],
            affected_npcs=npcs,
            start_time=time(),
            duration=random.randint(3, 10) * 86400,
            consequences=template.get("consequences", []),
            player_involvement="optional",
            rewards={"exp": 100, "money": 50}
        )
    
    def _get_world_state(self) -> str:
        """获取世界状态描述"""
        lines = ["当前世界概况："]
        
        # 地点数
        if hasattr(self.world, 'locations'):
            lines.append(f"- 地点数：{len(self.world.locations)}")
        
        # 活跃事件
        if self.active_events:
            lines.append(f"- 当前活跃事件：{len(self.active_events)}")
            for e in self.active_events[:3]:
                lines.append(f"  - {e.name}")
        
        return "\n".join(lines)
    
    def _select_location(self) -> str:
        """选择一个地点"""
        if hasattr(self.world, 'locations') and self.world.locations:
            return random.choice(list(self.world.locations.keys()))
        return "某地"
    
    def _select_npcs(self, count: int = 1) -> list[str]:
        """选择NPC"""
        npcs = []
        
        # 从世界获取NPC
        if hasattr(self.world, 'npcs'):
            all_npcs = list(self.world.npcs.keys())
            npcs = random.sample(all_npcs, min(count, len(all_npcs)))
        
        return npcs
    
    def get_active_events(self, location: str = None) -> list[WorldEvent]:
        """
        获取活跃事件
        
        Args:
            location: 如果指定，只返回该地点的事件
            
        Returns:
            事件列表
        """
        if location:
            return [
                e for e in self.active_events
                if location in e.affected_locations
            ]
        return self.active_events.copy()
    
    def get_event_report(self) -> str:
        """获取事件报告"""
        lines = ["【世界事件】", ""]
        
        if not self.active_events:
            lines.append("当前江湖平静，暂无大事发生。")
        else:
            for event in self.active_events:
                lines.append(f"⚡ {event.name}")
                lines.append(f"   {event.description}")
                lines.append(f"   类型：{event.event_type.name}")
                lines.append("")
        
        return "\n".join(lines)