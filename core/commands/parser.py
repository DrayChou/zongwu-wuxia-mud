# -*- coding: utf-8 -*-
"""
命令解析器模块
负责解析玩家输入并调用对应命令
"""
from typing import TYPE_CHECKING

from .base import CommandContext, StreamCommand
from .registry import get_registry

if TYPE_CHECKING:
    from ..game import Game
    from ..player import Player


class CommandParser:
    """
    命令解析器
    
    职责：
    1. 解析玩家输入
    2. 查找对应命令
    3. 执行命令并返回结果
    4. 错误处理
    
    兼容旧的调用方式:
        # 旧方式（逐步弃用）
        cmd_name, args = parser.parse_input(line)
        result = parser.execute(player, cmd_name, args)
        
        # 新方式（推荐）
        result = parser.handle(player, line)
    """
    
    def __init__(self, game: "Game"):
        self.game = game
        self.registry = get_registry()
        self._last_command = ""  # 用于重复上次的命令
        self._aliases: dict[str, str] = {}  # 兼容旧系统
    
    def parse_input(self, input_str: str) -> tuple[str, list[str]]:
        """
        解析命令（兼容旧接口）
        返回: (命令名, 参数列表)
        """
        input_str = input_str.strip()
        if not input_str:
            return "", []
        
        parts = input_str.split()
        cmd_name = parts[0].lower()
        args = parts[1:]
        
        return cmd_name, args
    
    def execute(self, player: "Player", cmd_name: str, args: list[str]) -> str:
        """
        执行命令（兼容旧接口）
        
        Args:
            player: 执行命令的玩家
            cmd_name: 命令名
            args: 参数列表
            
        Returns:
            命令执行结果
        """
        if not cmd_name:
            return "请输入命令。"
        
        # 查找命令
        command = self.registry.get(cmd_name)
        
        if not command:
            return f"未知命令：{cmd_name}。输入 'help' 查看帮助。"
        
        # 创建上下文
        ctx = CommandContext(
            game=self.game,
            player=player,
            args=args
        )
        
        # 执行命令
        try:
            return command.execute(ctx)
        except Exception as e:
            return f"命令执行出错：{str(e)}"
    
    def handle(self, player: "Player", input_line: str) -> str:
        """
        解析并执行命令
        
        Args:
            player: 执行命令的玩家
            input_line: 输入的命令行
            
        Returns:
            命令执行结果
        """
        # 去除首尾空白
        input_line = input_line.strip()
        
        if not input_line:
            return ""
        
        # 支持重复上次命令（输入 "."）
        if input_line == ".":
            input_line = self._last_command
        else:
            self._last_command = input_line
        
        # 分割命令和参数
        parts = input_line.split()
        cmd_name = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []
        
        # 查找命令
        command = self.registry.get(cmd_name)
        
        if not command:
            return f"未知命令：{cmd_name}。输入 'help' 查看帮助。"
        
        # 创建上下文
        ctx = CommandContext(
            game=self.game,
            player=player,
            args=args
        )
        
        # 检查执行条件
        can_execute, reason = command.can_execute(ctx)
        if not can_execute:
            return reason
        
        # 执行命令
        try:
            if isinstance(command, StreamCommand):
                # 流式命令返回生成器
                return command.execute(ctx)
            else:
                return command.execute(ctx)
        except Exception as e:
            return f"命令执行出错：{str(e)}"
    
    def parse_stream(self, player: "Player", input_line: str):
        """
        解析命令并流式返回结果
        
        Yields:
            命令输出的每一段
        """
        input_line = input_line.strip()
        
        if not input_line:
            yield ""
            return
        
        if input_line == ".":
            input_line = self._last_command
        else:
            self._last_command = input_line
        
        parts = input_line.split()
        cmd_name = parts[0].lower()
        args = parts[1:] if len(parts) > 1 else []
        
        command = self.registry.get(cmd_name)
        
        if not command:
            yield f"未知命令：{cmd_name}。输入 'help' 查看帮助。"
            return
        
        ctx = CommandContext(
            game=self.game,
            player=player,
            args=args
        )
        
        can_execute, reason = command.can_execute(ctx)
        if not can_execute:
            yield reason
            return
        
        try:
            if isinstance(command, StreamCommand):
                # 流式输出
                yield from command.execute_stream(ctx)
            else:
                # 普通命令也包装为流式
                result = command.execute(ctx)
                yield result
        except Exception as e:
            yield f"命令执行出错：{str(e)}"
    
    def parse(self, *args) -> str | tuple[str, list[str]]:
        """
        解析命令（兼容新旧接口）
        
        新接口（推荐）:
            result = parser.parse(player, "look")  -> 返回执行结果字符串
            
        旧接口（兼容）:
            cmd_name, args = parser.parse("look")  -> 返回 (命令名, 参数列表)
        """
        if len(args) == 1:
            # 旧接口: parse(input_line) -> (cmd_name, args)
            input_line = args[0]
            return self.parse_input(input_line)
        elif len(args) == 2:
            # 新接口: parse(player, input_line) -> result_str
            player, input_line = args
            return self.handle(player, input_line)
        else:
            raise TypeError(f"parse() takes 1 or 2 arguments ({len(args)} given)")
    
    def get_help(self, category: str = None) -> str:
        """获取帮助文本"""
        return self.registry.get_help_text(category)
    
    def list_commands(self) -> list[str]:
        """列出所有可用命令"""
        return self.registry.list_commands()


# 便捷函数
def parse_command(game: "Game", player: "Player", input_line: str) -> str:
    """
    快速解析命令
    
    示例:
        result = parse_command(game, player, "look")
    """
    parser = CommandParser(game)
    return parser.handle(player, input_line)
