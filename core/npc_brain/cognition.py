# -*- coding: utf-8 -*-
"""
认知系统模块

实现NPC的认知能力：
- 信念系统：对世界的认知
- 目标系统：追求和规划
- 推理系统：逻辑思考
"""
from dataclasses import dataclass, field
from typing import Any
from enum import Enum, auto


class CertaintyLevel(Enum):
    """确信度等级"""
    UNCERTAIN = auto()      # 不确定
    POSSIBLE = auto()       # 可能
    LIKELY = auto()         # 很可能
    CERTAIN = auto()        # 确定


@dataclass
class Belief:
    """
    信念 - NPC对某个事实的认知
    
    例如：
        Belief(
            subject="张三",
            predicate="是个善良的人",
            confidence=0.8,
            source="亲眼所见",
            evidence=["帮助老人", "救助小猫"]
        )
    """
    subject: str                    # 主体
    predicate: str                  # 谓词/内容
    confidence: float = 0.5         # 确信度 0-1
    source: str = ""                # 信息来源
    evidence: list[str] = field(default_factory=list)  # 证据
    timestamp: float = 0.0          # 形成时间
    last_updated: float = 0.0       # 最后更新时间
    
    def update_confidence(self, new_evidence: str, impact: float):
        """
        根据新证据更新确信度
        
        Args:
            new_evidence: 新证据描述
            impact: 影响值（正数增加确信度，负数降低）
        """
        self.evidence.append(new_evidence)
        self.confidence = max(0.0, min(1.0, self.confidence + impact))
        from time import time
        self.last_updated = time()
    
    def is_contradicted_by(self, other: "Belief") -> bool:
        """
        检查是否与其他信念矛盾
        
        Args:
            other: 另一个信念
            
        Returns:
            是否矛盾
        """
        # 简化实现：同主体但相反谓词
        if self.subject == other.subject:
            # 简单关键词检测
            negations = ["不", "没", "无", "非"]
            self_has_neg = any(n in self.predicate for n in negations)
            other_has_neg = any(n in other.predicate for n in negations)
            
            # 一个肯定一个否定，且谓词相似
            if self_has_neg != other_has_neg:
                # 移除否定词后比较
                self_core = self.predicate
                other_core = other.predicate
                for n in negations:
                    self_core = self_core.replace(n, "")
                    other_core = other_core.replace(n, "")
                
                if self_core.strip() == other_core.strip():
                    return True
        
        return False
    
    def format(self) -> str:
        """格式化输出"""
        certainty = {
            (0, 0.3): "不确定",
            (0.3, 0.6): "可能",
            (0.6, 0.8): "很可能",
            (0.8, 1.0): "确定"
        }
        
        level = "未知"
        for (low, high), name in certainty.items():
            if low <= self.confidence < high:
                level = name
                break
        
        return f"[{level}] {self.subject}{self.predicate}"


class GoalType(Enum):
    """目标类型"""
    SHORT_TERM = "短期"      # 即时目标
    MEDIUM_TERM = "中期"     # 日/周目标
    LONG_TERM = "长期"       # 人生目标
    REACTIVE = "反应性"      # 对事件的反应


@dataclass
class Goal:
    """
    目标 - NPC追求的目标
    
    例如：
        Goal(
            description="提升武功",
            priority=8,
            deadline=time() + 86400 * 7,  # 一周内
            subgoals=[
                Goal("练习内功", priority=7),
                Goal("寻找秘籍", priority=6)
            ]
        )
    """
    description: str
    priority: int = 5               # 优先级 1-10
    goal_type: GoalType = GoalType.SHORT_TERM
    deadline: float | None = None   # 截止时间（时间戳）
    subgoals: list["Goal"] = field(default_factory=list)
    progress: float = 0.0           # 进度 0-1
    created_at: float = 0.0
    completed_at: float | None = None
    
    def __post_init__(self):
        if self.created_at == 0.0:
            from time import time
            self.created_at = time()
    
    def is_urgent(self) -> bool:
        """检查是否紧急（接近截止时间）"""
        if not self.deadline:
            return False
        from time import time
        remaining = self.deadline - time()
        return remaining < 3600  # 少于一小时
    
    def is_completed(self) -> bool:
        """检查是否完成"""
        return self.progress >= 1.0 or self.completed_at is not None
    
    def update_progress(self, delta: float):
        """
        更新进度
        
        Args:
            delta: 进度变化（正数增加）
        """
        self.progress = min(1.0, self.progress + delta)
        if self.progress >= 1.0:
            from time import time
            self.completed_at = time()
    
    def get_effective_priority(self) -> float:
        """
        获取有效优先级（考虑紧急程度）
        
        Returns:
            有效优先级数值
        """
        effective = float(self.priority)
        
        # 紧急目标优先级提升
        if self.is_urgent():
            effective *= 1.5
        
        # 接近完成的目标优先级略降（可以暂时放放）
        if self.progress > 0.8:
            effective *= 0.9
        
        return effective


