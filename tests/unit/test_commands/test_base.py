# -*- coding: utf-8 -*-
"""
测试命令基类
"""
import pytest
from core.commands.base import Command, CommandContext, CommandCategory, StreamCommand


class TestCommand:
    """测试 Command 基类"""
    
    def test_command_creation(self):
        """测试创建命令实例"""
        class TestCmd(Command):
            name = "test"
            description = "测试命令"
            
            def execute(self, ctx: CommandContext) -> str:
                return "test result"
        
        cmd = TestCmd()
        assert cmd.name == "test"
        assert cmd.description == "测试命令"
        assert cmd.category == "general"
        assert cmd.aliases == []
    
    def test_command_with_aliases(self):
        """测试带别名的命令"""
        class TestCmd(Command):
            name = "test"
            description = "测试命令"
            aliases = ["t", "tst"]
            category = CommandCategory.MOVEMENT
            
            def execute(self, ctx: CommandContext) -> str:
                return "test"
        
        cmd = TestCmd()
        assert cmd.aliases == ["t", "tst"]
        assert cmd.category == CommandCategory.MOVEMENT
    
    def test_command_execute(self):
        """测试命令执行"""
        class HelloCommand(Command):
            name = "hello"
            description = "打招呼"
            
            def execute(self, ctx: CommandContext) -> str:
                name = ctx.player.name if ctx.player else "陌生人"
                return f"你好, {name}!"
        
        cmd = HelloCommand()
        
        # 创建模拟上下文
        class MockPlayer:
            name = "张三"
        
        class MockGame:
            pass
        
        ctx = CommandContext(
            game=MockGame(),
            player=MockPlayer(),
            args=["arg1", "arg2"]
        )
        
        result = cmd.execute(ctx)
        assert result == "你好, 张三!"
    
    def test_command_can_execute(self):
        """测试命令执行条件检查"""
        class CombatOnlyCommand(Command):
            name = "combat_cmd"
            description = "只能在战斗中使用"
            requires_combat = True
            
            def execute(self, ctx: CommandContext) -> str:
                return "executed"
        
        cmd = CombatOnlyCommand()
        
        # 模拟非战斗状态
        class MockPlayer:
            class state:
                name = "NORMAL"
        
        class MockGame:
            pass
        
        ctx = CommandContext(MockGame(), MockPlayer(), [])
        can_exec, reason = cmd.can_execute(ctx)
        
        assert not can_exec
        assert "不在战斗中" in reason
    
    def test_command_get_help(self):
        """测试获取帮助文本"""
        class TestCmd(Command):
            name = "test"
            description = "测试命令"
            aliases = ["t"]
            
            def execute(self, ctx: CommandContext) -> str:
                return "test"
        
        cmd = TestCmd()
        help_text = cmd.get_help()
        
        assert "test" in help_text
        assert "测试命令" in help_text
        assert "t" in help_text


class TestStreamCommand:
    """测试 StreamCommand 基类"""
    
    def test_stream_command(self):
        """测试流式命令"""
        class StreamTestCmd(StreamCommand):
            name = "stream_test"
            description = "流式测试"
            
            def execute_stream(self, ctx: CommandContext):
                yield "第一部分"
                yield "第二部分"
                yield "第三部分"
        
        cmd = StreamTestCmd()
        
        class MockGame:
            pass
        
        ctx = CommandContext(MockGame(), None, [])
        
        # 测试流式输出
        results = list(cmd.execute_stream(ctx))
        assert len(results) == 3
        assert results[0] == "第一部分"
        
        # 测试默认 execute 实现（合并输出）
        result = cmd.execute(ctx)
        assert "第一部分" in result
        assert "第二部分" in result
        assert "第三部分" in result


class TestCommandContext:
    """测试 CommandContext"""
    
    def test_context_creation(self):
        """测试上下文创建"""
        class MockGame:
            pass
        
        class MockPlayer:
            name = "测试玩家"
        
        ctx = CommandContext(
            game=MockGame(),
            player=MockPlayer(),
            args=["arg1", "arg2", "arg3"]
        )
        
        assert ctx.player.name == "测试玩家"
        assert ctx.args == ["arg1", "arg2", "arg3"]
        assert ctx.raw_input == "arg1 arg2 arg3"
    
    def test_context_arg_method(self):
        """测试上下文的 arg 方法"""
        class MockGame:
            pass
        
        ctx = CommandContext(MockGame(), None, ["first", "second"])
        
        assert ctx.arg(0) == "first"
        assert ctx.arg(1) == "second"
        assert ctx.arg(2, "default") == "default"
        assert ctx.arg(2) == ""  # 默认空字符串
