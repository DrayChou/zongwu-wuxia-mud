# -*- coding: utf-8 -*-
"""
玩家系统
"""
import random
from dataclasses import dataclass, field
from enum import Enum


class PlayerState(Enum):
    """玩家状态"""

    NORMAL = "正常"
    COMBAT = "战斗中"
    RESTING = "休息中"
    MEDITATING = "打坐中"
    TRAVELING = "旅行中"
    DEAD = "死亡"


@dataclass
class Player:
    """玩家类"""

    name: str
    gender: str = "男"
    age: int = 18

    # 基础属性 (1-100)
    strength: int = 50  # 力量 - 影响攻击力
    agility: int = 50  # 敏捷 - 影响闪避
    constitution: int = 50  # 体质 - 影响气血上限
    intelligence: int = 50  # 悟性 - 影响学习速度
    charm: int = 50  # 魅力 - 影响社交
    luck: int = 50  # 福缘 - 影响随机事件

    # 生命值
    hp: int = 100
    max_hp: int = 100
    mp: int = 100  # 内力
    max_mp: int = 100
    stamina: int = 100  # 体力
    max_stamina: int = 100
    hunger: int = 100  # 饥饿度
    max_hunger: int = 100

    # 状态
    state: PlayerState = PlayerState.NORMAL
    location: str = "qixiazhen"  # 当前位置（使用地点ID）
    level: int = 1  # 玩家等级

    # 武功系统
    skills: dict[str, int] = field(default_factory=dict)  # 武功: 等级
    internal_skill: str = "基础内功"
    internal_level: int = 1
    equipped_weapon: str | None = None
    equipped_armor: str | None = None

    # 生活技能
    medical: int = 0  # 医术
    poison: int = 0  # 毒术
    forging: int = 0  # 锻造
    cooking: int = 0  # 烹饪
    fishing: int = 0  # 钓鱼
    mining: int = 0  # 挖矿

    # 背包
    inventory: list[dict] = field(default_factory=list)
    money: int = 100  # 银两

    # 声望系统
    reputation: dict[str, int] = field(default_factory=dict)  # 势力: 声望值
    fame: int = 0  # 江湖名声
    infamy: int = 0  # 恶名

    # 身份
    sect: str = ""  # 所属门派
    sect_position: str = ""  # 门派职位
    title: str = "江湖小虾米"  # 称号

    # 任务
    active_quests: list[dict] = field(default_factory=list)
    completed_quests: list[str] = field(default_factory=list)

    # 社交
    friends: set[str] = field(default_factory=set)
    enemies: set[str] = field(default_factory=set)
    master: str | None = None  # 师父
    apprentices: list[str] = field(default_factory=list)  # 徒弟

    # 统计数据
    kill_count: int = 0
    death_count: int = 0
    total_play_time: int = 0  # 分钟

    def __post_init__(self):
        """初始化"""
        if not self.skills:
            self.skills = {"基础拳脚": 10, "基础轻功": 10}
        if not self.reputation:
            self.reputation = {
                "大明": 0,
                "大宋": 0,
                "大隋": 0,
                "蒙元": 0,
                "西夏": 0,
                "吐蕃": 0,
                "大理": 0,
                "大辽": 0,
                "大金": 0,
            }

    def get_attribute_bonus(self, attr: str) -> int:
        """获取属性加成"""
        base = getattr(self, attr, 50)
        # 可以根据装备、状态等添加额外加成
        return base

    def get_attack_power(self) -> int:
        """计算攻击力"""
        base = self.strength * 2
        weapon_bonus = 0
        if self.equipped_weapon:
            weapon_bonus = 10  # 简化处理
        return base + weapon_bonus

    def get_skill_passive_bonuses(self) -> dict[str, float]:
        """计算所有已学武功的被动加成"""
        bonuses = {
            "defense_bonus": 0,
            "dodge_bonus": 0,
            "damage_bonus": 0,
            "crit_chance": 0,
            "accuracy_bonus": 0,
        }

        try:
            from .combat import get_effect_processor

            effect_processor = get_effect_processor()

            for skill_name, level in self.skills.items():
                effects = effect_processor.get_skill_effects(skill_name)
                # 按熟练度比例计算加成
                level_factor = level / 100.0
                for key in bonuses:
                    if key in effects:
                        value = effects[key]
                        if isinstance(value, (int, float)):
                            bonuses[key] += value * level_factor
        except Exception:
            pass  # 如果特效处理器不可用，返回默认值

        return bonuses

    def get_defense(self) -> int:
        """计算防御力"""
        base = self.constitution * 1.5
        armor_bonus = 0
        if self.equipped_armor:
            armor_bonus = 10

        # 添加武功被动加成
        skill_bonuses = self.get_skill_passive_bonuses()
        skill_defense = skill_bonuses.get("defense_bonus", 0)

        return int(base + armor_bonus + skill_defense)

    def get_dodge_chance(self) -> float:
        """计算闪避概率"""
        base = self.agility * 0.5

        # 添加武功被动加成
        skill_bonuses = self.get_skill_passive_bonuses()
        skill_dodge = skill_bonuses.get("dodge_bonus", 0)

        return min(75, base + skill_dodge)  # 最高75%

    def learn_skill(self, skill_name: str, exp: int = 1) -> str:
        """学习武功"""
        current = self.skills.get(skill_name, 0)

        # 悟性影响学习效率
        efficiency = 1 + (self.intelligence - 50) / 100
        gain = int(exp * efficiency)

        new_level = min(100, current + gain)
        self.skills[skill_name] = new_level

        if current == 0:
            return f"你学会了「{skill_name}」！当前等级：{new_level}"
        elif new_level > current:
            return f"「{skill_name}」熟练度提升：{current} → {new_level}"
        else:
            return f"「{skill_name}」已经达到瓶颈，需要突破。"

    def practice(self) -> str:
        """练功"""
        if self.stamina < 20:
            return "你太累了，需要休息。"

        self.stamina -= 10
        result = []

        # 提升武功熟练度
        if self.skills:
            skill = random.choice(list(self.skills.keys()))
            msg = self.learn_skill(skill, random.randint(1, 3))
            result.append(msg)

        # 恢复内力
        mp_regen = 5 + self.internal_level
        self.mp = min(self.max_mp, self.mp + mp_regen)

        return "\n".join(result) if result else "你练了一会儿功，感觉有所精进。"

    def meditate(self) -> str:
        """打坐"""
        if self.state == PlayerState.MEDITATING:
            # 持续打坐
            mp_regen = 10 + self.internal_level * 2
            self.mp = min(self.max_mp, self.mp + mp_regen)

            # 小概率突破
            if random.random() < 0.01:
                self.internal_level += 1
                return f"你领悟了内功的更高境界！内功等级提升至{self.internal_level}！"

            return "你运转内力，气息渐渐平复。"

        self.state = PlayerState.MEDITATING
        return "你盘膝坐下，开始打坐调息。"

    def rest(self) -> str:
        """休息"""
        self.state = PlayerState.RESTING
        self.hp = min(self.max_hp, self.hp + 20)
        self.stamina = min(self.max_stamina, self.stamina + 30)
        return "你休息了一会儿，体力有所恢复。"

    def eat(self, food_name: str = None) -> str:
        """进食"""
        if food_name:
            # 检查背包
            for i, item in enumerate(self.inventory):
                if item.get("name") == food_name:
                    self.hunger = min(self.max_hunger, self.hunger + 30)
                    self.inventory.pop(i)
                    return f"你吃了{item.get('name')}，饥饿感减轻了。"
            return f"你没有{food_name}。"

        # 默认行为
        self.hunger = min(self.max_hunger, self.hunger + 10)
        return "你随便吃了点东西。"

    def take_damage(self, damage: int) -> bool:
        """受到伤害，返回是否死亡"""
        # 负伤害或零伤害不处理
        if damage <= 0:
            return False

        self.hp -= damage
        if self.hp <= 0:
            self.hp = 0
            self.state = PlayerState.DEAD
            self.death_count += 1
            return True

        # 确保HP不超过最大值
        self.hp = min(self.hp, self.max_hp)
        return False

    def heal(self, amount: int):
        """恢复生命"""
        self.hp = min(self.max_hp, self.hp + amount)

    def add_item(self, item: dict) -> bool:
        """添加物品"""
        if len(self.inventory) >= 50:
            return False
        self.inventory.append(item)
        return True

    def remove_item(self, item_name: str) -> dict | None:
        """移除物品"""
        for i, item in enumerate(self.inventory):
            if item.get("name") == item_name:
                return self.inventory.pop(i)
        return None

    def update_reputation(self, faction: str, delta: int):
        """更新声望"""
        current = self.reputation.get(faction, 0)
        self.reputation[faction] = max(-100, min(100, current + delta))

    def get_status_text(self) -> str:
        """获取状态文本"""
        lines = [
            f"\n【{self.name}】{self.title}",
            f"状态：{self.state.value}",
            f"位置：{self.location}",
            "",
            f"气血：{self.hp}/{self.max_hp}",
            f"内力：{self.mp}/{self.max_mp}",
            f"体力：{self.stamina}/{self.max_stamina}",
            f"饥饿：{self.hunger}/{self.max_hunger}",
            "",
            f"力量：{self.strength}  敏捷：{self.agility}  体质：{self.constitution}",
            f"悟性：{self.intelligence}  魅力：{self.charm}  福缘：{self.luck}",
            "",
            f"内功：{self.internal_skill} (Lv.{self.internal_level})",
            f"银两：{self.money}两",
            f"名声：{self.fame}",
        ]

        if self.sect:
            lines.insert(2, f"门派：{self.sect} {self.sect_position}")

        return "\n".join(lines)

    def to_dict(self) -> dict:
        """序列化"""
        return {
            "name": self.name,
            "gender": self.gender,
            "age": self.age,
            "attributes": {
                "strength": self.strength,
                "agility": self.agility,
                "constitution": self.constitution,
                "intelligence": self.intelligence,
                "charm": self.charm,
                "luck": self.luck,
            },
            "hp": self.hp,
            "max_hp": self.max_hp,
            "mp": self.mp,
            "max_mp": self.max_mp,
            "skills": self.skills,
            "internal_skill": self.internal_skill,
            "internal_level": self.internal_level,
            "life_skills": {
                "medical": self.medical,
                "poison": self.poison,
                "forging": self.forging,
                "cooking": self.cooking,
                "fishing": self.fishing,
                "mining": self.mining,
            },
            "location": self.location,
            "sect": self.sect,
            "sect_position": self.sect_position,
            "title": self.title,
            "reputation": self.reputation,
            "fame": self.fame,
            "money": self.money,
            "completed_quests": self.completed_quests,
            "stats": {
                "kill_count": self.kill_count,
                "death_count": self.death_count,
                "total_play_time": self.total_play_time,
            },
        }

    @staticmethod
    def from_dict(data: dict) -> "Player":
        """从字典创建玩家"""
        player = Player(name=data.get("name", "无名侠客"))

        # 基本属性
        player.gender = data.get("gender", "男")
        player.age = data.get("age", 18)

        # 属性
        attrs = data.get("attributes", {})
        player.strength = attrs.get("strength", 50)
        player.agility = attrs.get("agility", 50)
        player.constitution = attrs.get("constitution", 50)
        player.intelligence = attrs.get("intelligence", 50)
        player.charm = attrs.get("charm", 50)
        player.luck = attrs.get("luck", 50)

        # 生命值
        player.hp = data.get("hp", 100)
        player.max_hp = data.get("max_hp", 100)
        player.mp = data.get("mp", 100)
        player.max_mp = data.get("max_mp", 100)

        # 武功
        player.skills = data.get("skills", {})
        player.internal_skill = data.get("internal_skill", "基础内功")
        player.internal_level = data.get("internal_level", 1)

        # 生活技能
        life_skills = data.get("life_skills", {})
        player.medical = life_skills.get("medical", 0)
        player.poison = life_skills.get("poison", 0)
        player.forging = life_skills.get("forging", 0)
        player.cooking = life_skills.get("cooking", 0)
        player.fishing = life_skills.get("fishing", 0)
        player.mining = life_skills.get("mining", 0)

        # 位置和身份
        player.location = data.get("location", "qixiazhen")
        player.sect = data.get("sect", "")
        player.sect_position = data.get("sect_position", "")
        player.title = data.get("title", "江湖小虾米")

        # 声望
        player.reputation = data.get("reputation", {})
        player.fame = data.get("fame", 0)
        player.money = data.get("money", 100)

        # 任务和统计
        player.completed_quests = data.get("completed_quests", [])
        stats = data.get("stats", {})
        player.kill_count = stats.get("kill_count", 0)
        player.death_count = stats.get("death_count", 0)
        player.total_play_time = stats.get("total_play_time", 0)

        return player
