# -*- coding: utf-8 -*-
"""
NPC系统
包含AI决策、记忆、关系、日程
"""
import json
import logging
import random
import time as real_time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

# 配置日志
logger = logging.getLogger("npc")
logger.setLevel(logging.INFO)


class PersonalityTrait(Enum):
    """性格特质"""

    RIGHTEOUS = "正义"  # 高则乐于助人，低则作恶
    BRAVE = "勇敢"  # 高则勇于战斗，低则怯懦
    GREEDY = "贪婪"  # 高则贪财，低则清廉
    LOYAL = "忠诚"  # 高则守信，低则背叛
    INTELLIGENT = "智慧"  # 高则计谋多，低则单纯
    SOCIAL = "社交"  # 高则善交际，低则孤僻


class NPCState(Enum):
    """NPC状态"""

    IDLE = "空闲"
    MOVING = "移动中"
    WORKING = "工作中"
    SLEEPING = "睡觉"
    EATING = "进食"
    PRACTICING = "练功"
    TALKING = "交谈"
    FIGHTING = "战斗中"
    DEAD = "死亡"


@dataclass
class Memory:
    """NPC记忆"""

    timestamp: float  # 真实时间戳
    game_time: str  # 游戏时间描述
    content: str  # 记忆内容
    importance: int  # 重要程度 1-10
    target: str  # 相关对象（玩家或NPC）
    emotion: str  # 情感标签

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "game_time": self.game_time,
            "content": self.content,
            "importance": self.importance,
            "target": self.target,
            "emotion": self.emotion,
        }


