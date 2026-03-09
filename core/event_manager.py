# -*- coding: utf-8 -*-
"""
随机事件系统
支持事件触发、处理、选择分支
"""
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EventCategory(Enum):
    """事件类别"""

    LUCKY = "lucky"  # 幸运事件
    UNLUCKY = "unlucky"  # 不幸事件
    ENCOUNTER = "encounter"  # 遭遇事件
    DISCOVERY = "discovery"  # 发现事件
    WEATHER = "weather"  # 天气事件
    COMBAT = "combat"  # 战斗事件
    STORY = "story"  # 剧情事件


@dataclass
class EventChoice:
    """事件选择"""

    id: str
    text: str
    description: str = ""
    effects: dict[str, Any] = field(default_factory=dict)
    condition: dict[str, Any] | None = None


@dataclass
class RandomEvent:
    """随机事件"""

    id: str
    name: str
    description: str
    category: EventCategory
    probability: float
    effects: dict[str, Any] = field(default_factory=dict)
    choices: list[EventChoice] = field(default_factory=list)
    conditions: dict[str, Any] = field(default_factory=dict)
    duration_minutes: int = 0
    one_time: bool = False

    def can_trigger(self, player, location: str = "") -> bool:
        """检查事件是否可以触发"""
        # 检查等级要求
        if "requires_level" in self.conditions:
            player_level = getattr(player, "level", 1)
            if player_level < self.conditions["requires_level"]:
                return False

        # 检查地点要求
        if "location" in self.conditions and location != self.conditions["location"]:
            return False

        # 检查时间要求
        if "time_of_day" in self.conditions:
            # 简化处理，实际应该检查游戏时间
            pass

        # 检查特殊条件
        if "requires_quest" in self.conditions:
            quest_id = self.conditions["requires_quest"]
            if quest_id not in getattr(player, "completed_quests", []):
                return False

        return True


@dataclass
class ActiveEvent:
    """进行中的事件"""

    event_id: str
    started_at: float
    expires_at: float | None = None
    location: str = ""
    state: str = "active"  # active, completed, expired