@dataclass
class Thought:
    """
    思考 - NPC的某个想法或推理结果
    
    用于记录NPC的推理过程
    """
    content: str                    # 想法内容
    type: str = "observation"       # 类型：observation, inference, decision, plan
    confidence: float = 0.5         # 确信度
    related_beliefs: list[str] = field(default_factory=list)  # 相关信念ID
    timestamp: float = 0.0
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            from time import time
            self.timestamp = time()


class CognitionSystem:
    """
    认知系统
    
    管理NPC的信念、目标和推理
    """
    
    def __init__(self, npc):
        self.npc = npc
        self.beliefs: dict[str, list[Belief]] = {}  # subject -> [beliefs]
        self.goals: list[Goal] = []
        self.thoughts: list[Thought] = []  # 最近的想法
        self.max_thoughts = 50
    
    def add_belief(self, belief: Belief) -> bool:
        """
        添加信念
        
        Args:
            belief: 要添加的信念
            
        Returns:
            是否添加成功（如果矛盾且更确信，可能替换原有信念）
        """
        # 检查是否已存在相似信念
        existing = self.get_beliefs_about(belief.subject)
        for b in existing:
            if b.predicate == belief.predicate:
                # 更新确信度
                if belief.confidence > b.confidence:
                    b.confidence = belief.confidence
                    b.source = belief.source
                    b.evidence.extend(belief.evidence)
                return True
            
            # 检查矛盾
            if b.is_contradicted_by(belief):
                # 选择确信度更高的
                if belief.confidence > b.confidence:
                    # 替换旧信念
                    self._remove_belief(b)
                    break
                else:
                    # 保留旧信念，降低确信度
                    b.confidence *= 0.8
                    return False
        
        # 添加新信念
        if belief.subject not in self.beliefs:
            self.beliefs[belief.subject] = []
        self.beliefs[belief.subject].append(belief)
        
        # 记录想法
        self._add_thought(Thought(
            content=f"我认为{belief.subject}{belief.predicate}",
            type="belief_formed",
            confidence=belief.confidence
        ))
        
        return True
    
    def get_beliefs_about(self, subject: str) -> list[Belief]:
        """获取关于某个主体的所有信念"""
        return self.beliefs.get(subject, [])
    
    def get_belief(self, subject: str, predicate_pattern: str = None) -> Belief | None:
        """
        获取特定信念
        
        Args:
            subject: 主体
            predicate_pattern: 谓词模式（可选）
            
        Returns:
            最匹配的信念
        """
        beliefs = self.get_beliefs_about(subject)
        
        if not predicate_pattern:
            # 返回确信度最高的
            return max(beliefs, key=lambda b: b.confidence) if beliefs else None
        
        # 匹配模式
        for b in beliefs:
            if predicate_pattern in b.predicate:
                return b
        
        return None
    
    def _remove_belief(self, belief: Belief):
        """移除信念"""
        if belief.subject in self.beliefs:
            self.beliefs[belief.subject] = [
                b for b in self.beliefs[belief.subject] 
                if b != belief
            ]
    
    def add_goal(self, goal: Goal) -> None:
        """
        添加目标
        
        Args:
            goal: 要添加的目标
        """
        self.goals.append(goal)
        # 按优先级排序
        self.goals.sort(key=lambda g: g.get_effective_priority(), reverse=True)
    
    def get_active_goals(self, limit: int = 5) -> list[Goal]:
        """
        获取活跃目标
        
        Args:
            limit: 最大数量
            
        Returns:
            未完成的、优先级最高的目标列表
        """
        active = [g for g in self.goals if not g.is_completed()]
        return active[:limit]
    
    def get_top_goal(self) -> Goal | None:
        """获取当前最高优先级目标"""
        active = self.get_active_goals(1)
        return active[0] if active else None
    
    def _add_thought(self, thought: Thought):
        """添加想法，保持数量限制"""
        self.thoughts.append(thought)
        if len(self.thoughts) > self.max_thoughts:
            self.thoughts.pop(0)
    
    def infer(self, premise: str, conclusion: str) -> Thought:
        """
        进行推理
        
        Args:
            premise: 前提
            conclusion: 结论
            
        Returns:
            推理结果想法
        """
        thought = Thought(
            content=f"因为{premise}，所以{conclusion}",
            type="inference",
            confidence=0.7
        )
        self._add_thought(thought)
        return thought
    
    def format_beliefs(self, limit: int = 10) -> str:
        """
        格式化信念列表
        
        Args:
            limit: 最大数量
            
        Returns:
            格式化字符串
        """
        all_beliefs = []
        for subject_beliefs in self.beliefs.values():
            all_beliefs.extend(subject_beliefs)
        
        # 按确信度排序
        all_beliefs.sort(key=lambda b: b.confidence, reverse=True)
        
        lines = ["【信念】"]
        for b in all_beliefs[:limit]:
            lines.append(f"  {b.format()}")
        
        return "\n".join(lines)
    
    def format_goals(self) -> str:
        """格式化目标列表"""
        lines = ["【目标】"]
        
        for goal in self.goals[:5]:
            status = "✓" if goal.is_completed() else "○"
            urgent = "⚠️" if goal.is_urgent() else ""
            progress = f"{goal.progress*100:.0f}%"
            lines.append(f"  {status} {urgent} [{goal.priority}] {goal.description} ({progress})")
        
        return "\n".join(lines)
