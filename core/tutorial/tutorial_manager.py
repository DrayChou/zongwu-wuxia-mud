# -*- coding: utf-8 -*-
"""
教程管理器

管理自适应新手引导流程
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable
import time

from .learning_profile import LearningProfile, LearningStyle


class TutorialPhase(Enum):
    """教程阶段"""
    INTRO = auto()         # 介绍
    BASICS = auto()        # 基础操作
    MOVEMENT = auto()      # 移动
    INTERACTION = auto()   # 交互
    COMBAT = auto()        # 战斗
    QUESTS = auto()        # 任务
    SOCIAL = auto()        # 社交
    ADVANCED = auto()      # 高级功能
    COMPLETE = auto()      # 完成


@dataclass
class TutorialStep:
    """教程步骤"""
    id: str
    phase: TutorialPhase
    title: str
    content: str
    
    # 触发条件
    trigger_type: str = "manual"  # manual, action, location, time
    trigger_condition: dict = field(default_factory=dict)
    
    # 完成条件
    completion_type: str = "manual"  # manual, action, condition
    completion_condition: dict = field(default_factory=dict)
    
    # 针对不同学习风格的变体
    style_variants: dict[LearningStyle, str] = field(default_factory=dict)
    
    # 是否可以跳过
    skippable: bool = True
    
    # 超时时间（秒）
    timeout: float = 0.0
    
    def get_content(self, style: LearningStyle) -> str:
        """获取针对学习风格的内容"""
        if style in self.style_variants:
            return self.style_variants[style]
        return self.content


# 预定义教程步骤
DEFAULT_TUTORIAL: list[TutorialStep] = [
    # 介绍
    TutorialStep(
        id="welcome",
        phase=TutorialPhase.INTRO,
        title="欢迎来到综武世界",
        content="""
欢迎来到《综武：开局七侠镇，美酒换秘籍》！

这是一个开放世界的武侠MUD游戏，你可以：
- 自由探索九国大地
- 与有血有肉的NPC互动
- 修炼绝世武功
- 体验江湖恩怨

输入 'next' 继续，或 'skip' 跳过教程。
""".strip(),
        style_variants={
            LearningStyle.SPEEDRUN: "欢迎来到综武世界！输入 'help' 查看帮助，'skip' 跳过教程。",
            LearningStyle.EXPLORER: "欢迎来到武侠世界！建议你自由探索，发现这个世界的秘密。需要帮助时输入 'help'。",
        }
    ),
    
    # 基础操作
    TutorialStep(
        id="basic_commands",
        phase=TutorialPhase.BASICS,
        title="基础操作",
        content="""
基础命令：

观察环境：
  look 或 l    - 观察周围环境
  look [目标]  - 观察特定目标

移动：
  n/s/e/w      - 向东南西北移动
  u/d          - 上/下

互动：
  talk [NPC]   - 与NPC对话
  help         - 查看帮助

试试看输入 'look' 观察你现在的位置！
""".strip(),
        completion_type="action",
        completion_condition={"action": "look"},
        style_variants={
            LearningStyle.TRIAL_ERROR: "试试输入 'look' 看看周围。不要怕犯错，这是学习的过程！",
            LearningStyle.ANALYTICAL: "命令系统采用[动词][对象]结构。例如：look(观察) + 环境(对象)。输入 'look' 尝试。",
        }
    ),
    
    # 移动
    TutorialStep(
        id="movement",
        phase=TutorialPhase.MOVEMENT,
        title="移动探索",
        content="""
在这个世界中，你可以自由移动：

方向命令：
  n - 北    s - 南
  e - 东    w - 西
  ne - 东北  nw - 西北
  se - 东南  sw - 西南

提示：
- 输入 'look' 可以看到可移动的方向
- 不同地点有不同的NPC和事件
- 有些地点需要特定条件才能进入

试着移动到一个相邻的地点！
""".strip(),
        completion_type="action",
        completion_condition={"action_prefix": "move"},
        style_variants={
            LearningStyle.EXPLORER: "世界很大，到处去看看吧！记住你来的路，以便返回。",
        }
    ),
    
    # 交互
    TutorialStep(
        id="interaction",
        phase=TutorialPhase.INTERACTION,
        title="与NPC互动",
        content="""
NPC是这个世界的重要组成部分：

基本互动：
  talk [NPC名字]  - 与NPC交谈
  ask [NPC] about [话题] - 询问特定话题
  give [物品] to [NPC]   - 给予物品

关系系统：
- 与NPC对话会建立关系
- 好感度影响NPC对你的态度
- 某些NPC可以教你武功

试着找一个NPC交谈！
""".strip(),
        completion_type="action",
        completion_condition={"action_prefix": "talk"},
    ),
    
    # 任务
    TutorialStep(
        id="quests",
        phase=TutorialPhase.QUESTS,
        title="任务系统",
        content="""
任务是获得经验和奖励的重要途径：

查看任务：
  quest 或 quests    - 查看当前任务
  quest list         - 列出所有任务

接受任务：
- 与NPC对话时可能会获得任务
- 某些地点会触发任务

完成任务：
- 按照任务要求行动
- 完成后返回任务发布者

提示：
输入 'quest' 查看你当前的任务！
""".strip(),
        completion_type="action",
        completion_condition={"action": "quest"},
    ),
    
    # 完成
    TutorialStep(
        id="complete",
        phase=TutorialPhase.COMPLETE,
        title="教程完成",
        content="""
恭喜！你已完成新手教程！

