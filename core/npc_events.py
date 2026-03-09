# -*- coding: utf-8 -*-
"""
NPC事件处理模块
订阅玩家事件并做出反应
"""
from .event_bus import subscribe, GameEvent
from . import events


class NPCEventHandlers:
    """
    NPC事件处理器
    
    负责订阅游戏事件并控制NPC做出反应
    """
    
    def __init__(self, game):
        """
        初始化
        
        Args:
            game: 游戏实例
        """
        self.game = game
        self._setup_handlers()
    
    def _setup_handlers(self):
        """设置事件处理器"""
        
        # 玩家升级 - NPC可能会祝贺
        @subscribe(events.PLAYER_LEVEL_UP)
        def on_player_level_up(event: GameEvent):
            self._handle_player_level_up(event)
        
        # 玩家移动 - 更新NPC可见性
        @subscribe(events.PLAYER_MOVED)
        def on_player_moved(event: GameEvent):
            self._handle_player_moved(event)
        
        # 玩家获得物品 - 可能触发NPC反应
        @subscribe(events.PLAYER_ITEM_GET)
        def on_player_item_get(event: GameEvent):
            self._handle_player_item_get(event)
        
        # 战斗胜利 - NPC可能会传播消息
        @subscribe(events.COMBAT_VICTORY)
        def on_combat_victory(event: GameEvent):
            self._handle_combat_victory(event)
        
        # 玩家说话 - NPC可以听到并反应
        @subscribe(events.PLAYER_TALK)
        def on_player_talk(event: GameEvent):
            self._handle_player_talk(event)
    
    def _handle_player_level_up(self, event: GameEvent):
        """
        处理玩家升级事件
        
        同地点的友好NPC可能会祝贺玩家
        """
        player_name = event.data.get("player_name")
        new_level = event.data.get("new_level")
        location = event.data.get("location")
        
        # 获取同地点的NPC
        loc = self.game.world.get_location(location)
        if not loc:
            return
        
        for npc_id in loc.npcs:
            npc = self.game.npc_manager.get_npc(npc_id)
            if not npc or npc.id == player_name:
                continue
            
            # 检查关系
            relationship = npc.relationships.get(player_name, 0)
            
            # 关系好的NPC会祝贺
            if relationship > 20:
                # 20% 概率主动祝贺
                import random
                if random.random() < 0.2:
                    npc.remember_player_event(
                        player_name,
                        f"{player_name}升级到了{new_level}级，真是可喜可贺"
                    )
    
    def _handle_player_moved(self, event: GameEvent):
        """
        处理玩家移动事件
        
        玩家进入新地点时，该地点的NPC会注意到
        """
        player_name = event.data.get("player_name")
        to_location = event.data.get("to_location")
        
        loc = self.game.world.get_location(to_location)
        if not loc:
            return
        
        for npc_id in loc.npcs:
            npc = self.game.npc_manager.get_npc(npc_id)
            if not npc or npc.id == player_name:
                continue
            
            # NPC注意到玩家到来
            if player_name in npc.relationships:
                # 认识玩家的NPC会记住这次相遇
                npc.remember_player_event(
                    player_name,
                    f"在{loc.name}遇到了{player_name}"
                )
    
    def _handle_player_item_get(self, event: GameEvent):
        """
        处理玩家获得物品事件
        
        如果获得稀有物品，可能会引起NPC注意
        """
        player_name = event.data.get("player_name")
        item_name = event.data.get("item_name")
        item_type = event.data.get("item_type")
        location = event.data.get("location")
        
        # 稀有物品可能引起注意
        rare_types = ["legendary", "epic", "rare_weapon", "ancient_book"]
        if item_type in rare_types:
            # 同地点NPC可能会传播这个消息
            loc = self.game.world.get_location(location)
            if loc:
                for npc_id in loc.npcs:
                    npc = self.game.npc_manager.get_npc(npc_id)
                    if npc and npc.id != player_name:
                        # 30% 概率传播
                        import random
                        if random.random() < 0.3:
                            self._spread_gossip(npc, f"听说{player_name}得到了{item_name}")
    
    def _handle_combat_victory(self, event: GameEvent):
        """
        处理战斗胜利事件
        
        胜利消息会在当地传播
        """
        player_name = event.data.get("player_name")
        location = event.data.get("location")
        
        # 传播胜利消息
        loc = self.game.world.get_location(location)
        if loc:
            for npc_id in loc.npcs:
                npc = self.game.npc_manager.get_npc(npc_id)
                if npc and npc.id != player_name:
                    npc.remember_player_event(
                        player_name,
                        f"听说{player_name}在{loc.name}打了一场胜仗"
                    )
    
    def _handle_player_talk(self, event: GameEvent):
        """
        处理玩家说话事件
        
        NPC可以听到并可能反应
        """
        player_name = event.data.get("player_name")
        message = event.data.get("message", "")
        location = event.data.get("location")
        
        loc = self.game.world.get_location(location)
        if not loc:
            return
        
        for npc_id in loc.npcs:
            npc = self.game.npc_manager.get_npc(npc_id)
            if not npc or npc.id == player_name:
                continue
            
            # NPC听到玩家说话
            # 可以在这里添加关键词检测，让NPC对特定话题反应
            if npc.name in message or npc.id in message:
                # 玩家提到了NPC
                npc.remember_player_event(
                    player_name,
                    f"{player_name}在谈论我"
                )
    
    def _spread_gossip(self, npc, message: str):
        """
        传播八卦消息
        
        Args:
            npc: 传播消息的NPC
            message: 消息内容
        """
        # 这里可以集成到八卦系统
        # 简化实现：NPC记住这个消息
        if hasattr(npc, 'gossip_memory'):
            npc.gossip_memory.append({
                "message": message,
                "heard_from": "亲眼目睹",
                "trust": 1.0  # 可信度
            })


# 全局处理器实例
_npc_handlers = None


def setup_npc_event_handlers(game):
    """
    设置NPC事件处理器
    
    Args:
        game: 游戏实例
        
    Returns:
        NPCEventHandlers 实例
    """
    global _npc_handlers
    _npc_handlers = NPCEventHandlers(game)
    return _npc_handlers


def get_npc_handlers():
    """获取NPC事件处理器实例"""
    return _npc_handlers
