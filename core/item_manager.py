# -*- coding: utf-8 -*-
"""
物品管理系统
支持物品使用、装备、效果处理
"""
from dataclasses import dataclass
from enum import Enum
from typing import Any


class ItemType(Enum):
    """物品类型"""

    WEAPON = "weapon"
    ARMOR = "armor"
    ACCESSORY = "accessory"
    CONSUMABLE = "consumable"
    MATERIAL = "material"
    BOOK = "book"
    QUEST = "quest"
    MISC = "misc"


class ItemQuality(Enum):
    """物品品质"""

    COMMON = "common"
    UNCOMMON = "uncommon"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"
    MYTHIC = "mythic"


@dataclass
class ItemEffect:
    """物品效果"""

    type: str
    value: Any
    duration: int = 0  # 持续时间（回合/秒），0表示立即
    permanent: bool = False


class ItemManager:
    """物品管理器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.all_items: dict[str, dict] = {}
        self._load_items()

    def _load_items(self):
        """加载所有物品配置"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        items = loader.get_all_items()
        for item_data in items:
            item_id = item_data.get("id")
            if item_id:
                self.all_items[item_id] = item_data

    def get_item(self, item_id: str) -> dict | None:
        """获取物品配置"""
        return self.all_items.get(item_id)

    def find_item_by_name(self, name: str) -> dict | None:
        """根据名称查找物品"""
        for _item_id, item_data in self.all_items.items():
            if item_data.get("name") == name:
                return item_data
        return None

    def use_item(self, player, item_name: str) -> str:
        """使用物品"""
        # 在背包中查找物品
        item = None
        item_index = -1
        for i, inv_item in enumerate(player.inventory):
            if inv_item.get("name") == item_name:
                item = inv_item
                item_index = i
                break

        if not item:
            return f"你没有{item_name}。"

        item_type = item.get("type", "")

        # 根据类型处理
        if item_type == "consumable":
            return self._use_consumable(player, item, item_index)
        elif item_type == "weapon":
            return self._equip_weapon(player, item, item_index)
        elif item_type == "armor":
            return self._equip_armor(player, item, item_index)
        elif item_type == "accessory":
            return self._equip_accessory(player, item, item_index)
        elif item_type == "book":
            return self._use_book(player, item, item_index)
        else:
            return f"{item_name}无法使用。"

    def _use_consumable(self, player, item: dict, item_index: int) -> str:
        """使用消耗品"""
        effects = item.get("effects", {})
        results = [f"你使用了{item.get('name', '物品')}。"]

        # 恢复气血
        if "heal_hp" in effects:
            heal = effects["heal_hp"]
            old_hp = player.hp
            player.hp = min(player.max_hp, player.hp + heal)
            actual_heal = player.hp - old_hp
            results.append(f"恢复了{actual_heal}点气血。")

        # 恢复内力
        if "heal_mp" in effects:
            heal = effects["heal_mp"]
            old_mp = player.mp
            player.mp = min(player.max_mp, player.mp + heal)
            actual_heal = player.mp - old_mp
            results.append(f"恢复了{actual_heal}点内力。")

        # 恢复体力
        if "heal_stamina" in effects:
            heal = effects["heal_stamina"]
            old_stamina = player.stamina
            player.stamina = min(player.max_stamina, player.stamina + heal)
            actual_heal = player.stamina - old_stamina
            results.append(f"恢复了{actual_heal}点体力。")

        # 恢复饥饿度
        if "heal_hunger" in effects:
            heal = effects["heal_hunger"]
            player.hunger = min(player.max_hunger, player.hunger + heal)
            results.append("饥饿感减轻了。")

        # 治疗所有异常
        if effects.get("cure_all"):
            results.append("所有异常状态被清除了。")

        # 永久属性提升
        if effects.get("permanent"):
            if "strength" in effects:
                player.strength += effects["strength"]
                results.append(f"力量永久提升{effects['strength']}点！")
            if "agility" in effects:
                player.agility += effects["agility"]
                results.append(f"敏捷永久提升{effects['agility']}点！")
            if "constitution" in effects:
                player.constitution += effects["constitution"]
                results.append(f"体质永久提升{effects['constitution']}点！")
            if "intelligence" in effects:
                player.intelligence += effects["intelligence"]
                results.append(f"悟性永久提升{effects['intelligence']}点！")
            if "max_hp" in effects:
                player.max_hp += effects["max_hp"]
                results.append(f"气血上限永久提升{effects['max_hp']}点！")
            if "max_mp" in effects:
                player.max_mp += effects["max_mp"]
                results.append(f"内力上限永久提升{effects['max_mp']}点！")

        # 移除消耗品
        player.inventory.pop(item_index)

        return "\n".join(results)

    def _equip_weapon(self, player, item: dict, item_index: int) -> str:
        """装备武器"""
        # 卸下当前武器（如果有）
        if player.equipped_weapon:
            # 从已装备槽位获取武器配置并放回背包
            old_weapon_name = player.equipped_weapon
            # 查找武器配置（这里简化处理，实际需要根据名称找完整配置）
            old_weapon = None
            for _item_id, config in self.all_items.items():
                if config.get("name") == old_weapon_name:
                    old_weapon = config.copy()
                    break
            if old_weapon:
                player.inventory.append(old_weapon)

        # 从背包中移除新武器并装备
        if 0 <= item_index < len(player.inventory):
            player.inventory.pop(item_index)
        player.equipped_weapon = item.get("name")

        # 显示属性加成
        attrs = item.get("attributes", {})
        bonuses = []
        if "attack" in attrs:
            bonuses.append(f"攻击+{attrs['attack']}")
        if "strength" in attrs:
            bonuses.append(f"力量+{attrs['strength']}")
        if "agility" in attrs:
            bonuses.append(f"敏捷+{attrs['agility']}")

        result = f"你装备了{item.get('name')}"
        if bonuses:
            result += f" ({', '.join(bonuses)})"
        result += "。"

        return result

    def _equip_armor(self, player, item: dict, item_index: int) -> str:
        """装备护甲"""
        subtype = item.get("subtype", "body")

        # 卸下当前护甲（如果有）并放回背包
        if subtype == "body" and player.equipped_armor:
            old_armor_name = player.equipped_armor
            old_armor = None
            for _item_id, config in self.all_items.items():
                if config.get("name") == old_armor_name:
                    old_armor = config.copy()
                    break
            if old_armor:
                player.inventory.append(old_armor)

        # 从背包中移除新护甲并装备
        if 0 <= item_index < len(player.inventory):
            player.inventory.pop(item_index)

        # 处理不同部位的装备
        if subtype == "body":
            player.equipped_armor = item.get("name")
        elif subtype == "head":
            # 可以扩展为 equipped_helmet
            pass
        elif subtype == "feet":
            # 可以扩展为 equipped_boots
            pass

        # 显示属性加成
        attrs = item.get("attributes", {})
        bonuses = []
        if "defense" in attrs:
            bonuses.append(f"防御+{attrs['defense']}")
        if "constitution" in attrs:
            bonuses.append(f"体质+{attrs['constitution']}")
        if "hp" in attrs:
            bonuses.append(f"气血+{attrs['hp']}")

        result = f"你穿上了{item.get('name')}"
        if bonuses:
            result += f" ({', '.join(bonuses)})"
        result += "。"

        return result

    def _equip_accessory(self, player, item: dict, item_index: int) -> str:
        """装备饰品"""
        # 饰品系统可以扩展
        return f"你佩戴了{item.get('name')}。"

    def _use_book(self, player, item: dict, item_index: int) -> str:
        """使用书籍/秘籍"""
        skill_teached = item.get("skill_teached")

        if not skill_teached:
            return f"{item.get('name')}无法阅读。"

        # 检查是否已学会
        if skill_teached in player.skills:
            return f"你已经学会了{skill_teached}，无需再次阅读。"

        # 检查等级要求
        level_req = item.get("level_requirement", 1)
        if hasattr(player, "level") and player.level < level_req:
            return f"等级不足，需要等级{level_req}才能领悟。"

        # 学习武功
        player.skills[skill_teached] = 1

        # 如果是消耗品，移除
        if item.get("consumed_on_use", False):
            player.inventory.pop(item_index)
            return f"你仔细阅读了{item.get('name')}，领悟了{skill_teached}的奥秘！\n秘籍已消失。"

        return f"你仔细阅读了{item.get('name')}，领悟了{skill_teached}的奥秘！"

    def unequip(self, player, slot: str) -> str:
        """卸下装备"""
        if slot == "weapon" and player.equipped_weapon:
            old = player.equipped_weapon
            player.equipped_weapon = None
            return f"你卸下了{old}。"
        elif slot == "armor" and player.equipped_armor:
            old = player.equipped_armor
            player.equipped_armor = None
            return f"你脱下了{old}。"
        return "你没有装备该物品。"

    def get_equipment_status(self, player) -> str:
        """获取装备状态"""
        lines = ["【装备】"]

        if player.equipped_weapon:
            lines.append(f"武器: {player.equipped_weapon}")
        else:
            lines.append("武器: 无")

        if player.equipped_armor:
            lines.append(f"护甲: {player.equipped_armor}")
        else:
            lines.append("护甲: 无")

        return "\n".join(lines)

    def get_item_info(self, item_name: str) -> str:
        """获取物品详细信息"""
        item = self.find_item_by_name(item_name)
        if not item:
            return f"没有关于{item_name}的信息。"

        lines = [
            f"【{item.get('name')}】",
            f"类型: {item.get('type', '未知')}",
            f"品质: {item.get('quality', '普通')}",
            f"描述: {item.get('description', '无')}",
        ]

        if item.get("level_requirement"):
            lines.append(f"等级要求: {item['level_requirement']}")

        attrs = item.get("attributes")
        if attrs:
            lines.append(f"属性: {attrs}")

        effects = item.get("effects")
        if effects:
            lines.append(f"效果: {effects}")

        return "\n".join(lines)

    def can_use_item(self, player, item: dict) -> tuple[bool, str]:
        """检查是否可以使用物品"""
        # 检查等级
        level_req = item.get("level_requirement", 1)
        if hasattr(player, "level") and player.level < level_req:
            return False, f"等级不足，需要等级{level_req}"

        # 检查门派
        sect_req = item.get("sect_requirement")
        if sect_req and player.sect != sect_req:
            return False, f"只有{sect_req}弟子可以使用"

        return True, "可以使用"


# 全局物品管理器
_item_manager: ItemManager | None = None


def get_item_manager(data_path: str = "./data") -> ItemManager:
    """获取全局物品管理器"""
    global _item_manager
    if _item_manager is None:
        _item_manager = ItemManager(data_path)
    return _item_manager
