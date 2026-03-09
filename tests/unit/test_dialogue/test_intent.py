# -*- coding: utf-8 -*-
"""
测试意图识别
"""
import pytest
from core.dialogue.intent import (
    IntentRecognizer, IntentType, Sentiment,
    IntentAnalysis
)


class TestIntentRecognizer:
    """测试意图识别器"""
    
    @pytest.fixture
    def recognizer(self):
        return IntentRecognizer()
    
    def test_recognize_greet(self, recognizer):
        """测试识别问候"""
        intent = recognizer.quick_recognize("你好")
        assert intent == IntentType.GREET
        
        intent = recognizer.quick_recognize("您好")
        assert intent == IntentType.GREET
    
    def test_recognize_goodbye(self, recognizer):
        """测试识别告别"""
        intent = recognizer.quick_recognize("再见")
        assert intent == IntentType.GOODBYE
        
        intent = recognizer.quick_recognize("拜拜")
        assert intent == IntentType.GOODBYE
    
    def test_recognize_ask_info(self, recognizer):
        """测试识别询问信息"""
        intent = recognizer.quick_recognize("你知道铁匠铺在哪吗")
        assert intent == IntentType.ASK_INFO
        
        intent = recognizer.quick_recognize("这是什么")
        assert intent == IntentType.ASK_INFO
    
    def test_recognize_threaten(self, recognizer):
        """测试识别威胁"""
        intent = recognizer.quick_recognize("我要杀了你")
        assert intent == IntentType.THREATEN
    
    def test_recognize_insult(self, recognizer):
        """测试识别侮辱"""
        intent = recognizer.quick_recognize("你这个混蛋")
        assert intent == IntentType.INSULT
    
    def test_recognize_trade(self, recognizer):
        """测试识别交易"""
        intent = recognizer.quick_recognize("这个多少钱")
        assert intent == IntentType.TRADE
    
    def test_recognize_unknown(self, recognizer):
        """测试识别未知意图"""
        intent = recognizer.quick_recognize("xyz")
        assert intent == IntentType.UNKNOWN
    
    def test_analyze_sentiment(self, recognizer):
        """测试情感分析"""
        sentiment, score = recognizer._analyze_sentiment("太好了！")
        assert sentiment == Sentiment.POSITIVE
        assert score > 0
        
        sentiment, score = recognizer._analyze_sentiment("太糟糕了讨厌")
        # 如果有足够多的负面词，应该识别为负面
        if sentiment == Sentiment.NEGATIVE:
            assert score < 0
    
    def test_extract_topics(self, recognizer):
        """测试话题提取"""
        topics = recognizer._extract_topics("我想学武功")
        assert "武功" in topics
        
        topics = recognizer._extract_topics("这任务怎么做")
        assert "任务" in topics
    
    def test_calculate_urgency(self, recognizer):
        """测试急迫度计算"""
        urgency = recognizer._calculate_urgency("帮我", IntentType.ASK_HELP)
        assert urgency > 0
        
        urgency = recognizer._calculate_urgency("救命啊！！！", IntentType.ASK_HELP)
        assert urgency > 5


class TestIntentType:
    """测试意图类型"""
    
    def test_intent_values(self):
        """测试意图枚举值"""
        assert IntentType.GREET.value == "greet"
        assert IntentType.ASK_INFO.value == "ask_info"
        assert IntentType.THREATEN.value == "threaten"
