# -*- coding: utf-8 -*-
"""
命令基类模块
定义所有命令的抽象基类和通用工具
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from ..player import Player
    from ..game import Game


@dataclass
class CommandContext:
    """
    命令上下文
    封装命令执行所需的所有信息
    """
    game: "Game"
    player: "Player"
    args: list[str]
    
    @property
    def raw_input(self) -> str:
        """获取原始输入字符串"""
        return " ".join(self.args)
    
    def arg(self, index: int, default: str = "") -> str:
        """安全获取参数"""
        if 0 <= index < len(self.args):
            return self.args[index]
        return default


class Command(ABC):
    """
    命令基类
    
    所有具体命令都应继承此类
    """
    
    # 命令元数据
    name: str = ""                          # 主命令名
    description: str = ""                   # 命令描述
    aliases: list[str] = []                 # 别名列表
    category: str = "general"               # 分类
    
    # 权限控制
    requires_player: bool = True            # 是否需要玩家实例
    requires_combat: bool = False           # 是否需要在战斗中
    requires_non_combat: bool = False       # 是否需要非战斗状态
    
    @abstractmethod
    def execute(self, ctx: CommandContext) -> str:
        """
        执行命令
        
        Args:
            ctx: 命令上下文
            
        Returns:
            命令执行结果（字符串）
        """
        pass
    
    def can_execute(self, ctx: CommandContext) -> tuple[bool, str]:
        """
        检查是否可以执行
        
        Returns:
            (是否可以执行, 拒绝原因)
        """
        if self.requires_player and not ctx.player:
            return False, "未创建角色"
        
        if self.requires_combat and ctx.player.state.name != "COMBAT":
            return False, "你不在战斗中"
        
        if self.requires_non_combat and ctx.player.state.name == "COMBAT":
            return False, "战斗中无法使用此命令"
        
        return True, ""
    
    def get_help(self) -> str:
        """获取命令帮助文本"""
        aliases_str = f" (别名: {', '.join(self.aliases)})" if self.aliases else ""
        return f"{self.name}{aliases_str} - {self.description}"


class StreamCommand(Command):
    """
    流式输出命令基类
    
    用于需要逐步输出的命令（如对话、战斗动画）
    """
    
    @abstractmethod
    def execute_stream(self, ctx: CommandContext):
        """
        生成器方式执行命令
        
        Yields:
            str: 每一段输出内容
        """
        pass
    
    def execute(self, ctx: CommandContext) -> str:
        """
        默认实现：将流式输出合并为字符串
        子类可以覆盖此方法
        """
        return "".join(self.execute_stream(ctx))


def command(name: str, description: str = "", aliases: list[str] = None):
    """
    命令装饰器
    
    用于将函数快速注册为命令
    
    示例:
        @command("hello", "打招呼", ["hi"])
        def cmd_hello(ctx: CommandContext) -> str:
            return f"你好, {ctx.player.name}!"
    """
    def decorator(func: Callable):
        func._is_command = True
        func._command_name = name
        func._description = description
        func._aliases = aliases or []
        return func
    return decorator


# 命令分类常量
class CommandCategory:
    """命令分类常量"""
    MOVEMENT = "movement"       # 移动
    COMBAT = "combat"           # 战斗
    SOCIAL = "social"           # 社交
    ITEM = "item"               # 物品
    QUEST = "quest"             # 任务
    INFO = "info"               # 信息
    SYSTEM = "system"           # 系统
    CHEAT = "cheat"             # 调试
