# -*- coding: utf-8 -*-
"""
MUD命令系统
解析和执行玩家命令
"""
from collections.abc import Callable
from dataclasses import dataclass

from .achievement import get_achievement_manager
from .ai_npc import stream_talk_to_npc, talk_to_npc
from .audio import get_audio_manager
from .combat import get_combat_manager
from .event_manager import get_event_manager
from .item_manager import get_item_manager
from .life_skills import get_life_skill_manager
from .quest import get_quest_manager
from .ranking import get_ranking_manager
from .shop import get_shop_manager


@dataclass
class Command:
    """命令定义"""

    name: str
    aliases: list[str]  # 别名
    handler: Callable  # 处理函数
    description: str
    usage: str
    min_args: int = 0
    max_args: int = 10
    stream_handler: Callable | None = None  # 流式处理函数（返回生成器）


class CommandParser:
    """命令解析器"""

    def __init__(self, game):
        self.game = game
        self.commands: dict[str, Command] = {}
        self.aliases: dict[str, str] = {}  # 别名 -> 主命令

        self._register_default_commands()

    def _register_default_commands(self):
        """注册默认命令"""
        # 移动命令
        self.register(
            Command(
                name="north",
                aliases=["n", "北", "向北"],
                handler=self.cmd_move,
                description="向北移动",
                usage="north 或 北",
            )
        )
        self.register(
            Command(
                name="south",
                aliases=["s", "南", "向南"],
                handler=self.cmd_move,
                description="向南移动",
                usage="south 或 南",
            )
        )
        self.register(
            Command(
                name="east",
                aliases=["e", "东", "向东"],
                handler=self.cmd_move,
                description="向东移动",
                usage="east 或 东",
            )
        )
        self.register(
            Command(
                name="west",
                aliases=["w", "西", "向西"],
                handler=self.cmd_move,
                description="向西移动",
                usage="west 或 西",
            )
        )
        self.register(
            Command(
                name="go",
                aliases=["goto", "去", "前往", "移动"],
                handler=self.cmd_go,
                description="前往某地",
                usage="go <地点> 或 去 <地点>",
                min_args=1,
            )
        )

        # 观察命令
        self.register(
            Command(
                name="look",
                aliases=["l", "看", "查看", "观察"],
                handler=self.cmd_look,
                description="观察环境或对象",
                usage="look [对象] 或 看",
            )
        )
        self.register(
            Command(
                name="map",
                aliases=["m", "地图"],
                handler=self.cmd_map,
                description="查看地图",
                usage="map 或 地图",
            )
        )
        self.register(
            Command(
                name="examine",
                aliases=["ex", "inspect", "详细", "详情"],
                handler=self.cmd_examine,
                description="查看物品详情",
                usage="examine <物品名> 或 详情 <物品名>",
            )
        )

        # 交互命令
        self.register(
            Command(
                name="talk",
                aliases=["t", "chat", "对话", "交谈", "说话"],
                handler=self.cmd_talk,
                description="与NPC对话",
                usage="talk <NPC> 或 对话 <NPC>",
                min_args=1,
                stream_handler=self.cmd_talk_stream,
            )
        )
        self.register(
            Command(
                name="ask",
                aliases=["a", "问", "询问", "打听"],
                handler=self.cmd_ask,
                description="询问NPC",
                usage="ask <NPC> about <话题> 或 问 <NPC> <话题>",
                min_args=2,
            )
        )

        # 战斗命令
        self.register(
            Command(
                name="attack",
                aliases=["atk", "hit", "kill", "攻击", "打", "杀", "战斗"],
                handler=self.cmd_attack,
                description="攻击目标",
                usage="attack <目标> 或 攻击 <目标>",
                min_args=1,
            )
        )
        self.register(
            Command(
                name="use",
                aliases=["cast", "使用", "施放", "施展"],
                handler=self.cmd_use,
                description="使用武功或技能",
                usage="use <武功> [目标] 或 使用 <武功>",
            )
        )
        self.register(
            Command(
                name="flee",
                aliases=["escape", "run", "逃跑", "逃", "跑"],
                handler=self.cmd_flee,
                description="逃跑",
                usage="flee 或 逃跑",
            )
        )

        # 物品命令
        self.register(
            Command(
                name="inventory",
                aliases=["i", "inv", "背包", "包裹", "物品"],
                handler=self.cmd_inventory,
                description="查看背包",
                usage="inventory 或 背包",
            )
        )
        self.register(
            Command(
                name="get",
                aliases=["pick", "take", "捡", "拾取", "拿"],
                handler=self.cmd_get,
                description="拾取物品",
                usage="get <物品> 或 捡 <物品>",
                min_args=1,
            )
        )
        self.register(
            Command(
                name="drop",
                aliases=["put", "丢", "丢弃", "扔"],
                handler=self.cmd_drop,
                description="丢弃物品",
                usage="drop <物品> 或 丢 <物品>",
                min_args=1,
            )
        )
        self.register(
            Command(
                name="equip",
                aliases=["wear", "wield", "装备", "穿戴", "佩戴"],
                handler=self.cmd_equip,
                description="装备物品",
                usage="equip <物品> 或 装备 <物品>",
                min_args=1,
            )
        )
        self.register(
            Command(
                name="unequip",
                aliases=["remove", "卸下", "卸装", "脱下"],
                handler=self.cmd_unequip,
                description="卸下装备",
                usage="unequip <部位> 或 卸下 <部位>",
                min_args=1,
            )
        )

        # 生活命令
        self.register(
            Command(
                name="rest",
                aliases=["sleep", "休息", "睡觉"],
                handler=self.cmd_rest,
                description="休息恢复",
                usage="rest 或 休息",
            )
        )
        self.register(
            Command(
                name="practice",
                aliases=["prac", "lian", "练功", "修炼", "练习"],
                handler=self.cmd_practice,
                description="练功",
                usage="practice [武功] 或 练功 [武功]",
            )
        )
        self.register(
            Command(
                name="meditate",
                aliases=["dazuo", "med", "打坐", "冥想", "运功"],
                handler=self.cmd_meditate,
                description="打坐恢复内力",
                usage="meditate 或 打坐",
            )
        )
        self.register(
            Command(
                name="eat",
                aliases=["chi", "吃", "进食", "用膳"],
                handler=self.cmd_eat,
                description="进食",
                usage="eat [食物] 或 吃 [食物]",
            )
        )
        self.register(
            Command(
                name="heal",
                aliases=["cure", "zhiliao", "治疗", "疗伤", "医治"],
                handler=self.cmd_heal,
                description="治疗自己或他人",
                usage="heal [目标] 或 治疗 [目标]",
            )
        )

        # 状态命令
        self.register(
            Command(
                name="status",
                aliases=["st", "hp", "状态", "属性", "自身"],
                handler=self.cmd_status,
                description="查看状态",
                usage="status 或 状态",
            )
        )
        self.register(
            Command(
                name="skills",
                aliases=["sk", "gongfu", "武功", "技能", "功夫"],
                handler=self.cmd_skills,
                description="查看武功",
                usage="skills 或 武功",
            )
        )
        self.register(
            Command(
                name="reputation",
                aliases=["rep", "shengwang", "声望", "名气", "名声"],
                handler=self.cmd_reputation,
                description="查看声望",
                usage="reputation 或 声望",
            )
        )

        # 任务命令
        self.register(
            Command(
                name="quest",
                aliases=["q", "任务", "任务列表", " quests"],
                handler=self.cmd_quest,
                description="查看任务",
                usage="quest [list|complete|abandon] 或 任务",
            )
        )

        # 商店命令
        self.register(
            Command(
                name="shop",
                aliases=["store", "商店", "店铺", "买卖"],
                handler=self.cmd_shop,
                description="查看/使用商店",
                usage="shop [buy|sell|service] 或 商店",
            )
        )
        self.register(
            Command(
                name="buy",
                aliases=["购买", "买"],
                handler=self.cmd_buy,
                description="购买物品",
                usage="buy <物品> 或 购买 <物品>",
                min_args=1,
            )
        )
        self.register(
            Command(
                name="sell",
                aliases=["出售", "卖"],
                handler=self.cmd_sell,
                description="出售物品",
                usage="sell <物品> 或 出售 <物品>",
                min_args=1,
            )
        )

        # 成就命令
        self.register(
            Command(
                name="achievement",
                aliases=["ach", "成就", "成就列表"],
                handler=self.cmd_achievement,
                description="查看成就",
                usage="achievement [list|check] 或 成就",
            )
        )

        # 排行榜命令
        self.register(
            Command(
                name="ranking",
                aliases=["rank", "排行", "榜", "排行榜", "榜单"],
                handler=self.cmd_ranking,
                description="查看排行榜",
                usage="ranking [类别] 或 排行",
            )
        )

        # 生活技能命令
        self.register(
            Command(
                name="gather",
                aliases=["采集", "mine", "fish", "挖矿", "钓鱼", "采集资源"],
                handler=self.cmd_gather,
                description="采集资源",
                usage="gather <采集点> 或 采集",
            )
        )
        self.register(
            Command(
                name="craft",
                aliases=["制作", "forge", "锻造", "炼制"],
                handler=self.cmd_craft,
                description="制作物品",
                usage="craft <配方> 或 制作 <配方>",
            )
        )

        # 事件命令
        self.register(
            Command(
                name="event",
                aliases=["events", "事件", "随机事件"],
                handler=self.cmd_event,
                description="处理随机事件",
                usage="event [choose <选项>] 或 事件",
            )
        )

        # 音效命令
        self.register(
            Command(
                name="audio",
                aliases=["sound", "音效", "声音", "音乐"],
                handler=self.cmd_audio,
                description="音效控制",
                usage="audio [on|off|status|list] 或 音效",
            )
        )

        # 系统命令
        self.register(
            Command(
                name="help",
                aliases=["h", "?", "帮助", "说明", "命令列表"],
                handler=self.cmd_help,
                description="查看帮助",
                usage="help [命令] 或 帮助",
            )
        )
        self.register(
            Command(
                name="save",
                aliases=["savegame", "存档", "保存", "保存游戏"],
                handler=self.cmd_save,
                description="保存游戏",
                usage="save 或 存档",
            )
        )
        self.register(
            Command(
                name="load",
                aliases=["loadgame", "读档", "加载", "读取存档"],
                handler=self.cmd_load,
                description="加载游戏",
                usage="load [玩家名] 或 读档",
            )
        )
        self.register(
            Command(
                name="saves",
                aliases=["listsaves", "存档列表", "存档列表"],
                handler=self.cmd_saves,
                description="列出存档",
                usage="saves 或 存档列表",
            )
        )
        self.register(
            Command(
                name="quit",
                aliases=["exit", "bye", "退出", "离开", "再见"],
                handler=self.cmd_quit,
                description="退出游戏",
                usage="quit 或 退出",
            )
        )

        # 学习/拜师命令
        self.register(
            Command(
                name="learn",
                aliases=["学", "学习", "拜师"],
                handler=self.cmd_learn,
                description="学习武功",
                usage="learn <武功> from <NPC> 或 向 <NPC> 学习 <武功>",
                min_args=1,
            )
        )
        self.register(
            Command(
                name="master",
                aliases=["师傅", "师父", "拜师"],
                handler=self.cmd_master,
                description="拜师相关",
                usage="master [list|info] 或 师傅",
            )
        )

    def register(self, cmd: Command):
        """注册命令"""
        self.commands[cmd.name] = cmd
        for alias in cmd.aliases:
            self.aliases[alias] = cmd.name

    def parse(self, input_str: str) -> tuple[str, list[str]]:
        """解析命令
        返回: (命令名, 参数列表)
        """
        input_str = input_str.strip()
        if not input_str:
            return "", []

        parts = input_str.split()
        cmd_name = parts[0].lower()
        args = parts[1:]

        # 解析别名
        if cmd_name in self.aliases:
            cmd_name = self.aliases[cmd_name]

        return cmd_name, args

    def execute(self, player, cmd_name: str, args: list[str]) -> str:
        """执行命令"""
        if not cmd_name:
            return "请输入命令。"

        # 检查是否在战斗中
        from .combat import CombatState, get_combat_manager

        combat_manager = get_combat_manager()
        combat = combat_manager.get_combat(player.name)
        if combat:
            # 在战斗状态下，命令交给战斗系统处理
            result = combat_manager.process_command(player, cmd_name, args)
            # 检查战斗是否结束
            if combat.state in [
                CombatState.PLAYER_WON,
                CombatState.PLAYER_LOST,
                CombatState.ESCAPED,
            ]:
                combat_manager.end_combat(player.name)
            return result

        # 检查是否是对话中的数字选择（需要 game 实例）
        if self.game and cmd_name.isdigit() and self.game.current_dialogue:
            return self._handle_dialogue_choice(player, int(cmd_name))

        # 如果在对话状态且输入不是命令，则作为自然语言对话处理（需要 game 实例）
        if self.game and self.game.current_dialogue and cmd_name not in self.commands:
            npc = self.game.current_dialogue.get("npc")
            engine = self.game.current_dialogue.get("engine")
            if npc and engine:
                # 将完整输入作为对话内容
                full_input = " ".join([cmd_name] + args)
                response = engine.generate_response(player.name, full_input, self.game.world)
                return response

        cmd = self.commands.get(cmd_name)
        if not cmd:
            return f"未知命令：{cmd_name}。输入 help 查看帮助。"

        # 参数数量检查
        if len(args) < cmd.min_args:
            return f"参数不足。用法：{cmd.usage}"

        try:
            # 对于移动命令，将命令名作为方向参数传递
            if cmd.name in ["north", "south", "east", "west", "up", "down"] and not args:
                return cmd.handler(player, [cmd.name])
            return cmd.handler(player, args)
        except Exception as e:
            return f"命令执行出错：{str(e)}"

    def execute_streaming(self, player, cmd_name: str, args: list[str]):
        """流式执行命令（用于 LLM 对话等）

        Args:
            player: 玩家对象
            cmd_name: 命令名称
            args: 命令参数

        Yields:
            str: 每次返回一小段文本
        """
        if not cmd_name:
            yield "请输入命令。"
            return

        cmd = self.commands.get(cmd_name)
        if not cmd:
            yield f"未知命令：{cmd_name}。输入 help 查看帮助。"
            return

        # 检查是否有流式处理器
        if cmd.stream_handler:
            try:
                yield from cmd.stream_handler(player, args)
            except Exception as e:
                yield f"命令执行出错：{str(e)}"
        else:
            # 回退到普通执行
            try:
                result = cmd.handler(player, args)
                yield result
            except Exception as e:
                yield f"命令执行出错：{str(e)}"

    def _handle_dialogue_choice(self, player, choice_num: int) -> str:
        """处理对话中的数字选择 - 使用AI系统"""
        if not self.game.current_dialogue:
            return "当前没有进行对话。"

        npc = self.game.current_dialogue.get("npc")
        engine = self.game.current_dialogue.get("engine")
        options = self.game.current_dialogue.get("options", [])

        if not npc or choice_num < 1 or choice_num > len(options):
            return f"无效的选择。请输入 1-{len(options)} 之间的数字。"

        # 获取选择的选项
        desc, action = options[choice_num - 1]

        # 使用AI引擎处理选项（不立即清除对话状态，允许继续对话）
        if engine:
            # 将选项编号作为输入传给AI引擎
            response = engine.generate_response(player.name, str(choice_num), self.game.world)
            # 保持对话状态，允许继续交互
            return response

        # 清除对话状态
        self.game.current_dialogue = None
        return f"你选择了：{desc}"

    # ========== 命令处理函数 ==========

    def cmd_move(self, player, args: list[str]) -> str:
        """方向移动命令 - 由n/s/e/w触发"""
        if not args:
            return "请指定方向：北(north/n)、南(south/s)、东(east/e)、西(west/w)"

        direction = args[0].lower()
        direction_map = {
            "北": "north",
            "向北": "north",
            "n": "north",
            "north": "north",
            "南": "south",
            "向南": "south",
            "s": "south",
            "south": "south",
            "东": "east",
            "向东": "east",
            "e": "east",
            "east": "east",
            "西": "west",
            "向西": "west",
            "w": "west",
            "west": "west",
            "上": "up",
            "向上": "up",
            "u": "up",
            "up": "up",
            "下": "down",
            "向下": "down",
            "d": "down",
            "down": "down",
        }

        # 方向的中文名称
        direction_cn_names = {
            "north": "北",
            "south": "南",
            "east": "东",
            "west": "西",
            "up": "上",
            "down": "下",
        }

        direction = direction_map.get(direction, direction)
        direction_cn = direction_cn_names.get(direction, direction)

        # 获取当前位置
        current_loc = self.game.world.get_location(player.location)
        if not current_loc:
            return "你不知道自己在哪里..."

        # 根据方向找到目标地点
        target_loc = self._find_location_by_direction(current_loc, direction)

        if not target_loc:
            direction_names = {
                "north": "北方",
                "south": "南方",
                "east": "东方",
                "west": "西方",
                "up": "上方",
                "down": "下方",
            }
            return f"该方向({direction_names.get(direction, direction)})没有可去的路。"

        # 执行移动
        travel_time = current_loc.connections.get(target_loc.id, 60)
        player.location = target_loc.id
        player.stamina -= 5

        # 更新NPC位置信息
        if player.name in current_loc.npcs:
            current_loc.npcs.remove(player.name)
        target_loc.npcs.append(player.name)

        result = (
            f"你向{direction_cn}方走去，到达了{target_loc.display_name}，耗时{travel_time}分钟。\n"
        )
        result += self.game.world.get_scene_description(target_loc.id, player, self.game.npc_manager)

        return result

    def _find_location_by_direction(self, current_loc, direction: str):
        """根据方向找到目标地点"""
        # 方向对应的坐标偏移
        direction_offsets = {
            "north": (0, -30),  # 北：y减小
            "south": (0, 30),  # 南：y增大
            "east": (30, 0),  # 东：x增大
            "west": (-30, 0),  # 西：x减小
            "up": (0, -30),  # 上：等同于北
            "down": (0, 30),  # 下：等同于南
        }

        if direction not in direction_offsets:
            return None

        dx, dy = direction_offsets[direction]
        best_match = None
        best_score = -1

        # 遍历所有连接的地点，找到最符合方向的
        for conn_id in current_loc.connections:
            conn_loc = self.game.world.get_location(conn_id)
            if not conn_loc:
                continue

            # 计算方向向量
            diff_x = conn_loc.x - current_loc.x
            diff_y = conn_loc.y - current_loc.y

            # 计算方向匹配分数
            score = 0
            if dx != 0 and diff_x * dx > 0:  # x方向匹配
                score += abs(diff_x)
            if dy != 0 and diff_y * dy > 0:  # y方向匹配
                score += abs(diff_y)

            # 只选择正确方向上的地点
            if score > best_score:
                best_score = score
                best_match = conn_loc

        return best_match

    def cmd_go(self, player, args: list[str]) -> str:
        """前往某地"""
        destination = args[0]

        # 获取当前位置
        current_loc = self.game.world.get_location(player.location)
        if not current_loc:
            return "你不知道自己在哪里..."

        # 检查是否是有效目的地
        found_dest = None
        for conn_id in current_loc.connections:
            loc = self.game.world.get_location(conn_id)
            if loc and destination in [loc.id, loc.name]:
                found_dest = loc
                break

        if not found_dest:
            return f"你无法直接到达{destination}。"

        # 移动
        travel_time = current_loc.connections[found_dest.id]
        player.location = found_dest.id
        player.stamina -= 5

        # 更新NPC位置信息
        if player.name in current_loc.npcs:
            current_loc.npcs.remove(player.name)
        found_dest.npcs.append(player.name)

        result = f"你前往了{found_dest.name}，耗时{travel_time}分钟。\n"
        result += self.game.world.get_scene_description(found_dest.id, player, self.game.npc_manager)

        return result

    def cmd_look(self, player, args: list[str]) -> str:
        """观察"""
        if not args:
            # 观察环境
            return self.game.world.get_scene_description(player.location, player, self.game.npc_manager)

        target = args[0]

        # 查看NPC
        location = self.game.world.get_location(player.location)
        if location:
            for npc_id in location.npcs:
                npc = self.game.npc_manager.get_npc(npc_id)
                if npc and target in [npc.name, npc.id]:
                    desc = f"【{npc.name}】{npc.title}\n"
                    desc += f"{npc.position}"
                    if npc.sect:
                        desc += f" | {npc.sect}"
                    desc += "\n"
                    desc += f"看起来约{npc.age}岁。"
                    return desc

        return f"你没有看到{target}。"

    def cmd_examine(self, player, args: list[str]) -> str:
        """查看物品详情"""
        if not args:
            return "用法: examine <物品名>"

        target = args[0]

        # 检查是否是背包中的物品
        for item in player.inventory:
            if item.get("name") == target:
                item_manager = get_item_manager()
                return item_manager.get_item_info(target)

        # 检查是否已装备
        if player.equipped_weapon == target or player.equipped_armor == target:
            item_manager = get_item_manager()
            return item_manager.get_item_info(target)

        return f"你没有{target}。"

    def cmd_map(self, player, args: list[str]) -> str:
        """查看地图 - 显示当前区域和周围地点"""
        world = self.game.world
        current_loc = world.get_location(player.location)

        if not current_loc:
            return "你迷失在虚空中..."

        # 国家名称映射
        country_names = {
            "dasui": "大隋",
            "dasong": "大宋",
            "dajin": "大金",
            "xixia": "西夏",
            "tufan": "吐蕃",
            "dali": "大理",
            "daming": "大明",
            "mengyuan": "蒙元",
            "dalia": "大辽",
            "overseas": "海外",
        }

        # 构建地图输出
        lines = [
            "",
            "╔══════════════════════════════════════════════════════════════╗",
            f"║  【{current_loc.display_name}】                                        ",
            "╠══════════════════════════════════════════════════════════════╣",
            f"║  所属势力: {country_names.get(current_loc.country, current_loc.country):<10}                        ",
            f"║  危险等级: {'★' * current_loc.danger_level}{'☆' * (10 - current_loc.danger_level)}                        ",
            "╠══════════════════════════════════════════════════════════════╣",
            "║  可前往的地点:                                               ",
        ]

        # 计算方向并显示连接的地点
        def get_direction(from_loc, to_loc) -> str:
            dx = to_loc.x - from_loc.x
            dy = to_loc.y - from_loc.y
            if abs(dx) > abs(dy) * 1.5:
                return "东 →" if dx > 0 else "← 西"
            elif abs(dy) > abs(dx) * 1.5:
                return "南 ↓" if dy > 0 else "↑ 北"
            elif dx > 0 and dy > 0:
                return "东南 ↘"
            elif dx > 0 and dy < 0:
                return "东北 ↗"
            elif dx < 0 and dy > 0:
                return "西南 ↙"
            elif dx < 0 and dy < 0:
                return "西北 ↖"
            else:
                return "  ·"

        # 按距离排序连接的地点
        connections = []
        for conn_id, travel_time in current_loc.connections.items():
            conn_loc = world.get_location(conn_id)
            if conn_loc:
                direction = get_direction(current_loc, conn_loc)
                dist = (
                    (conn_loc.x - current_loc.x) ** 2 + (conn_loc.y - current_loc.y) ** 2
                ) ** 0.5
                connections.append((dist, direction, conn_loc, travel_time))

        connections.sort(key=lambda x: x[0])

        for _, direction, conn_loc, travel_time in connections[:6]:
            danger = "★" * conn_loc.danger_level
            line = f"║    {direction}  {conn_loc.display_name:<20} ({travel_time}分钟) {danger}"
            lines.append(line[:62] + " ║")

        # 显示当前地点的人物
        if current_loc.npcs:
            npc_names = []
            for npc_id in current_loc.npcs[:5]:
                npc = self.game.npc_manager.get_npc(npc_id)
                if npc:
                    npc_names.append(npc.name)
            if npc_names:
                lines.append("╠══════════════════════════════════════════════════════════════╣")
                npc_str = ", ".join(npc_names)
                if len(current_loc.npcs) > 5:
                    npc_str += f" 等{len(current_loc.npcs)}人"
                lines.append(
                    f"║  此处人物: {npc_str}"[:62]
                    + " " * (62 - len(f"║  此处人物: {npc_str}"[:62]))
                    + " ║"
                )

        # 简化的方向指南
        lines.extend(
            [
                "╠══════════════════════════════════════════════════════════════╣",
                "║                                                              ║",
                "║        ↑ 北          ★ = 当前位置                           ║",
                "║      ← · →          使用 'go <地点名>' 前往目的地            ║",
                "║        ↓ 南          使用 'look' 查看详细场景                ║",
                "║                                                              ║",
                "╚══════════════════════════════════════════════════════════════╝",
            ]
        )

        return "\n".join(lines)

    def cmd_talk(self, player, args: list[str]) -> str:
        """与NPC对话 - 使用AI系统"""
        npc_name = args[0]

        location = self.game.world.get_location(player.location)
        if not location:
            return "你不知道自己在哪里..."

        for npc_id in location.npcs:
            npc = self.game.npc_manager.get_npc(npc_id)
            if npc and npc_name in [npc.name, npc.id]:
                # 使用AI对话系统
                from .ai_npc import get_ai_engine

                engine = get_ai_engine(npc, self.game.data_path)

                # 获取关系状态描述
                impression = getattr(npc, "relationships", {}).get(player.name, 0)
                if impression > 50:
                    relation_desc = "面带微笑"
                elif impression > 0:
                    relation_desc = "点了点头"
                elif impression > -50:
                    relation_desc = "表情冷淡"
                else:
                    relation_desc = "眼中带着敌意"

                # 获取AI生成的开场白
                greeting = talk_to_npc(npc, player, "你好", self.game.world)

                result = f"【与{npc.name}对话】\n"
                result += f"{greeting}\n"
                result += f"（{npc.name}{relation_desc}）\n\n"

                # 获取对话选项
                options = engine.get_dialogue_options(player)

                result += "你可以：\n"
                result += "  [直接输入文字与NPC自然对话]\n"
                for i, (desc, _action) in enumerate(options[:5], 1):
                    result += f"  {i}. {desc}\n"

                # 存储当前对话状态
                self.game.current_dialogue = {"npc": npc, "options": options, "engine": engine}

                return result

        return f"这里没有人叫{npc_name}。"

    def cmd_talk_stream(self, player, args: list[str]):
        """与NPC对话 - 流式输出版本

        Yields:
            str: 每次返回一小段文本
        """
        npc_name = args[0]

        location = self.game.world.get_location(player.location)
        if not location:
            yield "你不知道自己在哪里..."
            return

        for npc_id in location.npcs:
            npc = self.game.npc_manager.get_npc(npc_id)
            if npc and npc_name in [npc.name, npc.id]:
                # 使用AI对话系统
                from .ai_npc import get_ai_engine

                engine = get_ai_engine(npc, self.game.data_path)

                # 获取关系状态描述
                impression = getattr(npc, "relationships", {}).get(player.name, 0)
                if impression > 50:
                    relation_desc = "面带微笑"
                elif impression > 0:
                    relation_desc = "点了点头"
                elif impression > -50:
                    relation_desc = "表情冷淡"
                else:
                    relation_desc = "眼中带着敌意"

                # 输出头部信息
                yield f"【与{npc.name}对话】\n"
                yield f"（{npc.name}{relation_desc}）\n\n"

                # 获取AI生成的开场白（流式）
                yield from stream_talk_to_npc(npc, player, "你好", self.game.world)

                yield "\n\n"

                # 获取对话选项
                options = engine.get_dialogue_options(player)

                yield "你可以：\n"
                yield "  [直接输入文字与NPC自然对话]\n"
                for i, (desc, _action) in enumerate(options[:5], 1):
                    yield f"  {i}. {desc}\n"

                # 存储当前对话状态
                self.game.current_dialogue = {"npc": npc, "options": options, "engine": engine}
                return

        yield f"这里没有人叫{npc_name}。"

    def cmd_ask(self, player, args: list[str]) -> str:
        """询问"""
        if len(args) < 3:
            return "用法：ask <NPC> about <话题>"

        npc_name = args[0]
        topic = args[2] if len(args) >= 3 else args[1]

        # 简化实现
        return f"你向{npc_name}询问了关于{topic}的事情..."

    def cmd_attack(self, player, args: list[str]) -> str:
        """攻击 - 使用完整战斗系统"""
        target = args[0]

        # 检查是否已经在战斗中
        combat_manager = get_combat_manager()
        existing_combat = combat_manager.get_combat(player.name)
        if existing_combat:
            return "你已经在战斗中了！"

        # 检查是否是NPC
        location = self.game.world.get_location(player.location)
        if location:
            for npc_id in location.npcs:
                npc = self.game.npc_manager.get_npc(npc_id)
                if npc and target in [npc.name, npc.id]:
                    # 开始战斗
                    return combat_manager.start_combat(player, npc)

        return f"这里没有{target}可以攻击。"

    def cmd_use(self, player, args: list[str]) -> str:
        """使用物品或武功"""
        if not args:
            return "你要使用什么？"

        target = args[0]

        # 检查是否是武功
        if target in player.skills:
            # 使用武功
            return f"你施展了{target}。"

        # 使用物品
        item_manager = get_item_manager()
        return item_manager.use_item(player, target)

    def cmd_inventory(self, player, args: list[str]) -> str:
        """查看背包"""
        if not player.inventory:
            return "你的背包是空的。"

        result = "【背包】\n"
        result += f"银两：{player.money}两\n\n"

        for item in player.inventory:
            result += f"- {item.get('name', '未知物品')}\n"

        return result

    def cmd_get(self, player, args: list[str]) -> str:
        """拾取"""
        item_name = args[0]

        location = self.game.world.get_location(player.location)
        if not location:
            return "你不知道自己在哪里..."

        for item in location.items:
            if item.get("name") == item_name:
                if player.add_item(item):
                    location.items.remove(item)
                    return f"你捡起了{item_name}。"
                else:
                    return "你的背包满了。"

        return f"这里没有{item_name}。"

    def cmd_drop(self, player, args: list[str]) -> str:
        """丢弃"""
        item_name = args[0]

        item = player.remove_item(item_name)
        if item:
            location = self.game.world.get_location(player.location)
            if location:
                location.items.append(item)
            return f"你丢弃了{item_name}。"

        return f"你没有{item_name}。"

    def cmd_equip(self, player, args: list[str]) -> str:
        """装备物品"""
        if not args:
            return "用法: equip <物品名> 或 equip -s 查看装备状态"

        if args[0] == "-s":
            item_manager = get_item_manager()
            return item_manager.get_equipment_status(player)

        item_name = args[0]

        # 检查是否是卸下装备
        if item_name in ["卸下", "unequip"]:
            if len(args) < 2:
                return "用法: equip 卸下 <武器|护甲>"
            slot = args[1]
            item_manager = get_item_manager()
            return item_manager.unequip(player, slot)

        # 装备物品
        item_manager = get_item_manager()
        return item_manager.use_item(player, item_name)

    def cmd_unequip(self, player, args: list[str]) -> str:
        """卸下装备"""
        if not args:
            return "用法: unequip <部位>（武器/护甲/饰品）"

        slot = args[0]
        item_manager = get_item_manager()
        return item_manager.unequip(player, slot)

    def cmd_flee(self, player, args: list[str]) -> str:
        """逃跑"""
        from .combat import get_combat_manager

        combat_manager = get_combat_manager()
        combat = combat_manager.get_combat(player.name)

        if not combat:
            return "你现在不需要逃跑。"

        return combat_manager.flee(player)

    def cmd_rest(self, player, args: list[str]) -> str:
        """休息"""
        return player.rest()

    def cmd_practice(self, player, args: list[str]) -> str:
        """练功"""
        return player.practice()

    def cmd_meditate(self, player, args: list[str]) -> str:
        """打坐"""
        return player.meditate()

    def cmd_eat(self, player, args: list[str]) -> str:
        """进食"""
        food = args[0] if args else None
        return player.eat(food)

    def cmd_heal(self, player, args: list[str]) -> str:
        """治疗"""
        if player.medical < 10:
            return "你的医术不够高明。"

        target_name = args[0] if args else player.name

        if target_name == player.name:
            heal_amount = player.medical // 2
            player.heal(heal_amount)
            return f"你给自己治疗，恢复了{heal_amount}点生命。"

        return f"你对{target_name}进行了治疗。"

    def cmd_status(self, player, args: list[str]) -> str:
        """查看状态"""
        return player.get_status_text()

    def cmd_skills(self, player, args: list[str]) -> str:
        """查看武功"""
        result = "【武功】\n"
        result += f"内功：{player.internal_skill} (Lv.{player.internal_level})\n\n"

        if player.skills:
            result += "已学武功：\n"
            for skill, level in sorted(player.skills.items(), key=lambda x: -x[1]):
                result += f"  {skill}: Lv.{level}\n"
        else:
            result += "你还没有学会任何武功。\n"

        # 生活技能
        result += "\n【生活技能】\n"
        result += f"医术：{player.medical}\n"
        result += f"毒术：{player.poison}\n"
        result += f"锻造：{player.forging}\n"
        result += f"烹饪：{player.cooking}\n"

        return result

    def cmd_reputation(self, player, args: list[str]) -> str:
        """查看声望"""
        result = "【声望】\n"
        result += f"江湖名声：{player.fame}\n"
        result += f"江湖恶名：{player.infamy}\n\n"

        result += "势力声望：\n"
        for faction, rep in sorted(player.reputation.items()):
            status = (
                "崇拜"
                if rep >= 80
                else (
                    "尊敬"
                    if rep >= 50
                    else (
                        "友好"
                        if rep > 0
                        else "中立" if rep == 0 else "敌对" if rep <= -50 else "仇恨"
                    )
                )
            )
            result += f"  {faction}: {rep} ({status})\n"

        return result

    def cmd_help(self, player, args: list[str]) -> str:
        """帮助"""
        if args:
            cmd_name = args[0]
            cmd = self.commands.get(cmd_name)
            if cmd:
                return f"【{cmd.name}】\n描述：{cmd.description}\n用法：{cmd.usage}"
            return f"未知命令：{cmd_name}"

        # 分类命令
        categories = {
            "移动": [
                ("go", "前往某地"),
                ("look", "观察环境"),
                ("map", "查看地图"),
            ],
            "交互": [
                ("talk", "与NPC对话"),
                ("ask", "询问NPC"),
            ],
            "战斗": [
                ("attack", "攻击目标"),
                ("use", "使用武功"),
            ],
            "修炼": [
                ("practice", "练功"),
                ("meditate", "打坐"),
                ("rest", "休息"),
                ("eat", "进食"),
            ],
            "状态": [
                ("status", "查看状态"),
                ("skills", "查看武功"),
                ("inventory", "查看背包"),
                ("reputation", "查看声望"),
            ],
            "商店": [
                ("shop", "查看商店"),
            ],
            "生活技能": [
                ("gather", "采集资源"),
                ("craft", "制作物品"),
            ],
            "成就": [
                ("achievement", "查看成就"),
            ],
            "排行榜": [
                ("ranking", "查看排行榜"),
            ],
            "事件": [
                ("event", "处理随机事件"),
            ],
            "存档": [
                ("save", "保存游戏"),
                ("load", "加载游戏"),
                ("saves", "列出存档"),
            ],
            "系统": [
                ("help", "查看帮助"),
                ("quit", "退出游戏"),
            ],
        }

        result = "【常用命令】\n"
        result += "=" * 60 + "\n"

        # 按分类显示，每行2-3列
        for category, commands in categories.items():
            result += f"\n【{category}】\n"

            # 每行显示3个命令
            for i in range(0, len(commands), 3):
                line_commands = commands[i : i + 3]
                line_parts = []
                for cmd_name, desc in line_commands:
                    # 获取命令别名
                    cmd = self.commands.get(cmd_name)
                    aliases = cmd.aliases[0] if cmd and cmd.aliases else ""
                    alias_str = f"({aliases})" if aliases else ""
                    line_parts.append(f"  {cmd_name}{alias_str:<6} - {desc}")

                # 格式化列
                if len(line_parts) == 1:
                    result += line_parts[0] + "\n"
                elif len(line_parts) == 2:
                    result += f"{line_parts[0]:<28} {line_parts[1]}\n"
                else:
                    result += f"{line_parts[0]:<22} {line_parts[1]:<22} {line_parts[2]}\n"

        result += "\n" + "=" * 60
        result += "\n💡 F5=快速存档 | F6=快速读档 | 每5次命令自动存档"
        result += "\n💡 输入 help <命令> 查看详细说明"

        return result

    def cmd_quit(self, player, args: list[str]) -> str:
        """退出"""
        self.game.running = False
        return "感谢游玩！期待下次再见。"

    def cmd_save(self, player, args: list[str]) -> str:
        """保存游戏"""
        slot = args[0] if args else "manual"
        success, result = self.game.save_game(slot=slot)
        if success:
            return f"✓ {result}"
        return f"✗ {result}"

    def cmd_load(self, player, args: list[str]) -> str:
        """加载游戏"""
        player_name = args[0] if args else None
        success, result = self.game.load_game(player_name)
        if success:
            # 重新设置当前玩家引用
            return f"✓ {result}"
        return f"✗ {result}"

    def cmd_saves(self, player, args: list[str]) -> str:
        """列出存档"""
        saves = self.game.list_saves()
        if not saves:
            return "没有找到存档。"

        result = "【存档列表】\n"
        result += "=" * 60 + "\n"

        # 分类显示
        auto_saves = [s for s in saves if s.slot.startswith("auto")]
        quick_saves = [s for s in saves if s.slot.startswith("quick")]
        manual_saves = [
            s
            for s in saves
            if s.slot not in ["auto", "quick"] and not s.slot.startswith(("auto", "quick"))
        ]

        if auto_saves:
            result += "\n📁 自动存档:\n"
            for save in auto_saves[:3]:
                result += f"   [{save.slot}] {save.player_name} - {save.location}\n"
                result += f"       {save.game_time} | {save.saved_at}\n"

        if quick_saves:
            result += "\n⚡ 快速存档 (F5/F6):\n"
            for save in quick_saves[:3]:
                result += f"   [{save.slot}] {save.player_name} - {save.location}\n"
                result += f"       {save.game_time} | {save.saved_at}\n"

        if manual_saves:
            result += "\n💾 手动存档:\n"
            for save in manual_saves[:10]:
                result += f"   [{save.slot}] {save.player_name} ({save.title})\n"
                result += f"       位置: {save.location} | {save.game_time}\n"

        result += "\n" + "=" * 60
        result += "\n💡 提示: F5=快速存档 | F6=快速读档 | 每5次命令自动存档"

        return result

    def cmd_quest(self, player, args: list[str]) -> str:
        """查看任务"""
        quest_manager = get_quest_manager()

        if not args:
            # 显示进行中的任务
            return quest_manager.get_quest_log(player)

        subcmd = args[0].lower()

        if subcmd in ["list", "l", "列表"]:
            # 显示可接任务
            available = quest_manager.get_available_quests(player)
            if not available:
                return "当前没有可接取的任务。"

            result = "【可接任务】\n"
            for quest in available[:10]:
                result += f"\n{quest.get('name')} [{quest.get('type', '支线')}]\n"
                result += f"  {quest.get('description', '')[:50]}...\n"
                if quest.get("level_requirement", 1) > 1:
                    result += f"  等级要求: {quest.get('level_requirement')}\n"
            return result

        elif subcmd in ["complete", "c", "完成"]:
            if len(args) < 2:
                return "用法: quest complete <任务ID>"
            quest_id = args[1]
            return quest_manager.complete_quest(player, quest_id)

        elif subcmd in ["abandon", "a", "放弃"]:
            if len(args) < 2:
                return "用法: quest abandon <任务ID>"
            quest_id = args[1]
            return quest_manager.abandon_quest(player, quest_id)

        return "用法: quest [list|complete|abandon]"

    def cmd_shop(self, player, args: list[str]) -> str:
        """商店命令"""
        shop_manager = get_shop_manager()
        location = player.location

        # 获取当前地点的商店
        shops = shop_manager.get_shops_at_location(location)
        if not shops:
            return "这里没有商店。"

        if not args:
            # 显示商店列表
            result = f"【{location}的商店】\n"
            for i, shop in enumerate(shops, 1):
                result += f"{i}. {shop.name} - {shop.description[:30]}...\n"
            result += "\n使用: shop <商店名> 进入商店"
            return result

        subcmd = args[0].lower()

        # 查找指定商店
        target_shop = None
        for shop in shops:
            if subcmd in [shop.name.lower(), shop.id.lower()]:
                target_shop = shop
                break

        if not target_shop:
            # 可能是购买/出售命令
            if len(args) >= 2:
                shop = shops[0]  # 默认第一个商店
                if subcmd == "buy":
                    item_idx = args[1]
                    # 获取商品列表
                    items = list(shop.items.keys())
                    try:
                        idx = int(item_idx) - 1
                        if 0 <= idx < len(items):
                            return shop.buy(player, items[idx])
                    except (ValueError, IndexError):
                        pass
                    return "无效的商品编号。"

                elif subcmd == "sell":
                    item_name = args[1]
                    return shop.sell(player, item_name)

                elif subcmd == "service":
                    try:
                        service_idx = int(args[1]) - 1
                        return shop.use_service(player, service_idx)
                    except (ValueError, IndexError):
                        return "无效的服务编号。"

            return f"没有找到商店：{subcmd}"

        # 显示商店详情
        if len(args) == 1:
            return target_shop.get_display_text()

        # 处理商店操作
        action = args[1].lower() if len(args) > 1 else ""

        if action == "buy":
            if len(args) < 3:
                return "用法: shop <商店> buy <商品编号>"
            try:
                item_idx = int(args[2]) - 1
                items = list(target_shop.items.keys())
                if 0 <= item_idx < len(items):
                    return target_shop.buy(player, items[item_idx])
                return "无效的商品编号。"
            except (ValueError, IndexError):
                return "用法: shop <商店> buy <商品编号>"

        elif action == "sell":
            if len(args) < 3:
                return "用法: shop <商店> sell <物品名>"
            item_name = args[2]
            return target_shop.sell(player, item_name)

        elif action == "service":
            if len(args) < 3:
                return "用法: shop <商店> service <服务编号>"
            try:
                service_idx = int(args[2]) - 1
                return target_shop.use_service(player, service_idx)
            except (ValueError, IndexError):
                return "无效的服务编号。"

        return target_shop.get_display_text()

    def cmd_achievement(self, player, args: list[str]) -> str:
        """成就命令"""
        achievement_manager = get_achievement_manager()

        if not args:
            # 显示所有成就
            return achievement_manager.get_all_achievements(player)

        subcmd = args[0].lower()

        if subcmd in ["list", "l", "列表"]:
            return achievement_manager.get_all_achievements(player)

        elif subcmd in ["check", "c", "检查"]:
            if len(args) < 2:
                return "用法: achievement check <成就ID>"
            achievement_id = args[1]
            return achievement_manager.get_achievement_status(player, achievement_id)

        return "用法: achievement [list|check <成就ID>]"

    def cmd_gather(self, player, args: list[str]) -> str:
        """采集命令"""
        life_skill_manager = get_life_skill_manager()

        if not args:
            # 显示当前地点的采集点
            spots = life_skill_manager.get_gathering_spots_at_location(player.location)
            if not spots:
                return "这里没有可以采集的资源。"

            result = f"【{player.location}的采集点】\n"
            for spot in spots:
                skill_req = f"(需要{spot.skill_type.value}Lv.{spot.min_level})"
                result += f"• {spot.name} {skill_req}\n"
            result += "\n使用: gather <采集点名称> 进行采集"
            return result

        spot_name = args[0]

        # 查找采集点
        spots = life_skill_manager.get_gathering_spots_at_location(player.location)
        for spot in spots:
            if spot_name in [spot.id, spot.name] or spot_name in spot.name:
                return life_skill_manager.gather(player, spot.id)

        return f"没有找到采集点：{spot_name}"

    def cmd_craft(self, player, args: list[str]) -> str:
        """制作命令"""
        life_skill_manager = get_life_skill_manager()

        if not args:
            # 显示可制作的配方
            recipes = life_skill_manager.get_available_recipes(player)
            if not recipes:
                return "你还没有学会任何配方。"

            result = "【可制作的配方】\n"
            for recipe in recipes[:15]:
                result += f"• {recipe.name} ({recipe.skill_type.value})\n"
            result += "\n使用: craft <配方ID> 进行制作"
            return result

        if args[0] == "info":
            if len(args) < 2:
                return "用法: craft info <配方ID>"
            return life_skill_manager.get_recipe_info(args[1])

        recipe_id = args[0]
        return life_skill_manager.craft(player, recipe_id)

    def cmd_ranking(self, player, args: list[str]) -> str:
        """排行榜命令"""
        ranking_manager = get_ranking_manager()

        if not args:
            # 显示玩家在所有排行榜的情况
            return ranking_manager.show_player_ranks(player)

        subcmd = args[0].lower()

        # 支持的排行榜类型
        category_map = {
            "level": "等级榜",
            "wealth": "财富榜",
            "combat": "战力榜",
            "reputation": "声望榜",
            "sect": "门派榜",
        }

        if subcmd in ["list", "l", "列表"]:
            # 列出所有排行榜类型
            result = "【排行榜类别】\n"
            for cat_id, cat_name in category_map.items():
                result += f"  {cat_id} - {cat_name}\n"
            result += "\n使用: ranking <类别> 查看具体榜单"
            return result

        if subcmd in category_map:
            limit = 10
            if len(args) > 1:
                import contextlib

                with contextlib.suppress(ValueError):
                    limit = int(args[1])
            return ranking_manager.get_ranking(subcmd, limit)

        return f"未知的排行榜类型：{subcmd}\n使用 'ranking list' 查看可用类型。"

    def cmd_event(self, player, args: list[str]) -> str:
        """事件命令"""
        event_manager = get_event_manager()

        if not args:
            # 显示当前活跃事件
            active_events = event_manager.get_active_events(player.location)
            if not active_events:
                return "当前没有进行中的事件。"

            result = "【进行中的事件】\n"
            for evt in active_events:
                event_data = event_manager.events.get(evt.event_id)
                if event_data:
                    result += f"• {event_data.name}\n"
            return result

        subcmd = args[0].lower()

        if subcmd in ["choose", "c", "选择"]:
            if len(args) < 2:
                return "用法: event choose <选项编号>"
            try:
                choice_idx = int(args[1]) - 1
                # 获取最近的事件
                active = event_manager.get_active_events()
                if active:
                    return event_manager.make_choice(player, active[0].event_id, choice_idx)
                return "没有进行中的事件。"
            except Exception as e:
                return f"无效的选择：{e}"

        if subcmd in ["trigger", "t", "触发"]:
            # 手动触发随机事件（测试用）
            result = event_manager.check_random_event(player, player.location)
            return result or "没有触发任何事件。"

        return "用法: event [choose <编号>|trigger]"

    def cmd_audio(self, player, args: list[str]) -> str:
        """音频命令: audio [on|off|toggle|volume <0-100>|status|list|test <音效名>]"""

        audio_manager = get_audio_manager()

        if not args:
            # 显示音频状态
            return audio_manager.get_status()

        subcmd = args[0].lower()

        if subcmd in ["on", "开启"]:
            audio_manager.enable()
            return "音效系统已开启。"

        if subcmd in ["off", "关闭"]:
            audio_manager.disable()
            return "音效系统已关闭。"

        if subcmd in ["toggle", "切换"]:
            new_state = audio_manager.toggle()
            return f"音效系统已{'开启' if new_state else '关闭'}。"

        if subcmd in ["volume", "vol", "音量"]:
            if len(args) < 2:
                return f"当前音量: {audio_manager.volume}%"
            try:
                volume = int(args[1])
                audio_manager.set_volume(volume)
                return f"音量已设置为 {audio_manager.volume}%"
            except ValueError:
                return "音量必须是0-100之间的数字。"

        if subcmd in ["status", "状态"]:
            return audio_manager.get_status()

        if subcmd in ["list", "列表"]:
            return audio_manager.list_sounds()

        if subcmd in ["test", "测试", "play", "播放"]:
            if len(args) < 2:
                return "用法: audio test <音效名>\n可用音效: " + ", ".join(
                    audio_manager.sounds.keys()
                )
            sound_id = args[1]
            indicator = audio_manager.play(sound_id)
            if indicator:
                return f"播放音效 '{sound_id}' {indicator}"
            return f"未知的音效 '{sound_id}'。使用 'audio list' 查看可用音效。"

        return "用法: audio [on|off|toggle|volume <0-100>|status|list|test <音效名>]"

    def cmd_buy(self, player, args: list[str]) -> str:
        """购买物品"""
        if not args:
            return "用法: buy <物品> 或 购买 <物品>"

        shop_manager = get_shop_manager()
        location = player.location
        shops = shop_manager.get_shops_at_location(location)

        if not shops:
            return "这里没有商店。"

        # 使用第一个商店
        shop = shops[0]
        item_name = " ".join(args)

        # 尝试按编号购买
        try:
            idx = int(item_name) - 1
            items = list(shop.items.keys())
            if 0 <= idx < len(items):
                return shop.buy(player, items[idx])
        except ValueError:
            pass

        # 按名称购买
        return shop.buy(player, item_name)

    def cmd_sell(self, player, args: list[str]) -> str:
        """出售物品"""
        if not args:
            return "用法: sell <物品> 或 出售 <物品>"

        shop_manager = get_shop_manager()
        location = player.location
        shops = shop_manager.get_shops_at_location(location)

        if not shops:
            return "这里没有商店。"

        shop = shops[0]
        item_name = " ".join(args)
        return shop.sell(player, item_name)

    def cmd_learn(self, player, args: list[str]) -> str:
        """学习武功"""
        if not args:
            return "用法: learn <武功名> [from <NPC>] 或 学习 <武功名>"

        # 解析参数
        skill_name = None
        teacher_name = None

        # 检查是否有 "from" 或 "向"
        if "from" in args:
            idx = args.index("from")
            skill_name = " ".join(args[:idx])
            teacher_name = " ".join(args[idx + 1 :])
        elif "向" in args:
            idx = args.index("向")
            skill_name = (
                " ".join(args[:idx])
                if idx > 0
                else " ".join(args[idx + 2 :]) if len(args) > idx + 2 else None
            )
            teacher_name = args[idx + 1] if len(args) > idx + 1 else None
        else:
            skill_name = " ".join(args)

        if not skill_name:
            return "请指定要学习的武功。"

        # 查找附近的NPC
        location = self.game.world.get_location(player.location)
        if not location:
            return "你不知道自己在哪里..."

        # 获取地点的NPC
        npcs_here = location.npcs
        if not npcs_here:
            return "这里没有人可以教你武功。"

        # 如果指定了老师
        if teacher_name:
            teacher = None
            for npc_id in npcs_here:
                npc = self.game.npc_manager.get_npc(npc_id)
                if npc and (teacher_name in npc.name or teacher_name == npc_id):
                    teacher = npc
                    break
            if not teacher:
                return f"这里没有叫 {teacher_name} 的人。"
        else:
            # 自动选择一个可以教武功的NPC
            teacher = None
            for npc_id in npcs_here:
                npc = self.game.npc_manager.get_npc(npc_id)
                if npc and npc.skills:
                    teacher = npc
                    break
            if not teacher:
                return "这里没有人可以教你武功。"

        # 检查老师是否会这门武功
        if skill_name not in teacher.skills:
            return f"{teacher.name}说：我不会这门武功，无法传授于你。"

        # 检查玩家是否已学会
        if skill_name in player.skills:
            return f"你已经学会了{skill_name}。"

        # 学习武功
        player.skills[skill_name] = 1  # 初学等级为1
        return f"{teacher.name}传授了你「{skill_name}」，你初步掌握了这门武功的精髓。"

    def cmd_master(self, player, args: list[str]) -> str:
        """拜师相关"""
        if not args or args[0] in ["list", "列表", "l"]:
            # 列出可能的师父
            location = self.game.world.get_location(player.location)
            if not location:
                return "你不知道自己在哪里..."

            npcs_here = location.npcs
            if not npcs_here:
                return "这里没有人可以拜师。"

            result = "【可以拜师的人】\n"
            count = 0
            for npc_id in npcs_here:
                npc = self.game.npc_manager.get_npc(npc_id)
                if npc and npc.skills:
                    count += 1
                    result += f"• {npc.name}"
                    if npc.title:
                        result += f"（{npc.title}）"
                    result += f" - 会 {len(npc.skills)} 门武功\n"

            if count == 0:
                return "这里没有人可以拜师。"

            result += "\n使用: talk <NPC> 与之对话，然后请求拜师"
            return result

        if args[0] in ["info", "信息", "i"]:
            if len(args) < 2:
                if player.master:
                    master = self.game.npc_manager.get_npc(player.master)
                    if master:
                        return f"你的师父是：{master.name}"
                    return f"你的师父ID：{player.master}"
                return "你还没有拜师。"

            # 查看指定NPC信息
            npc_name = " ".join(args[1:])
            npc = self.game.npc_manager.get_npc(npc_name)
            if not npc:
                return f"没有找到 {npc_name}。"

            result = f"【{npc.name}】\n"
            if npc.title:
                result += f"称号：{npc.title}\n"
            if npc.sect:
                result += f"门派：{npc.sect}\n"
            result += f"武功：{', '.join(npc.skills.keys()) if npc.skills else '无'}\n"
            return result

        return "用法: master [list|info <NPC>]"