现在你可以自由地探索这个世界了。
记住这些常用命令：
- help     - 查看帮助
- status   - 查看状态
- skills   - 查看武功
- inventory- 查看物品
- save     - 保存游戏

祝你江湖之路顺利！
""".strip(),
        skippable=False,
    ),
]


@dataclass
class TutorialProgress:
    """教程进度"""
    player_id: str
    current_step_index: int = 0
    completed_steps: list[str] = field(default_factory=list)
    skipped_steps: list[str] = field(default_factory=list)
    started_at: float = field(default_factory=time.time)
    completed_at: float | None = None
    
    def is_complete(self) -> bool:
        """是否已完成"""
        return self.completed_at is not None


class TutorialManager:
    """教程管理器"""
    
    def __init__(self):
        self.steps: list[TutorialStep] = DEFAULT_TUTORIAL
        self.player_progress: dict[str, TutorialProgress] = {}
        self._action_callbacks: list[Callable[[str, str, dict], None]] = []
        
        # 是否全局启用教程
        self.enabled: bool = True
    
    def register_action_callback(self, callback: Callable[[str, str, dict], None]):
        """注册动作回调，用于检测玩家行动"""
        self._action_callbacks.append(callback)
    
    def get_progress(self, player_id: str) -> TutorialProgress:
        """获取或创建玩家教程进度"""
        if player_id not in self.player_progress:
            self.player_progress[player_id] = TutorialProgress(player_id=player_id)
        return self.player_progress[player_id]
    
    def get_current_step(self, player_id: str) -> TutorialStep | None:
        """获取当前步骤"""
        progress = self.get_progress(player_id)
        
        if progress.is_complete():
            return None
        
        if progress.current_step_index >= len(self.steps):
            return None
        
        return self.steps[progress.current_step_index]
    
    def get_step_content(self, player_id: str, profile: LearningProfile) -> str | None:
        """获取当前步骤的内容（根据学习风格调整）"""
        step = self.get_current_step(player_id)
        if not step:
            return None
        
        return step.get_content(profile.dominant_style)
    
    def advance_step(self, player_id: str) -> TutorialStep | None:
        """
        推进到下一步
        
        Returns:
            下一步，如果已完成则返回None
        """
        progress = self.get_progress(player_id)
        
        if progress.is_complete():
            return None
        
        # 记录已完成
        current_step = self.steps[progress.current_step_index]
        progress.completed_steps.append(current_step.id)
        
        # 推进
        progress.current_step_index += 1
        
        # 检查是否完成
        if progress.current_step_index >= len(self.steps):
            progress.completed_at = time.time()
            return None
        
        return self.steps[progress.current_step_index]
    
    def skip_step(self, player_id: str) -> bool:
        """跳过当前步骤"""
        progress = self.get_progress(player_id)
        step = self.get_current_step(player_id)
        
        if not step or not step.skippable:
            return False
        
        progress.skipped_steps.append(step.id)
        progress.current_step_index += 1
        
        if progress.current_step_index >= len(self.steps):
            progress.completed_at = time.time()
        
        return True
    
    def skip_tutorial(self, player_id: str):
        """跳过整个教程"""
        progress = self.get_progress(player_id)
        progress.completed_at = time.time()
        
        # 标记所有剩余步骤为跳过
        for i in range(progress.current_step_index, len(self.steps)):
            progress.skipped_steps.append(self.steps[i].id)
    
    def check_action_completion(self, player_id: str, action: str, context: dict = None) -> bool:
        """
        检查动作是否完成当前步骤
        
        Returns:
            是否完成了步骤
        """
        progress = self.get_progress(player_id)
        step = self.get_current_step(player_id)
        
        if not step or progress.is_complete():
            return False
        
        if step.completion_type != "action":
            return False
        
        condition = step.completion_condition
        context = context or {}
        
        # 检查动作匹配
        if "action" in condition:
            if action == condition["action"]:
                self.advance_step(player_id)
                return True
        
        if "action_prefix" in condition:
            if action.startswith(condition["action_prefix"]):
                self.advance_step(player_id)
                return True
        
        return False
    
    def get_tutorial_summary(self, player_id: str) -> dict:
        """获取教程摘要"""
        progress = self.get_progress(player_id)
        
        total = len(self.steps)
        completed = len(progress.completed_steps)
        skipped = len(progress.skipped_steps)
        
        return {
            "total_steps": total,
            "completed": completed,
            "skipped": skipped,
            "progress_percentage": (completed / total * 100) if total > 0 else 0,
            "is_complete": progress.is_complete(),
            "current_step": self.get_current_step(player_id).id if self.get_current_step(player_id) else None,
        }
    
    def reset_tutorial(self, player_id: str):
        """重置教程进度"""
        if player_id in self.player_progress:
            del self.player_progress[player_id]
    
    def get_help_for_context(self, player_id: str, context: str) -> str | None:
        """
        根据上下文提供帮助
        
        Args:
            context: 上下文类型 (combat, movement, dialogue, etc.)
        
        Returns:
            帮助文本
        """
        help_texts = {
            "combat": """
战斗帮助：
  attack [目标]  - 攻击目标
  use [武功]     - 使用武功
  flee           - 逃跑
  status         - 查看状态
""",
            "movement": """
移动帮助：
  n/s/e/w/ne/nw/se/sw  - 方向移动
  look                 - 观察环境
  map                  - 查看地图
""",
            "dialogue": """
对话帮助：
  talk [NPC]           - 交谈
  ask [NPC] about [话题] - 询问
  give [物品] to [NPC]   - 给予
""",
        }
        
        return help_texts.get(context)
