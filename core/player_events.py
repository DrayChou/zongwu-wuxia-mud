# -*- coding: utf-8 -*-
"""
玩家事件支持模块
为 Player 类添加事件发布功能
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .player import Player
    from .event_bus import GameEvent


class PlayerEventMixin:
    """
    玩家事件 Mixin
    
    为 Player 类添加事件发布能力
    
    使用方法:
        class Player(PlayerEventMixin):
            def __init__(self, ...):
                super().__init__(...)
    """
    
    def _publish_event(self, event_type: str, data: dict) -> None:
        """
        发布玩家相关事件
        
        Args:
            event_type: 事件类型
            data: 事件数据
        """
        try:
            from .event_bus import GameEvent, publish
            
            event = GameEvent(
                event_type=event_type,
                data={
                    "player_name": self.name,
                    "player_level": getattr(self, 'level', 1),
                    "location": getattr(self, 'location', ''),
                    **data
                },
                source="player"
            )
            publish(event)
        except Exception:
            # 事件发布失败不应影响主流程
            pass
    
    def gain_exp(self, amount: int) -> str:
        """
        获得经验值（带事件发布）
        
        Args:
            amount: 经验值数量
            
        Returns:
            结果消息
        """
        old_level = self.level
        
        # 这里应该调用原来的 gain_exp 逻辑
        # 简化实现
        self.exp = getattr(self, 'exp', 0) + amount
        
        # 发布获得经验事件
        self._publish_event("player.exp_gain", {
            "amount": amount,
            "total_exp": self.exp
        })
        
        # 检查升级
        if self.level > old_level:
            self._publish_event("player.level_up", {
                "old_level": old_level,
                "new_level": self.level
            })
            return f"获得{amount}点经验！恭喜升级！"
        
        return f"获得{amount}点经验！"
    
    def take_damage_with_event(self, damage: int, source: str = "") -> bool:
        """
        受到伤害（带事件发布）
        
        Args:
            damage: 伤害值
            source: 伤害来源
            
        Returns:
            是否死亡
        """
        old_hp = self.hp
        
        # 调用原来的 take_damage
        is_dead = self.take_damage(damage)
        
        # 发布气血变化事件
        self._publish_event("player.hp_change", {
            "old_hp": old_hp,
            "new_hp": self.hp,
            "delta": old_hp - self.hp,
            "source": source
        })
        
        # 如果死亡，发布死亡事件
        if is_dead:
            self._publish_event("player.died", {
                "source": source,
                "death_count": getattr(self, 'death_count', 0)
            })
        
        return is_dead
    
    def heal_with_event(self, amount: int, source: str = "") -> None:
        """
        恢复生命（带事件发布）
        
        Args:
            amount: 恢复量
            source: 恢复来源
        """
        old_hp = self.hp
        
        # 调用原来的 heal
        self.heal(amount)
        
        # 发布气血变化事件
        if self.hp != old_hp:
            self._publish_event("player.hp_change", {
                "old_hp": old_hp,
                "new_hp": self.hp,
                "delta": self.hp - old_hp,
                "source": source
            })
    
    def add_item_with_event(self, item: dict) -> bool:
        """
        添加物品（带事件发布）
        
        Args:
            item: 物品数据
            
        Returns:
            是否成功
        """
        result = self.add_item(item)
        
        if result:
            self._publish_event("player.item.get", {
                "item_name": item.get("name", "未知物品"),
                "item_type": item.get("type", "unknown"),
                "inventory_count": len(self.inventory)
            })
        
        return result
    
    def move_to_with_event(self, new_location: str, travel_time: int = 0) -> str:
        """
        移动到新位置（带事件发布）
        
        Args:
            new_location: 新位置ID
            travel_time: 移动耗时
            
        Returns:
            移动结果
        """
        old_location = self.location
        
        # 更新位置
        self.location = new_location
        
        # 发布移动事件
        self._publish_event("player.moved", {
            "from_location": old_location,
            "to_location": new_location,
            "travel_time": travel_time
        })
        
        return f"移动到了{new_location}"
    
    def learn_skill_with_event(self, skill_name: str, level: int = 1) -> str:
        """
        学习武功（带事件发布）
        
        Args:
            skill_name: 武功名称
            level: 初始等级
            
        Returns:
            学习结果
        """
        is_new = skill_name not in self.skills
        old_level = self.skills.get(skill_name, 0)
        
        # 学习/提升武功
        self.skills[skill_name] = old_level + level
        
        # 发布武功提升事件
        self._publish_event("player.skill_up", {
            "skill_name": skill_name,
            "old_level": old_level,
            "new_level": self.skills[skill_name],
            "is_new": is_new
        })
        
        if is_new:
            return f"学会了{skill_name}！"
        else:
            return f"{skill_name}等级提升至{self.skills[skill_name]}！"


# 便捷函数
def publish_player_event(player: "Player", event_type: str, data: dict) -> None:
    """
    发布玩家事件的便捷函数
    
    Args:
        player: 玩家实例
        event_type: 事件类型
        data: 事件数据
    """
    try:
        from .event_bus import GameEvent, publish
        
        event = GameEvent(
            event_type=event_type,
            data={
                "player_name": player.name,
                "player_level": getattr(player, 'level', 1),
                "location": getattr(player, 'location', ''),
                **data
            },
            source="player"
        )
        publish(event)
    except Exception:
        pass
