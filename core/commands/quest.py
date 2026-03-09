# -*- coding: utf-8 -*-
"""
任务相关命令
"""
from .base import Command, CommandContext, CommandCategory
from .registry import register_command


class QuestCommand(Command):
    """任务管理"""
    name = "quest"
    description = "查看和管理任务"
    aliases = ["q", "任务", "quests", "mission"]
    category = CommandCategory.QUEST
    
    def execute(self, ctx: CommandContext) -> str:
        from ..quest import get_quest_manager
        quest_manager = get_quest_manager()
        
        if not ctx.args:
            # 显示进行中的任务
            return quest_manager.get_quest_log(ctx.player)
        
        subcmd = ctx.args[0].lower()
        
        if subcmd in ["list", "l", "列表", "available"]:
            # 显示可接任务
            available = quest_manager.get_available_quests(ctx.player)
            if not available:
                return "当前没有可接取的任务。"
            
            result = "【可接任务】\n"
            for quest in available[:10]:
                result += f"\n{quest.get('name')} [{quest.get('type', '支线')}]\n"
                result += f"  {quest.get('description', '')[:50]}...\n"
                if quest.get("level_requirement", 1) > 1:
                    result += f"  等级要求: {quest.get('level_requirement')}\n"
            return result
        
        elif subcmd in ["complete", "c", "完成", "finish"]:
            if len(ctx.args) < 2:
                return "用法: quest complete <任务ID>"
            quest_id = ctx.args[1]
            return quest_manager.complete_quest(ctx.player, quest_id)
        
        elif subcmd in ["abandon", "a", "放弃", "drop"]:
            if len(ctx.args) < 2:
                return "用法: quest abandon <任务ID>"
            quest_id = ctx.args[1]
            return quest_manager.abandon_quest(ctx.player, quest_id)
        
        elif subcmd in ["track", "t", "追踪"]:
            if len(ctx.args) < 2:
                return "用法: quest track <任务ID>"
            quest_id = ctx.args[1]
            return quest_manager.track_quest(ctx.player, quest_id)
        
        return "用法: quest [list|complete|abandon|track]"


# 注册命令
register_command(QuestCommand())
