# -*- coding: utf-8 -*-
"""
里程碑系统

追踪玩家成长，提供成就感和庆祝时刻
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Callable
import time


class MilestoneType(Enum):
    """里程碑类型"""
    # 基础成长
    FIRST_STEPS = auto()       # 初入江湖
    LEVEL_UP = auto()          # 等级提升
    SKILL_LEARNED = auto()     # 学会武功
    
    # 探索
    LOCATION_DISCOVERED = auto()   # 发现新地点
    SECRET_FOUND = auto()          # 发现秘密
    MAP_UNLOCKED = auto()          # 解锁区域
    
    # 社交
    FIRST_NPC_MET = auto()     # 结识第一个NPC
    FRIEND_MADE = auto()       # 结交朋友
    MASTER_FOUND = auto()      # 找到师父
    
    # 战斗
    FIRST_BATTLE = auto()      # 首次战斗
    BOSS_DEFEATED = auto()     # 击败BOSS
    WINNING_STREAK = auto()    # 连胜
    
    # 任务
    QUEST_COMPLETED = auto()   # 完成任务
    STORY_FINISHED = auto()    # 完成剧情
    
    # 特殊
    RARE_ITEM = auto()         # 获得稀有物品
    TITLE_EARNED = auto()      # 获得称号
    MASTERY = auto()           # 掌握某项技能


class MilestoneRarity(Enum):
    """里程碑稀有度"""
    COMMON = "普通"
    UNCOMMON = "罕见"
    RARE = "稀有"
    EPIC = "史诗"
    LEGENDARY = "传说"


@dataclass
class Milestone:
    """里程碑定义"""
    id: str
    name: str
    description: str
    milestone_type: MilestoneType
    rarity: MilestoneRarity
    
    # 解锁条件
    condition: dict = field(default_factory=dict)
    
    # 奖励
    exp_reward: int = 0
    money_reward: int = 0
    title_reward: str = ""
    item_reward: str = ""
    
    # 庆祝效果
    celebration_type: str = "normal"  # normal, big, legendary
    
    def check_unlocked(self, player_stats: dict) -> bool:
        """检查是否满足解锁条件"""
        for key, value in self.condition.items():
            if key not in player_stats:
                return False
            if callable(value):
                if not value(player_stats[key]):
                    return False
            elif player_stats[key] < value:
                return False
        return True


@dataclass
class UnlockedMilestone:
    """已解锁的里程碑"""
    milestone: Milestone
    unlocked_at: float
    celebrated: bool = False
    
    def to_dict(self) -> dict:
        return {
            "milestone_id": self.milestone.id,
            "unlocked_at": self.unlocked_at,
            "celebrated": self.celebrated,
        }


# 预定义里程碑
DEFAULT_MILESTONES: list[Milestone] = [
    # 初入江湖
    Milestone(
        id="first_steps",
        name="初入江湖",
        description="你踏上了武侠世界的旅程",
        milestone_type=MilestoneType.FIRST_STEPS,
        rarity=MilestoneRarity.COMMON,
        exp_reward=50,
        celebration_type="normal"
    ),
    
    # 等级提升
    Milestone(
        id="level_5",
        name="初窥门径",
        description="达到5级，武学初有小成",
        milestone_type=MilestoneType.LEVEL_UP,
        rarity=MilestoneRarity.COMMON,
        condition={"level": 5},
        exp_reward=100,
        celebration_type="normal"
    ),
    Milestone(
        id="level_10",
        name="小有所成",
        description="达到10级，在江湖中崭露头角",
        milestone_type=MilestoneType.LEVEL_UP,
        rarity=MilestoneRarity.UNCOMMON,
        condition={"level": 10},
        exp_reward=200,
        title_reward="新秀",
        celebration_type="big"
    ),
    Milestone(
        id="level_20",
        name="一代高手",
        description="达到20级，成为江湖中的一代高手",
        milestone_type=MilestoneType.LEVEL_UP,
        rarity=MilestoneRarity.RARE,
        condition={"level": 20},
        exp_reward=500,
        title_reward="高手",
        celebration_type="big"
    ),
    
    # 探索
    Milestone(
        id="first_location",
        name="初出茅庐",
        description="发现第一个新地点",
        milestone_type=MilestoneType.LOCATION_DISCOVERED,
        rarity=MilestoneRarity.COMMON,
        condition={"locations_discovered": 1},
        exp_reward=30,
    ),
    Milestone(
        id="explorer",
        name="江湖行者",
        description="发现10个不同的地点",
        milestone_type=MilestoneType.LOCATION_DISCOVERED,
        rarity=MilestoneRarity.UNCOMMON,
        condition={"locations_discovered": 10},
        exp_reward=150,
        title_reward="行者",
    ),
    
    # 社交
    Milestone(
        id="first_friend",
        name="一见如故",
        description="与第一个NPC建立友好关系",
        milestone_type=MilestoneType.FIRST_NPC_MET,
        rarity=MilestoneRarity.COMMON,
        condition={"npcs_met": 1},
        exp_reward=50,
    ),
    Milestone(
        id="social_butterfly",
        name="交际花",
        description="与10个NPC建立友好关系",
        milestone_type=MilestoneType.FRIEND_MADE,
        rarity=MilestoneRarity.UNCOMMON,
        condition={"friends": 10},
        exp_reward=200,
        title_reward="交际花",
    ),
    
    # 战斗
    Milestone(
        id="first_battle",
        name="初战告捷",
        description="赢得第一场战斗",
        milestone_type=MilestoneType.FIRST_BATTLE,
        rarity=MilestoneRarity.COMMON,
        condition={"battles_won": 1},
        exp_reward=50,
    ),
    Milestone(
        id="veteran",
        name="百战老兵",
        description="赢得50场战斗",
        milestone_type=MilestoneType.FIRST_BATTLE,
        rarity=MilestoneRarity.RARE,
        condition={"battles_won": 50},
        exp_reward=300,
        title_reward="老兵",
        celebration_type="big"
    ),
    
    # 任务
    Milestone(
        id="first_quest",
        name="初试锋芒",
        description="完成第一个任务",
        milestone_type=MilestoneType.QUEST_COMPLETED,
        rarity=MilestoneRarity.COMMON,
        condition={"quests_completed": 1},
        exp_reward=50,
    ),
    Milestone(
        id="quest_master",
        name="任务达人",
        description="完成20个任务",
        milestone_type=MilestoneType.QUEST_COMPLETED,
        rarity=MilestoneRarity.UNCOMMON,
        condition={"quests_completed": 20},
        exp_reward=250,
        title_reward="达人",
    ),
]


class MilestoneSystem:
    """里程碑系统"""
    
    def __init__(self):
        self.milestones: dict[str, Milestone] = {
            m.id: m for m in DEFAULT_MILESTONES
        }
        self.player_milestones: dict[str, dict[str, UnlockedMilestone]] = {}
        self._callbacks: list[Callable[[str, Milestone], None]] = []
    
    def register_callback(self, callback: Callable[[str, Milestone], None]):
        """注册里程碑解锁回调"""
        self._callbacks.append(callback)
    
    def check_milestones(self, player_id: str, player_stats: dict) -> list[Milestone]:
        """
        检查并解锁里程碑
        
        Returns:
            新解锁的里程碑列表
        """
        if player_id not in self.player_milestones:
            self.player_milestones[player_id] = {}
        
        unlocked = []
        
        for milestone_id, milestone in self.milestones.items():
            # 跳过已解锁的
            if milestone_id in self.player_milestones[player_id]:
                continue
            
            # 检查条件
            if milestone.check_unlocked(player_stats):
                self._unlock_milestone(player_id, milestone)
                unlocked.append(milestone)
        
        return unlocked
    
    def _unlock_milestone(self, player_id: str, milestone: Milestone):
        """解锁里程碑"""
        unlocked = UnlockedMilestone(
            milestone=milestone,
            unlocked_at=time.time()
        )
        self.player_milestones[player_id][milestone.id] = unlocked
        
        # 触发回调
        for callback in self._callbacks:
            try:
                callback(player_id, milestone)
            except Exception:
                pass
    
    def get_unlocked_milestones(self, player_id: str) -> list[UnlockedMilestone]:
        """获取玩家已解锁的里程碑"""
        if player_id not in self.player_milestones:
            return []
        return list(self.player_milestones[player_id].values())
    
    def get_pending_celebrations(self, player_id: str) -> list[UnlockedMilestone]:
        """获取待庆祝的里程碑"""
        if player_id not in self.player_milestones:
            return []
        return [
            um for um in self.player_milestones[player_id].values()
            if not um.celebrated
        ]
    
    def celebrate_milestone(self, player_id: str, milestone_id: str):
        """标记里程碑已庆祝"""
        if player_id in self.player_milestones:
            if milestone_id in self.player_milestones[player_id]:
                self.player_milestones[player_id][milestone_id].celebrated = True
    
    def generate_celebration_text(self, milestone: Milestone) -> str:
        """生成庆祝文本"""
        lines = [
            "╔══════════════════════════════════════╗",
            "║         🎉 里程碑达成！🎉           ║",
            "╠══════════════════════════════════════╣",
            f"║  {milestone.name:^36} ║",
            "╠══════════════════════════════════════╣",
        ]
        
        # 描述换行
        desc = milestone.description
        while len(desc) > 34:
            lines.append(f"║ {desc[:34]:<36} ║")
            desc = desc[34:]
        lines.append(f"║ {desc:<36} ║")
        
        lines.append("╠══════════════════════════════════════╣")
        
        # 奖励
        if milestone.exp_reward > 0:
            lines.append(f"║  经验 +{milestone.exp_reward:<29} ║")
        if milestone.money_reward > 0:
            lines.append(f"║  金钱 +{milestone.money_reward:<29} ║")
        if milestone.title_reward:
            lines.append(f"║  获得称号: {milestone.title_reward:<25} ║")
        
        lines.append("╚══════════════════════════════════════╝")
        
        return "\n".join(lines)
    
    def get_progress(self, player_id: str) -> dict:
        """获取里程碑进度"""
        total = len(self.milestones)
        unlocked = len(self.player_milestones.get(player_id, {}))
        
        by_type = {}
        for milestone in self.milestones.values():
            t = milestone.milestone_type.name
            if t not in by_type:
                by_type[t] = {"total": 0, "unlocked": 0}
            by_type[t]["total"] += 1
            
            if player_id in self.player_milestones:
                if milestone.id in self.player_milestones[player_id]:
                    by_type[t]["unlocked"] += 1
        
        return {
            "total": total,
            "unlocked": unlocked,
            "percentage": (unlocked / total * 100) if total > 0 else 0,
            "by_type": by_type,
        }
