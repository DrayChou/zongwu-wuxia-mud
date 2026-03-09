# -*- coding: utf-8 -*-
"""
战斗相关命令
包括：攻击、使用武功、逃跑、状态查看等
"""
from .base import Command, CommandContext, CommandCategory
from .registry import register_command


class AttackCommand(Command):
    """攻击命令"""
    name = "attack"
    description = "攻击目标"
    aliases = ["atk", "hit", "kill", "攻击", "打", "杀", "fight", "战斗"]
    category = CommandCategory.COMBAT
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "攻击谁？"
        
        target = ctx.args[0]
        
        # 检查是否已经在战斗中
        from ..combat import get_combat_manager
        combat_manager = get_combat_manager()
        existing_combat = combat_manager.get_combat(ctx.player.name)
        if existing_combat:
            return "你已经在战斗中了！"
        
        # 检查是否是NPC
        location = ctx.game.world.get_location(ctx.player.location)
        if location:
            for npc_id in location.npcs:
                npc = ctx.game.npc_manager.get_npc(npc_id)
                if npc and target in [npc.name, npc.id]:
                    # 开始战斗
                    return combat_manager.start_combat(ctx.player, npc)
        
        return f"这里没有{target}可以攻击。"


class UseCommand(Command):
    """使用武功或物品"""
    name = "use"
    description = "使用武功或物品"
    aliases = ["cast", "使用", "施放", "施展", "skill", "武功"]
    category = CommandCategory.COMBAT
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "你要使用什么？"
        
        target = ctx.args[0]
        
        # 检查是否是武功
        if target in ctx.player.skills:
            # 使用武功
            # 检查是否在战斗中
            from ..combat import get_combat_manager
            combat_manager = get_combat_manager()
            combat = combat_manager.get_combat(ctx.player.name)
            
            if combat:
                # 在战斗中使用武功
                return combat_manager.use_skill(ctx.player, target)
            else:
                return f"你施展了{target}。"
        
        # 使用物品
        from ..item_manager import get_item_manager
        item_manager = get_item_manager()
        return item_manager.use_item(ctx.player, target)


class FleeCommand(Command):
    """逃跑命令"""
    name = "flee"
    description = "逃离战斗"
    aliases = ["run", "escape", "逃跑", "逃", "跑"]
    category = CommandCategory.COMBAT
    requires_combat = True
    
    def execute(self, ctx: CommandContext) -> str:
        from ..combat import get_combat_manager
        combat_manager = get_combat_manager()
        
        return combat_manager.flee(ctx.player)


class StatusCommand(Command):
    """查看状态"""
    name = "status"
    description = "查看玩家状态"
    aliases = ["st", "stat", "状态", "hp"]
    category = CommandCategory.INFO
    
    def execute(self, ctx: CommandContext) -> str:
        return ctx.player.get_status_text()


class SkillsCommand(Command):
    """查看武功"""
    name = "skills"
    description = "查看已学武功"
    aliases = ["skill", "武功", "gongfu", "gongfa"]
    category = CommandCategory.INFO
    
    def execute(self, ctx: CommandContext) -> str:
        result = "【武功】\n"
        result += f"内功：{ctx.player.internal_skill} (Lv.{ctx.player.internal_level})\n\n"
        
        if ctx.player.skills:
            result += "已学武功：\n"
            for skill, level in sorted(ctx.player.skills.items(), key=lambda x: -x[1]):
                result += f"  {skill}: Lv.{level}\n"
        else:
            result += "你还没有学会任何武功。\n"
        
        # 生活技能
        result += "\n【生活技能】\n"
        result += f"医术：{ctx.player.medical}\n"
        result += f"毒术：{ctx.player.poison}\n"
        result += f"锻造：{ctx.player.forging}\n"
        result += f"烹饪：{ctx.player.cooking}\n"
        
        return result


class RestCommand(Command):
    """休息"""
    name = "rest"
    description = "休息恢复体力"
    aliases = ["sleep", "休息", "睡觉", "歇息"]
    category = CommandCategory.COMBAT
    requires_non_combat = True
    
    def execute(self, ctx: CommandContext) -> str:
        return ctx.player.rest()


class PracticeCommand(Command):
    """练功"""
    name = "practice"
    description = "练习武功"
    aliases = ["train", "练功", "修炼", "修习"]
    category = CommandCategory.COMBAT
    requires_non_combat = True
    
    def execute(self, ctx: CommandContext) -> str:
        return ctx.player.practice()


class MeditateCommand(Command):
    """打坐"""
    name = "meditate"
    description = "打坐恢复内力"
    aliases = ["dazuo", "打坐", "冥想"]
    category = CommandCategory.COMBAT
    requires_non_combat = True
    
    def execute(self, ctx: CommandContext) -> str:
        return ctx.player.meditate()


class HealCommand(Command):
    """治疗"""
    name = "heal"
    description = "使用医术治疗"
    aliases = ["cure", "治疗", "医治", "疗伤"]
    category = CommandCategory.COMBAT
    
    def execute(self, ctx: CommandContext) -> str:
        if ctx.player.medical < 10:
            return "你的医术不够高明。"
        
        target_name = ctx.args[0] if ctx.args else ctx.player.name
        
        if target_name == ctx.player.name:
            heal_amount = ctx.player.medical // 2
            ctx.player.heal(heal_amount)
            return f"你给自己治疗，恢复了{heal_amount}点生命。"
        
        return f"你对{target_name}进行了治疗。"


class EatCommand(Command):
    """进食"""
    name = "eat"
    description = "吃东西"
    aliases = ["food", "吃", "进食"]
    category = CommandCategory.COMBAT
    
    def execute(self, ctx: CommandContext) -> str:
        food = ctx.args[0] if ctx.args else None
        return ctx.player.eat(food)


# 注册所有命令
register_command(AttackCommand())
register_command(UseCommand())
register_command(FleeCommand())
register_command(StatusCommand())
register_command(SkillsCommand())
register_command(RestCommand())
register_command(PracticeCommand())
register_command(MeditateCommand())
register_command(HealCommand())
register_command(EatCommand())
