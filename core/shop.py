# -*- coding: utf-8 -*-
"""
商店系统
支持购买、出售、服务使用
"""
import random
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any


class ShopType(Enum):
    """商店类型"""

    INN = "inn"  # 客栈
    CLINIC = "clinic"  # 医馆
    BLACKSMITH = "blacksmith"  # 铁匠铺
    PAWN = "pawn"  # 当铺
    GENERAL = "general"  # 杂货店
    SECRET = "secret"  # 神秘商店


@dataclass
class ShopItem:
    """商店商品"""

    item_id: str
    name: str
    price: int
    stock: int
    max_stock: int
    restock_hours: int
    last_restock: float


@dataclass
class ShopService:
    """商店服务"""

    type: str
    name: str
    description: str
    price: int
    effects: dict[str, Any]


class Shop:
    """商店实例"""

    def __init__(self, shop_data: dict):
        self.id = shop_data.get("id", "")
        self.name = shop_data.get("name", "无名店铺")
        self.owner = shop_data.get("owner", "")
        self.location = shop_data.get("location", "")
        self.type = ShopType(shop_data.get("type", "general"))
        self.description = shop_data.get("description", "")
        self.operating_hours = shop_data.get("operating_hours", {})
        self.gossip = shop_data.get("gossip", [])

        # 商品
        self.items: dict[str, ShopItem] = {}
        self._init_items(shop_data.get("items", []))

        # 服务
        self.services: list[ShopService] = []
        self._init_services(shop_data.get("services", []))

        # 特殊属性
        self.buy_anything = shop_data.get("buy_anything", False)
        self.buy_rate = shop_data.get("buy_rate", 0.5)

    def _init_items(self, items_data: list[dict]):
        """初始化商品"""
        from .item_manager import get_item_manager

        item_manager = get_item_manager()

        for item_data in items_data:
            item_id = item_data.get("item_id")
            item_config = item_manager.get_item(item_id)

            if item_config:
                shop_item = ShopItem(
                    item_id=item_id,
                    name=item_config.get("name", item_id),
                    price=item_data.get("price", item_config.get("price", 100)),
                    stock=item_data.get("stock", 10),
                    max_stock=item_data.get("stock", 10),
                    restock_hours=item_data.get("restock_hours", 24),
                    last_restock=time.time(),
                )
                self.items[item_id] = shop_item

    def _init_services(self, services_data: list[dict]):
        """初始化服务"""
        for service_data in services_data:
            service = ShopService(
                type=service_data.get("type", ""),
                name=service_data.get("name", "未知服务"),
                description=service_data.get("description", ""),
                price=service_data.get("price", 0),
                effects=service_data.get("effects", {}),
            )
            self.services.append(service)

    def is_open(self, current_shichen: str) -> bool:
        """检查是否营业"""
        if self.operating_hours.get("random"):
            return random.random() < 0.3  # 神秘商店随机出现

        # 简化处理，实际应该比较时辰
        return True

    def restock(self):
        """补货"""
        current_time = time.time()
        for shop_item in self.items.values():
            hours_passed = (current_time - shop_item.last_restock) / 3600
            if hours_passed >= shop_item.restock_hours:
                shop_item.stock = shop_item.max_stock
                shop_item.last_restock = current_time

    def buy(self, player, item_id: str, quantity: int = 1) -> str:
        """购买物品"""
        if item_id not in self.items:
            return "本店没有出售此物品。"

        shop_item = self.items[item_id]

        if shop_item.stock <= 0:
            return f"{shop_item.name}已经卖完了。"

        if quantity > shop_item.stock:
            quantity = shop_item.stock

        total_price = shop_item.price * quantity

        # 检查金钱
        if player.money < total_price:
            return f"你的钱不够。需要{total_price}两，你只有{player.money}两。"

        # 检查背包空间
        if len(player.inventory) + quantity > 50:
            return "你的背包空间不足。"

        # 扣除金钱
        player.money -= total_price

        # 添加物品到背包
        from .item_manager import get_item_manager

        item_manager = get_item_manager()
        item_config = item_manager.get_item(item_id)

        for _ in range(quantity):
            if item_config:
                player.inventory.append(item_config.copy())
            shop_item.stock -= 1

        return f"你购买了{quantity}个{shop_item.name}，花费{total_price}两银子。"

    def sell(self, player, item_name: str) -> str:
        """出售物品"""
        # 在背包中查找
        item = None
        for inv_item in player.inventory:
            if inv_item.get("name") == item_name:
                item = inv_item
                break

        if not item:
            return f"你没有{item_name}。"

        # 计算价格
        item_price = item.get("price", 10)
        sell_price = int(item_price * self.buy_rate)

        if sell_price <= 0:
            return f"{item_name}不值钱，本店不收。"

        # 移除物品并给钱（使用remove更安全，避免索引问题）
        try:
            player.inventory.remove(item)
            player.money += sell_price
        except ValueError:
            return "出售失败，请重试。"

        return f"你出售了{item_name}，获得{sell_price}两银子。"

    def use_service(self, player, service_index: int) -> str:
        """使用服务"""
        if service_index < 0 or service_index >= len(self.services):
            return "无效的服务选项。"

        service = self.services[service_index]

        # 检查金钱
        if player.money < service.price:
            return f"你的钱不够。需要{service.price}两。"

        # 扣除金钱
        player.money -= service.price

        # 应用效果
        effects = service.effects
        results = [f"你使用了「{service.name}」服务。"]

        if "heal_hp" in effects:
            heal = effects["heal_hp"]
            player.hp = min(player.max_hp, player.hp + heal)
            results.append(f"恢复了{heal}点气血。")

        if "heal_hp_percent" in effects:
            percent = effects["heal_hp_percent"]
            heal = int(player.max_hp * percent)
            player.hp = min(player.max_hp, player.hp + heal)
            results.append("气血完全恢复了。")

        if "heal_mp_percent" in effects:
            percent = effects["heal_mp_percent"]
            heal = int(player.max_mp * percent)
            player.mp = min(player.max_mp, player.mp + heal)
            results.append("内力完全恢复了。")

        if "cure_poison" in effects:
            results.append("身上的毒素被清除了。")

        return "\n".join(results)

    def get_display_text(self) -> str:
        """获取商店展示文本"""
        lines = [f"【{self.name}】", self.description, ""]

        # 服务
        if self.services:
            lines.append("【服务】")
            for i, service in enumerate(self.services, 1):
                lines.append(f"  {i}. {service.name} - {service.price}两")
                lines.append(f"     {service.description}")
            lines.append("")

        # 商品
        if self.items:
            lines.append("【商品】")
            for i, (_item_id, shop_item) in enumerate(self.items.items(), len(self.services) + 1):
                stock_text = f"(库存:{shop_item.stock})" if shop_item.stock < 5 else ""
                lines.append(f"  {i}. {shop_item.name} - {shop_item.price}两 {stock_text}")
            lines.append("")

        # 闲聊
        if self.gossip:
            lines.append(f"💬 {random.choice(self.gossip)}")

        return "\n".join(lines)


