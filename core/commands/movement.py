# -*- coding: utf-8 -*-
"""
移动相关命令
包括：移动、观察、地图等
"""
from .base import Command, CommandContext, CommandCategory
from .registry import register_command


class LookCommand(Command):
    """观察命令"""
    name = "look"
    description = "观察周围环境或目标"
    aliases = ["l", "看"]
    category = CommandCategory.MOVEMENT
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            # 观察环境
            return ctx.game.world.get_scene_description(
                ctx.player.location, ctx.player, ctx.game.npc_manager
            )
        
        target = ctx.args[0]
        return self._look_target(ctx, target)
    
    def _look_target(self, ctx: CommandContext, target: str) -> str:
        """查看特定目标"""
        # 查看NPC
        location = ctx.game.world.get_location(ctx.player.location)
        if location:
            for npc_id in location.npcs:
                npc = ctx.game.npc_manager.get_npc(npc_id)
                if npc and target in [npc.name, npc.id]:
                    desc = f"【{npc.name}】{npc.title}\n"
                    desc += f"{npc.position}"
                    if npc.sect:
                        desc += f" | {npc.sect}"
                    desc += "\n"
                    desc += f"看起来约{npc.age}岁。"
                    return desc
        
        return f"你没有看到{target}。"


class GoCommand(Command):
    """移动命令"""
    name = "go"
    description = "前往某地"
    aliases = ["move", "去"]
    category = CommandCategory.MOVEMENT
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "你要去哪里？"
        
        destination = ctx.args[0]
        
        # 获取当前位置
        current_loc = ctx.game.world.get_location(ctx.player.location)
        if not current_loc:
            return "你不知道自己在哪里..."
        
        # 检查是否是有效目的地
        found_dest = None
        for conn_id in current_loc.connections:
            loc = ctx.game.world.get_location(conn_id)
            if loc and destination in [loc.id, loc.name]:
                found_dest = loc
                break
        
        if not found_dest:
            return f"你无法直接到达{destination}。"
        
        # 移动
        travel_time = current_loc.connections[found_dest.id]
        ctx.player.location = found_dest.id
        ctx.player.stamina -= 5
        
        # 更新NPC位置信息
        if ctx.player.name in current_loc.npcs:
            current_loc.npcs.remove(ctx.player.name)
        found_dest.npcs.append(ctx.player.name)
        
        result = f"你前往了{found_dest.name}，耗时{travel_time}分钟。\n"
        result += ctx.game.world.get_scene_description(found_dest.id, ctx.player, ctx.game.npc_manager)
        
        return result


class MapCommand(Command):
    """地图命令"""
    name = "map"
    description = "查看当前区域地图"
    aliases = ["m", "地图"]
    category = CommandCategory.MOVEMENT
    
    def execute(self, ctx: CommandContext) -> str:
        world = ctx.game.world
        current_loc = world.get_location(ctx.player.location)
        
        if not current_loc:
            return "你迷失在虚空中..."
        
        # 国家名称映射
        country_names = {
            "dasui": "大隋",
            "dasong": "大宋",
            "dajin": "大金",
            "xixia": "西夏",
            "tufan": "吐蕃",
            "dali": "大理",
            "daming": "大明",
            "mengyuan": "蒙元",
            "dalia": "大辽",
            "overseas": "海外",
        }
        
        # 构建地图输出
        lines = [
            "",
            "╔══════════════════════════════════════════════════════════════╗",
            f"║  【{current_loc.display_name}】",
            "╠══════════════════════════════════════════════════════════════╣",
            f"║  所属势力: {country_names.get(current_loc.country, current_loc.country):<10}",
            f"║  危险等级: {'★' * current_loc.danger_level}{'☆' * (10 - current_loc.danger_level)}",
            "╠══════════════════════════════════════════════════════════════╣",
            "║  可前往地点:",
        ]
        
        # 添加连接地点
        for conn_id, travel_time in current_loc.connections.items():
            conn_loc = world.get_location(conn_id)
            if conn_loc:
                danger_indicator = "⚠️" if conn_loc.danger_level > 5 else "  "
                lines.append(
                    f"║    {danger_indicator} {conn_loc.name:<15} ({travel_time}分钟)"
                )
        
        lines.extend([
            "╚══════════════════════════════════════════════════════════════╝",
            "",
        ])
        
        return "\n".join(lines)


# 快捷方向命令
class NorthCommand(GoCommand):
    """向北"""
    name = "north"
    description = "向北移动"
    aliases = ["n", "北"]
    
    def execute(self, ctx: CommandContext) -> str:
        ctx.args = ["北"]
        return super().execute(ctx)


class SouthCommand(GoCommand):
    """向南"""
    name = "south"
    description = "向南移动"
    aliases = ["s", "南"]
    
    def execute(self, ctx: CommandContext) -> str:
        ctx.args = ["南"]
        return super().execute(ctx)


class EastCommand(GoCommand):
    """向东"""
    name = "east"
    description = "向东移动"
    aliases = ["e", "东"]
    
    def execute(self, ctx: CommandContext) -> str:
        ctx.args = ["东"]
        return super().execute(ctx)


class WestCommand(GoCommand):
    """向西"""
    name = "west"
    description = "向西移动"
    aliases = ["w", "西"]
    
    def execute(self, ctx: CommandContext) -> str:
        ctx.args = ["西"]
        return super().execute(ctx)


class UpCommand(GoCommand):
    """向上"""
    name = "up"
    description = "向上移动"
    aliases = ["u", "上"]
    
    def execute(self, ctx: CommandContext) -> str:
        ctx.args = ["上"]
        return super().execute(ctx)


class DownCommand(GoCommand):
    """向下"""
    name = "down"
    description = "向下移动"
    aliases = ["d", "下"]
    
    def execute(self, ctx: CommandContext) -> str:
        ctx.args = ["下"]
        return super().execute(ctx)


# 注册所有命令
register_command(LookCommand())
register_command(GoCommand())
register_command(MapCommand())
register_command(NorthCommand())
register_command(SouthCommand())
register_command(EastCommand())
register_command(WestCommand())
register_command(UpCommand())
register_command(DownCommand())