@dataclass
class NPC:
    """NPC类"""

    id: str
    name: str
    title: str = ""  # 称号（如：吐蕃国师）
    age: int = 30
    gender: str = "男"
    pinyin: str = ""  # 拼音/英文名

    # AI大脑（延迟初始化）
    _brain: Any = field(default=None, repr=False, compare=False)

    @property
    def display_name(self) -> str:
        """显示名称：中文名(拼音)"""
        pinyin_display = self.pinyin if self.pinyin else self.id
        # 如果 ID 是拼音形式（纯英文），显示它
        if pinyin_display and pinyin_display != self.name:
            return f"{self.name}({pinyin_display})"
        return self.name

    @property
    def brain(self) -> Any:
        """获取或初始化AI大脑"""
        if self._brain is None:
            from core.ai_integration import get_ai_manager
            try:
                ai_manager = get_ai_manager()
                if ai_manager:
                    self._brain = ai_manager.get_npc_brain(self)
            except Exception:
                pass
        return self._brain

    def get_ai_response(self, player_name: str, player_input: str) -> str:
        """
        使用AI大脑生成对话回复

        Args:
            player_name: 玩家名称
            player_input: 玩家输入

        Returns:
            NPC回复文本
        """
        import asyncio

        brain = self.brain
        if not brain:
            # 回退到传统方式
            return self._interact_with_player_simple(player_name)

        try:
            ai_manager = None
            from core.ai_integration import get_ai_manager
            ai_manager = get_ai_manager()

            if ai_manager:
                # 使用asyncio运行异步对话处理
                result = asyncio.run(ai_manager.process_dialogue(
                    self, player_name, player_input
                ))
                return result.get("response", "...")
        except Exception as e:
            logger.debug(f"AI对话生成失败: {e}")

        # 回退到传统方式
        return self._interact_with_player_simple(player_name)

    def _interact_with_player_simple(self, player_name: str) -> str:
        """简单的玩家互动回退方案"""
        impression = self.relationships.get(player_name, 0)

        if impression > 50:
            greetings = ["好久不见！", "别来无恙？", "见到你真高兴！"]
        elif impression > 0:
            greetings = ["你好。", "有何贵干？"]
        elif impression > -50:
            greetings = ["哼。", "有什么事？"]
        else:
            greetings = ["我不想见到你！", "滚！"]

        greeting = random.choice(greetings)
        self.state = NPCState.TALKING

        # 记录互动记忆
        self._add_memory(f"在{self.current_location}遇见了{player_name}", player_name, "neutral")

        return f"{self.name}对你说：「{greeting}」"

    # 势力归属
    country: str = ""
    sect: str = ""  # 所属门派
    position: str = "散人"  # 身份地位

    # 当前状态
    current_location: str = ""
    state: NPCState = NPCState.IDLE
    destination: str | None = None  # 目的地

    # 属性（1-100）
    strength: int = 50  # 力量
    agility: int = 50  # 敏捷
    constitution: int = 50  # 体质
    intelligence: int = 50  # 悟性
    charm: int = 50  # 魅力

    # 生命值
    hp: int = 100
    max_hp: int = 100
    mp: int = 100  # 内力
    max_mp: int = 100

    # 性格
    personality: dict[PersonalityTrait, int] = field(
        default_factory=lambda: {
            PersonalityTrait.RIGHTEOUS: 50,
            PersonalityTrait.BRAVE: 50,
            PersonalityTrait.GREEDY: 50,
            PersonalityTrait.LOYAL: 50,
            PersonalityTrait.INTELLIGENT: 50,
            PersonalityTrait.SOCIAL: 50,
        }
    )

    # 武功技能
    skills: dict[str, int] = field(default_factory=dict)  # 武功名: 等级
    internal_skill: str = "基础内功"
    internal_level: int = 1

    # 记忆系统
    memories: list[Memory] = field(default_factory=list)
    short_term_memory: list[str] = field(default_factory=list)  # 最近发生的事

    # 关系网络（-100到+100）
    relationships: dict[str, int] = field(default_factory=dict)

    # 日程安排 {时辰: 活动}
    schedule: dict[str, str] = field(default_factory=dict)

    # 物品
    inventory: list[dict] = field(default_factory=list)
    money: int = 100

    # 状态效果
    status_effects: list[str] = field(default_factory=list)

    # AI决策间隔
    last_decision_time: float = field(default_factory=real_time.time)
    decision_interval: int = 30  # 真实秒数

    def __post_init__(self):
        """初始化默认日程"""
        if not self.schedule:
            self._init_default_schedule()

    def _init_default_schedule(self):
        """初始化默认日程"""
        self.schedule = {
            "卯时": "起床洗漱",
            "辰时": "早餐",
            "巳时": "工作/练功",
            "午时": "午餐",
            "未时": "工作/练功",
            "申时": "自由活动",
            "酉时": "晚餐",
            "戌时": "休闲/社交",
            "亥时": "准备休息",
            "子时": "睡觉",
            "丑时": "睡觉",
            "寅时": "睡觉",
        }

    def make_decision(self, world, player) -> str:
        """AI决策核心"""
        current_time = real_time.time()

        # 决策冷却
        if current_time - self.last_decision_time < self.decision_interval:
            return ""

        self.last_decision_time = current_time

        # 1. 检查紧急状态
        if self.hp < self.max_hp * 0.3:
            return self._handle_emergency(world)

        # 2. 按照日程活动
        shichen = world.current_time.get_shichen()
        scheduled_activity = self.schedule.get(shichen, "空闲")

        if scheduled_activity == "睡觉":
            self.state = NPCState.SLEEPING
            return f"{self.name}正在睡觉。"

        elif scheduled_activity in ["早餐", "午餐", "晚餐"]:
            self.state = NPCState.EATING
            return f"{self.name}正在用膳。"

        elif "练功" in scheduled_activity and random.random() < 0.5:
            self.state = NPCState.PRACTICING
            return self._practice_skill()

        # 3. 与玩家互动
        if player and player.location == self.current_location and self._should_interact_with_player(player):
            return self._interact_with_player(player)

        # 4. 移动决策
        if random.random() < 0.2:  # 20%概率移动
            return self._decide_movement(world)

        # 5. 社交活动
        if random.random() < 0.3:
            return self._social_activity(world)

        self.state = NPCState.IDLE
        return ""

    def _handle_emergency(self, world) -> str:
        """处理紧急情况"""
        # 寻找安全地点或治疗
        self.state = NPCState.IDLE
        return f"{self.name}看起来受伤了，需要治疗。"

    def _practice_skill(self) -> str:
        """练功"""
        if self.skills:
            skill = random.choice(list(self.skills.keys()))
            self.skills[skill] = min(100, self.skills[skill] + 1)
            return f"{self.name}正在练习{skill}。"
        return f"{self.name}正在打坐调息。"

    def _should_interact_with_player(self, player) -> bool:
        """决定是否与玩家互动"""
        # 检查对玩家的印象
        player_impression = self.relationships.get(player.name, 0)

        # 社交型NPC更主动
        social = self.personality.get(PersonalityTrait.SOCIAL, 50)

        probability = 0.3 + (social / 200) + (player_impression / 200)
        return random.random() < probability

    def _interact_with_player(self, player) -> str:
        """与玩家互动"""
        impression = self.relationships.get(player.name, 0)

        if impression > 50:
            greetings = ["好久不见！", "别来无恙？", "见到你真高兴！"]
        elif impression > 0:
            greetings = ["你好。", "有何贵干？"]
        elif impression > -50:
            greetings = ["哼。", "有什么事？"]
        else:
            greetings = ["我不想见到你！", "滚！"]

        greeting = random.choice(greetings)
        self.state = NPCState.TALKING

        # 记录互动记忆
        self._add_memory(f"在{self.current_location}遇见了{player.name}", player.name, "neutral")

        return f"{self.name}对你说：「{greeting}」"

    def _decide_movement(self, world) -> str:
        """决定移动"""
        current_loc = world.get_location(self.current_location)
        if not current_loc or not current_loc.connections:
            return ""

        # 选择目的地
        destinations = list(current_loc.connections.keys())
        if not destinations:
            return ""

        destination_id = random.choice(destinations)
        destination = world.get_location(destination_id)

        if destination:
            self.destination = destination_id
            self.state = NPCState.MOVING

            # 延迟到达
            return f"{self.name}朝{destination.name}方向去了。"

        return ""

    def _social_activity(self, world) -> str:
        """社交活动"""
        current_loc = world.get_location(self.current_location)
        if not current_loc or not current_loc.npcs:
            return ""

        # 找其他NPC聊天
        other_npcs = [npc_id for npc_id in current_loc.npcs if npc_id != self.id]
        if other_npcs and random.random() < 0.3:
            target = random.choice(other_npcs)
            return f"{self.name}正在和{target}交谈。"

        return ""

    def _add_memory(self, content: str, target: str, emotion: str, importance: int = 5):
        """添加记忆"""
        memory = Memory(
            timestamp=real_time.time(),
            game_time=str(datetime.now()),  # 应该使用游戏时间
            content=content,
            importance=importance,
            target=target,
            emotion=emotion,
        )
        self.memories.append(memory)

        # 保持记忆数量上限
        if len(self.memories) > 100:
            # 删除最不重要且最旧的记忆
            # 按重要性升序、时间戳升序排序（越靠前越不重要且越旧）
            self.memories.sort(key=lambda m: (m.importance, m.timestamp))
            self.memories.pop(0)

    def update_relationship(self, target: str, delta: int):
        """更新关系"""
        current = self.relationships.get(target, 0)
        new_value = max(-100, min(100, current + delta))
        self.relationships[target] = new_value

        # 记录重要关系变化
        if abs(delta) >= 10:
            emotion = "happy" if delta > 0 else "angry"
            self._add_memory(
                f"对{target}的关系发生了变化{'+' if delta > 0 else ''}{delta}",
                target,
                emotion,
                min(10, abs(delta) // 5),
            )

    def get_dialogue_options(self, player) -> list[tuple[str, str]]:
        """获取对话选项"""
        options = []
        impression = self.relationships.get(player.name, 0)

        options.append(("闲聊", "chat"))

        if impression > -20:
            options.append(("询问", "ask"))

        if self.sect and impression > 30:
            options.append(("请教武功", "learn"))

        if impression > 50:
            options.append(("赠送礼物", "gift"))
            options.append(("结为好友", "friend"))

        if self.position in ["掌门", "长老", "堂主"] and impression > 60:
            options.append(("加入门派", "join"))

        return options

    def to_dict(self) -> dict:
        """序列化"""
        return {
            "id": self.id,
            "name": self.name,
            "title": self.title,
            "age": self.age,
            "gender": self.gender,
            "country": self.country,
            "sect": self.sect,
            "position": self.position,
            "current_location": self.current_location,
            "state": self.state.value,
            "attributes": {
                "strength": self.strength,
                "agility": self.agility,
                "constitution": self.constitution,
                "intelligence": self.intelligence,
                "charm": self.charm,
            },
            "hp": self.hp,
            "max_hp": self.max_hp,
            "skills": self.skills,
            "internal_skill": self.internal_skill,
            "personality": {k.value: v for k, v in self.personality.items()},
            "relationships": self.relationships,
            "memories": [m.to_dict() for m in self.memories[-20:]],  # 只保存最近20条
            "schedule": self.schedule,
            "money": self.money,
        }

    @staticmethod
    def _state_from_value(value: str) -> NPCState:
        """从中文值获取NPCState枚举"""
        for state in NPCState:
            if state.value == value:
                return state
        return NPCState.IDLE

    def load_from_dict(self, data: dict):
        """从字典加载数据"""
        self.current_location = data.get("current_location", self.current_location)
        state_value = data.get("state", "空闲")
        self.state = self._state_from_value(state_value)
        self.hp = data.get("hp", self.hp)
        self.skills = data.get("skills", self.skills)
        self.relationships = data.get("relationships", self.relationships)
        self.money = data.get("money", self.money)
        # 记忆可以选择加载或重置
        # self.memories = [Memory(**m) for m in data.get("memories", [])]

    @staticmethod
    def from_dict(data: dict) -> "NPC":
        """从字典创建NPC"""
        npc = NPC(
            id=data.get("id", "unknown"),
            name=data.get("name", "无名"),
            title=data.get("title", ""),
            age=data.get("age", 30),
            gender=data.get("gender", "男"),
            country=data.get("country", ""),
            sect=data.get("sect", ""),
            position=data.get("position", "散人"),
            current_location=data.get("current_location", "qixiazhen"),
        )

        # 属性
        attrs = data.get("attributes", {})
        npc.strength = attrs.get("strength", 50)
        npc.agility = attrs.get("agility", 50)
        npc.constitution = attrs.get("constitution", 50)
        npc.intelligence = attrs.get("intelligence", 50)
        npc.charm = attrs.get("charm", 50)

        # 其他数据
        npc.hp = data.get("hp", 100)
        npc.max_hp = data.get("max_hp", 100)
        npc.skills = data.get("skills", {})
        npc.internal_skill = data.get("internal_skill", "基础内功")
        npc.relationships = data.get("relationships", {})
        npc.schedule = data.get("schedule", npc.schedule)
        npc.money = data.get("money", 100)

        # 状态
        state_value = data.get("state", "空闲")
        npc.state = NPC._state_from_value(state_value)

        return npc


class NPCManager:
    """NPC管理器"""

    def __init__(self, data_path: str = "./data"):
        self.npcs: dict[str, NPC] = {}
        self.active_npcs: list[str] = []  # 当前活跃的NPC
        self.data_path = data_path

    def load_npcs(self, npc_data_path: str = None):
        """从配置文件加载NPC数据"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        npcs_data = loader.load_npcs()

        for data in npcs_data:
            npc = self._create_npc_from_data(data)
            if npc:
                self.npcs[npc.id] = npc
                self.active_npcs.append(npc.id)

    # 门派到地点的映射
    SECT_TO_LOCATION = {
        # 金庸门派
        "少林派": "shaolin_dasong",
        "少林": "shaolin_dasong",
        "少林寺": "shaolin_dasong",
        "武当派": "wudangshan",
        "武当": "wudangshan",
        "武当派弟子": "wudangshan",
        "峨眉派": "emei",
        "峨眉": "emei",
        "峨眉弟子": "emei",
        "华山派": "huashan",
        "华山": "huashan",
        "嵩山派": "songshan",
        "嵩山": "songshan",
        "恒山派": "hengshan",
        "恒山": "hengshan",
        "泰山派": "taishan",
        "泰山": "taishan",
        "衡山派": "hengshan",  # 衡山派（扩展地点）
        "衡山": "hengshan",
        "昆仑派": "kunlunpai",
        "昆仑": "kunlunpai",
        "明教": "guangmingding",
        "日月神教": "heimuya",
        "黑木崖": "heimuya",
        "丐帮": "bianjing",
        "大理段氏": "dali_city",
        "大理": "dali_city",
        "天龙寺": "tianlongsi",
        "灵鹫宫": "lingjiugong",
        "天山": "lingjiugong",
        "全真教": "zhongnanshan",  # 全真 -> 终南山（扩展地点）
        "全真": "zhongnanshan",
        "古墓派": "zhongnanshan",  # 古墓 -> 终南山（扩展地点）
        "古墓": "zhongnanshan",
        "桃花岛": "jingcheng",  # 桃花岛 -> 京城（海外）
        "白驼山": "luoxie",  # 白驼山 -> 吐蕃（西域）
        "姑苏慕容": "yanziwu",  # 慕容 -> 燕子坞（扩展地点）
        "慕容家": "yanziwu",
        "慕容世家": "yanziwu",
        "燕子坞": "yanziwu",
        "星宿派": "lingjiugong",
        "星宿海": "lingjiugong",
        "大宋少林": "shaolin_dasong",
        "大宋丐帮": "bianjing",
        # 古龙门派
        "移花宫": "yihuagong",  # 移花宫（扩展地点）
        "恶人谷": "erengu",  # 恶人谷（扩展地点）
        "神剑山庄": "wanmeishanzhuang",  # 神剑山庄 -> 万梅山庄（扩展地点）
        "无争山庄": "jingcheng",
        "万福万寿": "jingcheng",
        "唐门": "qixiazhen",
        "金钱帮": "bianjing",
        "青衣楼": "heimuya",
        # 国家相关
        "护龙山庄": "hulongshanzhuang",
        "东厂": "dongchang",
        "六扇门": "jingcheng",
        "七侠镇衙门": "qixiazhen",
        "同福客栈": "tongfukezhan",  # 同福客栈（扩展地点）
        # 魔门（大唐双龙传）
        "阴癸派": "yinguipai",  # 阴癸派（扩展地点）
        "邪极宗": "xiejizong",  # 邪极宗（扩展地点）
        "慈航静斋": "cihangjingzhai",  # 慈航静斋（扩展地点）
        "魔教": "heimuya",
        # 书剑恩仇录
        "红花会": "bianjing",
        # 其他
        "江湖人物": "qixiazhen",
        "函谷八友": "leigushan",
        "梅庄": "heimuya",
        "自在门": "jingcheng",
        "温家": "bianjing",
        "李阀": "chang_an",
        "宋阀": "bianjing",
        "少帅军": "chang_an",
        "连云寨": "bianjing",
        "万门": "jingcheng",
        "无名岛人物": "dad",
        "突厥": "dad",
        "蒙古": "dad",
        "皇室": "jingcheng",
        "仙都派": "songshan",
        "奕剑阁": "chang_an",
        "唐朝": "chang_an",
        "四大寇": "lingjiugong",
        # 扩展门派
        "万梅山庄": "wanmeishanzhuang",
        "神侯府": "shenhoufu",
        "飞马牧场": "feimamuchang",
        "密宗": "jingangzong",
        "金刚宗": "jingangzong",
        "宁玛派": "ningmaipai",
        "西夏一品堂": "yipintang",
        "一品堂": "yipintang",
        "无量山": "wuliangshan",
        "侠客岛": "xiakedao",
        "蝙蝠岛": "bianfudao",
        "神水宫": "shenshuigong",
        "东溟派": "dongmingpai",
    }

    # 国家到默认地点的映射
    COUNTRY_TO_LOCATION = {
        "大明": "jingcheng",
        "daming": "jingcheng",
        "大宋": "bianjing",
        "dasong": "bianjing",
        "大隋": "chang_an",
        "dasui": "chang_an",
        "大理": "dali_city",
        "dali": "dali_city",
        "蒙元": "dad",
        "mengyuan": "dad",
        "大辽": "shangjing",
        "dalia": "shangjing",
        "西夏": "lingjiugong",
        "xixia": "lingjiugong",
        "吐蕃": "luoxie",
        "tufan": "luoxie",
        "大金": "shangjing",
        "dajin": "shangjing",
        # 其他势力
        "江湖": "qixiazhen",
        "恶人谷": "erengu",
        "十二星相": "bianjing",
        "无名岛": "dad",
        "快活城": "chang_an",
        "西域": "luoxie",
        "东瀛": "jingcheng",
        "高丽": "bianjing",
        "苗疆": "dali_city",
        "大漠": "dad",
        "东海": "jingcheng",
        "江南": "jingcheng",
        "江南花家": "jingcheng",
        "京城": "jingcheng",
    }

    # 国家到多个可选地点的映射（用于随机分散NPC）
    COUNTRY_LOCATIONS = {
        "大明": [
            "jingcheng",
            "qixiazhen",
            "hulongshanzhuang",
            "dongchang",
            "heimuya",
            "guangmingding",
            "kunlunpai",
            "guangyangfu",
            "shibalipu",
            "wanmeishanzhuang",
            "shenhoufu",
            "feimamuchang",
            "yinwushan",
            "erengu",
            "zhongnanshan",
            "yihuagong",
        ],
        "大宋": [
            "bianjing",
            "wudangshan",
            "shaolin_dasong",
            "songshan",
            "leigushan",
            "hengshan",
            "jiaxing",
            "xingzilin",
            "yanziwu",
            "dongtinghu",
        ],
        "大隋": ["chang_an", "cihangjingzhai", "yinguipai", "xiejizong", "yangongbaoku"],
        "大理": ["dali_city", "tianlongsi", "wuliangshan"],
        "蒙元": ["dad", "jingangzong"],
        "大辽": ["shangjing"],
        "西夏": ["xingqing", "yipintang", "lingjiugong"],
        "吐蕃": ["luoxie", "ningmaipai"],
        "大金": ["shangjing"],
        # 海外/其他
        "海外": ["xiakedao", "bianfudao", "shenshuigong", "dongmingpai"],
        "江湖": ["qixiazhen", "bianjing", "jingcheng"],
    }

    # 地点别名映射（把无效地点ID映射到有效地点）
    LOCATION_ALIASES = {
        # 仍需映射的别名（没有真实地点）
        "huashan": "songshan",  # 华山 -> 嵩山（同为五岳剑派）
        "taohuadao": "jingcheng",  # 桃花岛 -> 京城（海外岛屿）
        "emei": "shaolin_dasong",  # 峨眉 -> 少林（同为佛门）
        "gumu": "zhongnanshan",  # 古墓 -> 终南山（古墓在终南山）
        "meizhuang": "heimuya",  # 梅庄 -> 黑木崖（西湖梅庄）
        "taishan": "songshan",  # 泰山 -> 嵩山（五岳剑派）
        "hengshan_nan": "hengshan",  # 衡山南岳 -> 衡山派
        "tianshan": "lingjiugong",  # 天山 -> 缥缈峰
        "baituoshan": "luoxie",  # 白驼山 -> 吐蕃（西域）
        "xingxiuhai": "lingjiugong",  # 星宿海 -> 缥缈峰
        "jinqian": "bianjing",  # 金钱帮 -> 汴京
        "qingyilou": "heimuya",  # 青衣楼 -> 黑木崖
        "shenjian": "wanmeishanzhuang",  # 神剑山庄 -> 万梅山庄
        "wuzheng": "jingcheng",  # 无争山庄 -> 京城
        "wanfu": "jingcheng",  # 万福万寿 -> 京城
        # 国家/势力别名
        "dasui": "chang_an",
        "daming": "jingcheng",
        "dasong": "bianjing",
        "mengyuan": "dad",
    }

    def _create_npc_from_data(self, data: dict) -> NPC | None:
        """从配置数据创建NPC对象"""
        try:
            # 智能分配位置：优先使用配置的位置，否则根据门派/国家分配
            current_location = data.get("current_location", "")
            if not current_location:
                sect = data.get("sect", "")
                country = data.get("country", "")
                # 先尝试门派映射
                if sect in self.SECT_TO_LOCATION:
                    current_location = self.SECT_TO_LOCATION[sect]
                # 再尝试国家的多地点随机分配
                elif country in self.COUNTRY_LOCATIONS:
                    current_location = random.choice(self.COUNTRY_LOCATIONS[country])
                # 最后尝试国家单地点映射
                elif country in self.COUNTRY_TO_LOCATION:
                    current_location = self.COUNTRY_TO_LOCATION[country]
                else:
                    # 默认随机分配到主要城市
                    default_cities = ["qixiazhen", "jingcheng", "bianjing", "chang_an", "dad"]
                    current_location = random.choice(default_cities)

            # 检查是否是地点别名，转换到有效地点
            if current_location in self.LOCATION_ALIASES:
                current_location = self.LOCATION_ALIASES[current_location]

            npc = NPC(
                id=data["id"],
                name=data["name"],
                title=data.get("title", ""),
                age=data.get("age", 30),
                gender=data.get("gender", "男"),
                pinyin=data.get("pinyin", ""),  # 加载拼音
                country=data.get("country", ""),
                sect=data.get("sect", ""),
                position=data.get("position", "散人"),
                current_location=current_location,
            )

            # 设置属性
            for attr, value in data.get("attributes", {}).items():
                if hasattr(npc, attr):
                    setattr(npc, attr, value)

            # 设置技能
            npc.skills = data.get("skills", {})
            npc.internal_skill = data.get("internal_skill", "基础内功")
            npc.internal_level = data.get("internal_level", 1)

            # 设置性格
            personality_data = data.get("personality", {})
            from .npc import PersonalityTrait

            trait_map = {
                "正义": PersonalityTrait.RIGHTEOUS,
                "勇敢": PersonalityTrait.BRAVE,
                "贪婪": PersonalityTrait.GREEDY,
                "忠诚": PersonalityTrait.LOYAL,
                "智慧": PersonalityTrait.INTELLIGENT,
                "社交": PersonalityTrait.SOCIAL,
            }
            for cn_name, value in personality_data.items():
                if cn_name in trait_map:
                    npc.personality[trait_map[cn_name]] = value

            return npc
        except Exception as e:
            logger.error(f"创建NPC失败 {data.get('id', 'unknown')}: {e}")
            return None

    def get_npc(self, npc_id: str) -> NPC | None:
        """获取NPC（支持ID、名称或拼音）"""
        # 先尝试直接获取（ID）
        npc = self.npcs.get(npc_id)
        if npc:
            return npc

        # 按名称或拼音查找
        npc_id_lower = npc_id.lower()
        for npc in self.npcs.values():
            if npc.name == npc_id:
                return npc
            if npc.pinyin and npc.pinyin.lower() == npc_id_lower:
                return npc
        return None

    def get_npcs_at_location(self, location_id: str) -> list[NPC]:
        """获取某地的所有NPC"""
        return [npc for npc in self.npcs.values() if npc.current_location == location_id]

    def update_all(self, world, player):
        """更新所有活跃NPC"""
        for npc_id in self.active_npcs:
            npc = self.npcs.get(npc_id)
            if npc and npc.state != NPCState.DEAD:
                npc.make_decision(world, player)

    def save_to_file(self, filepath: str):
        """保存NPC数据到文件"""
        data = self.save_to_dict()
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def save_to_dict(self) -> dict:
        """保存NPC数据到字典"""
        return {npc_id: npc.to_dict() for npc_id, npc in self.npcs.items()}

    def load_from_dict(self, data: dict):
        """从字典加载NPC数据"""
        for npc_id, npc_data in data.items():
            if npc_id in self.npcs:
                # 更新现有NPC
                self.npcs[npc_id].load_from_dict(npc_data)
            else:
                # 创建新NPC
                npc = NPC.from_dict(npc_data)
                self.npcs[npc_id] = npc
                if npc_id not in self.active_npcs:
                    self.active_npcs.append(npc_id)


# 全局NPC管理器实例
_npc_manager: Optional["NPCManager"] = None


def get_npc_manager(data_path: str = "./data") -> "NPCManager":
    """获取全局NPC管理器实例"""
    global _npc_manager
    if _npc_manager is None:
        _npc_manager = NPCManager(data_path)
        _npc_manager.load_npcs()
    return _npc_manager
