# -*- coding: utf-8 -*-
"""
意图识别模块

理解玩家话语背后的真实意图
"""
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any
import re


class IntentType(Enum):
    """意图类型"""
    GREET = "greet"                 # 问候
    ASK_INFO = "ask_info"           # 询问信息
    ASK_HELP = "ask_help"           # 请求帮助
    THREATEN = "threaten"           # 威胁
    FLATTER = "flatter"             # 奉承
    INSULT = "insult"               # 侮辱
    TRADE = "trade"                 # 交易
    ASK_QUEST = "ask_quest"         # 询问任务
    SOCIAL_CHAT = "social_chat"     # 闲聊
    GOODBYE = "goodbye"             # 告别
    CONFess = "confess"             # 坦白/表白
    CHALLENGE = "challenge"         # 挑战
    COMPLIMENT = "compliment"       # 赞美
    COMPLAIN = "complain"           # 抱怨
    UNKNOWN = "unknown"             # 未知


class Sentiment(Enum):
    """情感极性"""
    POSITIVE = auto()
    NEUTRAL = auto()
    NEGATIVE = auto()


@dataclass
class IntentAnalysis:
    """
    意图分析结果
    """
    intent: IntentType              # 主要意图
    confidence: float = 0.0         # 置信度 0-1
    secondary_intent: IntentType | None = None  # 次要意图
    sentiment: Sentiment = Sentiment.NEUTRAL    # 情感极性
    sentiment_score: float = 0.0    # 情感分数 -1到1
    urgency: int = 0                # 急迫程度 0-10
    topics: list[str] = field(default_factory=list)  # 涉及话题
    entities: dict[str, Any] = field(default_factory=dict)  # 提取的实体
    subtext: str = ""               # 潜台词/言外之意


