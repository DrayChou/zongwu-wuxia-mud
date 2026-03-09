# -*- coding: utf-8 -*-
"""
世界管理系统
管理地图、地点、区域
"""
import random
from dataclasses import dataclass, field
from enum import Enum


class LocationType(Enum):
    """地点类型"""

    CITY = "城市"
    SECT = "门派"
    MOUNTAIN = "山脉"
    RIVER = "河流"
    VILLAGE = "村庄"
    WILDERNESS = "野外"
    BUILDING = "建筑"
    DUNGEON = "秘境"


@dataclass
class Location:
    """地点"""

    id: str
    name: str
    description: str
    location_type: LocationType
    country: str
    x: float  # 地图坐标
    y: float
    connections: dict[str, int] = field(default_factory=dict)  # 连接地点: 距离(分钟)
    npcs: list[str] = field(default_factory=list)  # 在此的NPC IDs
    items: list[dict] = field(default_factory=list)  # 地上的物品
    weather_effect: str | None = None  # 特殊天气效果
    danger_level: int = 0  # 危险等级 0-10
    pinyin: str = ""  # 拼音/英文名

    @property
    def display_name(self) -> str:
        """显示名称：中文名(拼音)"""
        if self.pinyin:
            return f"{self.name}({self.pinyin})"
        return self.name

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "location_type": self.location_type.value,
            "country": self.country,
            "x": self.x,
            "y": self.y,
            "connections": self.connections,
            "npcs": self.npcs,
            "danger_level": self.danger_level,
            "pinyin": self.pinyin,
        }


@dataclass
class Country:
    """国家/势力"""

    id: str
    name: str
    description: str
    capital: str  # 首都地点ID
    color: str  # 地图颜色
    relationship: dict[str, int] = field(default_factory=dict)  # 与其他国家关系