class ShopManager:
    """商店管理器"""

    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.shops: dict[str, Shop] = {}
        self._load_shops()

    def _load_shops(self):
        """加载商店配置"""
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        shops_data = loader.load_shops()

        for shop_data in shops_data:
            shop_id = shop_data.get("id")
            if shop_id:
                self.shops[shop_id] = Shop(shop_data)

    def get_shop(self, shop_id: str) -> Shop | None:
        """获取商店"""
        return self.shops.get(shop_id)

    def get_shops_at_location(self, location: str) -> list[Shop]:
        """获取某地的所有商店"""
        # 支持中英文位置匹配
        location_ids = [location]

        # 尝试从中文名找到英文ID，或从英文ID找到中文名
        from .data_loader import DataLoader

        loader = DataLoader(self.data_path)
        all_locations = loader.load_locations()

        for loc in all_locations:
            if loc.get("name") == location:
                location_ids.append(loc.get("id"))
            elif loc.get("id") == location:
                location_ids.append(loc.get("name"))

        # 同时检查所有可能的ID
        return [shop for shop in self.shops.values() if shop.location in location_ids]

    def update(self):
        """更新所有商店（补货等）"""
        for shop in self.shops.values():
            shop.restock()


# 全局商店管理器
_shop_manager: ShopManager | None = None


def get_shop_manager(data_path: str = "./data") -> ShopManager:
    """获取全局商店管理器"""
    global _shop_manager
    if _shop_manager is None:
        _shop_manager = ShopManager(data_path)
    return _shop_manager
