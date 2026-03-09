# -*- coding: utf-8 -*-
"""
学习风格分析

检测玩家的学习偏好，自适应调整引导方式
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any


class LearningStyle(Enum):
    """学习风格类型"""
    EXPLORER = auto()      # 探索型：喜欢自己尝试
    GUIDED = auto()        # 引导型：喜欢逐步指导  
    TRIAL_ERROR = auto()   # 试错型：通过失败学习
    SOCIAL = auto()        # 社交型：通过交流学习
    ANALYTICAL = auto()    # 分析型：喜欢理解原理
    SPEEDRUN = auto()      # 速通型：只想快速开始


@dataclass
class PlayerBehavior:
    """玩家行为记录"""
    action_type: str           # 行为类型
    timestamp: float          # 时间戳
    success: bool = True      # 是否成功
    help_requested: bool = False  # 是否请求帮助
    time_spent: float = 0.0   # 花费时间（秒）


@dataclass
class LearningProfile:
    """
    玩家学习档案
    
    追踪玩家的学习行为和偏好
    """
    player_id: str
    
    # 各学习风格的得分 (0-1)
    style_scores: dict[LearningStyle, float] = field(default_factory=lambda: {
        style: 0.5 for style in LearningStyle
    })
    
    # 主导学习风格（缓存）
    dominant_style: LearningStyle = LearningStyle.EXPLORER
    
    # 行为历史
    behaviors: list[PlayerBehavior] = field(default_factory=list)
    
    # 学习指标
    total_actions: int = 0
    successful_actions: int = 0
    help_requests: int = 0
    avg_decision_time: float = 5.0  # 平均决策时间
    
    # 偏好设置（显式设置）
    explicit_style: LearningStyle | None = None
    skip_tutorial: bool = False
    
    def record_behavior(self, behavior: PlayerBehavior):
        """记录玩家行为"""
        self.behaviors.append(behavior)
        self.total_actions += 1
        
        if behavior.success:
            self.successful_actions += 1
        if behavior.help_requested:
            self.help_requests += 1
        
        # 更新平均决策时间
        if behavior.time_spent > 0:
            n = len(self.behaviors)
            self.avg_decision_time = (
                (self.avg_decision_time * (n - 1) + behavior.time_spent) / n
            )
        
        # 更新学习风格
        self._update_style_scores(behavior)
        self._update_dominant_style()
    
    def _update_style_scores(self, behavior: PlayerBehavior):
        """根据行为更新学习风格得分"""
        # 探索型：快速尝试、不求助
        if not behavior.help_requested and behavior.time_spent < 3:
            self.style_scores[LearningStyle.EXPLORER] += 0.05
        
        # 引导型：求助频繁
        if behavior.help_requested:
            self.style_scores[LearningStyle.GUIDED] += 0.08
        
        # 试错型：失败但继续尝试
        if not behavior.success:
            self.style_scores[LearningStyle.TRIAL_ERROR] += 0.03
        
        # 社交型：询问NPC
        if behavior.action_type in ["talk", "ask", "gossip"]:
            self.style_scores[LearningStyle.SOCIAL] += 0.06
        
        # 分析型：阅读帮助、慢决策
        if behavior.action_type in ["help", "info", "status"]:
            self.style_scores[LearningStyle.ANALYTICAL] += 0.05
        if behavior.time_spent > 10:
            self.style_scores[LearningStyle.ANALYTICAL] += 0.03
        
        # 速通型：快速跳过
        if behavior.action_type in ["skip", "fast"]:
            self.style_scores[LearningStyle.SPEEDRUN] += 0.1
        
        # 归一化
        total = sum(self.style_scores.values())
        if total > 0:
            for style in self.style_scores:
                self.style_scores[style] /= total
    
    def _update_dominant_style(self):
        """更新主导学习风格"""
        if self.explicit_style:
            self.dominant_style = self.explicit_style
        else:
            self.dominant_style = max(
                self.style_scores,
                key=lambda s: self.style_scores[s]
            )
    
    def get_success_rate(self) -> float:
        """获取成功率"""
        if self.total_actions == 0:
            return 1.0
        return self.successful_actions / self.total_actions
    
    def get_help_rate(self) -> float:
        """获取求助率"""
        if self.total_actions == 0:
            return 0.0
        return self.help_requests / self.total_actions
    
    def to_dict(self) -> dict:
        """序列化"""
        return {
            "player_id": self.player_id,
            "style_scores": {s.name: v for s, v in self.style_scores.items()},
            "dominant_style": self.dominant_style.name,
            "total_actions": self.total_actions,
            "successful_actions": self.successful_actions,
            "help_requests": self.help_requests,
            "avg_decision_time": self.avg_decision_time,
            "explicit_style": self.explicit_style.name if self.explicit_style else None,
            "skip_tutorial": self.skip_tutorial,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "LearningProfile":
        """反序列化"""
        profile = cls(player_id=data["player_id"])
        
        # 恢复风格得分
        if "style_scores" in data:
            for style_name, value in data["style_scores"].items():
                try:
                    style = LearningStyle[style_name]
                    profile.style_scores[style] = value
                except KeyError:
                    pass
        
        # 恢复其他字段
        profile.dominant_style = LearningStyle[data.get("dominant_style", "EXPLORER")]
        profile.total_actions = data.get("total_actions", 0)
        profile.successful_actions = data.get("successful_actions", 0)
        profile.help_requests = data.get("help_requests", 0)
        profile.avg_decision_time = data.get("avg_decision_time", 5.0)
        
        explicit = data.get("explicit_style")
        if explicit:
            profile.explicit_style = LearningStyle[explicit]
        
        profile.skip_tutorial = data.get("skip_tutorial", False)
        
        return profile


class LearningProfileManager:
    """学习档案管理器"""
    
    def __init__(self):
        self._profiles: dict[str, LearningProfile] = {}
    
    def get_profile(self, player_id: str) -> LearningProfile:
        """获取或创建玩家学习档案"""
        if player_id not in self._profiles:
            self._profiles[player_id] = LearningProfile(player_id=player_id)
        return self._profiles[player_id]
    
    def record_action(
        self,
        player_id: str,
        action_type: str,
        success: bool = True,
        help_requested: bool = False,
        time_spent: float = 0.0
    ):
        """记录玩家动作"""
        profile = self.get_profile(player_id)
        behavior = PlayerBehavior(
            action_type=action_type,
            timestamp=__import__('time').time(),
            success=success,
            help_requested=help_requested,
            time_spent=time_spent
        )
        profile.record_behavior(behavior)
    
    def set_explicit_style(self, player_id: str, style: LearningStyle):
        """设置显式学习风格"""
        profile = self.get_profile(player_id)
        profile.explicit_style = style
        profile._update_dominant_style()
