# -*- coding: utf-8 -*-
"""
游戏主引擎
"""
import logging

# 添加父目录到路径
import os
import sys
import time

_current_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_current_dir)
sys.path.insert(0, _project_root)

# 配置日志
logger = logging.getLogger("game")
logger.setLevel(logging.INFO)

from core.commands import CommandParser  # noqa: E402
from core.npc import NPCManager  # noqa: E402
from core.player import Player  # noqa: E402
from core.world import World  # noqa: E402


class Game:
    """游戏主类"""

    def __init__(self):
        self.world = World()
        self.npc_manager = NPCManager()
        self.player: Player | None = None
        self.command_parser: CommandParser | None = None
        self.running = False
        self.current_dialogue = None

        # 游戏循环控制
        self.tick_interval = 1  # 真实秒数
        self.time_ratio = 10  # 1真实秒 = 10游戏分钟

    def initialize(self):
        """初始化游戏"""
        logger.info("正在加载世界...")

        # 加载世界地图
        self.world.load_from_data(None)

        # 加载NPC
        self.npc_manager.load_npcs()

        logger.info(f"✓ 加载了 {len(self.world.locations)} 个地点")
        logger.info(f"✓ 加载了 {len(self.npc_manager.npcs)} 个NPC")

        # 将NPC放置到地图
        for npc in self.npc_manager.npcs.values():
            loc = self.world.get_location(npc.current_location)
            if loc:
                loc.npcs.append(npc.id)

    def create_player(self, name: str) -> Player:
        """创建玩家"""
        player = Player(name=name)
        player.location = "qixiazhen"  # 使用地点ID

        # 添加到七侠镇
        qixia = self.world.get_location("qixiazhen")
        if qixia:
            qixia.npcs.append(player.name)

        return player

    def start(self):
        """启动游戏"""
        self.running = True

        # 欢迎信息
        self._show_welcome()

        # 创建玩家
        name = input("\n请输入你的名字：").strip()
        if not name:
            name = "无名侠客"

        self.player = self.create_player(name)
        self.command_parser = CommandParser(self)

        print(f"\n欢迎，{self.player.name}！")
        print("你来到了七侠镇，开始了你的江湖之旅...")
        print("输入 help 查看命令列表。\n")

        # 显示初始场景
        print(self.world.get_scene_description(self.player.location, self.player))

        # 启动游戏循环
        self._game_loop()

    def _show_welcome(self):
        """显示欢迎信息"""
        welcome_text = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║               综武世界 - 开局七侠镇，美酒换秘籍               ║
║                                                              ║
║     一个基于《综武：开局七侠镇，美酒换秘籍》小说的           ║
║                    武侠MUD游戏                               ║
║                                                              ║
║     在这个世界里，你可以：                                   ║
║     • 自由探索九国大地的数百个地点                           ║
║     • 与有血有肉的NPC互动，拜师学艺                          ║
║     • 修炼各种绝世武功，行医问诊                             ║
║     • 参与动态事件，影响世界走向                             ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
        print(welcome_text)

    def _game_loop(self):
        """游戏主循环"""
        last_update = time.time()

        while self.running:
            try:
                # 获取玩家输入
                user_input = input("\n> ").strip()

                if not user_input:
                    continue

                # 解析并执行命令
                cmd_name, args = self.command_parser.parse(user_input)
                result = self.command_parser.execute(self.player, cmd_name, args)

                if result:
                    print(result)

                # 更新游戏世界（每几次命令更新一次）
                current_time = time.time()
                if current_time - last_update >= self.tick_interval:
                    self._update_world()
                    last_update = current_time

            except KeyboardInterrupt:
                print("\n\n感谢游玩！")
                break
            except Exception as e:
                logger.error(f"游戏循环错误: {e}")

    def _update_world(self):
        """更新世界状态"""
        # 推进时间
        self.world.update(self.time_ratio)

        # 更新NPC
        self.npc_manager.update_all(self.world, self.player)

        # 随机事件检查
        self._check_random_events()

    def _check_random_events(self):
        """检查随机事件"""
        # 简单的随机事件系统
        import random

        if random.random() < 0.05:  # 5%概率触发
            events = [
                "一阵风吹过，带来几片落叶。",
                "远处传来马蹄声，渐渐远去。",
                "一只乌鸦从头顶飞过。",
                "你闻到一阵饭菜香。",
                "路上行人匆匆而过。",
            ]
            print(f"\n[事件] {random.choice(events)}")

    def save_game(self) -> bool:
        """保存游戏"""
        try:
            import json

            save_data = {
                "player": self.player.to_dict(),
                "game_time": {
                    "year": self.world.current_time.year,
                    "month": self.world.current_time.month,
                    "day": self.world.current_time.day,
                    "hour": self.world.current_time.hour,
                    "minute": self.world.current_time.minute,
                },
            }

            with open(f"save_{self.player.name}.json", "w", encoding="utf-8") as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)

            return True
        except Exception as e:
            print(f"保存失败：{e}")
            return False


def main():
    """主函数"""
    game = Game()
    game.initialize()
    game.start()


if __name__ == "__main__":
    main()
