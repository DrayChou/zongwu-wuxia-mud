# -*- coding: utf-8 -*-
"""
测试任务生成器
"""
import pytest
from core.narrative.quest_generator import (
    QuestGenerator, GeneratedQuest, QuestObjective, QuestReward,
    QuestTheme, QuestDifficulty
)


class MockLocation:
    name = "测试地点"


class MockWorld:
    def get_location(self, loc_id):
        return MockLocation()
    
    locations = {"loc1": MockLocation()}


class MockPlayer:
    name = "测试玩家"
    level = 20
    sect = "测试门派"
    title = "测试称号"
    location = "loc1"
    kill_count = 5
    friends = set()


class TestQuestGenerator:
    """测试任务生成器"""
    
    @pytest.fixture
    def generator(self):
        return QuestGenerator()
    
    @pytest.fixture
    def player(self):
        return MockPlayer()
    
    @pytest.fixture
    def world(self):
        return MockWorld()
    
    def test_analyze_player(self, generator, player):
        """测试玩家分析"""
        profile = generator._analyze_player(player)
        
        assert "type" in profile
        assert "combat_preference" in profile
        assert "level" in profile
    
    def test_select_theme(self, generator):
        """测试主题选择"""
        profile = {
            "combat_preference": 0.8,
            "social_preference": 0.2,
            "exploration_preference": 0.3
        }
        
        theme = generator._select_theme(profile)
        assert isinstance(theme, QuestTheme)
    
    def test_calculate_difficulty(self, generator, player):
        """测试难度计算"""
        difficulty = generator._calculate_difficulty(player)
        
        assert isinstance(difficulty, QuestDifficulty)
        assert difficulty.value >= 1
    
    def test_generate_from_template(self, generator, player, world):
        """测试模板生成"""
        quest = generator._generate_from_template(
            player,
            QuestTheme.COMBAT,
            QuestDifficulty.NORMAL,
            world
        )
        
        assert isinstance(quest, GeneratedQuest)
        assert quest.name != ""
        assert quest.description != ""
        assert len(quest.objectives) > 0
        assert quest.rewards.exp > 0
    
    def test_generated_quest_to_dict(self, generator, player, world):
        """测试任务转字典"""
        quest = generator._generate_from_template(
            player, QuestTheme.EXPLORATION, QuestDifficulty.EASY, world
        )
        
        data = quest.to_dict()
        
        assert "id" in data
        assert "name" in data
        assert "objectives" in data
        assert "rewards" in data


class TestQuestTheme:
    """测试任务主题"""
    
    def test_themes_exist(self):
        """测试主题存在"""
        themes = list(QuestTheme)
        
        assert QuestTheme.COMBAT in themes
        assert QuestTheme.EXPLORATION in themes
        assert QuestTheme.SOCIAL in themes
        assert len(themes) >= 5


class TestQuestDifficulty:
    """测试任务难度"""
    
    def test_difficulty_values(self):
        """测试难度值"""
        assert QuestDifficulty.EASY.value == 1
        assert QuestDifficulty.NORMAL.value == 2
        assert QuestDifficulty.HARD.value == 3
        assert QuestDifficulty.EXPERT.value == 4
        assert QuestDifficulty.MASTER.value == 5