class IntentRecognizer:
    """
    意图识别器
    
    结合规则匹配和LLM分析识别玩家意图
    """
    
    # 规则模式 - 快速匹配常见意图
    INTENT_PATTERNS = {
        IntentType.GREET: {
            "keywords": ["你好", "您好", "哈喽", "嗨", "在吗", "早上好", "晚上好", "好久不见"],
            "patterns": [r"^(你好|您好|嗨|哈喽)"],
        },
        IntentType.GOODBYE: {
            "keywords": ["再见", "拜拜", "告辞", "走了", "下次见", "回头见", "后会有期"],
            "patterns": [r"^(再见|拜拜|告辞|走了)"],
        },
        IntentType.ASK_INFO: {
            "keywords": ["请问", "你知道", "告诉我", "在哪", "是谁", "什么", "怎么", "为什么"],
            "patterns": [r"([在哪是谁]|什么|怎么|为什么).*", ".*([是什么]|在哪里|是谁)"],
        },
        IntentType.ASK_HELP: {
            "keywords": ["帮我", "求助", "救我", "能不能帮我", "请帮我", "我需要帮助"],
            "patterns": [r"(帮我|求助|救我)", r"能不能.*帮我"],
        },
        IntentType.THREATEN: {
            "keywords": ["杀了你", "不想活了", "给我小心", "走着瞧", "让你好看", "不会放过你"],
            "patterns": [r"(杀|死|小心|走着瞧)", r"让你.*好看"],
        },
        IntentType.FLATTER: {
            "keywords": ["你真美", "好厉害", "佩服", "敬仰", "崇拜", "天下第一", "绝世高手"],
            "patterns": [r"(真美|好厉害|佩服|敬仰)", r"(天下第一|绝世|不凡)"],
        },
        IntentType.INSULT: {
            "keywords": ["混蛋", "废物", "垃圾", "去死", "无耻", "卑鄙", "小人", "不要脸"],
            "patterns": [r"(混蛋|废物|垃圾|去死|无耻|卑鄙)"],
        },
        IntentType.TRADE: {
            "keywords": ["买", "卖", "多少钱", "价格", "交易", "买吗", "卖吗", "怎么卖"],
            "patterns": [r"(买|卖).*吗", r"多少.*钱", r"怎么.*卖"],
        },
        IntentType.ASK_QUEST: {
            "keywords": ["任务", "有什么可以帮忙", "需要帮助吗", "有事吗", "委托"],
            "patterns": [r".*任务.*", r"有什么.*(做|帮忙)"],
        },
        IntentType.COMPLIMENT: {
            "keywords": ["干得好", "厉害", "真棒", "不错", "佩服", "名不虚传"],
            "patterns": [r"(干得好|厉害|真棒|不错)"],
        },
        IntentType.COMPLAIN: {
            "keywords": ["太难了", "不公平", "被骗了", "倒霉", "糟透了", "气死我了"],
            "patterns": [r"(太难|不公平|被骗|倒霉|糟透)"],
        },
        IntentType.CHALLENGE: {
            "keywords": ["决斗", "比划", "切磋", "领教", "讨教", "敢不敢", "有种"],
            "patterns": [r"(决斗|比划|切磋|领教|讨教)"],
        },
    }
    
    # 情感关键词
    SENTIMENT_WORDS = {
        "positive": ["好", "棒", "厉害", "谢谢", "喜欢", "开心", "高兴", "不错", "佩服", "赞"],
        "negative": ["坏", "差", "讨厌", "恨", "生气", "愤怒", "难过", "伤心", "失望", "烦"],
    }
    
    def __init__(self, llm_client=None):
        """
        Args:
            llm_client: LLM客户端（可选，用于复杂分析）
        """
        self.llm = llm_client
    
    async def recognize(
        self,
        text: str,
        context: dict = None
    ) -> IntentAnalysis:
        """
        识别意图
        
        Args:
            text: 玩家输入
            context: 对话上下文
            
        Returns:
            意图分析结果
        """
        context = context or {}
        
        # 1. 快速规则匹配
        rule_result = self._rule_based_recognize(text)
        
        # 2. 情感分析
        sentiment, sentiment_score = self._analyze_sentiment(text)
        
        # 3. 话题提取
        topics = self._extract_topics(text)
        
        # 4. 实体提取
        entities = self._extract_entities(text)
        
        # 5. 如果有LLM，进行深度分析
        if self.llm and len(text) > 5:  # 只对较长文本使用LLM
            llm_analysis = await self._llm_analyze(text, context)
            if llm_analysis.confidence > rule_result.confidence:
                return llm_analysis
        
        # 组合结果
        return IntentAnalysis(
            intent=rule_result.intent,
            confidence=rule_result.confidence,
            sentiment=sentiment,
            sentiment_score=sentiment_score,
            urgency=self._calculate_urgency(text, rule_result.intent),
            topics=topics,
            entities=entities,
            subtext=self._infer_subtext(text, rule_result.intent)
        )
    
    def quick_recognize(self, text: str) -> IntentType:
        """
        快速意图识别（仅规则匹配，无LLM延迟）
        
        Args:
            text: 玩家输入
            
        Returns:
            意图类型
        """
        analysis = self._rule_based_recognize(text)
        return analysis.intent
    
    def _rule_based_recognize(self, text: str) -> IntentAnalysis:
        """基于规则的意图识别"""
        text_lower = text.lower().strip()
        
        best_match = IntentType.UNKNOWN
        best_confidence = 0.0
        
        for intent, patterns in self.INTENT_PATTERNS.items():
            confidence = 0.0
            
            # 关键词匹配
            for keyword in patterns["keywords"]:
                if keyword in text_lower:
                    confidence += 0.3
                    if text_lower.startswith(keyword):
                        confidence += 0.2
            
            # 正则匹配
            for pattern in patterns["patterns"]:
                if re.search(pattern, text_lower):
                    confidence += 0.4
            
            if confidence > best_confidence:
                best_confidence = confidence
                best_match = intent
        
        # 限制置信度上限
        best_confidence = min(0.9, best_confidence)
        
        return IntentAnalysis(
            intent=best_match,
            confidence=best_confidence
        )
    
    async def _llm_analyze(
        self,
        text: str,
        context: dict
    ) -> IntentAnalysis:
        """使用LLM进行深度分析"""
        try:
            prompt = f"""分析以下玩家话语的意图和情感。

玩家说："{text}"
对话上下文：{context.get('summary', '无')}

请分析：
1. 主要意图（从以下选择）：
   - greet: 问候
   - ask_info: 询问信息
   - ask_help: 请求帮助
   - threaten: 威胁
   - flatter: 奉承
   - insult: 侮辱
   - trade: 交易
   - ask_quest: 询问任务
   - social_chat: 闲聊
   - goodbye: 告别
   - challenge: 挑战
   - unknown: 未知

2. 置信度（0-1）
3. 情感极性（positive/neutral/negative）
4. 情感分数（-1到1）
5. 涉及话题（列表）
6. 潜台词（言外之意）

返回JSON格式：
{{
    "intent": "意图类型",
    "confidence": 0.8,
    "sentiment": "positive",
    "sentiment_score": 0.6,
    "topics": ["话题1", "话题2"],
    "subtext": "潜台词"
}}"""
            
            response = await self.llm.generate(prompt)
            
            # 解析JSON响应
            import json
            data = json.loads(response)
            
            return IntentAnalysis(
                intent=IntentType(data.get("intent", "unknown")),
                confidence=data.get("confidence", 0.5),
                sentiment=Sentiment[data.get("sentiment", "neutral").upper()],
                sentiment_score=data.get("sentiment_score", 0.0),
                topics=data.get("topics", []),
                subtext=data.get("subtext", "")
            )
        
        except Exception:
            # LLM分析失败，返回未知
            return IntentAnalysis(
                intent=IntentType.UNKNOWN,
                confidence=0.0
            )
    
    def _analyze_sentiment(self, text: str) -> tuple[Sentiment, float]:
        """
        分析情感
        
        Returns:
            (情感极性, 分数)
        """
        positive_count = sum(1 for w in self.SENTIMENT_WORDS["positive"] if w in text)
        negative_count = sum(1 for w in self.SENTIMENT_WORDS["negative"] if w in text)
        
        # 计算分数
        score = (positive_count - negative_count) * 0.3
        score = max(-1.0, min(1.0, score))
        
        if score > 0.2:
            return Sentiment.POSITIVE, score
        elif score < -0.2:
            return Sentiment.NEGATIVE, score
        else:
            return Sentiment.NEUTRAL, score
    
    def _extract_topics(self, text: str) -> list[str]:
        """提取话题"""
        # 简化实现：提取关键词
        topics = []
        
        # 常见话题关键词
        topic_keywords = {
            "武功": ["武功", "招式", "内功", "心法", "修炼"],
            "任务": ["任务", "委托", "帮忙", "事情"],
            "地点": ["地方", "在哪里", "怎么去", "附近"],
            "物品": ["东西", "物品", "装备", "武器"],
            "人物": ["谁", "人", "大侠", "高手"],
            "门派": ["门派", "宗派", "帮会", "教派"],
        }
        
        for topic, keywords in topic_keywords.items():
            if any(kw in text for kw in keywords):
                topics.append(topic)
        
        return topics[:3]  # 最多3个话题
    
    def _extract_entities(self, text: str) -> dict[str, Any]:
        """提取实体"""
        entities = {}
        
        # 提取人名（简化：假设2-4个字的可能是人名）
        # 实际应该用NER模型
        
        # 提取地点
        location_keywords = ["镇", "城", "山", "河", "村", "庄"]
        for kw in location_keywords:
            if kw in text:
                # 简单提取前面的词
                idx = text.find(kw)
                if idx > 0:
                    start = max(0, idx - 3)
                    entities["location"] = text[start:idx+1]
                break
        
        # 提取数字
        import re
        numbers = re.findall(r'\d+', text)
        if numbers:
            entities["numbers"] = [int(n) for n in numbers]
        
        return entities
    
    def _calculate_urgency(self, text: str, intent: IntentType) -> int:
        """计算急迫程度"""
        urgency = 0
        
        # 基于意图
        if intent in [IntentType.THREATEN, IntentType.ASK_HELP]:
            urgency += 5
        elif intent == IntentType.CHALLENGE:
            urgency += 4
        
        # 基于关键词
        urgent_words = ["快", "急", "救命", "马上", "立刻", "现在"]
        for word in urgent_words:
            if word in text:
                urgency += 2
        
        # 基于标点
        if "！" in text or "!!!" in text:
            urgency += 2
        
        return min(10, urgency)
    
    def _infer_subtext(self, text: str, intent: IntentType) -> str:
        """推断潜台词"""
        subtext_map = {
            IntentType.FLATTER: "想要讨好我",
            IntentType.THREATEN: "想要威胁或警告我",
            IntentType.ASK_HELP: "需要帮助但可能不好意思直说",
            IntentType.CHALLENGE: "想要测试我的实力",
            IntentType.COMPLAIN: "可能想要寻求安慰或解决方案",
        }
        
        return subtext_map.get(intent, "")
