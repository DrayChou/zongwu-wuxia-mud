# -*- coding: utf-8 -*-
"""
社交相关命令
包括：对话、询问等
"""
from .base import Command, StreamCommand, CommandContext, CommandCategory
from .registry import register_command


class TalkCommand(StreamCommand):
    """与NPC对话"""
    name = "talk"
    description = "与NPC对话"
    aliases = ["t", "chat", "对话", "交谈", "说话"]
    category = CommandCategory.SOCIAL
    
    def execute(self, ctx: CommandContext) -> str:
        """同步执行，合并流式输出"""
        return "".join(self.execute_stream(ctx))
    
    def execute_stream(self, ctx: CommandContext):
        """流式输出对话"""
        if not ctx.args:
            yield "你要和谁对话？"
            return
        
        npc_name = ctx.args[0]
        
        location = ctx.game.world.get_location(ctx.player.location)
        if not location:
            yield "你不知道自己在哪里..."
            return
        
        for npc_id in location.npcs:
            npc = ctx.game.npc_manager.get_npc(npc_id)
            if npc and npc_name in [npc.name, npc.id]:
                # 使用AI对话系统
                from ..ai_npc import get_ai_engine
                
                engine = get_ai_engine(npc, ctx.game.data_path)
                
                # 获取关系状态描述
                impression = getattr(npc, "relationships", {}).get(ctx.player.name, 0)
                if impression > 50:
                    relation_desc = "面带微笑"
                elif impression > 0:
                    relation_desc = "点了点头"
                elif impression > -50:
                    relation_desc = "表情冷淡"
                else:
                    relation_desc = "眼中带着敌意"
                
                # 输出头部信息（使用静态问候语，不调用AI）
                yield f"【与{npc.name}对话】\n"
                yield f"（{npc.name}{relation_desc}）\n\n"
                
                # 使用NPC配置中的静态问候语，避免AI调用延迟
                greeting = getattr(npc, 'dialogue', {}).get('greeting', f"{npc.name}看着你，没有说话。")
                yield f"{greeting}\n\n"
                
                # 获取对话选项
                options = engine.get_dialogue_options(ctx.player)
                
                yield "你可以：\n"
                yield "  [直接输入文字与NPC自然对话]\n"
                for i, (desc, _action) in enumerate(options[:5], 1):
                    yield f"  {i}. {desc}\n"
                
                # 存储当前对话状态
                ctx.game.current_dialogue = {
                    "npc": npc,
                    "options": options,
                    "engine": engine
                }
                return
        
        yield f"这里没有人叫{npc_name}。"


class AskCommand(Command):
    """询问NPC"""
    name = "ask"
    description = "向NPC询问信息"
    aliases = ["a", "问", "询问", "打听"]
    category = CommandCategory.SOCIAL
    
    def execute(self, ctx: CommandContext) -> str:
        if len(ctx.args) < 2:
            return "用法：ask <NPC> about <话题>"
        
        npc_name = ctx.args[0]
        
        # 解析话题
        if len(ctx.args) >= 3 and ctx.args[1] == "about":
            topic = " ".join(ctx.args[2:])
        else:
            topic = " ".join(ctx.args[1:])
        
        # 查找NPC
        location = ctx.game.world.get_location(ctx.player.location)
        if not location:
            return "你不知道自己在哪里..."
        
        for npc_id in location.npcs:
            npc = ctx.game.npc_manager.get_npc(npc_id)
            if npc and npc_name in [npc.name, npc.id]:
                # 使用AI生成回答
                from ..ai_npc import talk_to_npc
                
                question = f"告诉我关于{topic}的事情"
                response = talk_to_npc(npc, ctx.player, question, ctx.game.world)
                
                return f"【询问{npc.name}】\n你问道：\"{topic}是什么？\"\n\n{npc.name}说：\"{response}\""
        
        return f"这里没有人叫{npc_name}。"


class SayCommand(Command):
    """说话"""
    name = "say"
    description = "在当前位置说话"
    aliases = ["\"", "说", "说话", "喊道"]
    category = CommandCategory.SOCIAL
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "你说道：\"...\""
        
        message = " ".join(ctx.args)
        
        # 获取当前位置
        location = ctx.game.world.get_location(ctx.player.location)
        if not location:
            return "你不知道自己在哪里..."
        
        # 通知同位置的NPC（让它们可以反应）
        for npc_id in location.npcs:
            npc = ctx.game.npc_manager.get_npc(npc_id)
            if npc and npc.id != ctx.player.name:
                # NPC听到玩家说话
                npc.hear_player_say(ctx.player.name, message)
        
        return f"你说道：\"{message}\""


class EmoteCommand(Command):
    """动作表情"""
    name = "emote"
    description = "做出表情或动作"
    aliases = ["em", ":", "动作", "表情"]
    category = CommandCategory.SOCIAL
    
    def execute(self, ctx: CommandContext) -> str:
        if not ctx.args:
            return "你要做什么动作？"
        
        action = " ".join(ctx.args)
        return f"*{ctx.player.name} {action}*"


# 注册所有命令
register_command(TalkCommand())
register_command(AskCommand())
register_command(SayCommand())
register_command(EmoteCommand())
