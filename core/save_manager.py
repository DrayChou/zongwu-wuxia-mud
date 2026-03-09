# -*- coding: utf-8 -*-
"""
存档管理器 - 支持自动存档、快速存档、多档位存档
"""
import json
import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class SaveInfo:
    """存档信息"""

    slot: str  # 存档槽位 (auto/quick/1/2/3/...)
    player_name: str
    title: str
    location: str
    game_time: str
    saved_at: str
    play_time_minutes: int = 0
    level: int = 1  # 玩家等级/境界


class SaveManager:
    """存档管理器"""

    SAVE_DIR = "saves"
    AUTO_SAVE_INTERVAL = 5  # 每5次命令自动保存一次
    MAX_QUICK_SAVES = 3  # 快速存档数量（轮换）
    MAX_AUTO_SAVES = 3  # 自动存档数量（轮换）

    def __init__(self, game):
        self.game = game
        self.command_count = 0
        self.last_save_time = None
        self.current_slot = None

        # 确保存档目录存在
        Path(self.SAVE_DIR).mkdir(exist_ok=True)

    def _get_save_path(self, slot: str, player_name: str = None) -> str:
        """获取存档文件路径"""
        name = player_name or self.game.player.name
        # 清理文件名中的非法字符
        safe_name = "".join(c for c in name if c.isalnum() or c in "_-")
        return f"{self.SAVE_DIR}/{slot}_{safe_name}.json"

    def _serialize_game_state(self) -> dict:
        """序列化游戏状态"""
        return {
            "version": "2.0",
            "format": "compressed",
            "saved_at": datetime.now().isoformat(),
            "play_time_minutes": getattr(self.game.player, "total_play_time", 0),
            # 玩家数据
            "player": self.game.player.to_dict(),
            # 游戏时间
            "game_time": {
                "year": self.game.world.current_time.year,
                "month": self.game.world.current_time.month,
                "day": self.game.world.current_time.day,
                "hour": self.game.world.current_time.hour,
                "minute": self.game.world.current_time.minute,
            },
            # NPC状态（只保存变化的部分）
            "npcs": self._serialize_npcs(),
            # 世界状态
            "world": {
                "locations": self._serialize_locations(),
                "events": [],  # 当前活跃的事件
            },
            # 元数据
            "meta": {
                "command_count": self.command_count,
                "last_location": self.game.player.location,
            },
        }

    def _serialize_npcs(self) -> dict:
        """序列化NPC（只保存有变化的数据）"""
        npcs_data = {}
        for npc_id, npc in self.game.npc_manager.npcs.items():
            # 只保存与初始状态不同的数据
            data = {
                "current_location": npc.current_location,
                "state": npc.state.value,
                "hp": npc.hp,
                "relationships": npc.relationships,
            }
            # 只保存非空记忆
            if npc.memories:
                data["memories"] = [m.to_dict() for m in npc.memories[-10:]]
            npcs_data[npc_id] = data
        return npcs_data

    def _serialize_locations(self) -> dict:
        """序列化地点（只保存物品等状态）"""
        locations_data = {}
        for loc_id, loc in self.game.world.locations.items():
            # 只保存有物品或特殊状态的地点
            items = getattr(loc, "items", [])
            npcs_here = [npc for npc in loc.npcs if npc != self.game.player.name]
            if items or npcs_here:
                locations_data[loc_id] = {
                    "items": items,
                    "npcs": npcs_here,
                }
        return locations_data

    def save(self, slot: str = "auto", auto: bool = False) -> tuple[bool, str]:
        """
        保存游戏

        Args:
            slot: 存档槽位 (auto/quick/1/2/3/...)
            auto: 是否是自动存档

        Returns:
            (成功, 消息)
        """
        try:
            if not self.game.player:
                return False, "没有玩家数据"

            # 生成存档数据
            save_data = self._serialize_game_state()

            # 处理轮换存档
            if slot == "auto":
                save_path = self._rotate_save("auto", self.MAX_AUTO_SAVES)
            elif slot == "quick":
                save_path = self._rotate_save("quick", self.MAX_QUICK_SAVES)
            else:
                save_path = self._get_save_path(slot)

            # 写入文件（带临时文件保护）
            temp_path = save_path + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(save_data, f, ensure_ascii=False, separators=(",", ":"))
            shutil.move(temp_path, save_path)

            self.last_save_time = datetime.now()
            self.current_slot = slot

            if auto:
                return True, "[自动存档]"
            return True, f"已保存到: {save_path}"

        except Exception as e:
            return False, f"保存失败: {e}"

    def _rotate_save(self, prefix: str, max_saves: int) -> str:
        """轮换存档，保留最近N个"""
        name = "".join(c for c in self.game.player.name if c.isalnum() or c in "_-")

        # 查找现有的存档
        existing = []
        for i in range(max_saves, 0, -1):
            path = f"{self.SAVE_DIR}/{prefix}{i}_{name}.json"
            if os.path.exists(path):
                existing.append((i, path))

        # 移动旧存档
        for i in range(len(existing), 0, -1):
            old_path = f"{self.SAVE_DIR}/{prefix}{i}_{name}.json"
            if i >= max_saves:
                os.remove(old_path)
            else:
                new_path = f"{self.SAVE_DIR}/{prefix}{i+1}_{name}.json"
                shutil.move(old_path, new_path)

        return f"{self.SAVE_DIR}/{prefix}1_{name}.json"

    def auto_save(self) -> str | None:
        """自动存档（每N次命令）"""
        self.command_count += 1

        if self.command_count % self.AUTO_SAVE_INTERVAL == 0:
            success, msg = self.save(slot="auto", auto=True)
            return msg if success else None
        return None

    def quick_save(self) -> tuple[bool, str]:
        """快速存档 (F5)"""
        return self.save(slot="quick")

    def quick_load(self) -> tuple[bool, str]:
        """快速读档 (F6) - 读取最新的quick存档"""
        name = (
            "".join(c for c in self.game.player.name if c.isalnum() or c in "_-")
            if self.game.player
            else ""
        )

        # 查找最新的quick存档
        for i in range(1, self.MAX_QUICK_SAVES + 1):
            path = f"{self.SAVE_DIR}/quick{i}_{name}.json"
            if os.path.exists(path):
                return self.load(path)

        # 如果没有quick存档，尝试auto
        path = f"{self.SAVE_DIR}/auto1_{name}.json"
        if os.path.exists(path):
            return self.load(path)

        return False, "没有找到快速存档"

    def load(self, filepath: str = None, slot: str = None) -> tuple[bool, str]:
        """
        加载游戏

        Args:
            filepath: 完整的存档路径
            slot: 存档槽位（如果指定，自动查找）
        """
        try:
            if slot:
                filepath = self._get_save_path(slot)

            if not filepath or not os.path.exists(filepath):
                return False, f"存档文件不存在: {filepath}"

            with open(filepath, encoding="utf-8") as f:
                save_data = json.load(f)

            # 验证版本
            version = save_data.get("version", "1.0")
            if version not in ["1.0", "2.0"]:
                return False, f"不支持的存档版本: {version}"

            # 恢复游戏状态
            self._deserialize_game_state(save_data)

            # 更新加载的存档槽位
            filename = os.path.basename(filepath)
            if filename.startswith("quick"):
                self.current_slot = "quick"
            elif filename.startswith("auto"):
                self.current_slot = "auto"

            player_name = self.game.player.name
            location = self.game.player.location
            return True, f"已加载存档: {player_name} @ {location}"

        except Exception as e:
            return False, f"加载失败: {e}"

    def _deserialize_game_state(self, save_data: dict):
        """反序列化游戏状态"""
        from core.player import Player

        # 恢复玩家
        player_data = save_data["player"]

        # 如果玩家在战斗中，先结束战斗
        if hasattr(self.game, "player") and self.game.player:
            from .player import PlayerState

            if self.game.player.state == PlayerState.COMBAT:
                # 清理战斗状态
                from .combat import get_combat_manager

                combat_mgr = get_combat_manager()
                combat_mgr.end_combat(self.game.player.name)

        self.game.player = Player.from_dict(player_data)

        # 确保玩家状态不是战斗状态（避免读档后卡在战斗中）
        from .player import PlayerState

        if self.game.player.state == PlayerState.COMBAT:
            self.game.player.state = PlayerState.NORMAL

        # 兼容旧存档：将中文位置名称转换为ID
        old_location = self.game.player.location
        new_location = self.game.world.get_location_id(old_location)
        if old_location != new_location:
            self.game.player.location = new_location

        # 恢复游戏时间
        time_data = save_data.get("game_time", {})
        if time_data:
            self.game.world.current_time.year = time_data.get("year", 1)
            self.game.world.current_time.month = time_data.get("month", 1)
            self.game.world.current_time.day = time_data.get("day", 1)
            self.game.world.current_time.hour = time_data.get("hour", 6)
            self.game.world.current_time.minute = time_data.get("minute", 0)

        # 恢复NPC
        from .npc import NPCState

        npcs_data = save_data.get("npcs", {})
        for npc_id, npc_state in npcs_data.items():
            if npc_id in self.game.npc_manager.npcs:
                npc = self.game.npc_manager.npcs[npc_id]
                npc.current_location = npc_state.get("current_location", npc.current_location)
                # 修复：正确处理状态值
                state_value = npc_state.get("state", "空闲")
                try:
                    npc.state = NPCState(state_value)
                except ValueError:
                    npc.state = NPCState.IDLE
                npc.hp = npc_state.get("hp", npc.hp)
                npc.relationships.update(npc_state.get("relationships", {}))

        # 恢复地点状态
        locations_data = save_data.get("world", {}).get("locations", {})
        for loc_id, loc_state in locations_data.items():
            if loc_id in self.game.world.locations:
                loc = self.game.world.locations[loc_id]
                if hasattr(loc, "items"):
                    loc.items = loc_state.get("items", [])

        # 恢复元数据
        meta = save_data.get("meta", {})
        self.command_count = meta.get("command_count", 0)

    def list_saves(self, player_name: str = None) -> list[SaveInfo]:
        """列出所有存档"""
        saves = []

        if not os.path.exists(self.SAVE_DIR):
            return saves

        for filename in os.listdir(self.SAVE_DIR):
            if not filename.endswith(".json"):
                continue

            # 解析文件名获取槽位和玩家名
            # 格式: {slot}_{player}.json 或 {slot}1_{player}.json
            parts = filename[:-5].split("_", 1)  # 去掉.json
            if len(parts) != 2:
                continue

            slot, name = parts

            # 如果指定了玩家名，只显示该玩家的存档
            if player_name and name != player_name:
                continue

            try:
                filepath = os.path.join(self.SAVE_DIR, filename)
                with open(filepath, encoding="utf-8") as f:
                    data = json.load(f)

                player_data = data.get("player", {})
                game_time = data.get("game_time", {})

                saves.append(
                    SaveInfo(
                        slot=slot,
                        player_name=player_data.get("name", name),
                        title=player_data.get("title", "江湖小虾米"),
                        location=player_data.get("location", "未知"),
                        game_time=f"第{game_time.get('year', 1)}年{game_time.get('month', 1)}月{game_time.get('day', 1)}日",
                        saved_at=data.get("saved_at", "")[:19],
                        play_time_minutes=data.get("play_time_minutes", 0),
                        level=sum(player_data.get("skills", {}).values()) // 100 + 1,
                    )
                )
            except (OSError, json.JSONDecodeError, KeyError, AttributeError):
                continue

        # 按时间倒序
        saves.sort(key=lambda x: x.saved_at, reverse=True)
        return saves

    def delete_save(self, slot: str) -> bool:
        """删除指定槽位的存档"""
        path = self._get_save_path(slot)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False
