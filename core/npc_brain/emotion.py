# -*- coding: utf-8 -*-
"""
情感系统模块

实现NPC的情感状态：
- 基础情绪：喜怒哀乐等
- 情绪变化：受事件和性格影响
- 心情描述：用于对话表达
"""
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any


class EmotionalState(Enum):
    """基础情绪状态"""
    CALM = "平静"
    HAPPY = "高兴"
    EXCITED = "兴奋"
    SAD = "悲伤"
    ANGRY = "愤怒"
    FEARFUL = "恐惧"
    SURPRISED = "惊讶"
    DISGUSTED = "厌恶"
    BORED = "无聊"
    CURIOUS = "好奇"
    GRATEFUL = "感激"
    JEALOUS = "嫉妒"
    ANXIOUS = "焦虑"
    HOPEFUL = "充满希望"


@dataclass
class Emotion:
    """
    情绪实例
    
    记录特定情绪的强度和持续时间
    """
    state: EmotionalState
    intensity: float = 0.5          # 强度 0-1
    trigger: str = ""               # 触发事件
    cause: str = ""                 # 原因
    decay_rate: float = 0.1         # 自然衰减速度（每小时）
    timestamp: float = 0.0          # 产生时间
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            from time import time
            self.timestamp = time()
    
    def get_current_intensity(self) -> float:
        """
        获取当前强度（考虑时间衰减）
        
        Returns:
            衰减后的强度
        """
        from time import time
        hours_passed = (time() - self.timestamp) / 3600
        current = self.intensity - (hours_passed * self.decay_rate)
        return max(0.0, current)
    
    def is_active(self) -> bool:
        """检查情绪是否仍然活跃"""
        return self.get_current_intensity() > 0.1
    
    def format(self) -> str:
        """格式化输出"""
        intensity = self.get_current_intensity()
        
        if intensity > 0.7:
            level = "非常"
        elif intensity > 0.4:
            level = ""
        else:
            level = "有点"
        
        return f"{level}{self.state.value}"


class MoodTone(Enum):
    """心情基调"""
    POSITIVE = auto()       # 积极
    NEUTRAL = auto()        # 中性
    NEGATIVE = auto()       # 消极


@dataclass
class EmotionalProfile:
    """
    情感档案 - 记录NPC的情感特质
    
    影响NPC对事件的情感反应
    """
    # 基础倾向（-1到1，影响情感反应强度和方向）
    optimism: float = 0.0           # 乐观程度
    emotional_stability: float = 0.0  # 情绪稳定性（高则不易波动）
    empathy: float = 0.0            # 共情能力
    
    # 特定情绪倾向
    anger_threshold: float = 0.5    # 愤怒阈值（越低越容易愤怒）
    fear_threshold: float = 0.5     # 恐惧阈值
    joy_threshold: float = 0.5      # 快乐阈值（越低越容易快乐）
    
    # 情绪衰减偏好
    anger_decay: float = 0.15       # 愤怒衰减速度
    sadness_decay: float = 0.1      # 悲伤衰减速度
    happiness_decay: float = 0.2    # 快乐衰减速度