class World:
    """世界管理器"""

    def __init__(self, data_path: str = "./data", auto_load: bool = True):
        self.locations: dict[str, Location] = {}
        self.countries: dict[str, Country] = {}
        self.current_time = GameTime()
        self.weather_manager = WeatherManager()
        self.data_path = data_path

        # 自动加载数据
        if auto_load:
            self.load_from_data()

    def load_from_data(self, map_data_path: str = None):
        """从JSON配置文件加载世界数据"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)

        # 加载国家
        countries_data = loader.load_countries()
        for country_data in countries_data:
            country = Country(
                id=country_data["id"],
                name=country_data["name"],
                description=country_data["description"],
                capital=country_data.get("capital", ""),
                color=country_data["color"],
                relationship=country_data.get("relationships", {}),
            )
            self.countries[country.id] = country

        # 加载地点
        locations_data = loader.load_locations()
        for loc_data in locations_data:
            loc = Location(
                id=loc_data["id"],
                name=loc_data["name"],
                description=loc_data["description"],
                location_type=self._get_location_type(loc_data["location_type"]),
                country=loc_data["country"],
                x=loc_data["x"],
                y=loc_data["y"],
                danger_level=loc_data.get("danger_level", 0),
                pinyin=loc_data.get("pinyin", ""),  # 加载拼音
            )
            # 加载预定义的连接关系
            if "connections" in loc_data:
                loc.connections = loc_data["connections"]
            # 加载预设NPC
            if "npcs" in loc_data:
                loc.npcs = loc_data["npcs"]

            self.locations[loc.id] = loc

        # 如果没有预定义连接，则基于距离自动建立
        if not any(loc.connections for loc in self.locations.values()):
            self._build_connections()

    def _get_location_type(self, type_str: str) -> LocationType:
        """转换地点类型"""
        type_map = {
            "city": LocationType.CITY,
            "sect": LocationType.SECT,
            "mountain": LocationType.MOUNTAIN,
            "river": LocationType.RIVER,
        }
        return type_map.get(type_str, LocationType.WILDERNESS)

    def _build_connections(self):
        """建立地点间的连接关系"""
        # 同一国家的城市互相连接
        for loc_id, loc in self.locations.items():
            for other_id, other in self.locations.items():
                if loc_id == other_id:
                    continue
                if loc.country == other.country:
                    # 计算距离
                    dist = self._calculate_distance(loc, other)
                    if dist < 300:  # 300地图单位内可直达
                        # 距离转换为行走时间（分钟）
                        travel_time = int(dist / 10)  # 假设速度为10单位/分钟
                        loc.connections[other_id] = travel_time

    def _calculate_distance(self, loc1: Location, loc2: Location) -> float:
        """计算两地距离"""
        return ((loc1.x - loc2.x) ** 2 + (loc1.y - loc2.y) ** 2) ** 0.5

    def get_location(self, loc_id: str) -> Location | None:
        """获取地点（支持ID、名称或拼音）"""
        if loc_id is None:
            return None

        # 先尝试直接获取（ID）
        loc = self.locations.get(loc_id)
        if loc:
            return loc

        # 按名称或拼音查找
        loc_id_lower = loc_id.lower()
        for loc in self.locations.values():
            if loc.name == loc_id:
                return loc
            if loc.pinyin and loc.pinyin.lower() == loc_id_lower:
                return loc
        return None

    def get_location_id(self, loc_name: str) -> str:
        """根据名称获取地点ID（用于存档兼容）"""
        # 先检查是否已经是ID
        if loc_name in self.locations:
            return loc_name

        # 按名称或拼音查找
        loc_name_lower = loc_name.lower()
        for loc_id, loc in self.locations.items():
            if loc.name == loc_name:
                return loc_id
            if loc.pinyin and loc.pinyin.lower() == loc_name_lower:
                return loc_id
        return loc_name  # 如果找不到，返回原值

    def get_nearby_locations(
        self, loc_id: str, max_distance: float = 200
    ) -> list[tuple[Location, float]]:
        """获取附近地点"""
        center = self.locations.get(loc_id)
        if not center:
            return []

        nearby = []
        for loc in self.locations.values():
            if loc.id == loc_id:
                continue
            dist = self._calculate_distance(center, loc)
            if dist <= max_distance:
                nearby.append((loc, dist))

        return sorted(nearby, key=lambda x: x[1])

    def get_path(self, from_id: str, to_id: str) -> list[str] | None:
        """使用A*算法寻路"""
        if from_id not in self.locations or to_id not in self.locations:
            return None

        # 简化的Dijkstra算法
        import heapq

        distances = {loc: float("inf") for loc in self.locations}
        distances[from_id] = 0
        previous = {}
        queue = [(0, from_id)]

        while queue:
            current_dist, current_id = heapq.heappop(queue)

            if current_id == to_id:
                break

            if current_dist > distances[current_id]:
                continue

            current = self.locations[current_id]
            for neighbor_id, travel_time in current.connections.items():
                distance = current_dist + travel_time

                if distance < distances[neighbor_id]:
                    distances[neighbor_id] = distance
                    previous[neighbor_id] = current_id
                    heapq.heappush(queue, (distance, neighbor_id))

        # 重建路径
        if to_id not in previous and from_id != to_id:
            return None

        path = []
        current = to_id
        while current != from_id:
            path.append(current)
            current = previous.get(current)
            if current is None:
                return None
        path.append(from_id)
        path.reverse()

        return path

    def update(self, delta_time: int):
        """更新世界状态"""
        # 更新时间
        self.current_time.advance(delta_time)

        # 更新天气
        self.weather_manager.update(self.current_time)

    def get_scene_description(self, loc_id: str, player, npc_manager=None) -> str:
        """获取场景描述

        Args:
            loc_id: 地点ID或名称
            player: 玩家对象
            npc_manager: NPC管理器（可选，用于获取NPC名称）
        """
        loc = self.get_location(loc_id)  # 使用 get_location 支持ID和名称查找
        if not loc:
            return "这里是一片虚无..."

        descriptions = []

        # 基础描述 - 使用 display_name 显示中文名和拼音
        descriptions.append(f"\n【{loc.display_name}】")
        descriptions.append(loc.description)

        # 时间描述
        time_desc = self.current_time.get_desc()
        descriptions.append(f"\n时间：{time_desc}")

        # 天气描述
        weather = self.weather_manager.get_weather(loc_id)
        if weather:
            descriptions.append(f"天气：{weather}")

        # 可见NPC - 显示名称（中文名+拼音）
        visible_npc_names = []
        for npc_id in loc.npcs:
            # 如果是玩家自己，显示玩家名称
            if player and npc_id == player.name:
                visible_npc_names.append(player.name)
            # 否则尝试从NPC管理器获取名称
            elif npc_manager:
                npc = npc_manager.get_npc(npc_id)
                if npc:
                    visible_npc_names.append(npc.display_name)
                else:
                    # 如果找不到NPC对象，尝试使用ID作为备用
                    visible_npc_names.append(npc_id)
            else:
                visible_npc_names.append(npc_id)

        if visible_npc_names:
            # 限制显示数量，避免列表过长
            max_display = 10
            if len(visible_npc_names) > max_display:
                displayed = visible_npc_names[:max_display]
                descriptions.append(
                    f"\n这里的人：{', '.join(displayed)} 等{len(visible_npc_names)}人"
                )
            else:
                descriptions.append(f"\n这里的人：{', '.join(visible_npc_names)}")

        # 出口 - 使用 display_name
        if loc.connections:
            exits = []
            for conn_id, travel_time in loc.connections.items():
                conn_loc = self.locations.get(conn_id)
                if conn_loc:
                    exits.append(f"{conn_loc.display_name}({travel_time}分钟)")
            descriptions.append(f"\n你可以前往：{', '.join(exits)}")

        # 物品
        if loc.items:
            items_desc = [item.get("name", "未知物品") for item in loc.items]
            descriptions.append(f"\n地上的物品：{', '.join(items_desc)}")

        return "\n".join(descriptions)


class GameTime:
    """游戏时间管理"""

    def __init__(self, year: int = 1, month: int = 1, day: int = 1, hour: int = 6, minute: int = 0):
        self.year = year  # 游戏年
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = minute

        self.shichen_map = {
            23: "子时",
            0: "子时",
            1: "丑时",
            2: "丑时",
            3: "寅时",
            4: "寅时",
            5: "卯时",
            6: "卯时",
            7: "辰时",
            8: "辰时",
            9: "巳时",
            10: "巳时",
            11: "午时",
            12: "午时",
            13: "未时",
            14: "未时",
            15: "申时",
            16: "申时",
            17: "酉时",
            18: "酉时",
            19: "戌时",
            20: "戌时",
            21: "亥时",
            22: "亥时",
        }

    def advance(self, minutes: int):
        """推进时间"""
        self.minute += minutes

        while self.minute >= 60:
            self.minute -= 60
            self.hour += 1

        while self.hour >= 24:
            self.hour -= 24
            self.day += 1

        while self.day > 30:
            self.day -= 30
            self.month += 1

        while self.month > 12:
            self.month -= 12
            self.year += 1

    def get_shichen(self) -> str:
        """获取时辰"""
        return self.shichen_map.get(self.hour, "未知")

    def get_desc(self) -> str:
        """获取时间描述"""
        season = ["冬", "冬", "春", "春", "春", "夏", "夏", "夏", "秋", "秋", "秋", "冬"][
            self.month - 1
        ]
        return f"第{self.year}年 {season}季 {self.month}月{self.day}日 {self.get_shichen()}"

    def is_night(self) -> bool:
        """是否夜晚"""
        return self.hour >= 19 or self.hour < 5

    def is_day(self) -> bool:
        """是否白天"""
        return 6 <= self.hour <= 18


class WeatherManager:
    """天气管理器"""

    def __init__(self):
        self.current_weather: dict[str, str] = {}
        self.weather_types = ["晴朗", "多云", "阴天", "小雨", "大雨", "大雾", "风雪"]

    def update(self, game_time: GameTime):
        """更新天气"""
        # 每游戏3小时可能改变天气
        if game_time.hour % 3 == 0 and game_time.minute == 0:
            for loc_id in self.current_weather:
                if random.random() < 0.3:  # 30%概率改变
                    self.current_weather[loc_id] = random.choice(self.weather_types)

    def get_weather(self, loc_id: str) -> str:
        """获取某地天气"""
        if loc_id not in self.current_weather:
            self.current_weather[loc_id] = "晴朗"
        return self.current_weather[loc_id]
