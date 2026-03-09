# -*- coding: utf-8 -*-
"""
AI Game Master

智能游戏主持人，负责：
- 监控世界状态
- 生成动态事件
- 平衡游戏体验
- 响应玩家行为
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Callable
import random
import time


class WorldStatus(Enum):
    """世界状态"""
    PEACEFUL = "太平"      # 和平时期
    TENSE = "紧张"         # 局势紧张
    CONFLICT = "冲突"      # 冲突频发
    WAR = "战乱"          # 战乱时期
    GOLDEN_AGE = "盛世"    # 繁荣盛世


class EventPriority(Enum):
    """事件优先级"""
    CRITICAL = 5    # 关键事件
    HIGH = 4        # 高优先级
    MEDIUM = 3      # 中优先级
    LOW = 2         # 低优先级
    MINOR = 1       # 次要事件


@dataclass
class WorldMetrics:
    """世界指标"""
    # 势力平衡 (-100到+100，0表示平衡)
    faction_balance: float = 0.0
    
    # 经济指数
    economy_index: float = 50.0
    
    # 安全指数
    safety_index: float = 50.0
    
    # 活跃度
    activity_level: float = 50.0
    
    # 玩家总体进度
    player_progress: float = 0.0
    
    # 事件密度 (最近7天事件数)
    recent_event_count: int = 0
    
    def get_status(self) -> WorldStatus:
        """根据指标判断世界状态"""
        if self.safety_index < 20:
            return WorldStatus.WAR
        elif self.safety_index < 40:
            return WorldStatus.CONFLICT
        elif self.economy_index > 70 and self.safety_index > 60:
            return WorldStatus.GOLDEN_AGE
        elif self.faction_balance > 30 or self.faction_balance < -30:
            return WorldStatus.TENSE
        else:
            return WorldStatus.PEACEFUL


@dataclass
class GMEvent:
    """GM生成的事件"""
    id: str
    name: str
    description: str
    priority: EventPriority
    
    # 影响范围
    affected_factions: list[str] = field(default_factory=list)
    affected_locations: list[str] = field(default_factory=list)
    
    # 效果
    effects: dict[str, Any] = field(default_factory=dict)
    
    # 时机
    trigger_time: float = 0
    duration: float = 86400  # 默认持续1天
    
    # 响应选项
    player_responses: list[dict] = field(default_factory=list)
    
    # 状态
    is_active: bool = True
    triggered_by: str = "system"  # system, player, faction


@dataclass
class WorldState:
    """世界状态快照"""
    timestamp: float
    metrics: WorldMetrics
    active_events: list[GMEvent] = field(default_factory=list)
    
    # 势力状态
    faction_powers: dict[str, float] = field(default_factory=dict)
    
    # 热点区域
    hot_spots: list[str] = field(default_factory=list)
    
    # 趋势
    trends: dict[str, float] = field(default_factory=dict)


class AIGameMaster:
    """
    AI游戏主持人
    
    监控世界状态，生成适当的事件来保持游戏活力
    """
    
    # 事件生成间隔（秒）
    CHECK_INTERVAL = 3600  # 每小时检查一次
    
    # 最大同时活跃事件数
    MAX_ACTIVE_EVENTS = 10
    
    # 事件类型池
    EVENT_TEMPLATES = [
        {
            "name": "{faction}扩招弟子",
            "description": "{faction}正在扩大势力，招收新弟子。",
            "priority": EventPriority.LOW,
            "conditions": {"faction_power": (20, 80)},
        },
        {
            "name": "江湖纷争",
            "description": "{faction1}与{faction2}因边界问题产生冲突。",
            "priority": EventPriority.MEDIUM,
            "conditions": {"tension": (30, 70)},
        },
        {
            "name": "宝物出世",
            "description": "传言在{location}出现了珍贵宝物。",
            "priority": EventPriority.HIGH,
            "conditions": {"activity": (40, 100)},
        },
        {
            "name": "高手决斗",
            "description": "两位武林高手将在{location}决斗。",
            "priority": EventPriority.MEDIUM,
            "conditions": {"safety": (30, 70)},
        },
        {
            "name": "朝廷征税",
            "description": "朝廷加征赋税，江湖人士也需缴纳。",
            "priority": EventPriority.LOW,
            "conditions": {"economy": (20, 60)},
        },
        {
            "name": "魔教异动",
            "description": "魔教弟子在各地频繁活动，意图不明。",
            "priority": EventPriority.HIGH,
            "conditions": {"safety": (0, 50)},
        },
        {
            "name": "武林大会",
            "description": "各大门派商议举办武林大会，选拔盟主。",
            "priority": EventPriority.CRITICAL,
            "conditions": {"faction_balance": (-20, 20), "activity": (50, 100)},
        },
    ]
    
    def __init__(self, world: Any = None, llm_client: Any = None):
        self.world = world
        self.llm = llm_client
        
        # 世界历史
        self.world_history: list[WorldState] = []
        self.current_state: WorldState | None = None
        
        # 活跃事件
        self.active_events: list[GMEvent] = []
        self.event_history: list[GMEvent] = []
        
        # 最后检查时间
        self.last_check: float = 0
        
        # 回调
        self._event_callbacks: list[Callable[[GMEvent], None]] = []
        self._state_callbacks: list[Callable[[WorldState], None]] = []
    
    def register_event_callback(self, callback: Callable[[GMEvent], None]):
        """注册事件回调"""
        self._event_callbacks.append(callback)
    
    def register_state_callback(self, callback: Callable[[WorldState], None]):
        """注册状态回调"""
        self._state_callbacks.append(callback)
    
    def update_world_state(self, metrics: WorldMetrics):
        """更新世界状态"""
        state = WorldState(
            timestamp=time.time(),
            metrics=metrics,
            active_events=self.active_events.copy()
        )
        
        self.current_state = state
        self.world_history.append(state)
        
        # 只保留最近100个状态
        if len(self.world_history) > 100:
            self.world_history = self.world_history[-100:]
        
        # 触发回调
        for callback in self._state_callbacks:
            try:
                callback(state)
            except Exception:
                pass
    
    def tick(self, force: bool = False) -> list[GMEvent]:
        """
        GM心跳，检查并生成事件
        
        Returns:
            新生成的事件列表
        """
        current_time = time.time()
        
        if not force and (current_time - self.last_check) < self.CHECK_INTERVAL:
            return []
        
        self.last_check = current_time
        
        # 清理过期事件
        self._cleanup_expired_events()
        
        # 检查是否需要生成新事件
        new_events = []
        
        if self.current_state and len(self.active_events) < self.MAX_ACTIVE_EVENTS:
            # 根据世界状态决定生成什么类型的事件
            event = self._generate_appropriate_event()
            if event:
                new_events.append(event)
                self._activate_event(event)
        
        return new_events
    
    def _cleanup_expired_events(self):
        """清理过期事件"""
        current_time = time.time()
        expired = []
        
        for event in self.active_events:
            if event.trigger_time + event.duration < current_time:
                expired.append(event)
        
        for event in expired:
            event.is_active = False
            self.active_events.remove(event)
            self.event_history.append(event)
    
    def _generate_appropriate_event(self) -> GMEvent | None:
        """根据世界状态生成适当的事件"""
        if not self.current_state:
            return None
        
        metrics = self.current_state.metrics
        status = metrics.get_status()
        
        # 根据状态筛选模板
        candidates = []
        
        for template in self.EVENT_TEMPLATES:
            if self._check_conditions(template.get("conditions", {}), metrics):
                candidates.append(template)
        
        if not candidates:
            return None
        
        # 随机选择
        template = random.choice(candidates)
        
        # 填充变量
        event_id = f"gm_{int(time.time())}_{random.randint(1000, 9999)}"
        
        # 获取势力列表（从world或其他来源）
        factions = self._get_available_factions()
        locations = self._get_available_locations()
        
        name = template["name"].format(
            faction=random.choice(factions) if factions else "某门派",
            faction1=random.choice(factions) if factions else "一方",
            faction2=random.choice(factions) if factions else "另一方",
            location=random.choice(locations) if locations else "某地"
        )
        
        description = template["description"].format(
            faction=random.choice(factions) if factions else "某门派",
            faction1=random.choice(factions) if factions else "一方",
            faction2=random.choice(factions) if factions else "另一方",
            location=random.choice(locations) if locations else "某地"
        )
        
        return GMEvent(
            id=event_id,
            name=name,
            description=description,
            priority=template["priority"],
            trigger_time=time.time()
        )
    
    def _check_conditions(self, conditions: dict, metrics: WorldMetrics) -> bool:
        """检查条件是否满足"""
        for key, value_range in conditions.items():
            if key == "faction_power":
                # 简化处理，实际应该检查具体势力
                if not (value_range[0] <= 50 <= value_range[1]):
                    return False
            elif key == "tension":
                tension = abs(metrics.faction_balance)
                if not (value_range[0] <= tension <= value_range[1]):
                    return False
            elif key == "activity":
                if not (value_range[0] <= metrics.activity_level <= value_range[1]):
                    return False
            elif key == "safety":
                if not (value_range[0] <= metrics.safety_index <= value_range[1]):
                    return False
            elif key == "economy":
                if not (value_range[0] <= metrics.economy_index <= value_range[1]):
                    return False
            elif key == "faction_balance":
                if not (value_range[0] <= metrics.faction_balance <= value_range[1]):
                    return False
        
        return True
    
    def _get_available_factions(self) -> list[str]:
        """获取可用势力列表"""
        # 从world获取，或使用默认值
        if self.world and hasattr(self.world, 'factions'):
            return list(self.world.factions.keys())
        return ["少林派", "武当派", "丐帮", "明教", "峨眉派"]
    
    def _get_available_locations(self) -> list[str]:
        """获取可用地点列表"""
        if self.world and hasattr(self.world, 'locations'):
            return list(self.world.locations.keys())
        return ["七侠镇", "京城", "汴京", "长安", "少林寺"]
    
    def _activate_event(self, event: GMEvent):
        """激活事件"""
        self.active_events.append(event)
        
        # 触发回调
        for callback in self._event_callbacks:
            try:
                callback(event)
            except Exception:
                pass
    
    def respond_to_player_action(
        self,
        player_id: str,
        action: str,
        context: dict
    ) -> GMEvent | None:
        """
        响应玩家动作
        
        根据玩家行为生成相应的事件
        """
        # 根据动作类型决定响应
        if action == "defeat_boss":
            # 玩家击败强敌，可能引发关注
            if random.random() < 0.3:
                return self._generate_fame_event(player_id, context)
        
        elif action == "complete_quest":
            # 完成任务
            if random.random() < 0.2:
                return self._generate_opportunity_event(player_id, context)
        
        elif action == "join_sect":
            # 加入门派，影响势力平衡
            return self._generate_sect_event(player_id, context)
        
        return None
    
    def _generate_fame_event(self, player_id: str, context: dict) -> GMEvent:
        """生成名声事件"""
        event_id = f"gm_fame_{int(time.time())}"
        player_name = context.get("player_name", "某侠士")
        
        return GMEvent(
            id=event_id,
            name=f"{player_name}声名鹊起",
            description=f"{player_name}击败强敌的消息在江湖中传开，引起各方关注。",
            priority=EventPriority.MEDIUM,
            triggered_by=player_id,
            effects={"player_fame": 10}
        )
    
    def _generate_opportunity_event(self, player_id: str, context: dict) -> GMEvent:
        """生成机会事件"""
        event_id = f"gm_opp_{int(time.time())}"
        
        return GMEvent(
            id=event_id,
            name="新的机遇",
            description="你的表现引起了一位高人的注意，他似乎在关注你的成长。",
            priority=EventPriority.LOW,
            triggered_by=player_id
        )
    
    def _generate_sect_event(self, player_id: str, context: dict) -> GMEvent:
        """生成门派事件"""
        sect = context.get("sect", "某门派")
        event_id = f"gm_sect_{int(time.time())}"
        
        return GMEvent(
            id=event_id,
            name=f"{sect}新弟子",
            description=f"{sect}迎来了一位新弟子，门派势力有所增长。",
            priority=EventPriority.LOW,
            triggered_by=player_id,
            effects={"faction_power_delta": 2}
        )
    
    def get_world_report(self) -> dict:
        """获取世界报告"""
        if not self.current_state:
            return {"error": "No world state available"}
        
        metrics = self.current_state.metrics
        status = metrics.get_status()
        
        return {
            "timestamp": datetime.fromtimestamp(self.current_state.timestamp).isoformat(),
            "status": status.value,
            "metrics": {
                "faction_balance": round(metrics.faction_balance, 1),
                "economy_index": round(metrics.economy_index, 1),
                "safety_index": round(metrics.safety_index, 1),
                "activity_level": round(metrics.activity_level, 1),
            },
            "active_events": len(self.active_events),
            "recent_events": len(self.event_history[-10:]),
            "hot_spots": self.current_state.hot_spots,
        }
    
    def intervene(self, action: str, params: dict) -> bool:
        """
        人工干预
        
        允许管理员直接干预世界状态
        """
        if action == "spawn_event":
            event = self._generate_appropriate_event()
            if event:
                self._activate_event(event)
                return True
        
        elif action == "adjust_metric":
            metric = params.get("metric")
            value = params.get("value")
            if self.current_state and metric:
                setattr(self.current_state.metrics, metric, value)
                return True
        
        elif action == "end_event":
            event_id = params.get("event_id")
            for event in self.active_events:
                if event.id == event_id:
                    event.is_active = False
                    self.active_events.remove(event)
                    return True
        
        return False
