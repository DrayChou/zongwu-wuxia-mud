# -*- coding: utf-8 -*-
"""
游戏主引擎 V2 - 支持TUI界面
"""
import logging

# 添加路径
import os
import sys
import threading
import time

_current_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_current_dir)
sys.path.insert(0, _project_root)

# 配置日志
logger = logging.getLogger("game_v2")
logger.setLevel(logging.INFO)

from core.ai_integration import AIManager  # noqa: E402
from core.commands import CommandParser  # noqa: E402
from core.game_integration import GameSystems, get_game_systems  # noqa: E402
from core.memory.memory_manager import WorldMemoryManager  # noqa: E402
from core.npc import NPCManager  # noqa: E402
from core.player import Player  # noqa: E402
from core.save_manager import SaveManager  # noqa: E402
from core.tui import HAS_CURSES, MUDTUI, SimpleTUI, UIConfig  # noqa: E402
from core.world import World  # noqa: E402


class GameV2:
    """游戏主类 V2"""

    def __init__(self, use_tui: bool = True, mobile_mode: bool = False, data_path: str = "./data"):
        self.world = World()
        self.npc_manager = NPCManager(data_path=data_path)
        self.player: Player | None = None
        self.command_parser: CommandParser | None = None
        self.running = False
        self.current_dialogue = None
        self.data_path = data_path

        # 界面模式
        self.use_tui = use_tui and HAS_CURSES
        self.mobile_mode = mobile_mode
        self.tui = None
        self.simple_tui = None

        # 游戏循环控制
        self.tick_interval = 1  # 真实秒数
        self.time_ratio = 10  # 1真实秒 = 10游戏分钟
        self.last_update = 0

        # 命令队列（用于TUI模式）
        self.command_queue = []
        self.command_lock = threading.Lock()

        # 存档管理器
        self.save_manager: SaveManager | None = None

        # 世界记忆管理器（新版记忆系统）
        self.world_memory: WorldMemoryManager | None = None

        # AI管理器（新版AI系统）
        self.ai_manager: AIManager | None = None

        # 游戏子系统集成（Tutorial + Gameplay + World Dynamics）
        self.game_systems: GameSystems | None = None

    def initialize(self):
        """初始化游戏"""
        logger.info("正在加载世界...")

        # 加载世界地图
        self.world.load_from_data(None)

        # 加载NPC
        self.npc_manager.load_npcs()

        logger.info(f"✓ 加载了 {len(self.world.locations)} 个地点")
        logger.info(f"✓ 加载了 {len(self.npc_manager.npcs)} 个NPC")

        # 初始化世界记忆系统
        self._initialize_memory_system()

        # 初始化AI系统
        self._initialize_ai_system()

        # 初始化游戏子系统
        self._initialize_game_systems()

        # 初始化命令解析器
        self.command_parser = CommandParser(self)

        # 将NPC放置到地图
        for npc in self.npc_manager.npcs.values():
            loc = self.world.get_location(npc.current_location)
            if loc:
                loc.npcs.append(npc.id)

    def _initialize_memory_system(self):
        """初始化记忆系统"""
        try:
            self.world_memory = WorldMemoryManager(data_path=self.data_path)

            # 为所有NPC注册记忆系统
            for npc in self.npc_manager.npcs.values():
                self.world_memory.register_npc(npc.id)

            logger.info(f"✓ 记忆系统初始化完成，已注册 {len(self.npc_manager.npcs)} 个NPC")
        except Exception as e:
            logger.warning(f"记忆系统初始化失败: {e}")
            self.world_memory = None

    def _initialize_ai_system(self):
        """初始化AI系统"""
        try:
            self.ai_manager = AIManager(self)
            logger.info("✓ AI系统初始化完成")
        except Exception as e:
            logger.warning(f"AI系统初始化失败: {e}")
            self.ai_manager = None

    def _initialize_game_systems(self):
        """初始化游戏子系统（Tutorial + Gameplay + World Dynamics）"""
        try:
            self.game_systems = get_game_systems(self)
            self.game_systems.initialize()
            logger.info("✓ 游戏子系统集成完成")
        except Exception as e:
            logger.warning(f"游戏子系统初始化失败: {e}")
            self.game_systems = None

    def create_player(self, name: str) -> Player:
        """创建玩家"""
        player = Player(name=name)
        player.location = "qixiazhen"  # 使用地点ID而非名称

        # 设置为当前玩家
        self.player = player

        # 添加到七侠镇
        qixia = self.world.get_location("qixiazhen")
        if qixia:
            qixia.npcs.append(player.name)

        return player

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
        if self.simple_tui:
            print(welcome_text)

    def _process_command(self, command: str) -> str:
        """处理命令"""
        if not command:
            return ""

        # 检查是否是快捷键
        if command == "__F5__":
            success, msg = self.save_manager.quick_save()
            return f"[F5快速存档] {msg}" if success else f"[F5存档失败] {msg}"

        if command == "__F6__":
            success, msg = self.save_manager.quick_load()
            if success:
                # 重新设置命令解析器的玩家引用
                self.command_parser = CommandParser(self)
                return f"[F6快速读档] {msg}"
            return f"[F6读档失败] {msg}"

        # 检查是否处于对话模式
        if self.current_dialogue:
            # 检查是否退出对话
            if command.lower() in ["bye", "goodbye", "再见", "离开", "退出", "end", "q", "quit"]:
                npc_name = self.current_dialogue.get("npc", {}).name if self.current_dialogue.get("npc") else "NPC"
                self.current_dialogue = None
                return f"\n你结束了与{npc_name}的对话。"
            
            # 处理对话输入
            return self._handle_dialogue_input(command)

        # 解析命令
        cmd_name, args = self.command_parser.parse(command)

        # Help 命令使用分页显示（无论是否有参数）
        if cmd_name in ("help", "h", "?", "帮助"):
            result = self.command_parser.execute(self.player, cmd_name, args)
            if result and hasattr(self, "tui") and self.tui:
                title = f" 帮助: {args[0]} " if args else " 帮助 "
                self.tui.show_paginated(result, title=title, color=5)
            return ""

        # 执行命令
        result = self.command_parser.execute(self.player, cmd_name, args)

        # 自动存档（每N次命令）
        if self.save_manager:
            auto_msg = self.save_manager.auto_save()
            if auto_msg:
                result = f"{result}\n{auto_msg}" if result else auto_msg

        return result if result else ""

    def _handle_dialogue_input(self, command: str) -> str:
        """处理对话模式下的输入（非流式，保持兼容）"""
        if not self.current_dialogue:
            return ""
        
        npc = self.current_dialogue.get("npc")
        options = self.current_dialogue.get("options", [])
        engine = self.current_dialogue.get("engine")
        
        if not npc or not engine:
            self.current_dialogue = None
            return "对话状态异常，已退出对话。"
        
        # 检查是否是数字选择
        if command.strip().isdigit():
            choice_num = int(command.strip())
            if 1 <= choice_num <= len(options):
                # 使用流式生成来提供更好的体验
                full_response = ""
                for chunk in self._stream_dialogue_response(npc, str(choice_num)):
                    full_response += chunk
                
                result = f"【{npc.name}】\n{full_response}\n\n"
                result += "你可以继续对话，输入数字选择选项，或直接输入文字，输入'离开'结束对话。"
                return result
            else:
                return f"无效的选择。请输入 1-{len(options)} 之间的数字，或输入文字直接对话。"
        
        # 自然语言对话 - 使用流式生成
        full_response = ""
        for chunk in self._stream_dialogue_response(npc, command):
            full_response += chunk
        
        result = f"【{npc.name}】\n{full_response}\n\n"
        result += "你可以继续对话，输入数字选择选项，或直接输入文字，输入'离开'结束对话。"
        return result
    
    def _stream_dialogue_input(self, command: str):
        """处理对话模式下的输入 - 流式输出版本
        
        Yields:
            str: 每次输出一小段文本
        """
        if not self.current_dialogue:
            yield ""
            return
        
        npc = self.current_dialogue.get("npc")
        options = self.current_dialogue.get("options", [])
        
        if not npc:
            self.current_dialogue = None
            yield "对话状态异常，已退出对话。"
            return
        
        # 输出头部
        yield f"【{npc.name}】\n"
        
        # 获取输入内容
        user_input = str(command) if command.strip().isdigit() else command
        
        # 流式输出AI回复
        from core.ai_npc import stream_talk_to_npc
        for chunk in stream_talk_to_npc(npc, self.player, user_input, self.world):
            yield chunk
        
        yield "\n\n你可以继续对话，输入数字选择选项，或直接输入文字，输入'离开'结束对话。"
    
    def _stream_dialogue_response(self, npc, user_input: str):
        """流式获取对话回复"""
        from core.ai_npc import stream_talk_to_npc
        yield from stream_talk_to_npc(npc, self.player, user_input, self.world)

    def _update_world(self):
        """更新世界状态"""
        current_time = time.time()
        if current_time - self.last_update >= self.tick_interval:
            # 推进时间
            self.world.update(self.time_ratio)

            # 更新NPC
            self.npc_manager.update_all(self.world, self.player)

            # 执行八卦传播（记忆系统）
            if self.world_memory:
                try:
                    npcs = list(self.npc_manager.npcs.values())
                    self.world_memory.simulate_gossip_tick(npcs)
                except Exception as e:
                    logger.debug(f"八卦传播执行失败: {e}")

            # 更新AI系统
            if self.ai_manager:
                try:
                    # 更新所有NPC大脑
                    self.ai_manager.update_all_npc_brains()

                    # 检查并生成世界事件
                    events = self.ai_manager.check_and_generate_world_events()
                    for event in events:
                        logger.info(f"世界事件: {event.title}")
                except Exception as e:
                    logger.debug(f"AI系统更新失败: {e}")

            # 更新游戏子系统（Tutorial + Gameplay + World Dynamics）
            if self.game_systems:
                try:
                    self.game_systems.tick()
                except Exception as e:
                    logger.debug(f"游戏子系统更新失败: {e}")

            self.last_update = current_time

    def _game_loop_simple(self):
        """简化版游戏循环（无TUI）"""
        self._show_welcome()

        # 创建玩家
        name = input("\n请输入你的名字：").strip()
        if not name:
            name = "无名侠客"

        self.player = self.create_player(name)
        self.command_parser = CommandParser(self)

        # 初始化存档管理器
        self.save_manager = SaveManager(self)

        print(f"\n欢迎，{self.player.name}！")
        print("你来到了七侠镇，开始了你的江湖之旅...")
        print("输入 help 查看命令列表。\n")
        print("提示：每5次命令自动存档，可随时输入 save 手动存档")

        # 检查是否需要启动新手教程
        if self.game_systems:
            self._check_tutorial()

        # 初始化简化TUI
        self.simple_tui = SimpleTUI()

        self.running = True
        self.last_update = time.time()

        while self.running:
            try:
                # 清屏并显示状态
                self.simple_tui.clear_screen()
                self.simple_tui.print_header()
                self.simple_tui.print_status(self.player)

                # 显示场景
                scene = self.world.get_scene_description(
                    self.player.location, self.player, self.npc_manager
                )
                self.simple_tui.print_scene(scene)

                # 获取输入
                command = self.simple_tui.get_input()

                # 处理命令
                if command:
                    # 检查是否是对话模式下的输入（需要流式输出）
                    if self.current_dialogue and command.lower() not in ["bye", "goodbye", "再见", "离开", "退出", "end", "q", "quit"]:
                        # 对话模式：使用流式输出
                        print(f"\n【{self.current_dialogue['npc'].name}】")
                        print("", end="", flush=True)
                        
                        full_response = ""
                        for chunk in self._stream_dialogue_input(command):
                            print(chunk, end="", flush=True)
                            full_response += chunk
                        print()  # 最后换行
                        input("\n按回车继续...")
                    else:
                        # 普通模式
                        result = self._process_command(command)
                        if result:
                            print("\n" + result)
                            input("\n按回车继续...")

                # 更新世界
                self._update_world()

            except KeyboardInterrupt:
                print("\n\n感谢游玩！")
                break
            except Exception as e:
                logger.error(f"游戏循环错误: {e}")
                print(f"\n错误：{e}")
                input("按回车继续...")

    def _game_loop_tui(self):
        """TUI游戏循环"""
        # 创建TUI
        config = UIConfig()
        if self.mobile_mode:
            config.width = 40
            config.height = 60

        self.tui = MUDTUI(config)

        # 启动TUI
        def tui_main(stdscr):
            self.tui.init_screen(stdscr)

            # 显示欢迎
            welcome = f"""
欢迎，{self.player.name}！
你来到了七侠镇，开始了你的江湖之旅...
输入 help 查看命令列表。
"""

            # 初始场景
            scene = self.world.get_scene_description(self.player.location, self.player)
            self.tui.update_scene(scene)
            self.tui.update_status(self.player)
            self.tui.add_output(welcome, 5)

            # 关键：立即刷新所有窗口
            self.tui.refresh_all()
            self.tui.update_input()
            curses.doupdate()

            self.running = True
            self.last_update = time.time()

            # 主循环
            while self.running:
                try:
                    # 更新输入显示（保持光标位置）
                    self.tui.update_input()
                    self.tui.refresh_all()
                    curses.doupdate()

                    # 获取输入
                    command = self.tui.get_input()

                    if command:
                        # 处理命令
                        result = self._process_command(command)
                        if result:
                            self.tui.add_output(result)

                        # 更新显示
                        scene = self.world.get_scene_description(
                            self.player.location, self.player, self.npc_manager
                        )
                        self.tui.update_scene(scene)
                        self.tui.update_status(self.player)

                        # 命令处理后刷新
                        self.tui.refresh_all()
                        curses.doupdate()

                    # 更新世界
                    self._update_world()

                    time.sleep(0.05)

                except KeyboardInterrupt:
                    break
                except Exception as e:
                    self.tui.add_output(f"错误: {e}", 4)

        import curses

        curses.wrapper(tui_main)

    def start(self):
        """启动游戏"""
        if self.use_tui:
            # 先创建玩家（在普通模式下）
            print("正在启动 TUI 模式...")
            print("请确保终端窗口足够大（建议 80x24 或更大）")
            input("按回车继续...")

            self._show_welcome()
            name = input("\n请输入你的名字：").strip()
            if not name:
                name = "无名侠客"

            self.player = self.create_player(name)
            self.command_parser = CommandParser(self)

            # 初始化存档管理器
            self.save_manager = SaveManager(self)

            # 启动TUI模式
            self._game_loop_tui()
        else:
            # 简化模式
            self._game_loop_simple()

    def start_mobile(self):
        """启动手机竖屏模式"""
        self.mobile_mode = True
        self.start()

    def save_game(self, slot: str = "manual") -> tuple[bool, str]:
        """保存游戏（使用存档管理器）"""
        if not self.save_manager:
            return False, "存档管理器未初始化"
        return self.save_manager.save(slot=slot)

    def load_game(self, player_name: str = None) -> tuple[bool, str]:
        """加载游戏"""
        if not self.save_manager:
            return False, "存档管理器未初始化"
        return self.save_manager.load(player_name=player_name)

    def list_saves(self) -> list:
        """列出所有存档"""
        if not self.save_manager:
            return []
        return self.save_manager.list_saves()

    def broadcast_event(
        self,
        event_type: str,
        description: str,
        location: str,
        participants: list = None,
        priority: float = 0.5,
    ):
        """
        广播游戏事件到记忆系统

        Args:
            event_type: 事件类型 (combat, dialogue, trade, etc.)
            description: 事件描述
            location: 发生地点
            participants: 参与者列表
            priority: 事件优先级 (0-1)
        """
        if not self.world_memory:
            return

        try:
            from core.memory.base import GameEvent

            event = GameEvent(
                event_type=event_type,
                description=description,
                location=location,
                participants=participants or [],
                priority=priority,
            )

            npcs = list(self.npc_manager.npcs.values())
            self.world_memory.broadcast_event(event, npcs)
        except Exception as e:
            logger.debug(f"事件广播失败: {e}")

    def get_memory_stats(self) -> dict:
        """获取记忆系统统计信息"""
        if not self.world_memory:
            return {"error": "记忆系统未初始化"}
        return self.world_memory.get_global_stats()

    def _check_tutorial(self):
        """检查并启动新手教程"""
        if not self.player or not self.game_systems:
            return
        
        progress = self.game_systems.get_player_tutorial(self.player.name)
        
        if progress.is_complete():
            return
        
        # 获取当前教程步骤
        step = self.game_systems.tutorial_manager.get_current_step(self.player.name)
        if step:
            # 显示教程内容（简化版）
            from core.tutorial import LearningProfileManager
            profile = self.game_systems.learning_profile_manager.get_profile(self.player.name)
            content = step.get_content(profile.dominant_style)
            
            print("\n" + "="*50)
            print(f"【新手教程】{step.title}")
            print("="*50)
            print(content)
            print("="*50 + "\n")
            
            # 如果是第一步，询问是否跳过
            if progress.current_step_index == 0:
                skip = input("是否跳过教程？(y/n): ").lower().strip() == 'y'
                if skip:
                    self.game_systems.tutorial_manager.skip_tutorial(self.player.name)
                    print("已跳过教程。\n")

    def cleanup_memories(self, days: int = 30) -> int:
        """
        清理旧记忆

        Args:
            days: 保留天数

        Returns:
            int: 删除的记忆数量
        """
        if not self.world_memory:
            return 0

        total_deleted = 0
        for manager in self.world_memory.npc_managers.values():
            try:
                deleted = manager.cleanup_old_memories(days)
                total_deleted += deleted
            except Exception as e:
                logger.debug(f"清理记忆失败: {e}")

        return total_deleted

    def generate_dynamic_quest(self, theme: str | None = None):
        """
        为玩家生成动态任务

        Args:
            theme: 任务主题类型，None时自动推荐

        Returns:
            DynamicQuest | None: 生成的任务
        """
        if not self.ai_manager:
            return None

        if not self.player:
            return None

        try:
            quest = self.ai_manager.generate_quest_for_player(self.player, theme)
            if quest:
                # 添加到玩家任务列表
                self.player.active_quests.append(quest)
                return quest
        except Exception as e:
            logger.error(f"生成动态任务失败: {e}")

        return None

    def get_ai_npc_response(self, npc_id: str, player_input: str) -> str:
        """
        获取NPC的AI对话回复

        Args:
            npc_id: NPC ID
            player_input: 玩家输入

        Returns:
            str: NPC回复
        """
        if not self.ai_manager:
            return ""

        npc = self.npc_manager.get_npc(npc_id)
        if not npc:
            return ""

        try:
            import asyncio
            result = asyncio.run(self.ai_manager.process_dialogue(
                npc, self.player.name, player_input
            ))
            return result.get("response", "")
        except Exception as e:
            logger.error(f"AI对话失败: {e}")
            return ""

    def check_milestones(self) -> list:
        """检查并返回新解锁的里程碑"""
        if not self.game_systems or not self.player:
            return []
        
        # 构建玩家统计
        player_stats = {
            "level": getattr(self.player, 'level', 1),
            "locations_discovered": len(getattr(self.player, 'discovered_locations', [])),
            "npcs_met": len(getattr(self.player, 'met_npcs', [])),
            "friends": 0,  # 可以从社交系统获取
            "battles_won": getattr(self.player, 'battles_won', 0),
            "quests_completed": len(getattr(self.player, 'completed_quests', [])),
        }
        
        new_milestones = self.game_systems.check_player_milestones(
            self.player.name, player_stats
        )
        
        # 显示庆祝文本
        for milestone in new_milestones:
            celebration = self.game_systems.milestone_system.generate_celebration_text(milestone)
            print("\n" + celebration + "\n")
        
        return new_milestones

    def get_world_report(self) -> dict:
        """获取世界状态报告"""
        if not self.game_systems:
            return {"error": "系统未初始化"}
        return self.game_systems.get_world_report()

    def get_exp_multiplier(self, activity_type: str = "quest") -> float:
        """获取当前经验倍数（考虑反刷级）"""
        if not self.game_systems or not self.player:
            return 1.0
        return self.game_systems.get_exp_multiplier(self.player.name, activity_type)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="综武世界 MUD")
    parser.add_argument("--simple", action="store_true", help="使用简化模式（无TUI）")
    parser.add_argument("--mobile", action="store_true", help="手机竖屏模式")

    args = parser.parse_args()

    game = GameV2(use_tui=not args.simple, mobile_mode=args.mobile)
    game.initialize()

    if args.mobile:
        game.start_mobile()
    else:
        game.start()


if __name__ == "__main__":
    main()
