# -*- coding: utf-8 -*-
"""
命令系统模块

重构后的命令系统，支持：
- 模块化命令组织
- 自动命令注册
- 流式输出支持
- 权限控制

使用示例:
    from core.commands import CommandParser, CommandContext
    
    parser = CommandParser(game)
    result = parser.handle(player, "look")
"""

# 基础类型
from .base import (
    Command,
    StreamCommand,
    CommandContext,
    CommandCategory,
    command,
)

# 注册表
from .registry import (
    CommandRegistry,
    get_registry,
    register_command,
    get_command,
)

# 解析器
from .parser import CommandParser, parse_command

# 自动导入所有命令模块以触发注册
# 注意：必须在这个位置导入，确保注册表初始化后导入
from . import movement
from . import combat
from . import item
from . import social
from . import quest
from . import system

# 导出列表
__all__ = [
    # 基类
    "Command",
    "StreamCommand",
    "CommandContext",
    "CommandCategory",
    "command",
    # 注册表
    "CommandRegistry",
    "get_registry",
    "register_command",
    "get_command",
    # 解析器
    "CommandParser",
    "parse_command",
]
