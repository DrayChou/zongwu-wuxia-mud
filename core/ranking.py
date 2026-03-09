# -*- coding: utf-8 -*-
"""
排行榜系统
支持各类排行榜计算和显示
"""
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class RankingEntry:
    """排行榜条目"""

    rank: int
    player_name: str
    value: int
    extra_data: dict[str, Any] = field(default_factory=dict)


class RankingManager:
    """排行榜管理器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.rankings_dir = Path(data_path) / "rankings_data"
        self.rankings_dir.mkdir(parents=True, exist_ok=True)

        self.categories: dict[str, dict] = {}
        self._load_categories()

        # 缓存排行榜数据
        self._cache: dict[str, list[RankingEntry]] = {}
        self._last_update: dict[str, float] = {}

    def _load_categories(self):
        """加载排行榜类别配置"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        categories = loader.load_rankings()

        for cat in categories:
            cat_id = cat.get("id")
            if cat_id:
                self.categories[cat_id] = cat

    def _get_ranking_file(self, category: str) -> Path:
        """获取排行榜文件路径"""
        return self.rankings_dir / f"{category}.json"

    def update_ranking(self, category: str, player) -> int | None:
        """
        更新玩家排行榜数据
        返回玩家排名，如果未上榜返回None
        """
        if category not in self.categories:
            return None

        cat_config = self.categories[category]
        sort_by = cat_config.get("sort_by", "level")

        # 计算玩家值
        value = self._calculate_player_value(player, sort_by)

        # 读取当前排行榜
        entries = self._load_ranking_data(category)

        # 更新或添加玩家
        updated = False
        for entry in entries:
            if entry["player_name"] == player.name:
                entry["value"] = value
                entry["updated_at"] = time.time()
                updated = True
                break

        if not updated:
            entries.append(
                {
                    "player_name": player.name,
                    "value": value,
                    "extra_data": self._get_extra_data(player, category),
                    "updated_at": time.time(),
                }
            )

        # 排序并截断
        entries.sort(key=lambda x: x["value"], reverse=True)
        max_entries = cat_config.get("max_entries", 100)
        entries = entries[:max_entries]

        # 保存
        self._save_ranking_data(category, entries)

        # 计算排名
        for i, entry in enumerate(entries, 1):
            if entry["player_name"] == player.name:
                return i

        return None

    def _calculate_player_value(self, player, sort_by: str) -> int:
        """计算玩家的排行值"""
        if sort_by == "level":
            return getattr(player, "level", 1)
        elif sort_by == "money":
            return player.money
        elif sort_by == "combat_power":
            return self._calculate_combat_power(player)
        elif sort_by == "reputation_total":
            return sum(player.reputation.values())
        elif sort_by == "sect_contribution":
            return getattr(player, "sect_contribution", 0)
        elif sort_by == "kill_count":
            return player.kill_count
        elif sort_by == "fame":
            return player.fame
        return 0

    def _calculate_combat_power(self, player) -> int:
        """计算战斗力"""
        power = 0

        # 属性加成
        power += player.strength * 10
        power += player.agility * 8
        power += player.constitution * 8
        power += player.intelligence * 5

        # 武功加成
        for _skill_name, level in player.skills.items():
            power += level * 5

        # 内功加成
        power += player.internal_level * 20

        # 装备加成
        if player.equipped_weapon:
            power += 50
        if player.equipped_armor:
            power += 40

        return power

    def _get_extra_data(self, player, category: str) -> dict:
        """获取额外显示数据"""
        data = {}

        if category == "level":
            data["sect"] = player.sect
            data["title"] = player.title
        elif category == "wealth":
            data["sect"] = player.sect
        elif category == "combat":
            data["sect"] = player.sect
            data["internal_skill"] = player.internal_skill
        elif category == "sect":
            data["sect"] = player.sect
            data["sect_position"] = player.sect_position

        return data

    def _load_ranking_data(self, category: str) -> list[dict]:
        """加载排行榜数据"""
        file_path = self._get_ranking_file(category)

        if not file_path.exists():
            return []

        try:
            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)
                return data.get("entries", [])
        except (OSError, json.JSONDecodeError, KeyError):
            return []

    def _save_ranking_data(self, category: str, entries: list[dict]):
        """保存排行榜数据"""
        file_path = self._get_ranking_file(category)

        data = {"category": category, "updated_at": time.time(), "entries": entries}

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_ranking(self, category: str, limit: int = 10) -> str:
        """获取排行榜显示文本"""
        if category not in self.categories:
            return "未知的排行榜类型。"

        cat_config = self.categories[category]
        entries = self._load_ranking_data(category)

        if not entries:
            return f"【{cat_config['name']}】\n暂无数据。"

        lines = [
            f"【{cat_config['name']}】",
            f"{cat_config.get('description', '')}\n",
            f"{'排名':<4} {'玩家':<12} {'数值':<10} {'其他'}",
            "-" * 50,
        ]

        for i, entry in enumerate(entries[:limit], 1):
            name = entry["player_name"]
            value = entry["value"]
            extra = entry.get("extra_data", {})

            # 格式化额外数据
            extra_str = ""
            if extra.get("sect"):
                extra_str += f"[{extra['sect']}]"
            if extra.get("title"):
                extra_str += f" {extra['title']}"

            lines.append(f"{i:<4} {name:<12} {value:<10} {extra_str}")

        return "\n".join(lines)

    def get_player_rank(self, player_name: str, category: str) -> int | None:
        """获取玩家在指定排行榜的排名"""
        entries = self._load_ranking_data(category)

        for i, entry in enumerate(entries, 1):
            if entry["player_name"] == player_name:
                return i

        return None

    def get_all_player_ranks(self, player_name: str) -> dict[str, int]:
        """获取玩家在所有排行榜的排名"""
        ranks = {}

        for category in self.categories:
            rank = self.get_player_rank(player_name, category)
            if rank:
                ranks[category] = rank

        return ranks

    def show_player_ranks(self, player) -> str:
        """显示玩家在所有排行榜的情况"""
        lines = [f"【{player.name}的排行】\n"]

        for cat_id, cat_config in self.categories.items():
            rank = self.get_player_rank(player.name, cat_id)
            if rank:
                lines.append(f"{cat_config['name']}: 第{rank}名")
            else:
                lines.append(f"{cat_config['name']}: 未上榜")

        # 更新排行榜
        self.update_all_rankings(player)

        return "\n".join(lines)

    def update_all_rankings(self, player):
        """更新玩家在所有排行榜的数据"""
        for category in self.categories:
            self.update_ranking(category, player)

    def give_ranking_rewards(self, category: str):
        """发放排行榜奖励（每日）"""
        cat_config = self.categories.get(category, {})
        rewards = cat_config.get("rewards", {}).get("daily", {})

        if not rewards:
            return

        entries = self._load_ranking_data(category)
        results = []

        for i, entry in enumerate(entries, 1):
            reward = None

            if i == 1 and "rank_1" in rewards:
                reward = rewards["rank_1"]
            elif 2 <= i <= 10 and "rank_2_10" in rewards:
                reward = rewards["rank_2_10"]
            elif 11 <= i <= 50 and "rank_11_50" in rewards:
                reward = rewards["rank_11_50"]

            if reward:
                results.append({"player": entry["player_name"], "rank": i, "reward": reward})

        return results


# 全局排行榜管理器
_ranking_manager: RankingManager | None = None


def get_ranking_manager(data_path: str = "./data") -> RankingManager:
    """获取全局排行榜管理器"""
    global _ranking_manager
    if _ranking_manager is None:
        _ranking_manager = RankingManager(data_path)
    return _ranking_manager
