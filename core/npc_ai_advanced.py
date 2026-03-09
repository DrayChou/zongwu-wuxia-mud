# -*- coding: utf-8 -*-
"""
NPC高级AI行为系统
支持NPC之间互动、自主移动、任务发布、记忆影响行为
"""
import random
import time
from dataclasses import dataclass
from enum import Enum


class NPCBehaviorState(Enum):
    """NPC行为状态"""

    IDLE = "idle"  # 空闲
    MOVING = "moving"  # 移动中
    INTERACTING = "interacting"  # 互动中
    WORKING = "working"  # 工作中
    RESTING = "resting"  # 休息中
    SEEKING = "seeking"  # 寻找目标


@dataclass
class NPCRelationship:
    """NPC之间的关系"""

    target_npc: str
    value: int  # -100到100
    type: str = "neutral"  # friend, enemy, neutral, family


class NPCBehaviorManager:
    """NPC行为管理器"""

    def __init__(self, game_world):
        self.world = game_world
        self.npc_relationships: dict[str, dict[str, NPCRelationship]] = {}
        self.behavior_cooldowns: dict[str, float] = {}
        self.npc_conversations: list[dict] = []  # NPC间对话记录

    def update_npc_behavior(self, npc, delta_time: float = 1.0) -> str | None:
        """
        更新单个NPC的行为
        返回行为描述文本
        """
        # 检查冷却
        if not self._can_act(npc.id):
            return None

        self._set_cooldown(npc.id, random.randint(10, 30))

        # 决策权重
        weights = {
            "move": 0.3,
            "interact_npc": 0.2,
            "work": 0.2,
            "rest": 0.1,
            "talk_to_player": 0.1,
            "special": 0.1,
        }

        # 根据状态调整权重
        if npc.state.value in ["睡觉"]:
            return None

        if npc.hp < npc.max_hp * 0.3:
            weights["rest"] = 0.5
            weights["work"] = 0

        # 随机选择行为
        action = random.choices(list(weights.keys()), weights=list(weights.values()))[0]

        if action == "move":
            return self._try_move(npc)
        elif action == "interact_npc":
            return self._try_interact_with_npc(npc)
        elif action == "work":
            return self._try_work(npc)
        elif action == "rest":
            return self._try_rest(npc)
        elif action == "special":
            return self._try_special_action(npc)

        return None

    def _try_move(self, npc) -> str | None:
        """尝试移动"""
        # 获取当前位置
        current_loc = self.world.get_location(npc.current_location)
        if not current_loc or not current_loc.connections:
            return None

        # 选择目的地
        destinations = list(current_loc.connections.keys())
        if not destinations:
            return None

        # 根据日程选择目的地
        # 简化处理：随机选择
        destination_id = random.choice(destinations)
        destination = self.world.get_location(destination_id)

        if destination:
            # 执行移动
            npc.current_location = destination_id
            npc.state = npc.state.MOVING

            return f"{npc.name}朝{destination.name}方向去了。"

        return None

    def _try_interact_with_npc(self, npc) -> str | None:
        """尝试与其他NPC互动"""
        # 获取当前位置的其他NPC
        current_loc = self.world.get_location(npc.current_location)
        if not current_loc:
            return None

        other_npcs = [nid for nid in current_loc.npcs if nid != npc.id]

        if not other_npcs:
            return None

        # 选择目标
        target_id = random.choice(other_npcs)

        # 获取关系
        relation = self._get_relationship(npc.id, target_id)

        # 根据关系决定互动类型
        if relation.value > 30:
            # 友好互动
            interactions = [
                f"{npc.name}和{target_id}热情地打招呼。",
                f"{npc.name}与{target_id}闲聊了几句。",
                f"{npc.name}和{target_id}交换了最近江湖上的消息。",
            ]
        elif relation.value < -30:
            # 敌对互动
            interactions = [
                f"{npc.name}狠狠地瞪了{target_id}一眼。",
                f"{npc.name}和{target_id}之间气氛紧张。",
                f"{npc.name}冷哼一声，别过头去。",
            ]
        else:
            # 中立互动
            interactions = [
                f"{npc.name}向{target_id}点了点头。",
                f"{npc.name}看了{target_id}一眼。",
            ]

        # 记录对话
        self._record_npc_conversation(npc.id, target_id, "greeting")

        return random.choice(interactions)

    def _try_work(self, npc) -> str | None:
        """尝试工作"""
        if not npc.sect:
            return None

        # 根据门派和职位决定工作内容
        work_actions = {
            "掌门": [f"{npc.name}正在处理门派事务。"],
            "长老": [f"{npc.name}正在教导弟子武功。"],
            "弟子": [f"{npc.name}正在勤练武功。", f"{npc.name}正在打扫庭院。"],
        }

        position = getattr(npc, "position", "弟子")
        actions = work_actions.get(position, [f"{npc.name}正在忙碌。"])

        npc.state = npc.state.WORKING
        return random.choice(actions)

    def _try_rest(self, npc) -> str | None:
        """尝试休息"""
        if npc.hp >= npc.max_hp * 0.8:
            return None

        npc.hp = min(npc.max_hp, npc.hp + 10)
        npc.state = npc.state.RESTING

        return f"{npc.name}坐下休息了一会儿。"

    def _try_special_action(self, npc) -> str | None:
        """尝试特殊行为"""
        # 根据NPC特性决定
        if hasattr(npc, "personality"):
            from .npc import PersonalityTrait

            # 正义型NPC可能帮助弱者
            if npc.personality.get(PersonalityTrait.RIGHTEOUS, 50) > 70 and random.random() < 0.3:
                return f"{npc.name}帮助了一位需要帮助的路人。"

            # 社交型NPC可能组织聚会
            if npc.personality.get(PersonalityTrait.SOCIAL, 50) > 70 and random.random() < 0.2:
                return f"{npc.name}正在邀请大家参加聚会。"

        return None

    def _get_relationship(self, npc1_id: str, npc2_id: str) -> NPCRelationship:
        """获取两个NPC之间的关系"""
        if npc1_id not in self.npc_relationships:
            self.npc_relationships[npc1_id] = {}

        if npc2_id not in self.npc_relationships[npc1_id]:
            # 初始化随机关系
            base_value = random.randint(-20, 20)
            rel_type = "neutral"
            if base_value > 30:
                rel_type = "friend"
            elif base_value < -30:
                rel_type = "enemy"

            self.npc_relationships[npc1_id][npc2_id] = NPCRelationship(
                target_npc=npc2_id, value=base_value, type=rel_type
            )

        return self.npc_relationships[npc1_id][npc2_id]

    def update_relationship(self, npc1_id: str, npc2_id: str, delta: int):
        """更新NPC关系"""
        rel = self._get_relationship(npc1_id, npc2_id)
        rel.value = max(-100, min(100, rel.value + delta))

        # 更新关系类型
        if rel.value > 50:
            rel.type = "friend"
        elif rel.value < -50:
            rel.type = "enemy"
        else:
            rel.type = "neutral"

    def _can_act(self, npc_id: str) -> bool:
        """检查NPC是否可以行动"""
        if npc_id not in self.behavior_cooldowns:
            return True
        return time.time() > self.behavior_cooldowns[npc_id]

    def _set_cooldown(self, npc_id: str, seconds: int):
        """设置行动冷却"""
        self.behavior_cooldowns[npc_id] = time.time() + seconds

    def _record_npc_conversation(self, npc1_id: str, npc2_id: str, topic: str):
        """记录NPC间对话"""
        self.npc_conversations.append(
            {"npc1": npc1_id, "npc2": npc2_id, "topic": topic, "time": time.time()}
        )

        # 保持记录数量
        if len(self.npc_conversations) > 100:
            self.npc_conversations.pop(0)

    def get_npc_relationship_report(self, npc_id: str) -> str:
        """获取NPC关系报告"""
        if npc_id not in self.npc_relationships:
            return "该NPC还没有建立任何关系。"

        relations = self.npc_relationships[npc_id]

        lines = ["【NPC关系】"]

        # 分类显示
        friends = [(tid, r) for tid, r in relations.items() if r.type == "friend"]
        enemies = [(tid, r) for tid, r in relations.items() if r.type == "enemy"]
        # neutral列表暂不使用，仅用于分类统计

        if friends:
            lines.append("\n好友:")
            for tid, r in friends[:5]:
                lines.append(f"  {tid}: {r.value}")

        if enemies:
            lines.append("\n敌对:")
            for tid, r in enemies[:5]:
                lines.append(f"  {tid}: {r.value}")

        return "\n".join(lines)