class EventManager:
    """事件管理器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.events: dict[str, RandomEvent] = {}
        self.active_events: dict[str, ActiveEvent] = {}
        self.triggered_one_time: set = set()  # 已触发的一次性事件
        self.event_handlers: dict[str, Callable] = {}

        self._load_events()
        self._register_default_handlers()

    def _load_events(self):
        """加载事件配置"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        events_data = loader.load_random_events()

        for data in events_data:
            event_id = data.get("id")
            if not event_id:
                continue

            # 解析选择
            choices = []
            for choice_data in data.get("choices", []):
                choice = EventChoice(
                    id=choice_data.get("text", "unknown"),
                    text=choice_data.get("text", "选择"),
                    effects=choice_data.get("effect", {}),
                )
                choices.append(choice)

            event = RandomEvent(
                id=event_id,
                name=data.get("name", "未知事件"),
                description=data.get("description", ""),
                category=EventCategory(data.get("category", "lucky")),
                probability=data.get("probability", 0.1),
                effects=data.get("effect", {}),
                choices=choices,
                conditions={
                    "requires_level": data.get("requires_level"),
                    "location": data.get("location"),
                    "time_of_day": data.get("time_of_day"),
                },
                duration_minutes=data.get("duration_minutes", 0),
                one_time=data.get("one_time", False),
            )
            self.events[event_id] = event

    def _register_default_handlers(self):
        """注册默认事件处理器"""
        self.event_handlers["found_money"] = self._handle_found_money
        self.event_handlers["injured"] = self._handle_injured
        self.event_handlers["wandering_merchant"] = self._handle_wandering_merchant
        self.event_handlers["ancient_ruin"] = self._handle_ancient_ruin
        self.event_handlers["storm"] = self._handle_storm
        self.event_handlers["injured_traveler"] = self._handle_injured_traveler
        self.event_handlers["mysterious_stranger"] = self._handle_mysterious_stranger

    def check_random_event(self, player, location: str = "") -> str | None:
        """
        检查是否触发随机事件
        返回事件描述，如果没有触发则返回None
        """
        # 获取可触发的事件
        available_events = [
            e
            for e in self.events.values()
            if e.can_trigger(player, location) and e.id not in self.triggered_one_time
        ]

        if not available_events:
            return None

        # 根据概率选择事件
        for event in available_events:
            if random.random() < event.probability:
                return self.trigger_event(event.id, player, location)

        return None

    def trigger_event(self, event_id: str, player, location: str = "") -> str:
        """触发指定事件"""
        event = self.events.get(event_id)
        if not event:
            return "事件不存在。"

        # 检查一次性事件
        if event.one_time:
            self.triggered_one_time.add(event_id)

        # 创建活跃事件
        active = ActiveEvent(event_id=event_id, started_at=time.time(), location=location)
        if event.duration_minutes > 0:
            active.expires_at = time.time() + event.duration_minutes * 60

        self.active_events[event_id] = active

        # 调用事件处理器
        handler = self.event_handlers.get(event_id)
        if handler:
            return handler(player, event)

        return self._handle_generic_event(player, event)

    def _handle_found_money(self, player, event: RandomEvent) -> str:
        """处理意外之财"""
        money = random.randint(10, 100)
        player.money += money
        return f"💰 {event.name}\n{event.description}\n你获得了 {money} 两银子！"

    def _handle_injured(self, player, event: RandomEvent) -> str:
        """处理意外受伤"""
        damage = event.effects.get("hp", -20)
        player.hp = max(0, player.hp + damage)
        return f"⚠️ {event.name}\n{event.description}\n你失去了 {abs(damage)} 点气血。"

    def _handle_wandering_merchant(self, player, event: RandomEvent) -> str:
        """处理流浪商人"""
        # 可以在当前位置临时生成商店
        return f"🎪 {event.name}\n{event.description}\n\n你可以使用 'shop' 命令查看商人商品。"

    def _handle_ancient_ruin(self, player, event: RandomEvent) -> str:
        """处理古老遗迹"""
        exp = event.effects.get("exp", 500)
        # 简化处理，实际应该增加经验系统
        result = f"🏛️ {event.name}\n{event.description}\n"
        result += f"你探索了遗迹，获得 {exp} 点经验！\n"

        # 物品掉落
        if random.random() < event.effects.get("item_chance", 0.3):
            # 随机给一个物品
            from .item_manager import get_item_manager

            item_manager = get_item_manager()
            items = list(item_manager.all_items.values())
            if items:
                item = random.choice(items)
                player.inventory.append(item.copy())
                result += f"你还发现了一件物品：{item.get('name', '神秘物品')}！"

        return result

    def _handle_storm(self, player, event: RandomEvent) -> str:
        """处理暴风雨"""
        return f"⛈️ {event.name}\n{event.description}\n移动速度降低，视野受限。"

    def _handle_injured_traveler(self, player, event: RandomEvent) -> str:
        """处理受伤的旅人"""
        result = f"🤕 {event.name}\n{event.description}\n\n你要怎么做？\n"
        for i, choice in enumerate(event.choices, 1):
            result += f"  {i}. {choice.text}\n"
        result += "\n(使用 'event choose <编号>' 做出选择)"

        return result

    def _handle_mysterious_stranger(self, player, event: RandomEvent) -> str:
        """处理神秘人"""
        quest_trigger = event.effects.get("quest_trigger")
        result = f"🎭 {event.name}\n{event.description}\n\n"
        result += "神秘人低声说道：'年轻人，我有一件事想请你帮忙...'\n"

        if quest_trigger:
            result += "\n(触发了新任务！使用 'quest list' 查看)"

        return result

    def _handle_generic_event(self, player, event: RandomEvent) -> str:
        """通用事件处理"""
        return f"📢 {event.name}\n{event.description}"

    def make_choice(self, player, event_id: str, choice_index: int) -> str:
        """做出事件选择"""
        event = self.events.get(event_id)
        if not event:
            return "事件不存在。"

        if choice_index < 0 or choice_index >= len(event.choices):
            return "无效的选择。"

        choice = event.choices[choice_index]
        effects = choice.effects

        result = f"你选择了：{choice.text}\n"

        # 应用效果
        if "karma" in effects:
            karma = effects["karma"]
            result += f"善恶值变化：{karma:+d}\n"

        if "exp" in effects:
            exp = effects["exp"]
            result += f"获得 {exp} 点经验！\n"

        if "money" in effects:
            money = effects["money"]
            player.money += money
            result += f"获得 {money} 两银子。\n"

        # 完成事件
        if event_id in self.active_events:
            self.active_events[event_id].state = "completed"

        return result

    def update(self, player, location: str = ""):
        """更新事件状态，检查触发"""
        # 清理过期事件
        current_time = time.time()
        expired = [
            eid
            for eid, evt in self.active_events.items()
            if evt.expires_at and current_time > evt.expires_at
        ]
        for eid in expired:
            self.active_events[eid].state = "expired"

        # 随机触发新事件
        return self.check_random_event(player, location)

    def get_active_events(self, location: str = "") -> list[ActiveEvent]:
        """获取当前活跃事件"""
        if location:
            return [
                e
                for e in self.active_events.values()
                if e.state == "active" and (not e.location or e.location == location)
            ]
        return [e for e in self.active_events.values() if e.state == "active"]


# 全局事件管理器
_event_manager: EventManager | None = None


def get_event_manager(data_path: str = "./data") -> EventManager:
    """获取全局事件管理器"""
    global _event_manager
    if _event_manager is None:
        _event_manager = EventManager(data_path)
    return _event_manager
