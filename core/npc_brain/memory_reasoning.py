# -*- coding: utf-8 -*-
"""
记忆推理模块

基于记忆的推理能力：
- 模式识别：从历史中发现规律
- 预测：预测他人行为
- 归因：分析事件原因
"""
from dataclasses import dataclass
from typing import Any


@dataclass
class Pattern:
    """
    模式 - 从记忆中发现的规律
    
    例如：
        Pattern(
            subject="张三",
            behavior="每周三去酒馆",
            frequency=0.8,
            evidence_count=5
        )
    """
    subject: str
    behavior: str
    frequency: float            # 发生频率 0-1
    evidence_count: int         # 证据数量
    last_observed: float = 0.0  # 最后观察到的时间
    confidence: float = 0.5     # 置信度


@dataclass
class Prediction:
    """
    预测 - 对未来事件的预测
    """
    subject: str
    predicted_behavior: str
    confidence: float           # 置信度 0-1
    basis: list[str]            # 预测依据
    timeframe: str              # 时间范围


class MemoryReasoning:
    """
    记忆推理系统
    
    帮助NPC从记忆中学习和推理
    """
    
    def __init__(self, brain):
        """
        Args:
            brain: NPCBrain 实例
        """
        self.brain = brain
        self.patterns: list[Pattern] = []
        self.max_patterns = 20
    
    def infer_intent(self, actor: str, action: str, context: dict = None) -> str:
        """
        推断行为意图
        
        Args:
            actor: 行为者
            action: 行为描述
            context: 上下文信息
            
        Returns:
            意图描述
        """
        context = context or {}
        
        # 获取与该演员相关的记忆
        relevant_memories = self._get_memories_about(actor)
        
        # 获取对该演员的信念
        beliefs = self.brain.cognition.get_beliefs_about(actor)
        
        # 获取当前关系
        relationship = self.brain.npc.relationships.get(actor, 0)
        
        # 简单规则推理
        # 1. 检查是否是该演员的惯常行为
        patterns = self._find_patterns_about(actor)
        for pattern in patterns:
            if pattern.behavior in action:
                return f"按照习惯行事（置信度：{pattern.confidence:.0%}）"
        
        # 2. 基于关系推断
        if relationship > 50:
            return "可能是善意行为"
        elif relationship < -30:
            return "可能有不良企图"
        
        # 3. 基于历史类似事件
        similar = self._find_similar_events(action)
        if similar:
            return f"类似于之前的经历：{similar[0][:20]}..."
        
        return "意图不明，需要更多信息"
    
    def predict_behavior(self, subject: str, situation: str) -> Prediction:
        """
        预测他人在特定情境下的行为
        
        Args:
            subject: 预测对象
            situation: 情境描述
            
        Returns:
            预测结果
        """
        # 查找该主体在类似情境下的历史行为
        similar_memories = self._find_similar_situations(situation, subject)
        
        # 查找行为模式
        patterns = self._find_patterns_about(subject)
        
        # 统计最可能的行为
        behavior_counts: dict[str, int] = {}
        for memory in similar_memories:
            # 简化：提取记忆中的行为关键词
            behavior = self._extract_behavior(memory)
            behavior_counts[behavior] = behavior_counts.get(behavior, 0) + 1
        
        if not behavior_counts:
            return Prediction(
                subject=subject,
                predicted_behavior="无法预测",
                confidence=0.0,
                basis=["没有相关历史数据"],
                timeframe="未知"
            )
        
        # 找出最可能的行为
        most_likely = max(behavior_counts, key=behavior_counts.get)
        total = sum(behavior_counts.values())
        confidence = behavior_counts[most_likely] / total
        
        return Prediction(
            subject=subject,
            predicted_behavior=most_likely,
            confidence=confidence,
            basis=[f"历史记录中{confidence:.0%}的情况如此"],
            timeframe="短期内"
        )
    
    def analyze_causation(self, event: str, context: dict = None) -> list[str]:
        """
        分析事件原因
        
        Args:
            event: 事件描述
            context: 上下文
            
        Returns:
            可能的原因列表
        """
        causes = []
        
        # 查找该事件的前因
        temporal_memories = self._get_memories_before(event)
        
        # 简单的时序关联
        if temporal_memories:
            # 找出在事件前发生的相关事情
            for mem in temporal_memories[:3]:
                causes.append(f"可能是因为之前的：{mem[:30]}...")
        
        if not causes:
            causes.append("原因不明")
        
        return causes
    
    def learn_pattern(self, subject: str, behavior: str) -> Pattern | None:
        """
        从记忆中学习行为模式
        
        Args:
            subject: 行为主体
            behavior: 行为描述
            
        Returns:
            新发现或更新的模式
        """
        # 查找该主体该行为的历史
        count = self._count_occurrences(subject, behavior)
        
        if count < 3:
            return None  # 需要至少3次观察才算模式
        
        # 计算频率
        total_memories = len(self._get_memories_about(subject))
        frequency = count / max(total_memories, 1)
        
        # 检查是否已有此模式
        for pattern in self.patterns:
            if pattern.subject == subject and pattern.behavior == behavior:
                # 更新现有模式
                pattern.frequency = frequency
                pattern.evidence_count = count
                pattern.confidence = min(1.0, pattern.confidence + 0.1)
                from time import time
                pattern.last_observed = time()
                return pattern
        
        # 创建新模式
        new_pattern = Pattern(
            subject=subject,
            behavior=behavior,
            frequency=frequency,
            evidence_count=count,
            confidence=min(1.0, count * 0.2),
            last_observed=0.0
        )
        
        self.patterns.append(new_pattern)
        
        # 限制模式数量
        if len(self.patterns) > self.max_patterns:
            # 移除置信度最低的模式
            self.patterns.sort(key=lambda p: p.confidence)
            self.patterns.pop(0)
        
        return new_pattern
    
    def _get_memories_about(self, subject: str) -> list[str]:
        """获取关于某主体的记忆"""
        # 从NPC的记忆系统中检索
        if hasattr(self.brain.npc, 'memories'):
            return [
                str(m) for m in self.brain.npc.memories 
                if subject in str(m)
            ]
        return []
    
    def _find_similar_situations(self, situation: str, subject: str = None) -> list[str]:
        """查找类似情境的记忆"""
        # 简单的关键词匹配
        keywords = set(situation.split())
        matches = []
        
        memories = self._get_memories_about(subject) if subject else []
        
        for memory in memories:
            memory_words = set(str(memory).split())
            overlap = keywords & memory_words
            if len(overlap) >= 2:  # 至少2个关键词匹配
                matches.append(str(memory))
        
        return matches[:5]
    
    def _find_patterns_about(self, subject: str) -> list[Pattern]:
        """查找关于某主体的模式"""
        return [p for p in self.patterns if p.subject == subject]
    
    def _find_similar_events(self, event: str) -> list[str]:
        """查找类似事件"""
        # 提取关键词
        keywords = set(event.split())
        matches = []
        
        if hasattr(self.brain.npc, 'memories'):
            for memory in self.brain.npc.memories:
                mem_str = str(memory)
                mem_words = set(mem_str.split())
                overlap = keywords & mem_words
                if len(overlap) >= 2:
                    matches.append(mem_str)
        
        return matches[:3]
    
    def _extract_behavior(self, memory: str) -> str:
        """从记忆中提取行为"""
        # 简化实现：返回整个记忆
        return memory[:50]
    
    def _count_occurrences(self, subject: str, behavior: str) -> int:
        """统计行为发生次数"""
        count = 0
        memories = self._get_memories_about(subject)
        
        for memory in memories:
            if behavior in str(memory):
                count += 1
        
        return count
    
    def _get_memories_before(self, event: str) -> list[str]:
        """获取某事件前的记忆"""
        # 简化实现：返回最近的记忆
        if hasattr(self.brain.npc, 'memories'):
            return [str(m) for m in self.brain.npc.memories[-5:]]
        return []
    
    def format_patterns(self) -> str:
        """格式化模式列表"""
        if not self.patterns:
            return "【行为模式】暂无"
        
        lines = ["【行为模式】"]
        for pattern in sorted(self.patterns, key=lambda p: p.confidence, reverse=True)[:5]:
            freq_str = f"{pattern.frequency:.0%}" if pattern.frequency > 0 else "偶尔"
            lines.append(f"  {pattern.subject}: {pattern.behavior} ({freq_str}) [置信度{pattern.confidence:.0%}]")
        
        return "\n".join(lines)
