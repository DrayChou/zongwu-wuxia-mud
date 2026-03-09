# -*- coding: utf-8 -*-
"""
系统相关命令
包括：帮助、保存、加载、退出等
"""
from .base import Command, CommandContext, CommandCategory
from .registry import register_command


class HelpCommand(Command):
    """帮助命令"""
    name = "help"
    description = "查看命令帮助"
    aliases = ["h", "?", "帮助", "手册"]
    category = CommandCategory.SYSTEM
    
    def execute(self, ctx: CommandContext) -> str:
        from .registry import get_registry
        registry = get_registry()
        
        if ctx.args:
            # 查看特定命令的帮助
            cmd_name = ctx.args[0]
            cmd = registry.get(cmd_name)
            if cmd:
                aliases_str = f" (别名: {', '.join(cmd.aliases)})" if cmd.aliases else ""
                return f"【{cmd.name}】{aliases_str}\n描述：{cmd.description}"
            return f"未知命令：{cmd_name}"
        
        # 显示分类帮助
        categories = {
            "移动": ["go", "look", "map", "north", "south", "east", "west"],
            "战斗": ["attack", "use", "flee", "rest"],
            "社交": ["talk", "ask", "say"],
            "物品": ["inventory", "get", "drop", "equip"],
            "状态": ["status", "skills"],
            "任务": ["quest"],
            "系统": ["save", "load", "help", "quit"],
        }
        
        result = "【常用命令】\n"
        result += "=" * 60 + "\n"
        
        for category, cmd_names in categories.items():
            result += f"\n【{category}】\n"
            
            for cmd_name in cmd_names:
                cmd = registry.get(cmd_name)
                if cmd:
                    alias = cmd.aliases[0] if cmd.aliases else ""
                    alias_str = f"({alias})" if alias else ""
                    result += f"  {cmd.name}{alias_str:<8} - {cmd.description}\n"
        
        result += "\n" + "=" * 60
        result += "\n💡 F5=快速存档 | F6=快速读档"
        result += "\n💡 输入 help <命令> 查看详细说明"
        
        return result


class SaveCommand(Command):
    """保存游戏"""
    name = "save"
    description = "保存游戏进度"
    aliases = ["s", "存档", "保存"]
    category = CommandCategory.SYSTEM
    
    def execute(self, ctx: CommandContext) -> str:
        slot = ctx.args[0] if ctx.args else "manual"
        success, result = ctx.game.save_game(slot=slot)
        if success:
            return f"✓ {result}"
        return f"✗ {result}"


class LoadCommand(Command):
    """加载游戏"""
    name = "load"
    description = "加载游戏存档"
    aliases = ["l", "读档", "加载"]
    category = CommandCategory.SYSTEM
    
    def execute(self, ctx: CommandContext) -> str:
        player_name = ctx.args[0] if ctx.args else None
        success, result = ctx.game.load_game(player_name)
        if success:
            return f"✓ {result}"
        return f"✗ {result}"


class SavesCommand(Command):
    """列出存档"""
    name = "saves"
    description = "查看所有存档"
    aliases = ["slots", "存档列表", "listsaves"]
    category = CommandCategory.SYSTEM
    
    def execute(self, ctx: CommandContext) -> str:
        saves = ctx.game.list_saves()
        if not saves:
            return "没有找到存档。"
        
        result = "【存档列表】\n"
        result += "=" * 60 + "\n"
        
        # 分类显示
        auto_saves = [s for s in saves if s.slot.startswith("auto")]
        quick_saves = [s for s in saves if s.slot.startswith("quick")]
        manual_saves = [s for s in saves if not s.slot.startswith(("auto", "quick"))]
        
        if auto_saves:
            result += "\n📁 自动存档:\n"
            for save in auto_saves[:3]:
                result += f"   [{save.slot}] {save.player_name} - {save.location}\n"
        
        if quick_saves:
            result += "\n⚡ 快速存档:\n"
            for save in quick_saves[:3]:
                result += f"   [{save.slot}] {save.player_name} - {save.location}\n"
        
        if manual_saves:
            result += "\n💾 手动存档:\n"
            for save in manual_saves[:10]:
                result += f"   [{save.slot}] {save.player_name}\n"
        
        result += "\n" + "=" * 60
        result += "\n💡 F5=快速存档 | F6=快速读档"
        
        return result


class QuitCommand(Command):
    """退出游戏"""
    name = "quit"
    description = "退出游戏"
    aliases = ["q", "exit", "bye", "退出", "离开"]
    category = CommandCategory.SYSTEM
    
    def execute(self, ctx: CommandContext) -> str:
        ctx.game.running = False
        return "感谢游玩！期待下次再见。"


# 注册所有命令
register_command(HelpCommand())
register_command(SaveCommand())
register_command(LoadCommand())
register_command(SavesCommand())
register_command(QuitCommand())
