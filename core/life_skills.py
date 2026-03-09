# -*- coding: utf-8 -*-
"""
生活技能系统
支持挖矿、钓鱼、采集、锻造、炼药、烹饪
"""
import random
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any


class LifeSkillType(Enum):
    """生活技能类型"""

    MINING = "mining"  # 挖矿
    FISHING = "fishing"  # 钓鱼
    GATHERING = "gathering"  # 采集
    FORGING = "forging"  # 锻造
    SMITHING = "smithing"  # 锻造（别名）
    ALCHEMY = "alchemy"  # 炼药
    COOKING = "cooking"  # 烹饪
    CRAFTING = "crafting"  # 制造
    TAILORING = "tailoring"  # 裁缝
    ENCHANTING = "enchanting"  # 附魔


@dataclass
class GatheringSpot:
    """采集点"""

    id: str
    name: str
    location: str
    skill_type: LifeSkillType
    min_level: int
    drops: list[dict[str, Any]]
    respawn_time: int  # 秒


@dataclass
class Recipe:
    """配方"""

    id: str
    name: str
    skill_type: LifeSkillType
    min_level: int
    materials: dict[str, int]  # 材料ID: 数量
    output: str  # 产出物品ID
    output_count: int = 1
    success_rate: float = 1.0


class LifeSkillManager:
    """生活技能管理器"""

    # 技能类型到玩家属性名的映射
    # 注意：gathering使用fishing属性（采集类通用）
    # crafting/tailoring/enchanting使用forging属性（制造类通用）
    SKILL_MAP = {
        LifeSkillType.MINING: "mining",
        LifeSkillType.FISHING: "fishing",
        LifeSkillType.GATHERING: "fishing",  # 采集使用fishing属性
        LifeSkillType.FORGING: "forging",
        LifeSkillType.SMITHING: "forging",  # 锻造别名
        LifeSkillType.ALCHEMY: "medical",  # 炼药用医术
        LifeSkillType.COOKING: "cooking",
        LifeSkillType.CRAFTING: "forging",  # 制造使用forging属性
        LifeSkillType.TAILORING: "forging",  # 裁缝使用forging属性
        LifeSkillType.ENCHANTING: "medical",  # 附魔使用medical属性
    }

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.gathering_spots: dict[str, GatheringSpot] = {}
        self.recipes: dict[str, Recipe] = {}
        self.last_gather_time: dict[str, float] = {}  # 记录采集点上次采集时间

        self._load_recipes()
        self._init_gathering_spots()

    def _load_recipes(self):
        """加载配方"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        recipes_data = loader.load_crafting_recipes()

        for data in recipes_data:
            recipe = Recipe(
                id=data.get("id", ""),
                name=data.get("name", "未知配方"),
                skill_type=LifeSkillType(data.get("type", "crafting")),
                min_level=data.get("level_required", 1),
                materials={m["item_id"]: m["amount"] for m in data.get("materials", [])},
                output=data.get("result", {}).get("item_id", ""),
                output_count=data.get("result", {}).get("count", 1),
                success_rate=data.get("success_rate", 1.0),
            )
            self.recipes[recipe.id] = recipe

    def _init_gathering_spots(self):
        """初始化采集点"""
        # 矿点
        self.gathering_spots["iron_mine"] = GatheringSpot(
            id="iron_mine",
            name="铁矿脉",
            location="kunlunpai",  # 昆仑派（昆仑山脉）
            skill_type=LifeSkillType.MINING,
            min_level=1,
            drops=[
                {"item_id": "iron_ore", "chance": 0.7, "count": (1, 3)},
                {"item_id": "copper_ore", "chance": 0.3, "count": (1, 2)},
                {"item_id": "silver_ore", "chance": 0.05, "count": (1, 1)},
            ],
            respawn_time=300,
        )

        self.gathering_spots["gold_mine"] = GatheringSpot(
            id="gold_mine",
            name="金矿脉",
            location="guangmingding",  # 光明顶（昆仑山脉深处）
            skill_type=LifeSkillType.MINING,
            min_level=20,
            drops=[
                {"item_id": "gold_ore", "chance": 0.5, "count": (1, 2)},
                {"item_id": "gem", "chance": 0.1, "count": (1, 1)},
            ],
            respawn_time=600,
        )

        # 钓鱼点
        self.gathering_spots["qixia_river"] = GatheringSpot(
            id="qixia_river",
            name="七侠镇小河",
            location="qixiazhen",  # 七侠镇
            skill_type=LifeSkillType.FISHING,
            min_level=1,
            drops=[
                {"item_id": "carp", "chance": 0.6, "count": (1, 2)},
                {"item_id": "grass_carp", "chance": 0.3, "count": (1, 1)},
                {"item_id": "old_boot", "chance": 0.1, "count": (1, 1)},
            ],
            respawn_time=180,
        )

        self.gathering_spots["tianchi"] = GatheringSpot(
            id="tianchi",
            name="天池",
            location="lingjiugong",  # 天山缥缈峰
            skill_type=LifeSkillType.FISHING,
            min_level=30,
            drops=[
                {"item_id": "snow_lotus_fish", "chance": 0.3, "count": (1, 1)},
                {"item_id": "golden_fish", "chance": 0.2, "count": (1, 1)},
            ],
            respawn_time=600,
        )

        # 采集点（药材）
        self.gathering_spots["qixia_herbs"] = GatheringSpot(
            id="qixia_herbs",
            name="七侠镇草药丛",
            location="qixiazhen",  # 七侠镇
            skill_type=LifeSkillType.GATHERING,
            min_level=1,
            drops=[
                {"item_id": "herb_common", "chance": 0.7, "count": (1, 3)},
                {"item_id": "herb_ginseng", "chance": 0.1, "count": (1, 1)},
            ],
            respawn_time=300,
        )

        self.gathering_spots["wudang_herbs"] = GatheringSpot(
            id="wudang_herbs",
            name="武当山灵草",
            location="wudangshan",  # 武当山
            skill_type=LifeSkillType.GATHERING,
            min_level=15,
            drops=[
                {"item_id": "herb_mystic", "chance": 0.5, "count": (1, 2)},
                {"item_id": "herb_immortal", "chance": 0.05, "count": (1, 1)},
            ],
            respawn_time=600,
        )

    def gather(self, player, spot_id: str) -> str:
        """采集资源"""
        spot = self.gathering_spots.get(spot_id)
        if not spot:
            return "采集点不存在。"

        # 检查位置
        if player.location != spot.location:
            return f"{spot.name}不在这里。你需要前往{spot.location}。"

        # 检查技能等级
        skill_value = self._get_skill_value(player, spot.skill_type)
        if skill_value < spot.min_level:
            return f"你的{spot.skill_type.value}技能等级不足，需要等级{spot.min_level}。"

        # 检查冷却
        last_time = self.last_gather_time.get(spot_id, 0)
        if time.time() - last_time < spot.respawn_time:
            return f"{spot.name}已经被采集一空，需要等待一段时间才能恢复。"

        # 执行采集
        self.last_gather_time[spot_id] = time.time()

        # 增加技能经验
        exp_gain = random.randint(1, 3)
        self._add_skill_exp(player, spot.skill_type, exp_gain)

        # 随机掉落
        results = [f"你在{spot.name}采集了一番。"]
        got_items = []

        for drop in spot.drops:
            if random.random() < drop["chance"]:
                from .item_manager import get_item_manager

                item_manager = get_item_manager()
                item_config = item_manager.get_item(drop["item_id"])

                if item_config:
                    count = random.randint(*drop["count"])
                    for _ in range(count):
                        player.inventory.append(item_config.copy())
                    got_items.append(f"{item_config.get('name', drop['item_id'])} x{count}")

        if got_items:
            results.append(f"获得了: {', '.join(got_items)}")
        else:
            results.append("运气不好，什么都没有发现。")

        results.append(f"{spot.skill_type.value}技能经验 +{exp_gain}")

        return "\n".join(results)

    def craft(self, player, recipe_id: str) -> str:
        """制作物品"""
        recipe = self.recipes.get(recipe_id)
        if not recipe:
            return "配方不存在。"

        # 检查技能等级
        skill_value = self._get_skill_value(player, recipe.skill_type)
        if skill_value < recipe.min_level:
            return f"你的{recipe.skill_type.value}技能等级不足，需要等级{recipe.min_level}。"

        # 检查材料
        inventory_ids = [item.get("id", "") for item in player.inventory]
        for material_id, amount in recipe.materials.items():
            if inventory_ids.count(material_id) < amount:
                from .item_manager import get_item_manager

                item_manager = get_item_manager()
                item_name = item_manager.get_item(material_id)
                name = item_name.get("name", material_id) if item_name else material_id
                return f"材料不足：需要{name} x{amount}"

        # 扣除材料
        for material_id, amount in recipe.materials.items():
            removed = 0
            for i in range(len(player.inventory) - 1, -1, -1):
                if player.inventory[i].get("id") == material_id:
                    player.inventory.pop(i)
                    removed += 1
                    if removed >= amount:
                        break

        # 判定成功率
        success_rate = recipe.success_rate + (skill_value - recipe.min_level) * 0.02
        success_rate = min(0.95, success_rate)

        if random.random() > success_rate:
            # 增加技能经验（失败也有少量经验）
            self._add_skill_exp(player, recipe.skill_type, 1)
            return f"制作失败！{recipe.name}没有制作成功。\n{recipe.skill_type.value}技能经验 +1"

        # 制作成功
        from .item_manager import get_item_manager

        item_manager = get_item_manager()
        output_config = item_manager.get_item(recipe.output)

        if output_config:
            for _ in range(recipe.output_count):
                player.inventory.append(output_config.copy())

        # 增加技能经验
        exp_gain = random.randint(2, 5)
        self._add_skill_exp(player, recipe.skill_type, exp_gain)

        # 检查技能升级
        old_level = skill_value // 10
        new_level = self._get_skill_value(player, recipe.skill_type) // 10
        level_up_text = ""
        if new_level > old_level:
            level_up_text = f"\n🎉 {recipe.skill_type.value}技能升级到Lv.{new_level}!"

        return f"成功制作了{recipe.name}！\n获得: {output_config.get('name', recipe.output)} x{recipe.output_count}\n{recipe.skill_type.value}技能经验 +{exp_gain}{level_up_text}"

    def _get_skill_value(self, player, skill_type: LifeSkillType) -> int:
        """获取玩家技能值"""
        attr_name = self.SKILL_MAP.get(skill_type, "")
        if attr_name:
            return getattr(player, attr_name, 0)
        return 0

    def _add_skill_exp(self, player, skill_type: LifeSkillType, exp: int):
        """增加技能经验"""
        attr_name = self.SKILL_MAP.get(skill_type, "")
        if attr_name:
            current = getattr(player, attr_name, 0)
            setattr(player, attr_name, current + exp)

    def get_available_recipes(self, player, skill_type: LifeSkillType = None) -> list[Recipe]:
        """获取可制作的配方"""
        available = []

        for recipe in self.recipes.values():
            if skill_type and recipe.skill_type != skill_type:
                continue

            skill_value = self._get_skill_value(player, recipe.skill_type)
            if skill_value >= recipe.min_level:
                available.append(recipe)

        return available

    def get_recipe_info(self, recipe_id: str) -> str:
        """获取配方信息"""
        recipe = self.recipes.get(recipe_id)
        if not recipe:
            return "配方不存在。"

        from .item_manager import get_item_manager

        item_manager = get_item_manager()

        lines = [
            f"【{recipe.name}】",
            f"类型: {recipe.skill_type.value}",
            f"需求等级: {recipe.min_level}",
            "\n材料:",
        ]

        for material_id, amount in recipe.materials.items():
            item_config = item_manager.get_item(material_id)
            name = item_config.get("name", material_id) if item_config else material_id
            lines.append(f"  {name} x{amount}")

        output_config = item_manager.get_item(recipe.output)
        output_name = output_config.get("name", recipe.output) if output_config else recipe.output
        lines.append(f"\n产出: {output_name} x{recipe.output_count}")
        lines.append(f"成功率: {recipe.success_rate * 100:.0f}%")

        return "\n".join(lines)

    def get_gathering_spots_at_location(self, location: str) -> list[GatheringSpot]:
        """获取某地的采集点"""
        return [spot for spot in self.gathering_spots.values() if spot.location == location]


# 全局生活技能管理器
_life_skill_manager: LifeSkillManager | None = None


def get_life_skill_manager(data_path: str = "./data") -> LifeSkillManager:
    """获取全局生活技能管理器"""
    global _life_skill_manager
    if _life_skill_manager is None:
        _life_skill_manager = LifeSkillManager(data_path)
    return _life_skill_manager
