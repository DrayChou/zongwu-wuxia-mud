# -*- coding: utf-8 -*-
"""
物品相关命令
包括：背包、拾取、丢弃、装备等
"""
from .base import Command, CommandContext, CommandCategory
from .registry import register_command


class InventoryCommand(Command):
    """查看背包"""
    name = "inventory"
    description = "查看背包物品"
    aliases = ["i", "inv", "bag", "背包", "物品"]
    category = CommandCategory.ITEM
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.player.inventory:
            return "你的背包是空的。"
        
        result = "【背包】\n"
        result += f"银两：{ctx.player.money}两\n\n"
        
        for item in ctx.player.inventory:
            result += f"- {item.get('name', '未知物品')}\n"
        
        return result


class GetCommand(Command):
    """拾取物品"""
    name = "get"
    description = "拾取地上的物品"
    aliases = ["pick", "拿", "捡", "拾取", " pickup"]
    category = CommandCategory.ITEM
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "拾取什么？"
        
        item_name = ctx.args[0]
        
        location = ctx.game.world.get_location(ctx.player.location)
        if not location:
            return "你不知道自己在哪里..."
        
        for item in location.items:
            if item.get("name") == item_name:
                if ctx.player.add_item(item):
                    location.items.remove(item)
                    return f"你捡起了{item_name}。"
                else:
                    return "你的背包满了。"
        
        return f"这里没有{item_name}。"


class DropCommand(Command):
    """丢弃物品"""
    name = "drop"
    description = "丢弃背包中的物品"
    aliases = ["discard", "丢", "扔", "丢弃"]
    category = CommandCategory.ITEM
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "丢弃什么？"
        
        item_name = ctx.args[0]
        
        item = ctx.player.remove_item(item_name)
        if item:
            location = ctx.game.world.get_location(ctx.player.location)
            if location:
                location.items.append(item)
            return f"你丢弃了{item_name}。"
        
        return f"你没有{item_name}。"


class EquipCommand(Command):
    """装备物品"""
    name = "equip"
    description = "装备武器或护甲"
    aliases = ["wear", "wield", "装备", "穿", "拿"]
    category = CommandCategory.ITEM
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "用法: equip <物品名> 或 equip -s 查看装备状态"
        
        if ctx.args[0] == "-s":
            from ..item_manager import get_item_manager
            item_manager = get_item_manager()
            return item_manager.get_equipment_status(ctx.player)
        
        item_name = ctx.args[0]
        
        # 检查是否是卸下装备
        if item_name in ["卸下", "unequip"]:
            if len(ctx.args) < 2:
                return "用法: equip 卸下 <武器|护甲>"
            slot = ctx.args[1]
            from ..item_manager import get_item_manager
            item_manager = get_item_manager()
            return item_manager.unequip(ctx.player, slot)
        
        # 装备物品
        from ..item_manager import get_item_manager
        item_manager = get_item_manager()
        return item_manager.use_item(ctx.player, item_name)


class UnequipCommand(Command):
    """卸下装备"""
    name = "unequip"
    description = "卸下已装备的物品"
    aliases = ["remove", "卸下", "脱下", "脱"]
    category = CommandCategory.ITEM
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "用法: unequip <部位>（武器/护甲/饰品）"
        
        slot = ctx.args[0]
        from ..item_manager import get_item_manager
        item_manager = get_item_manager()
        return item_manager.unequip(ctx.player, slot)


class ExamineCommand(Command):
    """查看物品详情"""
    name = "examine"
    description = "查看物品详细信息"
    aliases = ["exa", "detail", "查看", "详情", "检查"]
    category = CommandCategory.ITEM
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "用法: examine <物品名> 或 详情 <物品名>"
        
        target = ctx.args[0]
        
        # 检查是否是背包中的物品
        for item in ctx.player.inventory:
            if item.get("name") == target:
                from ..item_manager import get_item_manager
                item_manager = get_item_manager()
                return item_manager.get_item_info(target)
        
        # 检查是否已装备
        if ctx.player.equipped_weapon == target or ctx.player.equipped_armor == target:
            from ..item_manager import get_item_manager
            item_manager = get_item_manager()
            return item_manager.get_item_info(target)
        
        return f"你没有{target}。"


class GiveCommand(Command):
    """给予物品"""
    name = "give"
    description = "给予NPC或其他玩家物品"
    aliases = ["gift", "给", "送", "给予"]
    category = CommandCategory.ITEM
    
    def execute(self, ctx: CommandContext) -> str:
        if len(ctx.args) < 2:
            return "用法: give <物品> to <对象> 或 give <对象> <物品>"
        
        # 解析参数
        if "to" in ctx.args:
            to_idx = ctx.args.index("to")
            item_name = " ".join(ctx.args[:to_idx])
            target_name = " ".join(ctx.args[to_idx + 1:])
        else:
            # give <对象> <物品>
            target_name = ctx.args[0]
            item_name = " ".join(ctx.args[1:])
        
        # 查找物品
        item = None
        for inv_item in ctx.player.inventory:
            if inv_item.get("name") == item_name:
                item = inv_item
                break
        
        if not item:
            return f"你没有{item_name}。"
        
        # 查找目标NPC
        location = ctx.game.world.get_location(ctx.player.location)
        if location:
            for npc_id in location.npcs:
                npc = ctx.game.npc_manager.get_npc(npc_id)
                if npc and target_name in [npc.name, npc.id]:
                    # 给予物品
                    if npc.receive_item(item):
                        ctx.player.inventory.remove(item)
                        return f"你把{item_name}给了{npc.name}。"
                    else:
                        return f"{npc.name}不接受这个物品。"
        
        return f"这里没有{target_name}。"


# 注册所有命令
register_command(InventoryCommand())
register_command(GetCommand())
register_command(DropCommand())
register_command(EquipCommand())
register_command(UnequipCommand())
register_command(ExamineCommand())
register_command(GiveCommand())
