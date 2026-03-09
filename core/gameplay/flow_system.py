# -*- coding: utf-8 -*-
"""
心流体验系统

根据玩家能力动态调整挑战难度，保持心流状态
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any
import time


class FlowState(Enum):
    """心流状态"""
    BORED = "无聊"           # 挑战太低
    RELAXED = "放松"        # 挑战略低
    FLOW = "心流"           # 最佳挑战
    STRESSED = "紧张"       # 挑战略高
    OVERWHELMED = "崩溃"    # 挑战太高


@dataclass
class PlayerPerformance:
    """玩家表现数据"""
    timestamp: float
    challenge_level: float    # 挑战难度 1-10
    success: bool
    completion_time: float    # 完成时间（秒）
    health_remaining: float   # 剩余生命值比例
    
    # 计算得分
    def calculate_score(self) -> float:
        """计算表现分数"""
        score = 0.0
        
        # 成功加分
        if self.success:
            score += 50
        
        # 时间效率（假设最佳时间是30秒）
        time_efficiency = max(0, 1 - (self.completion_time - 30) / 60)
        score += time_efficiency * 30
        
        # 生命效率
        score += self.health_remaining * 20
        
        return score


@dataclass
class FlowProfile:
    """心流档案"""
    player_id: str
    
    # 技能等级（各领域）
    skill_levels: dict[str, float] = field(default_factory=dict)
    
    # 最近表现
    recent_performances: list[PlayerPerformance] = field(default_factory=list)
    
    # 当前心流状态
    current_state: FlowState = FlowState.FLOW
    
    # 平均挑战偏好
    preferred_challenge: float = 5.0  # 1-10
    
    # 连续成功/失败计数
    consecutive_successes: int = 0
    consecutive_failures: int = 0
    
    def record_performance(self, performance: PlayerPerformance):
        """记录表现"""
        self.recent_performances.append(performance)
        
        # 只保留最近20次
        if len(self.recent_performances) > 20:
            self.recent_performances = self.recent_performances[-20:]
        
        # 更新连续计数
        if performance.success:
            self.consecutive_successes += 1
            self.consecutive_failures = 0
        else:
            self.consecutive_failures += 1
            self.consecutive_successes = 0
        
        # 更新心流状态
        self._update_flow_state()
    
    def _update_flow_state(self):
        """更新心流状态"""
        if len(self.recent_performances) < 3:
            return
        
        # 计算最近成功率
        recent = self.recent_performances[-5:]
        success_rate = sum(1 for p in recent if p.success) / len(recent)
        
        # 计算平均得分
        avg_score = sum(p.calculate_score() for p in recent) / len(recent)
        
        # 判断心流状态
        if success_rate >= 0.9 and avg_score > 80:
            self.current_state = FlowState.BORED
        elif success_rate >= 0.7 and avg_score > 70:
            self.current_state = FlowState.RELAXED
        elif success_rate >= 0.5 and avg_score > 50:
            self.current_state = FlowState.FLOW
        elif success_rate >= 0.3:
            self.current_state = FlowState.STRESSED
        else:
            self.current_state = FlowState.OVERWHELMED
    
    def get_skill_level(self, domain: str) -> float:
        """获取特定领域的技能等级"""
        return self.skill_levels.get(domain, 5.0)
    
    def update_skill(self, domain: str, delta: float):
        """更新技能等级"""
        current = self.get_skill_level(domain)
        self.skill_levels[domain] = max(1.0, min(10.0, current + delta))


class FlowSystem:
    """心流体验系统"""
    
    def __init__(self):
        self.profiles: dict[str, FlowProfile] = {}
    
    def get_profile(self, player_id: str) -> FlowProfile:
        """获取或创建心流档案"""
        if player_id not in self.profiles:
            self.profiles[player_id] = FlowProfile(player_id=player_id)
        return self.profiles[player_id]
    
    def record_challenge_result(
        self,
        player_id: str,
        challenge_level: float,
        success: bool,
        completion_time: float,
        health_remaining: float = 1.0
    ):
        """
        记录挑战结果
        
        Args:
            player_id: 玩家ID
            challenge_level: 挑战难度 1-10
            success: 是否成功
            completion_time: 完成时间（秒）
            health_remaining: 剩余生命值比例
        """
        profile = self.get_profile(player_id)
        
        performance = PlayerPerformance(
            timestamp=time.time(),
            challenge_level=challenge_level,
            success=success,
            completion_time=completion_time,
            health_remaining=health_remaining
        )
        
        profile.record_performance(performance)
    
    def recommend_challenge_level(self, player_id: str, domain: str) -> float:
        """
        推荐合适的挑战难度
        
        Returns:
            推荐的挑战难度 1-10
        """
        profile = self.get_profile(player_id)
        skill = profile.get_skill_level(domain)
        
        # 根据心流状态调整
        adjustments = {
            FlowState.BORED: 1.5,      # 提高难度
            FlowState.RELAXED: 0.8,    # 略微提高
            FlowState.FLOW: 0.0,       # 保持
            FlowState.STRESSED: -0.8,  # 略微降低
            FlowState.OVERWHELMED: -1.5,  # 大幅降低
        }
        
        adjustment = adjustments.get(profile.current_state, 0)
        
        # 根据连续成功/失败额外调整
        if profile.consecutive_successes >= 3:
            adjustment += 0.5
        elif profile.consecutive_failures >= 3:
            adjustment -= 0.5
        
        recommended = skill + adjustment
        return max(1.0, min(10.0, recommended))
    
    def get_flow_state(self, player_id: str) -> FlowState:
        """获取玩家当前心流状态"""
        profile = self.get_profile(player_id)
        return profile.current_state
    
    def get_flow_message(self, player_id: str) -> str | None:
        """获取心流状态提示"""
        state = self.get_flow_state(player_id)
        
        messages = {
            FlowState.BORED: "看起来这些挑战对你来说太简单了，也许该尝试更难的内容？",
            FlowState.RELAXED: "你目前进展顺利，可以尝试稍微有挑战性的内容。",
            FlowState.FLOW: "你正处于最佳状态！保持这个节奏！",
            FlowState.STRESSED: "这些挑战有些困难，不妨先练习一下基本功。",
            FlowState.OVERWHELMED: "看来你现在面临很大挑战，建议先降低难度或休息一下。",
        }
        
        return messages.get(state)
    
    def adjust_difficulty(
        self,
        player_id: str,
        base_difficulty: float,
        domain: str = "general"
    ) -> float:
        """
        调整难度以适应玩家
        
        Args:
            player_id: 玩家ID
            base_difficulty: 基础难度 1-10
            domain: 领域
        
        Returns:
            调整后的难度
        """
        profile = self.get_profile(player_id)
        recommended = self.recommend_challenge_level(player_id, domain)
        
        # 在基础难度和推荐难度之间取平衡
        adjusted = (base_difficulty + recommended) / 2
        
        return max(1.0, min(10.0, adjusted))
    
    def generate_adaptive_content(
        self,
        player_id: str,
        content_type: str,
        base_stats: dict
    ) -> dict:
        """
        生成自适应内容
        
        Args:
            player_id: 玩家ID
            content_type: 内容类型 (combat, quest, etc.)
            base_stats: 基础属性
        
        Returns:
            调整后的属性
        """
        profile = self.get_profile(player_id)
        adjusted_stats = base_stats.copy()
        
        # 根据心流状态调整
        multipliers = {
            FlowState.BORED: 1.3,      # 增加30%难度
            FlowState.RELAXED: 1.1,
            FlowState.FLOW: 1.0,
            FlowState.STRESSED: 0.85,
            FlowState.OVERWHELMED: 0.7,
        }
        
        multiplier = multipliers.get(profile.current_state, 1.0)
        
        # 调整关键属性
        if "enemy_hp" in adjusted_stats:
            adjusted_stats["enemy_hp"] = int(adjusted_stats["enemy_hp"] * multiplier)
        if "enemy_damage" in adjusted_stats:
            adjusted_stats["enemy_damage"] = int(adjusted_stats["enemy_damage"] * multiplier)
        if "reward_exp" in adjusted_stats:
            # 心流状态奖励额外经验
            if profile.current_state == FlowState.FLOW:
                adjusted_stats["reward_exp"] = int(adjusted_stats["reward_exp"] * 1.1)
        
        return adjusted_stats
    
    def get_progress_suggestion(self, player_id: str) -> str | None:
        """获取进度建议"""
        profile = self.get_profile(player_id)
        
        if profile.consecutive_successes >= 5:
            return "【建议】你已经连续成功多次，尝试更高难度的挑战吧！"
        
        if profile.consecutive_failures >= 3:
            return "【建议】连续失败可能会影响信心，可以先做些简单的任务恢复状态。"
        
        if profile.current_state == FlowState.FLOW:
            return "【提示】你现在状态很好，是挑战强敌的好时机！"
        
        return None