class NPCQuestManager:
    """NPC任务发布管理器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.npc_quests: dict[str, list[str]] = {}  # NPCID: [quest_ids]

    def can_give_quest(self, npc, player) -> str | None:
        """
        检查NPC是否可以给玩家发布任务
        返回任务ID，如果没有则返回None
        """
        from .quest import get_quest_manager

        quest_manager = get_quest_manager()

        # 获取该NPC相关的可接任务
        available = quest_manager.get_available_quests(player)

        # 筛选与当前NPC相关的任务
        # 简化处理：根据NPC的职位和地点匹配
        npc_related = []
        for quest in available:
            # 检查任务是否由该NPC发布
            if quest.get("giver") == npc.id or quest.get("location") == npc.current_location:
                npc_related.append(quest)

        if npc_related:
            return random.choice(npc_related)["id"]

        return None

    def give_quest(self, npc, player, quest_id: str) -> str:
        """NPC给玩家发布任务"""
        from .quest import get_quest_manager

        quest_manager = get_quest_manager()

        result = quest_manager.start_quest(player, quest_id, npc.name)

        # 记录NPC发布了任务
        if npc.id not in self.npc_quests:
            self.npc_quests[npc.id] = []
        self.npc_quests[npc.id].append(
            {"quest_id": quest_id, "player": player.name, "time": time.time()}
        )

        return result
