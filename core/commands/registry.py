# -*- coding: utf-8 -*-
"""
命令注册表模块
统一管理所有命令的注册和查找
"""
from typing import Type, Optional

from .base import Command


class CommandRegistry:
    """
    命令注册表
    
    负责：
    1. 命令注册
    2. 命令查找（支持别名）
    3. 命令分类管理
    4. 命令列表生成
    
    使用示例:
        registry = CommandRegistry()
        registry.register(LookCommand())
        
        cmd = registry.get("look")  # 或 "l"
        if cmd:
            result = cmd.execute(ctx)
    """
    
    def __init__(self):
        # 主命令名 -> Command实例
        self._commands: dict[str, Command] = {}
        # 别名 -> 主命令名
        self._aliases: dict[str, str] = {}
        # 分类 -> 命令名列表
        self._categories: dict[str, list[str]] = {}
    
    def register(self, command: Command) -> bool:
        """
        注册命令
        
        Args:
            command: 命令实例
            
        Returns:
            是否注册成功
        """
        if not command.name:
            return False
        
        # 注册主名
        self._commands[command.name] = command
        
        # 注册别名
        for alias in command.aliases:
            self._aliases[alias] = command.name
        
        # 注册分类
        if command.category:
            if command.category not in self._categories:
                self._categories[command.category] = []
            if command.name not in self._categories[command.category]:
                self._categories[command.category].append(command.name)
        
        return True
    
    def get(self, name: str) -> Optional[Command]:
        """
        获取命令
        
        Args:
            name: 命令名或别名
            
        Returns:
            命令实例，未找到返回None
        """
        # 直接查找主名
        if name in self._commands:
            return self._commands[name]
        
        # 查找别名
        if name in self._aliases:
            main_name = self._aliases[name]
            return self._commands.get(main_name)
        
        return None
    
    def has(self, name: str) -> bool:
        """检查是否存在命令"""
        return name in self._commands or name in self._aliases
    
    def list_commands(self, category: str = None) -> list[str]:
        """
        列出所有命令名
        
        Args:
            category: 如果指定，只返回该分类的命令
            
        Returns:
            命令名列表
        """
        if category:
            return self._categories.get(category, [])
        return list(self._commands.keys())
    
    def get_category_commands(self, category: str) -> list[Command]:
        """
        获取某分类下的所有命令
        
        Args:
            category: 分类名
            
        Returns:
            Command实例列表
        """
        names = self._categories.get(category, [])
        return [self._commands[name] for name in names if name in self._commands]
    
    def get_all_categories(self) -> list[str]:
        """获取所有分类"""
        return list(self._categories.keys())
    
    def get_help_text(self, category: str = None) -> str:
        """
        生成帮助文本
        
        Args:
            category: 如果指定，只生成该分类的帮助
            
        Returns:
            格式化的帮助文本
        """
        lines = []
        
        if category:
            # 特定分类
            commands = self.get_category_commands(category)
            if commands:
                lines.append(f"【{category}命令】")
                for cmd in sorted(commands, key=lambda x: x.name):
                    lines.append(f"  {cmd.get_help()}")
        else:
            # 所有分类
            for cat in sorted(self._categories.keys()):
                cat_commands = self.get_category_commands(cat)
                if cat_commands:
                    lines.append(f"\n【{cat}】")
                    for cmd in sorted(cat_commands, key=lambda x: x.name):
                        lines.append(f"  {cmd.name:<12} - {cmd.description}")
        
        return "\n".join(lines)
    
    def count(self) -> int:
        """返回注册的命令数量"""
        return len(self._commands)


# 全局注册表实例
_global_registry = CommandRegistry()


def get_registry() -> CommandRegistry:
    """获取全局命令注册表"""
    return _global_registry


def register_command(command: Command) -> bool:
    """
    注册命令到全局注册表
    
    这是命令注册的便捷函数
    """
    return _global_registry.register(command)


def get_command(name: str) -> Optional[Command]:
    """
    从全局注册表获取命令
    
    这是命令查找的便捷函数
    """
    return _global_registry.get(name)
