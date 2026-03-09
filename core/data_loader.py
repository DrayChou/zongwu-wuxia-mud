# -*- coding: utf-8 -*-
"""
数据加载器
从JSON配置文件加载游戏数据
"""
import json
import logging
from pathlib import Path
from typing import Any

# 配置日志
logger = logging.getLogger("data_loader")
logger.setLevel(logging.INFO)


class DataLoader:
    """游戏数据加载器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = Path(data_path)
        self._cache: dict[str, Any] = {}

    def _load_json(self, filepath: Path) -> dict | None:
        """加载JSON文件

        Args:
            filepath: JSON 文件路径

        Returns:
            解析后的字典，失败返回 None
        """
        try:
            with open(filepath, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"文件不存在: {filepath}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败 {filepath}: {e}")
            return None

    def load_npcs(self, use_cache: bool = True) -> list[dict]:
        """
        加载NPC配置

        Returns:
            NPC数据列表
        """
        cache_key = "npcs"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "npcs" / "npcs.json"
        data = self._load_json(filepath)

        if data and "npcs" in data:
            npcs = data["npcs"]
            if use_cache:
                self._cache[cache_key] = npcs
            return npcs

        return []

    def load_npc_by_id(self, npc_id: str) -> dict | None:
        """加载单个NPC配置"""
        npcs = self.load_npcs()
        for npc in npcs:
            if npc.get("id") == npc_id:
                return npc
        return None

    def load_locations(self, use_cache: bool = True) -> list[dict]:
        """
        加载地点配置（包括扩展地点）

        Returns:
            地点数据列表
        """
        cache_key = "locations"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        locations = []

        # 加载基础地点
        filepath = self.data_path / "locations" / "locations.json"
        data = self._load_json(filepath)
        if data and "locations" in data:
            locations.extend(data["locations"])

        # 加载扩展地点
        extended_filepath = self.data_path / "locations" / "extended_locations.json"
        extended_data = self._load_json(extended_filepath)
        if extended_data and "locations" in extended_data:
            locations.extend(extended_data["locations"])

        if use_cache:
            self._cache[cache_key] = locations
        return locations

    def load_countries(self, use_cache: bool = True) -> list[dict]:
        """
        加载国家/势力配置

        Returns:
            国家数据列表
        """
        cache_key = "countries"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "locations" / "locations.json"
        data = self._load_json(filepath)

        if data and "countries" in data:
            countries = data["countries"]
            if use_cache:
                self._cache[cache_key] = countries
            return countries

        return []

    def load_location_by_id(self, location_id: str) -> dict | None:
        """加载单个地点配置"""
        locations = self.load_locations()
        for loc in locations:
            if loc.get("id") == location_id:
                return loc
        return None

    def load_skills(self, use_cache: bool = True) -> list[dict]:
        """
        加载武功技能配置（包括扩展技能）

        Returns:
            技能数据列表
        """
        cache_key = "skills"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        skills = []

        # 加载基础技能
        filepath = self.data_path / "skills" / "skills.json"
        data = self._load_json(filepath)
        if data and "skills" in data:
            skills.extend(data["skills"])

        # 加载扩展技能
        for ext_file in ["extended_skills.json", "more_skills.json"]:
            ext_filepath = self.data_path / "skills" / ext_file
            ext_data = self._load_json(ext_filepath)
            if ext_data and "skills" in ext_data:
                skills.extend(ext_data["skills"])

        if use_cache:
            self._cache[cache_key] = skills
        return skills

    def load_skill_by_id(self, skill_id: str) -> dict | None:
        """加载单个技能配置"""
        skills = self.load_skills()
        for skill in skills:
            if skill.get("id") == skill_id:
                return skill
        return None

    def get_skills_by_type(self, skill_type: str) -> list[dict]:
        """按类型获取技能"""
        skills = self.load_skills()
        return [s for s in skills if s.get("type") == skill_type]

    def get_skills_by_sect(self, sect: str) -> list[dict]:
        """按门派获取技能"""
        skills = self.load_skills()
        return [s for s in skills if s.get("sect") == sect]

    def clear_cache(self):
        """清除缓存"""
        self._cache.clear()

    def load_items(self, use_cache: bool = True) -> list[dict]:
        """加载物品配置（包括扩展物品）"""
        cache_key = "items"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        items = []

        # 加载基础物品
        filepath = self.data_path / "items" / "items.json"
        data = self._load_json(filepath)
        if data and "items" in data:
            items.extend(data["items"])

        # 加载扩展物品
        ext_filepath = self.data_path / "items" / "extended_items.json"
        ext_data = self._load_json(ext_filepath)
        if ext_data and "items" in ext_data:
            items.extend(ext_data["items"])

        if use_cache:
            self._cache[cache_key] = items
        return items

    def load_item_by_id(self, item_id: str) -> dict | None:
        """加载单个物品配置"""
        items = self.load_items()
        for item in items:
            if item.get("id") == item_id:
                return item
        return None

    def load_quests(self, use_cache: bool = True) -> list[dict]:
        """加载任务配置（包括扩展任务）"""
        cache_key = "quests"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        quests = []

        # 加载基础任务
        filepath = self.data_path / "quests" / "quests.json"
        data = self._load_json(filepath)
        if data and "quests" in data:
            quests.extend(data["quests"])

        # 加载扩展任务
        extended_filepath = self.data_path / "quests" / "extended_quests.json"
        extended_data = self._load_json(extended_filepath)
        if extended_data and "quests" in extended_data:
            quests.extend(extended_data["quests"])

        if use_cache:
            self._cache[cache_key] = quests
        return quests

    def load_quest_by_id(self, quest_id: str) -> dict | None:
        """加载单个任务配置"""
        quests = self.load_quests()
        for quest in quests:
            if quest.get("id") == quest_id:
                return quest
        return None

    def load_shops(self, use_cache: bool = True) -> list[dict]:
        """加载商店配置"""
        cache_key = "shops"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "shops" / "shops.json"
        data = self._load_json(filepath)

        if data and "shops" in data:
            shops = data["shops"]
            if use_cache:
                self._cache[cache_key] = shops
            return shops
        return []

    def load_shop_by_id(self, shop_id: str) -> dict | None:
        """加载单个商店配置"""
        shops = self.load_shops()
        for shop in shops:
            if shop.get("id") == shop_id:
                return shop
        return None

    def load_dialogue_templates(self, use_cache: bool = True) -> dict:
        """加载对话模板配置"""
        cache_key = "dialogue_templates"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "dialogues" / "dialogue_templates.json"
        data = self._load_json(filepath)

        if data:
            if use_cache:
                self._cache[cache_key] = data
            return data
        return {}

    def load_npc_dialogues(self, use_cache: bool = True) -> dict:
        """加载NPC个性化对话配置"""
        cache_key = "npc_dialogues"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "dialogues" / "npc_dialogues.json"
        data = self._load_json(filepath)

        if data and "npc_dialogues" in data:
            dialogues = data["npc_dialogues"]
            if use_cache:
                self._cache[cache_key] = dialogues
            return dialogues
        return {}

    def get_npc_dialogue(self, npc_id: str, dialogue_type: str) -> list[str]:
        """获取特定NPC的对话模板"""
        npc_dialogues = self.load_npc_dialogues()
        npc_data = npc_dialogues.get(npc_id, {})
        return npc_data.get(dialogue_type, [])

    def load_enemies(self, use_cache: bool = True) -> list[dict]:
        """加载敌人配置（包括扩展敌人）"""
        cache_key = "enemies"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        enemies = []

        # 加载基础敌人
        filepath = self.data_path / "enemies" / "enemies.json"
        data = self._load_json(filepath)
        if data and "enemies" in data:
            enemies.extend(data["enemies"])

        # 加载扩展敌人
        extended_filepath = self.data_path / "enemies" / "extended_enemies.json"
        extended_data = self._load_json(extended_filepath)
        if extended_data and "enemies" in extended_data:
            enemies.extend(extended_data["enemies"])

        if use_cache:
            self._cache[cache_key] = enemies
        return enemies

    def load_drop_tables(self, use_cache: bool = True) -> dict:
        """加载掉落表配置"""
        cache_key = "drop_tables"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "drops" / "drop_tables.json"
        data = self._load_json(filepath)

        if data and "drop_tables" in data:
            tables = data["drop_tables"]
            if use_cache:
                self._cache[cache_key] = tables
            return tables
        return {}

    def load_balance_config(self, config_name: str, use_cache: bool = True) -> dict:
        """加载平衡配置"""
        cache_key = f"balance_{config_name}"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "balance" / f"{config_name}.json"
        data = self._load_json(filepath)

        if data:
            if use_cache:
                self._cache[cache_key] = data
            return data
        return {}

    def load_achievements(self, use_cache: bool = True) -> list[dict]:
        """加载成就配置"""
        cache_key = "achievements"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "achievements" / "achievements.json"
        data = self._load_json(filepath)

        if data and "achievements" in data:
            achievements = data["achievements"]
            if use_cache:
                self._cache[cache_key] = achievements
            return achievements
        return []

    def load_random_events(self, use_cache: bool = True) -> list[dict]:
        """加载随机事件配置"""
        cache_key = "random_events"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "events" / "random_events.json"
        data = self._load_json(filepath)

        if data and "events" in data:
            events = data["events"]
            if use_cache:
                self._cache[cache_key] = events
            return events
        return []

    def load_crafting_recipes(self, use_cache: bool = True) -> list[dict]:
        """加载合成配方配置"""
        cache_key = "crafting_recipes"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "crafting" / "recipes.json"
        data = self._load_json(filepath)

        if data and "recipes" in data:
            recipes = data["recipes"]
            if use_cache:
                self._cache[cache_key] = recipes
            return recipes
        return []

    def load_sects(self, use_cache: bool = True) -> list[dict]:
        """加载门派配置"""
        cache_key = "sects"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "sects" / "sects.json"
        data = self._load_json(filepath)

        if data and "sects" in data:
            sects = data["sects"]
            if use_cache:
                self._cache[cache_key] = sects
            return sects
        return []

    def load_sect_by_id(self, sect_id: str) -> dict | None:
        """加载单个门派配置"""
        sects = self.load_sects()
        for sect in sects:
            if sect.get("id") == sect_id:
                return sect
        return None

    def load_tips(self, use_cache: bool = True) -> list[dict]:
        """加载提示语配置"""
        cache_key = "tips"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "tips" / "loading_tips.json"
        data = self._load_json(filepath)

        if data and "tips" in data:
            tips = data["tips"]
            if use_cache:
                self._cache[cache_key] = tips
            return tips
        return []

    def load_story_chapters(self, use_cache: bool = True) -> list[dict]:
        """加载主线剧情配置"""
        cache_key = "story_chapters"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "story" / "main_story.json"
        data = self._load_json(filepath)

        if data and "chapters" in data:
            chapters = data["chapters"]
            if use_cache:
                self._cache[cache_key] = chapters
            return chapters
        return []

    def load_rankings(self, use_cache: bool = True) -> list[dict]:
        """加载排行榜配置"""
        cache_key = "rankings"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "rankings" / "rankings.json"
        data = self._load_json(filepath)

        if data and "categories" in data:
            rankings = data["categories"]
            if use_cache:
                self._cache[cache_key] = rankings
            return rankings
        return []

    def load_ui_texts(self, use_cache: bool = True) -> dict:
        """加载UI文本配置"""
        cache_key = "ui_texts"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "ui" / "ui_texts.json"
        data = self._load_json(filepath)

        if data:
            if use_cache:
                self._cache[cache_key] = data
            return data
        return {}

    def load_additional_npcs(self, use_cache: bool = True) -> list[dict]:
        """加载额外NPC配置"""
        cache_key = "additional_npcs"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "npcs" / "additional_npcs.json"
        data = self._load_json(filepath)

        npcs = []
        if data and "npcs" in data:
            npcs = data["npcs"]

        # 同时加载经典武侠NPC
        classic_filepath = self.data_path / "npcs" / "classic_wuxia_npcs.json"
        classic_data = self._load_json(classic_filepath)
        if classic_data and "npcs" in classic_data:
            npcs.extend(classic_data["npcs"])

        # 加载古龙武侠NPC
        gulong_filepath = self.data_path / "npcs" / "gulong_npcs.json"
        gulong_data = self._load_json(gulong_filepath)
        if gulong_data and "npcs" in gulong_data:
            npcs.extend(gulong_data["npcs"])

        if use_cache:
            self._cache[cache_key] = npcs
        return npcs

    def load_extended_quests(self, use_cache: bool = True) -> list[dict]:
        """加载扩展任务配置"""
        cache_key = "extended_quests"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "quests" / "extended_quests.json"
        data = self._load_json(filepath)

        if data and "quests" in data:
            quests = data["quests"]
            if use_cache:
                self._cache[cache_key] = quests
            return quests
        return []

    def get_all_npcs(self) -> list[dict]:
        """获取所有NPC（包括基础NPC和额外NPC）"""
        base_npcs = self.load_npcs()
        additional_npcs = self.load_additional_npcs()
        return base_npcs + additional_npcs

    def get_all_quests(self) -> list[dict]:
        """获取所有任务（包括基础任务和扩展任务）"""
        base_quests = self.load_quests()
        extended_quests = self.load_extended_quests()
        return base_quests + extended_quests

    def load_extended_enemies(self, use_cache: bool = True) -> list[dict]:
        """加载扩展敌人配置"""
        cache_key = "extended_enemies"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "enemies" / "extended_enemies.json"
        data = self._load_json(filepath)

        if data and "enemies" in data:
            enemies = data["enemies"]
            if use_cache:
                self._cache[cache_key] = enemies
            return enemies
        return []

    def get_all_enemies(self) -> list[dict]:
        """获取所有敌人（包括基础敌人和扩展敌人）"""
        base_enemies = self.load_enemies()
        extended_enemies = self.load_extended_enemies()
        return base_enemies + extended_enemies

    def load_extended_items(self, use_cache: bool = True) -> list[dict]:
        """加载扩展物品配置"""
        cache_key = "extended_items"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "items" / "extended_items.json"
        data = self._load_json(filepath)

        if data and "items" in data:
            items = data["items"]
            if use_cache:
                self._cache[cache_key] = items
            return items
        return []

    def get_all_items(self) -> list[dict]:
        """获取所有物品（包括基础物品和扩展物品）"""
        base_items = self.load_items()
        extended_items = self.load_extended_items()
        return base_items + extended_items

    def load_extended_skills(self, use_cache: bool = True) -> list[dict]:
        """加载扩展技能配置"""
        cache_key = "extended_skills"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "skills" / "extended_skills.json"
        data = self._load_json(filepath)

        if data and "skills" in data:
            skills = data["skills"]
            if use_cache:
                self._cache[cache_key] = skills
            return skills
        return []

    def get_all_skills(self) -> list[dict]:
        """获取所有技能（包括基础技能和扩展技能）"""
        base_skills = self.load_skills()
        extended_skills = self.load_extended_skills()
        return base_skills + extended_skills

    def get_all_locations(self) -> list[dict]:
        """获取所有地点（包括基础地点和扩展地点）"""
        base_locations = self.load_locations()
        # 尝试加载扩展地点
        extended_filepath = self.data_path / "locations" / "extended_locations.json"
        extended_data = self._load_json(extended_filepath)
        if extended_data and isinstance(extended_data, dict):
            extended_locations = extended_data.get("locations", [])
        else:
            extended_locations = extended_data or []

        # 合并去重（基于id）
        location_ids = {loc.get("id") for loc in base_locations}
        for loc in extended_locations:
            if loc.get("id") not in location_ids:
                base_locations.append(loc)
        return base_locations

    def load_ai_dialogues(self, use_cache: bool = True) -> dict:
        """加载AI NPC对话配置"""
        cache_key = "ai_dialogues"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        filepath = self.data_path / "dialogues" / "ai_dialogues.json"
        data = self._load_json(filepath)

        if data:
            if use_cache:
                self._cache[cache_key] = data
            return data
        return {}

    def get_intent_patterns(self) -> dict[str, list[str]]:
        """获取意图识别模式"""
        ai_dialogues = self.load_ai_dialogues()
        intent_patterns = ai_dialogues.get("intent_patterns", {})
        return {intent: config.get("patterns", []) for intent, config in intent_patterns.items()}

    def get_response_templates(self) -> dict:
        """获取回复模板配置"""
        ai_dialogues = self.load_ai_dialogues()
        return ai_dialogues.get("response_templates", {})

    def get_special_npc_dialogues(self, npc_id: str) -> dict[str, list[str]]:
        """获取特定NPC的特殊对话"""
        ai_dialogues = self.load_ai_dialogues()
        special_dialogues = ai_dialogues.get("special_npc_dialogues", {})
        return special_dialogues.get(npc_id, {})

    def get_dialogue_options_config(self) -> dict:
        """获取对话选项配置"""
        ai_dialogues = self.load_ai_dialogues()
        return ai_dialogues.get("dialogue_options", {})

    def get_memory_config(self) -> dict:
        """获取记忆系统配置"""
        ai_dialogues = self.load_ai_dialogues()
        return ai_dialogues.get(
            "memory_config",
            {
                "max_short_term": 10,
                "max_long_term": 100,
                "importance_threshold": 5,
                "memory_decay_days": 30,
            },
        )

    def reload_all(self):
        """重新加载所有数据"""
        self.clear_cache()
        self.load_npcs(use_cache=True)
        self.load_locations(use_cache=True)
        self.load_countries(use_cache=True)
        self.load_skills(use_cache=True)
        self.load_items(use_cache=True)
        self.load_quests(use_cache=True)
        self.load_shops(use_cache=True)
        self.load_dialogue_templates(use_cache=True)
        self.load_npc_dialogues(use_cache=True)
        self.load_enemies(use_cache=True)
        self.load_drop_tables(use_cache=True)
        self.load_achievements(use_cache=True)
        self.load_random_events(use_cache=True)
        self.load_crafting_recipes(use_cache=True)
        self.load_sects(use_cache=True)
        self.load_tips(use_cache=True)
        self.load_story_chapters(use_cache=True)
        self.load_rankings(use_cache=True)
        self.load_ui_texts(use_cache=True)
        self.load_additional_npcs(use_cache=True)
        self.load_extended_quests(use_cache=True)
        self.load_ai_dialogues(use_cache=True)


# 全局数据加载器实例
_data_loader: DataLoader | None = None


def get_data_loader(data_path: str = "./data") -> DataLoader:
    """获取全局数据加载器实例"""
    global _data_loader
    if _data_loader is None:
        _data_loader = DataLoader(data_path)
    return _data_loader


def load_npcs(data_path: str = "./data") -> list[dict]:
    """便捷函数：加载所有NPC"""
    return get_data_loader(data_path).load_npcs()


def load_locations(data_path: str = "./data") -> list[dict]:
    """便捷函数：加载所有地点"""
    return get_data_loader(data_path).load_locations()


def load_skills(data_path: str = "./data") -> list[dict]:
    """便捷函数：加载所有技能"""
    return get_data_loader(data_path).load_skills()
