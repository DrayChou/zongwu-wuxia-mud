# -*- coding: utf-8 -*-
"""
任务系统
支持任务追踪、目标检查、奖励发放
"""
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any


class QuestStatus(Enum):
    """任务状态"""

    NOT_STARTED = "未开始"
    ACTIVE = "进行中"
    COMPLETED = "已完成"
    FAILED = "已失败"


class QuestType(Enum):
    """任务类型"""

    MAIN = "主线"
    SIDE = "支线"
    DAILY = "日常"
    GUILD = "门派"
    ESCORT = "护送"
    LEGENDARY = "传说"


@dataclass
class QuestObjective:
    """任务目标"""

    type: str
    description: str
    target: str = ""
    amount: int = 1
    current: int = 0
    completed: bool = False
    location: str = ""

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "description": self.description,
            "target": self.target,
            "amount": self.amount,
            "current": self.current,
            "completed": self.completed,
            "location": self.location,
        }

    @staticmethod
    def from_dict(data: dict) -> "QuestObjective":
        return QuestObjective(
            type=data.get("type", ""),
            description=data.get("description", ""),
            target=data.get("target", ""),
            amount=data.get("amount", 1),
            current=data.get("current", 0),
            completed=data.get("completed", False),
            location=data.get("location", ""),
        )


@dataclass
class ActiveQuest:
    """进行中的任务"""

    quest_id: str
    name: str
    description: str
    quest_type: QuestType
    status: QuestStatus
    objectives: list[QuestObjective]
    rewards: dict[str, Any]
    start_time: float
    time_limit: int | None = None  # 分钟
    giver: str = ""  # 任务发布者
    location: str = ""  # 任务地点

    def to_dict(self) -> dict:
        return {
            "quest_id": self.quest_id,
            "name": self.name,
            "description": self.description,
            "quest_type": self.quest_type.value,
            "status": self.status.value,
            "objectives": [obj.to_dict() for obj in self.objectives],
            "rewards": self.rewards,
            "start_time": self.start_time,
            "time_limit": self.time_limit,
            "giver": self.giver,
            "location": self.location,
        }

    @staticmethod
    def from_dict(data: dict) -> "ActiveQuest":
        return ActiveQuest(
            quest_id=data.get("quest_id", ""),
            name=data.get("name", ""),
            description=data.get("description", ""),
            quest_type=QuestType(data.get("quest_type", "SIDE")),
            status=QuestStatus(data.get("status", "NOT_STARTED")),
            objectives=[QuestObjective.from_dict(obj) for obj in data.get("objectives", [])],
            rewards=data.get("rewards", {}),
            start_time=data.get("start_time", time.time()),
            time_limit=data.get("time_limit"),
            giver=data.get("giver", ""),
            location=data.get("location", ""),
        )

    def is_expired(self) -> bool:
        """检查任务是否超时"""
        if not self.time_limit:
            return False
        elapsed = (time.time() - self.start_time) / 60
        return elapsed > self.time_limit

    def check_completion(self) -> bool:
        """检查是否完成所有目标"""
        return all(obj.completed for obj in self.objectives)

    def get_progress_text(self) -> str:
        """获取进度文本"""
        lines = [f"【{self.name}】{self.quest_type.value}"]
        lines.append(self.description)
        lines.append("")
        lines.append("目标：")
        for obj in self.objectives:
            status = "✓" if obj.completed else "○"
            if obj.amount > 1:
                lines.append(f"  {status} {obj.description} ({obj.current}/{obj.amount})")
            else:
                lines.append(f"  {status} {obj.description}")
        return "\n".join(lines)


