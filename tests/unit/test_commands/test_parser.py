# -*- coding: utf-8 -*-
"""
测试命令解析器
"""
import pytest
from core.commands.parser import CommandParser
from core.commands.base import Command, CommandContext


class TestCommandParser:
    """测试 CommandParser"""
    
    @pytest.fixture
    def mock_game(self):
        """创建模拟游戏对象"""
        class MockGame:
            running = True
            current_dialogue = None
            
            def save_game(self, slot="manual"):
                return (True, "保存成功")
        
        return MockGame()
    
    @pytest.fixture
    def mock_player(self):
        """创建模拟玩家对象"""
        class MockPlayer:
            name = "测试玩家"
            location = "test_location"
            
            class state:
                name = "NORMAL"
        
        return MockPlayer()
    
    @pytest.fixture
    def parser(self, mock_game):
        """创建解析器实例"""
        return CommandParser(mock_game)
    
    def test_parser_creation(self, parser):
        """测试解析器创建"""
        assert parser is not None
        assert parser.game is not None
    
    def test_parse_empty_input(self, parser, mock_player):
        """测试解析空输入"""
        result = parser.parse(mock_player, "")
        assert result == ""
        
        result = parser.parse(mock_player, "   ")
        assert result == ""
    
    def test_parse_unknown_command(self, parser, mock_player):
        """测试解析未知命令"""
        result = parser.parse(mock_player, "unknowncommand")
        assert "未知命令" in result
        assert "help" in result
    
    def test_parse_known_command(self, parser, mock_player):
        """测试解析已知命令"""
        # look 命令应该存在
        result = parser.parse(mock_player, "look")
        # look 命令会返回场景描述，至少不应该报错
        assert "未知命令" not in result
    
    def test_parse_with_args(self, parser, mock_player):
        """测试带参数的命令解析"""
        # go 命令需要参数
        result = parser.parse(mock_player, "go north")
        # 应该返回移动结果或错误
        assert isinstance(result, str)
    
    def test_parse_repeat_command(self, parser, mock_player):
        """测试重复上次命令（使用 .）"""
        # 先执行一个命令
        parser.parse(mock_player, "look")
        
        # 使用 . 重复
        result = parser.parse(mock_player, ".")
        # 应该再次执行 look
        assert isinstance(result, str)
    
    def test_parse_with_alias(self, parser, mock_player):
        """测试使用别名解析"""
        # l 是 look 的别名
        result1 = parser.parse(mock_player, "look")
        result2 = parser.parse(mock_player, "l")
        
        # 两个命令应该产生类似的结果（都是观察）
        assert "未知命令" not in result1
        assert "未知命令" not in result2
    
    def test_get_help(self, parser):
        """测试获取帮助"""
        help_text = parser.get_help()
        
        assert help_text is not None
        assert len(help_text) > 0
        # 应该包含一些命令
        assert "移动" in help_text or "战斗" in help_text or "系统" in help_text
    
    def test_list_commands(self, parser):
        """测试列出命令"""
        commands = parser.list_commands()
        
        assert isinstance(commands, list)
        assert len(commands) > 0
        # 应该包含基本命令
        assert "look" in commands or "help" in commands


class TestCommandParserCompatibility:
    """测试解析器兼容性（旧接口）"""
    
    @pytest.fixture
    def mock_game(self):
        class MockGame:
            pass
        return MockGame()
    
    @pytest.fixture
    def mock_player(self):
        class MockPlayer:
            name = "测试玩家"
            location = "test"
        return MockPlayer()
    
    def test_old_parse_interface(self, mock_game, mock_player):
        """测试旧版 parse 接口"""
        parser = CommandParser(mock_game)
        
        # 旧接口：parse(player, input_line)
        result = parser.parse(mock_player, "status")
        assert isinstance(result, str)
        assert "未知命令" not in result or "气血" in result
    
    def test_parse_input_method(self, mock_game):
        """测试 parse_input 方法"""
        parser = CommandParser(mock_game)
        
        cmd_name, args = parser.parse_input("go north")
        assert cmd_name == "go"
        assert args == ["north"]
    
    def test_execute_method(self, mock_game, mock_player):
        """测试 execute 方法"""
        parser = CommandParser(mock_game)
        
        # 执行已知命令
        result = parser.execute(mock_player, "help", [])
        assert isinstance(result, str)
        assert len(result) > 0


class TestStreamParser:
    """测试流式命令解析"""
    
    @pytest.fixture
    def mock_game(self):
        class MockGame:
            pass
        return MockGame()
    
    @pytest.fixture
    def mock_player(self):
        class MockPlayer:
            name = "测试"
        return MockPlayer()
    
    def test_parse_stream(self, mock_game, mock_player):
        """测试流式解析"""
        parser = CommandParser(mock_game)
        
        # 普通命令流式输出
        results = list(parser.parse_stream(mock_player, "status"))
        
        assert len(results) > 0
        assert all(isinstance(r, str) for r in results)
