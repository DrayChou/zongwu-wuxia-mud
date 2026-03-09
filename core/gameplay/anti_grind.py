# -*- coding: utf-8 -*-
"""
反刷级机制

防止玩家通过重复单调行为快速升级
提供收益递减和多样化激励
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Any
import time


class ActivityType(Enum):
    """活动类型"""
    COMBAT = "战斗"
    TRAINING = "练功"
    QUEST = "任务"
    EXPLORATION = "探索"
    SOCIAL = "社交"
    CRAFTING = "制造"
    GATHERING = "采集"


@dataclass
class ActivitySession:
    """活动会话记录"""
    activity_type: ActivityType
    start_time: float
    end_time: float | None = None
    count: int = 0  # 重复次数
    exp_gained: int = 0
    
    def duration(self) -> float:
        """获取持续时间"""
        end = self.end_time or time.time()
        return end - self.start_time
    
    def is_recent(self, window_seconds: float = 3600) -> bool:
        """检查是否是近期活动"""
        return (time.time() - self.start_time) < window_seconds


@dataclass
class ActivityTracker:
    """活动追踪器"""
    player_id: str
    
    # 近期活动历史
    recent_activities: list[ActivitySession] = field(default_factory=list)
    
    # 当前活动
    current_session: ActivitySession | None = None
    
    # 今日统计
    daily_stats: dict[str, Any] = field(default_factory=dict)
    last_reset_date: str = ""
    
    # 连续相同活动计数
    consecutive_same_activity: int = 0
    last_activity_type: ActivityType | None = None
    
    def _check_daily_reset(self):
        """检查是否需要重置每日统计"""
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self.last_reset_date:
            self.daily_stats = {}
            self.last_reset_date = today
            self.recent_activities = []
    
    def start_activity(self, activity_type: ActivityType):
        """开始新活动"""
        self._check_daily_reset()
        
        # 结束当前活动
        if self.current_session:
            self.end_current_activity()
        
        # 更新连续计数
        if activity_type == self.last_activity_type:
            self.consecutive_same_activity += 1
        else:
            self.consecutive_same_activity = 1
            self.last_activity_type = activity_type
        
        # 创建新会话
        self.current_session = ActivitySession(
            activity_type=activity_type,
            start_time=time.time()
        )
    
    def end_current_activity(self, exp_gained: int = 0):
        """结束当前活动"""
        if not self.current_session:
            return
        
        self.current_session.end_time = time.time()
        self.current_session.exp_gained = exp_gained
        
        # 添加到历史
        self.recent_activities.append(self.current_session)
        
        # 清理过期记录（保留最近24小时）
        cutoff = time.time() - 86400
        self.recent_activities = [
            a for a in self.recent_activities
            if a.start_time > cutoff
        ]
        
        # 更新每日统计
        activity_name = self.current_session.activity_type.value
        if activity_name not in self.daily_stats:
            self.daily_stats[activity_name] = {
                "count": 0,
                "duration": 0.0,
                "exp": 0,
            }
        
        self.daily_stats[activity_name]["count"] += self.current_session.count
        self.daily_stats[activity_name]["duration"] += self.current_session.duration()
        self.daily_stats[activity_name]["exp"] += exp_gained
        
        self.current_session = None
    
    def record_action(self, count: int = 1):
        """记录动作"""
        if self.current_session:
            self.current_session.count += count
    
    def get_recent_activity_time(self, activity_type: ActivityType) -> float:
        """获取某活动的近期总时间（秒）"""
        total = 0.0
        for activity in self.recent_activities:
            if activity.activity_type == activity_type:
                total += activity.duration()
        
        # 加上当前活动
        if (self.current_session and 
            self.current_session.activity_type == activity_type):
            total += self.current_session.duration()
        
        return total
    
    def get_activity_ratio(self, activity_type: ActivityType) -> float:
        """获取某活动占总时间的比例"""
        total_time = sum(a.duration() for a in self.recent_activities)
        
        if self.current_session:
            total_time += self.current_session.duration()
        
        if total_time == 0:
            return 0.0
        
        activity_time = self.get_recent_activity_time(activity_type)
        return activity_time / total_time


class AntiGrindSystem:
    """
    反刷级系统
    
    通过收益递减鼓励多样化玩法
    """
    
    # 收益递减阈值（分钟）
    DIMINISHING_THRESHOLD = {
        ActivityType.COMBAT: 60,      # 连续战斗1小时开始递减
        ActivityType.TRAINING: 90,    # 连续练功1.5小时
        ActivityType.GATHERING: 120,  # 连续采集2小时
    }
    
    # 递减率
    DIMINISH_RATE = 0.1  # 每超过阈值10%，收益减少10%
    
    # 最大递减
    MAX_DIMINISH = 0.8  # 最多减少到20%
    
    # 多样化奖励
    DIVERSITY_BONUS = {
        2: 0.05,   # 2种活动：5%奖励
        3: 0.10,   # 3种活动：10%奖励
        4: 0.15,   # 4种活动：15%奖励
        5: 0.20,   # 5种活动：20%奖励
    }
    
    def __init__(self):
        self.trackers: dict[str, ActivityTracker] = {}
    
    def get_tracker(self, player_id: str) -> ActivityTracker:
        """获取或创建追踪器"""
        if player_id not in self.trackers:
            self.trackers[player_id] = ActivityTracker(player_id=player_id)
        return self.trackers[player_id]
    
    def start_activity(self, player_id: str, activity_type: ActivityType):
        """玩家开始活动"""
        tracker = self.get_tracker(player_id)
        tracker.start_activity(activity_type)
    
    def end_activity(self, player_id: str, exp_gained: int = 0):
        """玩家结束活动"""
        tracker = self.get_tracker(player_id)
        tracker.end_current_activity(exp_gained)
    
    def calculate_exp_multiplier(
        self,
        player_id: str,
        activity_type: ActivityType
    ) -> float:
        """
        计算经验值倍数
        
        Returns:
            倍数（1.0为正常，<1.0为递减，>1.0为奖励）
        """
        tracker = self.get_tracker(player_id)
        
        multiplier = 1.0
        
        # 1. 计算收益递减
        activity_time = tracker.get_recent_activity_time(activity_type)
        activity_minutes = activity_time / 60
        
        threshold = self.DIMINISHING_THRESHOLD.get(activity_type, 60)
        
        if activity_minutes > threshold:
            excess = activity_minutes - threshold
            excess_ratio = excess / threshold
            diminish = min(excess_ratio * self.DIMINISH_RATE, self.MAX_DIMINISH)
            multiplier -= diminish
        
        # 2. 计算多样化奖励
        diverse_activities = set()
        for activity in tracker.recent_activities:
            diverse_activities.add(activity.activity_type)
        
        if tracker.current_session:
            diverse_activities.add(tracker.current_session.activity_type)
        
        diversity_count = len(diverse_activities)
        if diversity_count in self.DIVERSITY_BONUS:
            multiplier += self.DIVERSITY_BONUS[diversity_count]
        
        return max(0.1, multiplier)  # 最低保留10%
    
    def get_status_message(self, player_id: str) -> str | None:
        """获取状态提示消息"""
        tracker = self.get_tracker(player_id)
        
        if not tracker.current_session:
            return None
        
        activity_type = tracker.current_session.activity_type
        activity_time = tracker.get_recent_activity_time(activity_type)
        activity_minutes = activity_time / 60
        
        threshold = self.DIMINISHING_THRESHOLD.get(activity_type, 60)
        
        # 警告阈值（达到80%时提醒）
        warning_threshold = threshold * 0.8
        
        if activity_minutes > threshold:
            multiplier = self.calculate_exp_multiplier(player_id, activity_type)
            return (
                f"【提示】你已经连续{activity_type.value}{int(activity_minutes)}分钟了，"
                f"经验收益已降低至{int(multiplier * 100)}%。"
                f"建议尝试其他活动恢复收益！"
            )
        elif activity_minutes > warning_threshold:
            remaining = threshold - activity_minutes
            return (
                f"【提示】你已{activity_type.value}{int(activity_minutes)}分钟，"
                f"再过{int(remaining)}分钟收益将开始递减。"
            )
        
        return None
    
    def get_diversity_suggestion(self, player_id: str) -> str | None:
        """获取多样化建议"""
        tracker = self.get_tracker(player_id)
        
        # 收集已进行的活动
        activities_done = set()
        for activity in tracker.recent_activities:
            activities_done.add(activity.activity_type)
        
        if tracker.current_session:
            activities_done.add(tracker.current_session.activity_type)
        
        # 所有可能的活动
        all_activities = set(ActivityType)
        
        # 未尝试的活动
        not_tried = all_activities - activities_done
        
        if not_tried:
            # 建议未尝试的活动
            suggestions = {
                ActivityType.COMBAT: "找些对手切磋武艺",
                ActivityType.TRAINING: "找个安静的地方练功",
                ActivityType.QUEST: "看看有什么任务可以做",
                ActivityType.EXPLORATION: "探索一下周边的地方",
                ActivityType.SOCIAL: "找NPC聊聊天",
                ActivityType.CRAFTING: "尝试制造一些物品",
                ActivityType.GATHERING: "采集一些资源",
            }
            
            suggested = not_tried.pop()
            return f"【建议】{suggestions.get(suggested, '尝试新的活动')}可以获得额外奖励！"
        
        return None
    
    def get_activity_report(self, player_id: str) -> dict:
        """获取活动报告"""
        tracker = self.get_tracker(player_id)
        
        report = {
            "current_activity": None,
            "recent_activities": [],
            "diversity_bonus": 0.0,
            "warnings": [],
        }
        
        if tracker.current_session:
            report["current_activity"] = {
                "type": tracker.current_session.activity_type.value,
                "duration": tracker.current_session.duration(),
            }
        
        # 统计各类活动
        activity_stats = {}
        for activity_type in ActivityType:
            time_spent = tracker.get_recent_activity_time(activity_type)
            if time_spent > 0:
                multiplier = self.calculate_exp_multiplier(player_id, activity_type)
                activity_stats[activity_type.value] = {
                    "time_minutes": int(time_spent / 60),
                    "exp_multiplier": round(multiplier, 2),
                }
                
                if multiplier < 1.0:
                    report["warnings"].append(
                        f"{activity_type.value}收益已降低至{int(multiplier * 100)}%"
                    )
        
        report["recent_activities"] = activity_stats
        
        # 计算多样化奖励
        diverse_count = len(activity_stats)
        if diverse_count in self.DIVERSITY_BONUS:
            report["diversity_bonus"] = self.DIVERSITY_BONUS[diverse_count]
        
        return report