class QuestManager:
    """任务管理器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.all_quests: dict[str, dict] = {}
        self._load_quests()

    def _load_quests(self):
        """加载所有任务配置"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        quests = loader.get_all_quests()
        for quest_data in quests:
            quest_id = quest_data.get("id")
            if quest_id:
                self.all_quests[quest_id] = quest_data

    def get_available_quests(self, player, npc_id: str = None, location: str = None) -> list[dict]:
        """获取可接取的任务"""
        available = []

        for quest_id, quest_data in self.all_quests.items():
            # 检查是否已完成
            if quest_id in player.completed_quests:
                continue

            # 检查是否已接取
            if any(q.quest_id == quest_id for q in player.active_quests):
                continue

            # 检查等级要求
            level_req = quest_data.get("level_requirement", 1)
            if hasattr(player, "level") and player.level < level_req:
                continue

            # 检查前置任务
            prerequisites = quest_data.get("prerequisites", [])
            if prerequisites and not all(p in player.completed_quests for p in prerequisites):
                continue

            # 检查NPC发布者
            if npc_id:
                # 简化处理，实际应该检查任务是否与NPC关联
                pass

            available.append(quest_data)

        return available

    def start_quest(self, player, quest_id: str, giver: str = "") -> str:
        """接取任务"""
        # 检查任务是否存在
        if quest_id not in self.all_quests:
            return "任务不存在。"

        # 检查是否已接取
        if any(q.quest_id == quest_id for q in player.active_quests):
            return "你已经接取了这个任务。"

        # 检查是否已完成
        if quest_id in player.completed_quests:
            return "你已经完成过这个任务了。"

        quest_data = self.all_quests[quest_id]

        # 检查等级
        level_req = quest_data.get("level_requirement", 1)
        if hasattr(player, "level") and player.level < level_req:
            return f"等级不足，需要等级 {level_req}。"

        # 检查前置任务
        prerequisites = quest_data.get("prerequisites", [])
        if prerequisites and not all(p in player.completed_quests for p in prerequisites):
            return "你还有前置任务未完成。"

        # 创建任务目标
        objectives = []
        for obj_data in quest_data.get("objectives", []):
            obj = QuestObjective(
                type=obj_data.get("type", ""),
                description=obj_data.get("description", ""),
                target=obj_data.get("target", ""),
                amount=obj_data.get("amount", 1),
                current=0,
                completed=False,
                location=obj_data.get("location", ""),
            )
            objectives.append(obj)

        # 创建进行中的任务
        quest_type_str = quest_data.get("type", "SIDE")
        try:
            quest_type = QuestType(quest_type_str.upper())
        except (ValueError, KeyError):
            quest_type = QuestType.SIDE

        active_quest = ActiveQuest(
            quest_id=quest_id,
            name=quest_data.get("name", "未知任务"),
            description=quest_data.get("description", ""),
            quest_type=quest_type,
            status=QuestStatus.ACTIVE,
            objectives=objectives,
            rewards=quest_data.get("rewards", {}),
            start_time=time.time(),
            time_limit=quest_data.get("time_limit_minutes"),
            giver=giver,
            location=quest_data.get("location", ""),
        )

        player.active_quests.append(active_quest)
        return f"接取任务：{active_quest.name}\n{active_quest.description}"

    def complete_quest(self, player, quest_id: str) -> str:
        """完成任务"""
        # 查找进行中的任务
        quest = None
        for q in player.active_quests:
            if q.quest_id == quest_id:
                quest = q
                break

        if not quest:
            return "你没有进行这个任务。"

        # 检查是否完成所有目标
        if not quest.check_completion():
            return "任务目标尚未完成。"

        # 发放奖励
        rewards_text = self._give_rewards(player, quest.rewards)

        # 移动到已完成
        player.active_quests.remove(quest)
        player.completed_quests.append(quest_id)

        return f"完成任务：{quest.name}\n{rewards_text}"

    def _give_rewards(self, player, rewards: dict[str, Any]) -> str:
        """发放奖励"""
        reward_texts = []

        # 经验
        if "exp" in rewards:
            exp = rewards["exp"]
            # 将经验值用于提升内功等级
            if hasattr(player, "internal_level") and player.internal_level < 100:
                # 每100点经验可以提升1级内功
                level_gain = exp // 100
                if level_gain > 0:
                    player.internal_level = min(100, player.internal_level + level_gain)
                    reward_texts.append(f"获得 {exp} 点经验，内功提升至 Lv.{player.internal_level}")
                else:
                    # 经验不足提升等级，用于武功熟练度
                    reward_texts.append(f"获得 {exp} 点经验")
            else:
                reward_texts.append(f"获得 {exp} 点经验")

        # 金钱
        if "money" in rewards:
            money = rewards["money"]
            if money != 0:
                new_money = player.money + money
                # 防止金钱为负数
                if new_money < 0:
                    player.money = 0
                    reward_texts.append(f"金钱清零（扣除 {-money} 两）")
                else:
                    player.money = new_money
                    if money > 0:
                        reward_texts.append(f"获得 {money} 两银子")
                    else:
                        reward_texts.append(f"扣除 {-money} 两银子")

        # 物品
        if "items" in rewards:
            for item_id in rewards["items"]:
                # 这里简化处理，实际应该加载物品数据
                reward_texts.append(f"获得物品：{item_id}")

        # 武功
        if "skills" in rewards:
            for skill_name in rewards["skills"]:
                if skill_name not in player.skills:
                    player.skills[skill_name] = 1
                    reward_texts.append(f"学会武功：{skill_name}")

        # 声望
        if "reputation" in rewards:
            for faction, amount in rewards["reputation"].items():
                if hasattr(player, "update_reputation"):
                    player.update_reputation(faction, amount)
                else:
                    # 兼容处理：直接修改reputation字典
                    if not hasattr(player, "reputation"):
                        player.reputation = {}
                    player.reputation[faction] = player.reputation.get(faction, 0) + amount
                reward_texts.append(f"{faction} 声望 {amount:+d}")

        # 称号
        if "title" in rewards:
            player.title = rewards["title"]
            reward_texts.append(f"获得称号：{rewards['title']}")

        return "\n".join(reward_texts) if reward_texts else "没有获得奖励。"

    def update_quest_progress(
        self, player, objective_type: str, target: str = "", amount: int = 1, location: str = ""
    ) -> list[str]:
        """更新任务进度"""
        updates = []

        for quest in player.active_quests:
            updated = False
            for obj in quest.objectives:
                if obj.completed:
                    continue

                # 检查目标类型匹配
                if obj.type != objective_type:
                    continue

                # 检查目标匹配
                if obj.target and obj.target != target:
                    continue

                # 检查地点匹配
                if obj.location and obj.location != location:
                    continue

                # 更新进度
                obj.current = min(obj.amount, obj.current + amount)
                if obj.current >= obj.amount:
                    obj.completed = True
                    updates.append(f"任务「{quest.name}」目标完成：{obj.description}")
                else:
                    updates.append(
                        f"任务「{quest.name}」进度更新：{obj.description} ({obj.current}/{obj.amount})"
                    )
                updated = True

            # 检查任务是否完成
            if updated and quest.check_completion():
                updates.append(f"任务「{quest.name}」所有目标已完成，可以交任务了！")

        return updates

    def get_quest_log(self, player) -> str:
        """获取任务日志"""
        if not player.active_quests:
            return "你没有进行中的任务。"

        lines = ["【进行中的任务】\n"]
        for quest in player.active_quests:
            lines.append(quest.get_progress_text())
            if quest.time_limit:
                elapsed = (time.time() - quest.start_time) / 60
                remaining = quest.time_limit - elapsed
                if remaining > 0:
                    lines.append(f"剩余时间：{int(remaining)} 分钟")
                else:
                    lines.append("⚠️ 任务已超时！")
            lines.append("")

        return "\n".join(lines)

    def abandon_quest(self, player, quest_id: str) -> str:
        """放弃任务"""
        for quest in player.active_quests:
            if quest.quest_id == quest_id:
                player.active_quests.remove(quest)
                return f"已放弃任务：{quest.name}"
        return "你没有进行这个任务。"


# 全局任务管理器
_quest_manager: QuestManager | None = None


def get_quest_manager(data_path: str = "./data") -> QuestManager:
    """获取全局任务管理器"""
    global _quest_manager
    if _quest_manager is None:
        _quest_manager = QuestManager(data_path)
    return _quest_manager