class EmotionSystem:
    """
    情感系统
    
    管理NPC的情绪状态
    """
    
    # 事件到情绪的映射规则
    EMOTION_RULES = {
        "being_attacked": {
            EmotionalState.CALM: EmotionalState.ANGRY,
            EmotionalState.HAPPY: EmotionalState.ANGRY,
            EmotionalState.SAD: EmotionalState.FEARFUL,
            EmotionalState.FEARFUL: EmotionalState.FEARFUL,
        },
        "receiving_gift": {
            EmotionalState.CALM: EmotionalState.HAPPY,
            EmotionalState.ANGRY: EmotionalState.CALM,
            EmotionalState.SAD: EmotionalState.GRATEFUL,
        },
        "being_insulted": {
            EmotionalState.CALM: EmotionalState.ANGRY,
            EmotionalState.HAPPY: EmotionalState.SURPRISED,
            EmotionalState.ANGRY: EmotionalState.ANGRY,
        },
        "witnessing_injustice": {
            EmotionalState.CALM: EmotionalState.ANGRY,
            EmotionalState.HAPPY: EmotionalState.SAD,
        },
        "receiving_help": {
            EmotionalState.CALM: EmotionalState.GRATEFUL,
            EmotionalState.SAD: EmotionalState.HOPEFUL,
            EmotionalState.ANGRY: EmotionalState.CALM,
        },
        "learning_secrets": {
            EmotionalState.CALM: EmotionalState.CURIOUS,
            EmotionalState.BORED: EmotionalState.EXCITED,
        },
        "long_wait": {
            EmotionalState.CALM: EmotionalState.BORED,
            EmotionalState.HAPPY: EmotionalState.CALM,
        },
        "unexpected_event": {
            EmotionalState.CALM: EmotionalState.SURPRISED,
            EmotionalState.BORED: EmotionalState.CURIOUS,
        },
    }
    
    def __init__(self, npc, profile: EmotionalProfile = None):
        self.npc = npc
        self.profile = profile or EmotionalProfile()
        self.current_emotions: list[Emotion] = []  # 当前活跃情绪
        self.dominant_emotion: EmotionalState = EmotionalState.CALM
        self.mood_history: list[tuple[float, EmotionalState]] = []  # 心情历史
    
    def process_event(self, event_type: str, context: dict = None):
        """
        处理事件，更新情绪
        
        Args:
            event_type: 事件类型
            context: 上下文信息
        """
        context = context or {}
        
        # 获取规则
        rules = self.EMOTION_RULES.get(event_type, {})
        
        # 基于当前主导情绪确定反应
        current_state = self.get_dominant_emotion()
        
        if current_state in rules:
            new_state = rules[current_state]
            
            # 计算强度
            intensity = self._calculate_intensity(event_type, context)
            
            # 添加新情绪
            self.add_emotion(Emotion(
                state=new_state,
                intensity=intensity,
                trigger=event_type,
                cause=context.get("description", ""),
                decay_rate=self._get_decay_rate(new_state)
            ))
        
        # 性格调整
        self._apply_personality_modifiers(event_type, context)
    
    def add_emotion(self, emotion: Emotion):
        """
        添加情绪
        
        Args:
            emotion: 要添加的情绪
        """
        # 移除同类型的旧情绪
        self.current_emotions = [
            e for e in self.current_emotions 
            if e.state != emotion.state
        ]
        
        self.current_emotions.append(emotion)
        self._update_dominant_emotion()
    
    def _calculate_intensity(self, event_type: str, context: dict) -> float:
        """
        计算情绪强度
        
        Args:
            event_type: 事件类型
            context: 上下文
            
        Returns:
            强度值 0-1
        """
        base_intensity = context.get("intensity", 0.5)
        
        # 根据关系调整
        if "player_name" in context:
            relationship = self.npc.relationships.get(context["player_name"], 0)
            # 关系越好，正面事件强度越高，负面事件强度也越高（失望）
            if base_intensity > 0:
                base_intensity *= (1 + relationship / 200)
        
        # 稳定性影响
        stability_factor = 1 - abs(self.profile.emotional_stability)
        
        return min(1.0, base_intensity * (0.5 + stability_factor))
    
    def _get_decay_rate(self, state: EmotionalState) -> float:
        """获取特定情绪的衰减速度"""
        decay_map = {
            EmotionalState.ANGRY: self.profile.anger_decay,
            EmotionalState.SAD: self.profile.sadness_decay,
            EmotionalState.HAPPY: self.profile.happiness_decay,
            EmotionalState.EXCITED: self.profile.happiness_decay * 1.5,
            EmotionalState.FEARFUL: 0.2,
        }
        return decay_map.get(state, 0.1)
    
    def _apply_personality_modifiers(self, event_type: str, context: dict):
        """应用性格调整"""
        # 易怒型NPC愤怒持续时间更长
        if self.profile.anger_threshold < 0.3:
            for emotion in self.current_emotions:
                if emotion.state == EmotionalState.ANGRY:
                    emotion.decay_rate *= 0.5
        
        # 乐观型NPC更容易从悲伤恢复
        if self.profile.optimism > 0.5:
            for emotion in self.current_emotions:
                if emotion.state == EmotionalState.SAD:
                    emotion.decay_rate *= 1.5
    
    def _update_dominant_emotion(self):
        """更新主导情绪"""
        # 清理过期情绪
        self.current_emotions = [e for e in self.current_emotions if e.is_active()]
        
        if not self.current_emotions:
            self.dominant_emotion = EmotionalState.CALM
            return
        
        # 找出强度最高的情绪
        strongest = max(self.current_emotions, key=lambda e: e.get_current_intensity())
        self.dominant_emotion = strongest.state
        
        # 记录历史
        from time import time
        self.mood_history.append((time(), self.dominant_emotion))
        if len(self.mood_history) > 100:
            self.mood_history.pop(0)
    
    def get_dominant_emotion(self) -> EmotionalState:
        """获取当前主导情绪"""
        self._update_dominant_emotion()
        return self.dominant_emotion
    
    def get_mood_tone(self) -> MoodTone:
        """获取心情基调"""
        dominant = self.get_dominant_emotion()
        
        positive_emotions = {
            EmotionalState.HAPPY, EmotionalState.EXCITED, 
            EmotionalState.GRATEFUL, EmotionalState.CURIOUS,
            EmotionalState.HOPEFUL
        }
        negative_emotions = {
            EmotionalState.ANGRY, EmotionalState.SAD, 
            EmotionalState.FEARFUL, EmotionalState.DISGUSTED,
            EmotionalState.JEALOUS, EmotionalState.ANXIOUS
        }
        
        if dominant in positive_emotions:
            return MoodTone.POSITIVE
        elif dominant in negative_emotions:
            return MoodTone.NEGATIVE
        else:
            return MoodTone.NEUTRAL
    
    def get_mood_description(self) -> str:
        """
        获取心情描述（用于对话）
        
        Returns:
            心情描述字符串
        """
        dominant = self.get_dominant_emotion()
        
        # 找最强的活跃情绪
        active_emotions = [e for e in self.current_emotions if e.is_active()]
        if not active_emotions:
            return "看起来心情平静"
        
        strongest = max(active_emotions, key=lambda e: e.get_current_intensity())
        
        # 根据强度返回描述
        intensity = strongest.get_current_intensity()
        
        descriptions = {
            EmotionalState.HAPPY: ["看起来心情不错", "面带微笑", "显得很愉快"],
            EmotionalState.SAD: ["看起来有些忧郁", "神色黯然", "似乎有心事"],
            EmotionalState.ANGRY: ["看起来不太高兴", "面色不善", "显得怒气冲冲"],
            EmotionalState.FEARFUL: ["看起来有些紧张", "神色不安", "显得战战兢兢"],
            EmotionalState.EXCITED: ["显得很兴奋", "情绪激动", "兴致勃勃"],
            EmotionalState.CURIOUS: ["露出好奇的神色", "饶有兴趣地看着你", "显得很关注"],
            EmotionalState.BORED: ["看起来有些无聊", "神情慵懒", "显得心不在焉"],
            EmotionalState.GRATEFUL: ["露出感激的神情", "显得很感动", "态度很亲切"],
        }
        
        desc_list = descriptions.get(dominant, ["看起来心情平静"])
        
        # 根据强度选择描述
        if intensity > 0.7:
            return desc_list[-1]  # 最强的描述
        elif intensity > 0.4:
            return desc_list[len(desc_list) // 2]  # 中等描述
        else:
            return desc_list[0]  # 最轻的描述
    
    def modify_towards(self, target: EmotionalState, amount: float):
        """
        向目标情绪调整
        
        Args:
            target: 目标情绪
            amount: 调整量
        """
        # 检查是否已有该情绪
        for emotion in self.current_emotions:
            if emotion.state == target:
                emotion.intensity = min(1.0, emotion.intensity + amount)
                self._update_dominant_emotion()
                return
        
        # 添加新情绪
        self.add_emotion(Emotion(
            state=target,
            intensity=amount,
            trigger="manual_adjustment"
        ))
    
    def format_status(self) -> str:
        """格式化情感状态"""
        lines = ["【情感状态】"]
        
        dominant = self.get_dominant_emotion()
        lines.append(f"主导情绪: {dominant.value}")
        
        if self.current_emotions:
            lines.append("活跃情绪:")
            for emotion in self.current_emotions[:5]:
                if emotion.is_active():
                    lines.append(f"  - {emotion.format()} ({emotion.get_current_intensity():.1%})")
        
        return "\n".join(lines)
