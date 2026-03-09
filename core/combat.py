# -*- coding: utf-8 -*-
"""
战斗系统
支持回合制战斗、武功使用、战斗AI
"""
import random
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

# ===== 战斗配置常量 =====
CRITICAL_CHANCE = 0.15  # 暴击率 15%
CRITICAL_MULTIPLIER = 1.5  # 暴击伤害倍率
SKILL_MASTERY_CHANCE = 0.3  # 武功熟练度提升概率
DAMAGE_VARIANCE = (0.8, 1.2)  # 伤害浮动范围


class CombatState(Enum):
    """战斗状态"""

    PREPARING = "准备中"
    ONGOING = "进行中"
    PLAYER_WON = "玩家胜利"
    PLAYER_LOST = "玩家失败"
    ESCAPED = "逃脱"


class CombatAction(Enum):
    """战斗行动"""

    ATTACK = "普通攻击"
    SKILL = "使用武功"
    DEFEND = "防御"
    DODGE = "闪避"
    ITEM = "使用物品"
    ESCAPE = "逃跑"


@dataclass
class CombatLog:
    """战斗日志条目"""

    timestamp: float
    actor: str
    action: str
    result: str
    damage: int = 0
    is_critical: bool = False


@dataclass
class CombatInstance:
    """战斗实例"""

    player: Any
    enemy: Any
    state: CombatState = CombatState.PREPARING
    current_turn: int = 0
    logs: list[CombatLog] = field(default_factory=list)
    player_action: CombatAction | None = None
    enemy_action: CombatAction | None = None
    turn_start_time: float = field(default_factory=time.time)

    def __post_init__(self):
        """初始化战斗"""
        self.state = CombatState.ONGOING
        self._add_log("系统", "战斗开始", f"{self.player.name} 对阵 {self.enemy.name}")

    def _add_log(
        self, actor: str, action: str, result: str, damage: int = 0, is_critical: bool = False
    ):
        """添加战斗日志"""
        self.logs.append(
            CombatLog(
                timestamp=time.time(),
                actor=actor,
                action=action,
                result=result,
                damage=damage,
                is_critical=is_critical,
            )
        )

    def player_turn(self, action: CombatAction, **kwargs) -> str:
        """玩家回合"""
        if self.state != CombatState.ONGOING:
            return "战斗已结束。"

        self.player_action = action
        result = ""

        if action == CombatAction.ATTACK:
            result = self._player_attack()
        elif action == CombatAction.SKILL:
            skill_name = kwargs.get("skill_name")
            result = self._player_use_skill(skill_name)
        elif action == CombatAction.DEFEND:
            result = self._player_defend()
        elif action == CombatAction.ESCAPE:
            result = self._player_escape()
        elif action == CombatAction.ITEM:
            item_name = kwargs.get("item_name")
            result = self._player_use_item(item_name)

        # 检查敌人是否被击败
        if hasattr(self.enemy, "hp") and self.enemy.hp <= 0:
            self.state = CombatState.PLAYER_WON
            self._add_log("系统", "战斗结束", f"{self.enemy.name} 被击败了！")
            return result + "\n" + self._get_victory_rewards()

        # 敌人回合
        enemy_result = self._enemy_turn()

        # 处理回合结束时的状态效果
        status_result = self._process_status_effects()

        # 检查玩家是否被击败
        if self.player.hp <= 0:
            self.state = CombatState.PLAYER_LOST
            self._add_log("系统", "战斗结束", f"{self.player.name} 倒下了...")
            return result + "\n" + enemy_result + "\n" + status_result + "\n你战败了！"

        self.current_turn += 1
        return result + "\n" + enemy_result + "\n" + status_result

    def _process_status_effects(self) -> str:
        """处理回合结束时的状态效果"""
        results = []

        # 处理玩家状态效果
        if hasattr(self.player, "status_effects") and self.player.status_effects:
            effects_to_remove = []
            for effect in self.player.status_effects:
                if effect == "bleeding":
                    bleed_damage = 5
                    self.player.hp = max(0, self.player.hp - bleed_damage)
                    results.append(f"你流血了，损失{bleed_damage}点气血！")
                elif effect == "poisoned":
                    poison_damage = 3
                    self.player.hp = max(0, self.player.hp - poison_damage)
                    results.append(f"毒素发作，损失{poison_damage}点气血！")
                elif effect == "stunned":
                    results.append("你从眩晕中恢复。")
                    effects_to_remove.append(effect)

            # 移除眩晕效果（持续1回合）
            for effect in effects_to_remove:
                self.player.status_effects.remove(effect)

        # 处理敌人状态效果
        if hasattr(self.enemy, "status_effects") and self.enemy.status_effects:
            effects_to_remove = []
            for effect in self.enemy.status_effects:
                if effect == "bleeding":
                    bleed_damage = 5
                    if hasattr(self.enemy, "hp"):
                        self.enemy.hp = max(0, self.enemy.hp - bleed_damage)
                    results.append(f"{self.enemy.name}流血了，损失{bleed_damage}点气血！")
                elif effect == "poisoned":
                    poison_damage = 3
                    if hasattr(self.enemy, "hp"):
                        self.enemy.hp = max(0, self.enemy.hp - poison_damage)
                    results.append(f"{self.enemy.name}毒素发作！")
                elif effect == "stunned":
                    effects_to_remove.append(effect)

            for effect in effects_to_remove:
                self.enemy.status_effects.remove(effect)

        return "\n".join(results) if results else ""

    def _player_attack(self) -> str:
        """玩家普通攻击"""
        # 计算伤害
        attack_power = self.player.get_attack_power()
        defense = getattr(self.enemy, "defense", 50)
        damage = max(1, int(attack_power - defense * 0.5))

        # 暴击判定
        is_critical = random.random() < 0.1
        if is_critical:
            damage = int(damage * 1.5)

        # 造成伤害
        if hasattr(self.enemy, "hp"):
            self.enemy.hp -= damage

        result = f"你对{self.enemy.name}发动攻击，造成{damage}点伤害"
        if is_critical:
            result += "（暴击！）"

        self._add_log(self.player.name, "普通攻击", f"造成{damage}点伤害", damage, is_critical)
        return result

    def _player_use_skill(self, skill_name: str) -> str:
        """玩家使用武功"""
        if not skill_name or skill_name not in self.player.skills:
            return f"你不会「{skill_name}」。"

        skill_level = self.player.skills[skill_name]

        # 检查内力
        mp_cost = max(5, skill_level // 5)
        if self.player.mp < mp_cost:
            return f"内力不足，需要{mp_cost}点内力。"

        self.player.mp -= mp_cost

        # 获取特效处理器
        effect_processor = get_effect_processor()

        # 计算基础伤害
        base_damage = self.player.get_attack_power()
        skill_bonus = skill_level * 2
        base_damage = int((base_damage + skill_bonus) * random.uniform(*DAMAGE_VARIANCE))

        # 应用伤害特效
        damage, effect_descs, is_critical = effect_processor.apply_damage_effects(
            skill_name, base_damage, self.player, self.enemy
        )

        # 造成伤害
        if hasattr(self.enemy, "hp"):
            self.enemy.hp -= damage

        result = f"你施展「{skill_name}」，对{self.enemy.name}造成{damage}点伤害"
        if is_critical:
            result += "（暴击！）"
        if effect_descs:
            result += f" [{', '.join(effect_descs)}]"

        self._add_log(
            self.player.name, f"武功「{skill_name}」", f"造成{damage}点伤害", damage, is_critical
        )

        # 应用命中后特效
        hit_effects = effect_processor.apply_hit_effects(
            skill_name, self.player, self.enemy, damage
        )
        if hit_effects:
            result += "\n" + "\n".join(hit_effects)

        # 检查连击
        if effect_processor.check_combo(skill_name):
            combo_damage = int(damage * 0.5)
            if hasattr(self.enemy, "hp"):
                self.enemy.hp -= combo_damage
            result += f"\n连击！追加{combo_damage}点伤害！"

        # 武功熟练度提升
        if random.random() < SKILL_MASTERY_CHANCE:
            self.player.skills[skill_name] = min(100, skill_level + 1)
            result += f"\n「{skill_name}」熟练度略微提升。"

        return result

    def _player_defend(self) -> str:
        """玩家防御"""
        self._add_log(self.player.name, "防御", "采取防御姿态")
        return "你采取防御姿态，受到的伤害降低。"

    def _player_escape(self) -> str:
        """玩家逃跑"""
        # 逃跑成功率基于敏捷差
        player_agility = self.player.agility
        enemy_agility = getattr(self.enemy, "agility", 50)
        escape_chance = 0.5 + (player_agility - enemy_agility) / 200
        escape_chance = max(0.1, min(0.9, escape_chance))

        if random.random() < escape_chance:
            self.state = CombatState.ESCAPED
            self._add_log(self.player.name, "逃跑", "成功逃脱！")
            return "你成功逃脱了战斗！"
        else:
            self._add_log(self.player.name, "逃跑", "逃跑失败！")
            return "你试图逃跑，但被拦住了！"

    def _player_use_item(self, item_name: str) -> str:
        """玩家使用物品"""
        # 查找物品
        item = None
        for inv_item in self.player.inventory:
            if inv_item.get("name") == item_name:
                item = inv_item
                break

        if not item:
            return f"你没有{item_name}。"

        # 使用物品效果
        item_type = item.get("type", "")
        result = f"你使用了{item_name}。"

        if item_type == "consumable":
            effects = item.get("effects", {})
            if "heal_hp" in effects:
                heal = effects["heal_hp"]
                self.player.hp = min(self.player.max_hp, self.player.hp + heal)
                result += f"\n恢复了{heal}点气血。"
            if "heal_mp" in effects:
                heal = effects["heal_mp"]
                self.player.mp = min(self.player.max_mp, self.player.mp + heal)
                result += f"\n恢复了{heal}点内力。"

            # 移除消耗品
            self.player.inventory.remove(item)

        self._add_log(self.player.name, "使用物品", f"使用了{item_name}")
        return result

    def _enemy_turn(self) -> str:
        """敌人回合 - 增强AI策略"""
        # 获取AI行为模式
        ai_behavior = getattr(self.enemy, "ai_behavior", "aggressive")

        # 计算血量比例
        enemy_hp_ratio = self.enemy.hp / self.enemy.max_hp if self.enemy.max_hp > 0 else 1.0
        player_hp_ratio = self.player.hp / self.player.max_hp if self.player.max_hp > 0 else 1.0

        # 检查是否有武功可用
        has_skills = hasattr(self.enemy, "skills") and self.enemy.skills

        # 根据AI行为模式决策
        if ai_behavior == "aggressive":
            # 激进型：优先使用武功攻击
            if has_skills and random.random() < 0.6:
                return self._enemy_use_skill()
            return self._enemy_attack()

        elif ai_behavior == "defensive":
            # 防守型：低血量时更可能防御
            if enemy_hp_ratio < 0.3 and random.random() < 0.5:
                return self._enemy_defend()
            if has_skills and random.random() < 0.4:
                return self._enemy_use_skill()
            return self._enemy_attack()

        elif ai_behavior == "coward":
            # 胆小型：低血量时尝试逃跑
            if enemy_hp_ratio < 0.3 and random.random() < 0.4:
                return self._enemy_try_escape()
            if enemy_hp_ratio < 0.5:
                return self._enemy_defend()
            return self._enemy_attack()

        elif ai_behavior == "berserk":
            # 狂暴型：低血量时攻击更猛烈
            if enemy_hp_ratio < 0.5:
                return self._enemy_berserk_attack()
            if has_skills and random.random() < 0.5:
                return self._enemy_use_skill()
            return self._enemy_attack()

        elif ai_behavior == "tactical":
            # 战术型：根据战场情况决策
            if player_hp_ratio < 0.3:
                # 玩家血量低，追击
                return self._enemy_attack()
            elif enemy_hp_ratio < 0.3:
                # 自己血量低，防御
                return self._enemy_defend()
            elif has_skills and random.random() < 0.5:
                return self._enemy_use_skill()
            return self._enemy_attack()

        # 默认行为
        if has_skills and random.random() < 0.3:
            return self._enemy_use_skill()
        return self._enemy_attack()

    def _enemy_defend(self) -> str:
        """敌人防御"""
        self.enemy_action = CombatAction.DEFEND
        self._add_log(self.enemy.name, "防御", "进入防御姿态")
        return f"{self.enemy.name}进入防御姿态，准备迎接你的攻击。"

    def _enemy_try_escape(self) -> str:
        """敌人尝试逃跑"""
        self.enemy_action = CombatAction.ESCAPE
        escape_chance = 0.3

        if random.random() < escape_chance:
            self.state = CombatState.ESCAPED
            return f"{self.enemy.name}转身逃跑，消失在远方！"

        self._add_log(self.enemy.name, "逃跑", "逃跑失败")
        return f"{self.enemy.name}试图逃跑，但被你拦住了！"

    def _enemy_berserk_attack(self) -> str:
        """敌人狂暴攻击"""
        self.enemy_action = CombatAction.ATTACK

        # 计算伤害（狂暴状态下增加50%）
        enemy_strength = getattr(self.enemy, "strength", 50)
        attack_power = int(enemy_strength * 2 * 1.5)  # 狂暴加成
        defense = self.player.get_defense()

        if self.player_action == CombatAction.DEFEND:
            defense = int(defense * 1.5)

        damage = max(1, int(attack_power - defense * 0.5))

        # 闪避判定
        dodge_chance = self.player.get_dodge_chance()
        if random.random() < dodge_chance / 100:
            return f"{self.enemy.name}疯狂攻击，但你成功闪避！"

        self.player.hp -= damage
        self._add_log(self.enemy.name, "狂暴攻击", f"造成{damage}点伤害", damage)
        return f"{self.enemy.name}陷入狂暴！对你造成{damage}点伤害！"

    def _enemy_attack(self) -> str:
        """敌人普通攻击"""
        # 计算伤害
        enemy_strength = getattr(self.enemy, "strength", 50)
        attack_power = enemy_strength * 2
        defense = self.player.get_defense()

        # 如果玩家防御，伤害降低
        if self.player_action == CombatAction.DEFEND:
            defense *= 1.5

        damage = max(1, int(attack_power - defense * 0.5))

        # 闪避判定
        dodge_chance = self.player.get_dodge_chance()
        if self.player_action == CombatAction.DODGE:
            dodge_chance *= 2

        if random.random() < dodge_chance / 100:
            self._add_log(self.enemy.name, "普通攻击", f"被{self.player.name}闪避了！")
            return f"{self.enemy.name}发动攻击，但你成功闪避！"

        # 造成伤害
        self.player.hp -= damage

        self._add_log(self.enemy.name, "普通攻击", f"造成{damage}点伤害", damage)
        return f"{self.enemy.name}发动攻击，对你造成{damage}点伤害。"

    def _enemy_use_skill(self) -> str:
        """敌人使用武功"""
        if not hasattr(self.enemy, "skills") or not self.enemy.skills:
            return self._enemy_attack()

        skill_name = random.choice(list(self.enemy.skills.keys()))
        skill_level = self.enemy.skills[skill_name]

        # 计算伤害
        enemy_strength = getattr(self.enemy, "strength", 50)
        base_damage = enemy_strength * 2
        skill_bonus = skill_level * 2
        damage = int((base_damage + skill_bonus) * random.uniform(0.8, 1.2))

        # 玩家防御
        defense = self.player.get_defense()
        if self.player_action == CombatAction.DEFEND:
            defense *= 1.5
        damage = max(1, damage - int(defense * 0.3))

        self.player.hp -= damage

        self._add_log(self.enemy.name, f"武功「{skill_name}」", f"造成{damage}点伤害", damage)
        return f"{self.enemy.name}施展「{skill_name}」，对你造成{damage}点伤害。"

    def _get_victory_rewards(self) -> str:
        """获取胜利奖励"""
        rewards = []

        # 经验值
        enemy_level = getattr(self.enemy, "level", 10)
        exp_gain = enemy_level * 10 + random.randint(5, 15)

        # 这里简化处理，实际应该调用玩家的经验系统
        rewards.append(f"获得{exp_gain}点经验")

        # 掉落物品
        if hasattr(self.enemy, "drops"):
            for drop in self.enemy.drops:
                if random.random() < drop.get("chance", 0.3):
                    rewards.append(f"获得物品：{drop.get('item', '未知物品')}")

        # 增加击杀统计
        self.player.kill_count += 1

        return "战斗胜利！\n" + "\n".join(rewards)

    def get_status(self) -> str:
        """获取战斗状态"""
        lines = [
            f"【战斗】第{self.current_turn + 1}回合",
            "",
            f"{self.player.name}: HP {self.player.hp}/{self.player.max_hp} | MP {self.player.mp}/{self.player.max_mp}",
            f"{self.enemy.name}: HP {getattr(self.enemy, 'hp', '?')}/{getattr(self.enemy, 'max_hp', '?')}",
            "",
            "请选择行动：",
            "1. 普通攻击",
            "2. 使用武功",
            "3. 防御",
            "4. 使用物品",
            "5. 逃跑",
        ]
        return "\n".join(lines)

    def get_last_logs(self, count: int = 3) -> str:
        """获取最近日志"""
        recent_logs = self.logs[-count:] if len(self.logs) >= count else self.logs
        return "\n".join([f"[{log.actor}] {log.action}: {log.result}" for log in recent_logs])


class CombatManager:
    """战斗管理器"""

    def __init__(self):
        self.active_combats: dict[str, CombatInstance] = {}

    def start_combat(self, player, enemy) -> str:
        """开始战斗"""
        combat = CombatInstance(player, enemy)
        self.active_combats[player.name] = combat

        # 设置玩家状态
        from .player import PlayerState

        player.state = PlayerState.COMBAT

        return f"战斗开始！你对阵 {enemy.name}\n\n{combat.get_status()}"

    def get_combat(self, player_name: str) -> CombatInstance | None:
        """获取进行中的战斗"""
        return self.active_combats.get(player_name)

    def end_combat(self, player_name: str):
        """结束战斗"""
        if player_name in self.active_combats:
            del self.active_combats[player_name]

    def flee(self, player) -> str:
        """逃跑"""
        combat = self.get_combat(player.name)
        if not combat:
            return "你不在战斗中，无需逃跑。"

        result = combat.player_turn(CombatAction.ESCAPE)
        if combat.state == CombatState.ESCAPED:
            self.end_combat(player.name)
            from .player import PlayerState

            player.state = PlayerState.NORMAL
        return result

    def process_command(self, player, command: str, args: list[str]) -> str:
        """处理战斗命令"""
        combat = self.get_combat(player.name)
        if not combat:
            return "你不在战斗中。"

        if command in ["1", "attack", "a", "攻击"]:
            return combat.player_turn(CombatAction.ATTACK)
        elif command in ["2", "skill", "s", "武功"]:
            # 显示武功列表
            if not args:
                skills_list = "\n".join(
                    [f"  {name} Lv.{level}" for name, level in player.skills.items()]
                )
                return f"选择武功（输入 skill <武功名>）：\n{skills_list}"
            skill_name = args[0]
            return combat.player_turn(CombatAction.SKILL, skill_name=skill_name)
        elif command in ["3", "defend", "d", "防御"]:
            return combat.player_turn(CombatAction.DEFEND)
        elif command in ["4", "item", "i", "物品"]:
            if not args:
                # 显示可用物品
                items = [
                    item.get("name")
                    for item in player.inventory
                    if item.get("type") == "consumable"
                ]
                if not items:
                    return "你没有可用的消耗品。"
                return "选择物品（输入 item <物品名>）：\n" + "\n".join(
                    [f"  {item}" for item in items]
                )
            return combat.player_turn(CombatAction.ITEM, item_name=args[0])
        elif command in ["5", "escape", "e", "逃跑"]:
            result = combat.player_turn(CombatAction.ESCAPE)
            if combat.state == CombatState.ESCAPED:
                self.end_combat(player.name)
                from .player import PlayerState

                player.state = PlayerState.NORMAL
            return result
        elif command == "status":
            return combat.get_status()
        elif command == "log":
            return combat.get_last_logs(5)

        return f"未知的战斗命令：{command}。输入 1-5 选择行动，或输入 status 查看状态。"


# ===== 武功特效处理器 =====


class SkillEffectProcessor:
    """武功特效处理器 - 支持默认特效生成"""

    # 默认特效映射（按武功类型）
    DEFAULT_EFFECTS_BY_TYPE = {
        # 内功类
        "neigong": {"mp_bonus": 40, "mp_regen": 10, "hp_regen": 5},
        "内功": {"mp_bonus": 40, "mp_regen": 10, "hp_regen": 5},
        # 剑法类
        "jianfa": {"accuracy_bonus": 25, "crit_chance": 0.15, "combo_chance": 0.1},
        "剑法": {"accuracy_bonus": 25, "crit_chance": 0.15, "combo_chance": 0.1},
        # 刀法类
        "daofa": {"damage_bonus": 25, "crit_chance": 0.2},
        "刀法": {"damage_bonus": 25, "crit_chance": 0.2},
        # 拳掌类
        "quanzhang": {"damage_bonus": 20, "combo_chance": 0.15},
        "zhangfa": {"damage_bonus": 18, "stun_chance": 0.1},
        "掌法": {"damage_bonus": 20, "combo_chance": 0.15, "stun_chance": 0.1},
        "拳法": {"damage_bonus": 18, "combo_chance": 0.2},
        # 轻功类
        "qinggong": {"dodge_bonus": 25, "speed_bonus": 20},
        "轻功": {"dodge_bonus": 25, "speed_bonus": 20},
        # 指爪类
        "zhao": {"accuracy_bonus": 25, "stun_chance": 0.12},
        "指法": {"accuracy_bonus": 30, "stun_chance": 0.15, "crit_chance": 0.1},
        "爪法": {"damage_bonus": 20, "bleed_chance": 0.2},
        # 奇门/特殊
        "qimen": {"counter_chance": 0.2},
        "奇门": {"counter_chance": 0.2},
        "特殊": {"combo_chance": 0.2, "stun_chance": 0.1},
        # 暗器类
        "anqi": {"accuracy_bonus": 40, "crit_chance": 0.3, "speed_bonus": 15},
        "暗器": {"accuracy_bonus": 40, "crit_chance": 0.3, "speed_bonus": 15},
        # 防御类
        "防御": {"defense_bonus": 30},
        # 腿法/棍法
        "腿法": {"damage_bonus": 18, "combo_chance": 0.2, "stun_chance": 0.1},
        "棍法": {"damage_bonus": 22, "accuracy_bonus": 15, "stun_chance": 0.15},
        # 医术
        "yishu": {"heal_bonus": 50},
        "医术": {"heal_bonus": 50},
        # 杖法
        "杖法": {"damage_bonus": 20, "stun_chance": 0.15},
        # 鞭法
        "鞭法": {"damage_bonus": 15, "accuracy_bonus": 20, "bleed_chance": 0.15},
    }

    # 高阶武功加成 (power >= 90)
    HIGH_LEVEL_BONUS = {
        "neigong": {"mp_bonus": 30, "defense_bonus": 15},
        "内功": {"mp_bonus": 30, "defense_bonus": 15},
        "jianfa": {"accuracy_bonus": 15, "counter_chance": 0.15},
        "剑法": {"accuracy_bonus": 15, "counter_chance": 0.15},
        "daofa": {"damage_bonus": 20},
        "刀法": {"damage_bonus": 20},
        "quanzhang": {"damage_bonus": 20, "combo_chance": 0.15},
        "zhangfa": {"damage_bonus": 20},
        "掌法": {"damage_bonus": 20, "combo_chance": 0.15},
        "拳法": {"damage_bonus": 15, "combo_chance": 0.2},
        "qinggong": {"dodge_bonus": 20, "counter_chance": 0.1},
        "轻功": {"dodge_bonus": 20, "counter_chance": 0.1},
        "指法": {"accuracy_bonus": 15},
        "爪法": {"damage_bonus": 15},
        "qimen": {"counter_chance": 0.15},
        "奇门": {"counter_chance": 0.15},
        "anqi": {"crit_chance": 0.1},
        "暗器": {"crit_chance": 0.1},
    }

    # 门派特效加成
    SECT_BONUS = {
        "少林": {"defense_bonus": 10},
        "武当": {"counter_chance": 0.1, "mp_regen": 5},
        "峨眉": {"accuracy_bonus": 10},
        "丐帮": {"damage_bonus": 15, "combo_chance": 0.1},
        "逍遥派": {"mp_absorb": 0.1, "dodge_bonus": 10},
        "明教": {"damage_bonus": 15, "crit_chance": 0.05},
        "桃花岛": {"accuracy_bonus": 15},
        "古墓派": {"speed_bonus": 15, "dodge_bonus": 10},
        "全真教": {"mp_bonus": 20, "defense_bonus": 10},
        "大理": {"accuracy_bonus": 20, "stun_chance": 0.1},
        "姑苏慕容": {"counter_chance": 0.15},
        "密宗": {"damage_bonus": 20},
        "血刀门": {"damage_bonus": 25, "hp_absorb": 0.1},
        "阴癸派": {"mp_absorb": 0.2, "damage_bonus": 10},
        "灵鹫宫": {"dodge_bonus": 15, "mp_bonus": 25},
        "日月神教": {"speed_bonus": 20, "crit_chance": 0.1},
    }

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self._skill_effects_cache: dict[str, dict[str, Any]] = {}
        self._load_skill_effects()

    def _generate_default_effects(self, skill: dict[str, Any]) -> dict[str, Any]:
        """根据武功类型和属性生成默认特效"""
        effects = {}
        skill_type = skill.get("type", "qimen")
        power = skill.get("power", 70)
        sect = skill.get("sect", skill.get("source", ""))

        # 获取基础类型特效
        base_effects = self.DEFAULT_EFFECTS_BY_TYPE.get(skill_type, {"damage_bonus": 15})
        effects.update(base_effects)

        # 高阶武功额外加成 (power >= 90)
        if power >= 90:
            high_level_effects = self.HIGH_LEVEL_BONUS.get(skill_type, {})
            for key, value in high_level_effects.items():
                if key in effects and isinstance(value, (int, float)):
                    effects[key] = effects.get(key, 0) + value
                else:
                    effects[key] = value

        # 门派加成
        if sect and sect in self.SECT_BONUS:
            sect_effects = self.SECT_BONUS[sect]
            for key, value in sect_effects.items():
                if key in effects and isinstance(value, (int, float)):
                    effects[key] = effects.get(key, 0) + value
                else:
                    effects[key] = value

        return effects

    def _load_skill_effects(self):
        """加载武功特效数据，自动为无效特效生成默认值"""
        import json
        from pathlib import Path

        skills_files = [
            Path(self.data_path) / "skills" / "skills.json",
            Path(self.data_path) / "skills" / "extended_skills.json",
            Path(self.data_path) / "skills" / "more_skills.json",
        ]

        for skills_file in skills_files:
            if skills_file.exists():
                try:
                    with open(skills_file, encoding="utf-8") as f:
                        data = json.load(f)
                        for skill in data.get("skills", []):
                            skill_id = skill.get("id")
                            skill_name = skill.get("name")
                            effects = skill.get("effects", {})

                            # 处理无效特效：字符串或空对象 -> 生成默认特效
                            if isinstance(effects, str) or not effects:
                                effects = self._generate_default_effects(skill)

                            if skill_id:
                                self._skill_effects_cache[skill_id] = effects
                            if skill_name:
                                self._skill_effects_cache[skill_name] = effects

                except Exception:
                    pass  # 忽略加载错误

    def get_skill_effects(self, skill_name: str) -> dict[str, Any]:
        """获取武功特效"""
        return self._skill_effects_cache.get(skill_name, {"damage_bonus": 10})

    def apply_damage_effects(
        self, skill_name: str, base_damage: int, attacker, defender
    ) -> tuple[int, list[str], bool]:
        """应用伤害类特效，返回 (最终伤害, 特效描述, 是否暴击)"""
        effects = self.get_skill_effects(skill_name)
        final_damage = base_damage
        descriptions = []
        is_critical = False

        # 伤害加成
        if "damage_bonus" in effects:
            bonus = effects["damage_bonus"]
            final_damage += bonus
            descriptions.append(f"伤害+{bonus}")

        # 护甲穿透（减少防御效果）
        penetration = effects.get("armor_penetration", 0)
        if penetration > 0 and hasattr(defender, "defense_reduction"):
            defender.defense_reduction = penetration
            descriptions.append(f"穿透{penetration}%")

        # 火焰伤害
        if "fire_damage" in effects:
            fire_dmg = effects["fire_damage"]
            final_damage += fire_dmg
            descriptions.append(f"火焰+{fire_dmg}")

        # 暴击率（武功自定义或默认）
        crit_chance = effects.get("crit_chance", CRITICAL_CHANCE)
        is_critical = random.random() < crit_chance
        if is_critical:
            final_damage = int(final_damage * CRITICAL_MULTIPLIER)

        return final_damage, descriptions, is_critical

    def apply_hit_effects(
        self, skill_name: str, attacker, defender, damage_dealt: int
    ) -> list[str]:
        """应用命中后特效，返回特效描述列表"""
        effects = self.get_skill_effects(skill_name)
        descriptions = []

        # 内力吸收
        if "mp_absorb" in effects:
            absorb_rate = effects["mp_absorb"]
            absorbed = int(damage_dealt * absorb_rate)
            if hasattr(attacker, "mp") and hasattr(attacker, "max_mp"):
                actual = min(absorbed, attacker.max_mp - attacker.mp)
                attacker.mp += actual
                if hasattr(defender, "mp"):
                    defender.mp = max(0, defender.mp - actual)
                if actual > 0:
                    descriptions.append(f"吸取了{actual}点内力")

        # 气血吸收
        if "hp_absorb" in effects:
            absorb_rate = effects["hp_absorb"]
            absorbed = int(damage_dealt * absorb_rate)
            if hasattr(attacker, "hp") and hasattr(attacker, "max_hp"):
                actual = min(absorbed, attacker.max_hp - attacker.hp)
                attacker.hp += actual
                if actual > 0:
                    descriptions.append(f"吸取了{actual}点气血")

        # 眩晕效果
        if "stun_chance" in effects and random.random() < effects["stun_chance"]:
            if hasattr(defender, "status_effects"):
                defender.status_effects.append("stunned")
            descriptions.append(f"{getattr(defender, 'name', '对手')}被定住了！")

        # 流血效果  # noqa: SIM102
        if "bleed_chance" in effects and random.random() < effects["bleed_chance"]:
            if hasattr(defender, "status_effects"):
                defender.status_effects.append("bleeding")
            descriptions.append(f"{getattr(defender, 'name', '对手')}开始流血！")

        # 中毒效果
        if ("poison_chance" in effects and random.random() < effects["poison_chance"]
                and hasattr(defender, "status_effects") and not self.check_poison_immunity(defender)):
            defender.status_effects.append("poisoned")
            descriptions.append(f"{getattr(defender, 'name', '对手')}中毒了！")

        return descriptions

    def get_defense_bonus(self, skill_name: str) -> int:
        """获取防御加成"""
        effects = self.get_skill_effects(skill_name)
        return effects.get("defense_bonus", 0)

    def get_dodge_bonus(self, skill_name: str) -> int:
        """获取闪避加成"""
        effects = self.get_skill_effects(skill_name)
        return effects.get("dodge_bonus", 0)

    def get_armor_penetration(self, skill_name: str) -> int:
        """获取护甲穿透"""
        effects = self.get_skill_effects(skill_name)
        return effects.get("armor_penetration", 0)

    def check_counter(self, skill_name: str) -> bool:
        """检查是否触发反击"""
        effects = self.get_skill_effects(skill_name)
        return random.random() < effects.get("counter_chance", 0)

    def check_reflect(self, skill_name: str) -> tuple[bool, float]:
        """检查是否触发伤害反弹，返回 (是否触发, 反弹比例)"""
        effects = self.get_skill_effects(skill_name)
        reflect_chance = effects.get("reflect_chance", 0)
        if random.random() < reflect_chance:
            return True, effects.get("reflect_ratio", 0.5)
        return False, 0

    def check_poison_immunity(self, character) -> bool:
        """检查角色是否有毒免疫"""
        if not hasattr(character, "skills"):
            return False
        for skill_name in character.skills:
            effects = self.get_skill_effects(skill_name)
            if effects.get("poison_immunity", False):
                return True
        return False

    def check_combo(self, skill_name: str) -> bool:
        """检查是否触发连击"""
        effects = self.get_skill_effects(skill_name)
        return random.random() < effects.get("combo_chance", 0)


# 全局特效处理器
_effect_processor: SkillEffectProcessor | None = None
_effect_processor_lock = threading.Lock()


def get_effect_processor(data_path: str = "./data") -> SkillEffectProcessor:
    """获取全局特效处理器（线程安全）"""
    global _effect_processor
    if _effect_processor is None:
        with _effect_processor_lock:
            if _effect_processor is None:
                _effect_processor = SkillEffectProcessor(data_path)
    return _effect_processor


# 全局战斗管理器
_combat_manager: CombatManager | None = None
_combat_manager_lock = threading.Lock()


def get_combat_manager() -> CombatManager:
    """获取全局战斗管理器（线程安全）"""
    global _combat_manager
    if _combat_manager is None:
        with _combat_manager_lock:
            if _combat_manager is None:
                _combat_manager = CombatManager()
    return _combat_manager
