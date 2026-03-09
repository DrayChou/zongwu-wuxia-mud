# -*- coding: utf-8 -*-
"""
成就系统
支持成就解锁、追踪、奖励发放
"""
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any


class AchievementCategory(Enum):
    """成就类别"""

    PROGRESSION = "progression"  # 进度
    COMBAT = "combat"  # 战斗
    WEALTH = "wealth"  # 财富
    SOCIAL = "social"  # 社交
    COLLECTION = "collection"  # 收集
    SECT = "sect"  # 门派
    SPECIAL = "special"  # 特殊


@dataclass
class Achievement:
    """成就定义（模板）"""

    id: str
    name: str
    description: str
    category: AchievementCategory
    condition: dict[str, Any]
    reward: dict[str, Any]
    secret: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "condition": self.condition,
            "reward": self.reward,
            "secret": self.secret,
        }


class AchievementManager:
    """成就管理器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.achievements: dict[str, Achievement] = {}
        self._load_achievements()

    def _load_achievements(self):
        """加载成就配置"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        achievements_data = loader.load_achievements()

        for data in achievements_data:
            achievement = Achievement(
                id=data.get("id", ""),
                name=data.get("name", "未知成就"),
                description=data.get("description", ""),
                category=AchievementCategory(data.get("category", "progression")),
                condition=data.get("condition", {}),
                reward=data.get("reward", {}),
                secret=data.get("secret", False),
            )
            self.achievements[achievement.id] = achievement

    def _get_player_unlocked_set(self, player) -> set:
        """获取玩家已解锁成就的集合"""
        if not hasattr(player, "unlocked_achievements"):
            player.unlocked_achievements = set()
        return player.unlocked_achievements

    def is_achievement_unlocked(self, player, achievement_id: str) -> bool:
        """检查玩家是否已解锁指定成就"""
        return achievement_id in self._get_player_unlocked_set(player)

    def check_achievements(self, player) -> list[str]:
        """检查并解锁成就，返回新解锁的成就名称列表"""
        newly_unlocked = []
        unlocked_set = self._get_player_unlocked_set(player)

        for achievement in self.achievements.values():
            if achievement.id in unlocked_set:
                continue

            if self._check_condition(player, achievement.condition):
                self.unlock_achievement(player, achievement.id)
                newly_unlocked.append(achievement.name)

        return newly_unlocked

    def _check_condition(self, player, condition: dict[str, Any]) -> bool:
        """检查成就条件"""
        if not condition:
            return False

        for key, value in condition.items():
            if key == "money":
                if player.money < value:
                    return False
            elif key == "level":
                player_level = getattr(player, "level", 1)
                if player_level < value:
                    return False
            elif key == "kill_count":
                if player.kill_count < value:
                    return False
            elif key == "kill_boss":
                # 检查是否击败特定BOSS
                defeated = getattr(player, "defeated_bosses", [])
                if value not in defeated:
                    return False
            elif key == "npc_friends":
                friend_count = len(player.friends)
                if friend_count < value:
                    return False
            elif key == "unique_skills":
                skill_count = len(player.skills)
                if skill_count < value:
                    return False
            elif key == "sect":
                if player.sect != value:
                    return False
            elif key == "no_kills":
                if player.kill_count > 0:
                    return False
            elif key == "completed_quests" and len(player.completed_quests) < value:
                return False

        return True

    def unlock_achievement(self, player, achievement_id: str) -> str:
        """解锁成就"""
        achievement = self.achievements.get(achievement_id)
        if not achievement:
            return "成就不存在。"

        unlocked_set = self._get_player_unlocked_set(player)
        if achievement_id in unlocked_set:
            return f"成就「{achievement.name}」已经解锁过了。"

        # 添加到玩家解锁集合
        unlocked_set.add(achievement_id)

        # 记录解锁时间
        if not hasattr(player, "achievement_unlock_times"):
            player.achievement_unlock_times = {}
        player.achievement_unlock_times[achievement_id] = time.time()

        # 发放奖励
        reward_text = self._give_rewards(player, achievement.reward)

        return f"🏆 解锁成就：{achievement.name}\n{achievement.description}\n{reward_text}"

    def _give_rewards(self, player, reward: dict[str, Any]) -> str:
        """发放成就奖励"""
        rewards = []

        if "exp" in reward:
            exp = reward["exp"]
            rewards.append(f"获得 {exp} 点经验")

        if "money" in reward:
            money = reward["money"]
            player.money += money
            rewards.append(f"获得 {money} 两银子")

        if "title" in reward:
            player.title = reward["title"]
            rewards.append(f"获得称号：{reward['title']}")

        if "item" in reward:
            item_id = reward["item"]
            # 添加物品到背包
            from .item_manager import get_item_manager

            item_manager = get_item_manager()
            item_config = item_manager.get_item(item_id)
            if item_config:
                player.inventory.append(item_config)
                rewards.append(f"获得物品：{item_config.get('name', item_id)}")

        return "\n".join(rewards) if rewards else ""

    def get_achievement_status(self, player, achievement_id: str) -> str:
        """获取成就状态"""
        achievement = self.achievements.get(achievement_id)
        if not achievement:
            return "成就不存在。"

        is_unlocked = self.is_achievement_unlocked(player, achievement_id)

        if achievement.secret and not is_unlocked:
            return "【???】\n这是一个隐藏成就，需要你自己发现解锁条件。"

        status = "✅ 已解锁" if is_unlocked else "🔒 未解锁"
        lines = [
            f"【{achievement.name}】",
            f"描述：{achievement.description}",
            f"类别：{achievement.category.value}",
            f"状态：{status}",
        ]

        if is_unlocked:
            unlock_time = player.achievement_unlock_times.get(achievement_id)
            if unlock_time:
                lines.append(
                    f"解锁时间：{time.strftime('%Y-%m-%d %H:%M', time.localtime(unlock_time))}"
                )

        return "\n".join(lines)

    def get_all_achievements(self, player) -> str:
        """获取所有成就列表"""
        total = len(self.achievements)
        unlocked_set = self._get_player_unlocked_set(player)
        unlocked = len(unlocked_set)

        lines = [f"【成就列表】 {unlocked}/{total} 已解锁\n", "=" * 50]

        # 按类别分组
        by_category: dict[AchievementCategory, list[Achievement]] = {}
        for achievement in self.achievements.values():
            cat = achievement.category
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(achievement)

        category_names = {
            AchievementCategory.PROGRESSION: "📈 进度",
            AchievementCategory.COMBAT: "⚔️ 战斗",
            AchievementCategory.WEALTH: "💰 财富",
            AchievementCategory.SOCIAL: "🤝 社交",
            AchievementCategory.COLLECTION: "📚 收集",
            AchievementCategory.SECT: "🏛️ 门派",
            AchievementCategory.SPECIAL: "✨ 特殊",
        }

        for category, achievements in by_category.items():
            lines.append(f"\n{category_names.get(category, category.value)}")
            for achievement in achievements:
                is_unlocked = achievement.id in unlocked_set
                if achievement.secret and not is_unlocked:
                    lines.append("  🔒 ???")
                else:
                    icon = "✅" if is_unlocked else "🔒"
                    lines.append(f"  {icon} {achievement.name}")

        return "\n".join(lines)

    def on_event(self, player, event_type: str, event_data: dict = None) -> list[str]:
        """处理游戏事件，检查相关成就"""
        event_data = event_data or {}
        newly_unlocked = []

        # 特定事件触发的成就检查
        if event_type == "kill":
            # 战斗相关成就
            pass
        elif event_type == "quest_complete":
            # 任务相关成就
            pass
        elif event_type == "level_up":
            # 升级相关成就
            pass

        # 通用检查
        newly_unlocked = self.check_achievements(player)

        return newly_unlocked


# 全局成就管理器
_achievement_manager: AchievementManager | None = None


def get_achievement_manager(data_path: str = "./data") -> AchievementManager:
    """获取全局成就管理器"""
    global _achievement_manager
    if _achievement_manager is None:
        _achievement_manager = AchievementManager(data_path)
    return _achievement_manager
