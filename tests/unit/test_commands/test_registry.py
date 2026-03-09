# -*- coding: utf-8 -*-
"""
测试命令注册表
"""
import pytest
from core.commands.registry import CommandRegistry, register_command, get_command
from core.commands.base import Command, CommandContext


class TestCommandRegistry:
    """测试 CommandRegistry"""
    
    @pytest.fixture
    def registry(self):
        """创建新的注册表实例"""
        return CommandRegistry()
    
    @pytest.fixture
    def sample_command(self):
        """创建示例命令"""
        class TestCommand(Command):
            name = "test"
            description = "测试命令"
            aliases = ["t", "tst"]
            
            def execute(self, ctx: CommandContext) -> str:
                return "test executed"
        
        return TestCommand()
    
    def test_register_command(self, registry, sample_command):
        """测试注册命令"""
        result = registry.register(sample_command)
        
        assert result is True
        assert registry.count() == 1
        assert registry.has("test")
    
    def test_get_command(self, registry, sample_command):
        """测试获取命令"""
        registry.register(sample_command)
        
        # 通过主名获取
        cmd = registry.get("test")
        assert cmd is not None
        assert cmd.name == "test"
        
        # 通过别名获取
        cmd_by_alias = registry.get("t")
        assert cmd_by_alias is not None
        assert cmd_by_alias.name == "test"
    
    def test_get_nonexistent_command(self, registry):
        """测试获取不存在的命令"""
        cmd = registry.get("nonexistent")
        assert cmd is None
    
    def test_list_commands(self, registry):
        """测试列出所有命令"""
        class Cmd1(Command):
            name = "cmd1"
            description = "命令1"
            def execute(self, ctx): return ""
        
        class Cmd2(Command):
            name = "cmd2"
            description = "命令2"
            def execute(self, ctx): return ""
        
        registry.register(Cmd1())
        registry.register(Cmd2())
        
        commands = registry.list_commands()
        assert len(commands) == 2
        assert "cmd1" in commands
        assert "cmd2" in commands
    
    def test_category_management(self, registry):
        """测试命令分类"""
        class MoveCommand(Command):
            name = "go"
            description = "移动"
            category = "movement"
            def execute(self, ctx): return ""
        
        class CombatCommand(Command):
            name = "attack"
            description = "攻击"
            category = "combat"
            def execute(self, ctx): return ""
        
        registry.register(MoveCommand())
        registry.register(CombatCommand())
        
        # 按分类列出
        move_cmds = registry.list_commands("movement")
        assert "go" in move_cmds
        assert "attack" not in move_cmds
        
        # 获取所有分类
        categories = registry.get_all_categories()
        assert "movement" in categories
        assert "combat" in categories
    
    def test_get_help_text(self, registry):
        """测试获取帮助文本"""
        class TestCmd(Command):
            name = "test"
            description = "测试命令"
            aliases = ["t"]
            def execute(self, ctx): return ""
        
        registry.register(TestCmd())
        
        help_text = registry.get_help_text()
        assert "test" in help_text
        assert "测试命令" in help_text
    
    def test_command_without_name(self, registry):
        """测试注册无名命令"""
        class NoNameCommand(Command):
            name = ""  # 空名称
            description = "无名命令"
            def execute(self, ctx): return ""
        
        result = registry.register(NoNameCommand())
        assert result is False


class TestGlobalRegistry:
    """测试全局注册表"""
    
    def test_register_and_get_global(self):
        """测试全局注册和获取"""
        class GlobalTestCmd(Command):
            name = "global_test"
            description = "全局测试"
            def execute(self, ctx): return ""
        
        # 注册到全局
        register_command(GlobalTestCmd())
        
        # 从全局获取
        cmd = get_command("global_test")
        assert cmd is not None
        assert cmd.name == "global_test"
    
    def test_global_command_categories(self):
        """测试全局命令分类"""
        from core.commands.registry import get_registry
        
        registry = get_registry()
        categories = registry.get_all_categories()
        
        # 应该有一些预定义的命令分类
        assert len(categories) > 0
    
    def test_existing_commands_registered(self):
        """测试已有命令已自动注册"""
        # 移动命令
        assert get_command("look") is not None
        assert get_command("go") is not None
        assert get_command("map") is not None
        
        # 战斗命令
        assert get_command("attack") is not None
        assert get_command("flee") is not None
        
        # 系统命令
        assert get_command("help") is not None
        assert get_command("quit") is not None
