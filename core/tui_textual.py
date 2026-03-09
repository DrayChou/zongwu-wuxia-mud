# -*- coding: utf-8 -*-
"""
Textual 版 MUD 界面 - 现代化终端 UI
"""
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container
from textual.widgets import Footer, Header, Input, Label, RichLog, Static


class ScenePanel(Static):
    """场景显示面板"""

    DEFAULT_CSS = """
    ScenePanel {
        width: 100%;
        height: 100%;
        border: solid green;
        padding: 1;
    }
    """

    def __init__(self):
        super().__init__()
        self.scene_text = "🏯 七侠镇\n\n这里是关中七侠镇，一个繁华的小镇。\n街道两旁店铺林立，人来人往。\n\n你可以看到：\n- 同福客栈\n- 十八里铺\n- 镇西口\n\n[方向: 北 南 东 西]"

    def compose(self) -> ComposeResult:
        yield Label(self.scene_text, id="scene-content")

    def update_scene(self, text: str):
        """更新场景描述"""
        self.scene_text = text
        content = self.query_one("#scene-content", Label)
        content.update(text)


class StatusPanel(Static):
    """状态面板"""

    DEFAULT_CSS = """
    StatusPanel {
        width: 100%;
        height: 100%;
        border: solid yellow;
        padding: 1;
    }
    """

    def compose(self) -> ComposeResult:
        yield Label("【侠客状态】", classes="panel-title")
        yield Label("")
        yield Label("[bold]姓名:[/bold] 无名侠客", id="status-name")
        yield Label("[bold]称号:[/bold] 江湖小虾米", id="status-title")
        yield Label("")
        yield Label("[green]气血: 100/100[/green]", id="status-hp")
        yield Label("[blue]内力: 50/50[/blue]", id="status-mp")
        yield Label("[yellow]体力: 80/100[/yellow]", id="status-stamina")
        yield Label("")
        yield Label("[bold]位置:[/bold] 七侠镇", id="status-location")
        yield Label("[bold]时间:[/bold] 辰时", id="status-time")


class MessagePanel(RichLog):
    """消息输出面板"""

    DEFAULT_CSS = """
    MessagePanel {
        width: 100%;
        height: 100%;
        border: solid blue;
        padding: 1;
    }
    """

    def __init__(self):
        super().__init__()
        self.auto_scroll = True

    def on_mount(self):
        """初始化消息"""
        self.write("[dim]欢迎来到综武世界...[/dim]")
        self.write("[dim]输入 'help' 查看帮助[/dim]")
        self.write("")

    def add_message(self, message: str, msg_type: str = "normal"):
        """添加消息"""
        color_map = {
            "normal": "white",
            "success": "green",
            "warning": "yellow",
            "error": "red",
            "info": "cyan",
        }
        color = color_map.get(msg_type, "white")
        self.write(f"[{color}]{message}[/{color}]")


class MUDTextual(App):
    """Textual MUD 主应用"""

    CSS = """
    /* 主屏幕布局 - 桌面端 */
    Screen {
        layout: grid;
        grid-size: 3 2;
        grid-columns: 2fr 1fr 1fr;
        grid-rows: 1fr 4;
    }

    /* 场景面板 - 占左侧两格高度 */
    #scene-container {
        row-span: 1;
        height: 100%;
    }

    /* 右侧面板容器 */
    #right-panels {
        column-span: 2;
        layout: grid;
        grid-size: 1 2;
        grid-rows: 1fr 2fr;
        height: 100%;
    }

    /* 输入区域 */
    #input-container {
        column-span: 3;
        height: 3;
        dock: bottom;
    }

    Input {
        width: 100%;
    }

    /* 移动端适配 (< 60列) */
    @media (max-width: 60) {
        Screen {
            grid-size: 1 4;
            grid-rows: 2fr 1fr 2fr 3;
        }

        #scene-container {
            row-span: 1;
            column-span: 1;
        }

        #right-panels {
            column-span: 1;
            grid-size: 2 1;
            grid-columns: 1fr 1fr;
        }

        #input-container {
            column-span: 1;
        }
    }

    /* 面板标题样式 */
    .panel-title {
        text-style: bold;
        text-align: center;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "退出"),
        Binding("ctrl+l", "clear", "清屏"),
        Binding("up", "history_up", "上一条"),
        Binding("down", "history_down", "下一条"),
    ]

    def __init__(self):
        super().__init__()
        self.command_history = []
        self.history_index = 0
        self.current_location = "qixiazhen"

    def compose(self) -> ComposeResult:
        """构建界面"""
        yield Header(show_clock=True)

        # 场景面板
        with Container(id="scene-container"):
            yield ScenePanel()

        # 右侧面板（状态 + 消息）
        with Container(id="right-panels"):
            yield StatusPanel()
            yield MessagePanel()

        # 输入区
        with Container(id="input-container"):
            yield Input(placeholder="输入命令 (help 查看帮助, Ctrl+Q 退出)...", id="command-input")

        yield Footer()

    def on_mount(self):
        """界面加载完成"""
        self.query_one("#command-input", Input).focus()
        self.add_message("欢迎来到综武世界！", "success")
        self.add_message("你来到了七侠镇，开始了你的江湖之旅...", "info")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """处理命令输入"""
        input_widget = self.query_one("#command-input", Input)
        command = event.value.strip()

        if not command:
            return

        # 记录历史
        self.command_history.append(command)
        self.history_index = len(self.command_history)

        # 显示输入的命令
        self.add_message(f"> {command}", "normal")

        # 处理命令
        result = self.process_command(command)
        if result:
            self.add_message(result["message"], result["type"])

        # 清空输入框
        input_widget.value = ""

    def process_command(self, command: str) -> dict:
        """处理游戏命令"""
        parts = command.lower().split()
        if not parts:
            return None

        cmd = parts[0]
        args = parts[1:]

        commands = {
            "help": self.cmd_help,
            "look": self.cmd_look,
            "go": self.cmd_go,
            "status": self.cmd_status,
            "say": self.cmd_say,
            "quit": self.cmd_quit,
            "n": lambda: self.cmd_go(["north"]),
            "s": lambda: self.cmd_go(["south"]),
            "e": lambda: self.cmd_go(["east"]),
            "w": lambda: self.cmd_go(["west"]),
        }

        handler = commands.get(cmd)
        if handler:
            try:
                if args:
                    return handler(args)
                return handler()
            except TypeError:
                return handler()
        else:
            return {"message": f"未知命令: {cmd}，输入 help 查看帮助", "type": "error"}

    def cmd_help(self) -> dict:
        """帮助命令"""
        help_text = """
[bold]常用命令：[/bold]
  [green]look[/green]       - 查看周围环境
  [green]go <方向>[/green]  - 移动 (n/s/e/w 或 north/south/east/west)
  [green]status[/green]    - 查看状态
  [green]say <内容>[/green] - 说话
  [green]help[/green]       - 显示帮助
  [green]quit[/green]       - 退出游戏

[dim]方向缩写: n(北) s(南) e(东) w(西)[/dim]
        """
        return {"message": help_text, "type": "info"}

    def cmd_look(self) -> dict:
        """查看环境"""
        scenes = {
            "七侠镇": "🏯 七侠镇\n\n繁华的关中重镇，同福客栈坐落于此。\n街道两旁店铺林立，江湖人士往来不绝。",
            "十八里铺": "🌳 十八里铺\n\n七侠镇外的驿站，通往各地的必经之地。\n路边有一家茶摊，可供路人歇脚。",
            "终南山": "⛰️ 终南山\n\n山势雄伟，云雾缭绕。\n这里是全真教的地盘，远处可见重阳宫。",
        }
        scene = scenes.get(self.current_location, "一片未知之地...")

        # 更新场景面板
        scene_panel = self.query_one(ScenePanel)
        scene_panel.update_scene(scene)

        return {"message": "你环顾四周...", "type": "success"}

    def cmd_go(self, direction) -> dict:
        """移动命令"""
        if isinstance(direction, list):
            direction = direction[0] if direction else ""

        locations = {
            "七侠镇": {"north": "十八里铺", "south": "终南山"},
            "十八里铺": {"south": "七侠镇"},
            "终南山": {"north": "七侠镇"},
        }

        dir_map = {
            "north": "北",
            "n": "北",
            "south": "南",
            "s": "南",
            "east": "东",
            "e": "东",
            "west": "西",
            "w": "西",
        }

        current_exits = locations.get(self.current_location, {})
        next_location = current_exits.get(direction)

        if next_location:
            self.current_location = next_location
            # 更新状态面板
            status_panel = self.query_one(StatusPanel)
            location_label = status_panel.query_one("#status-location", Label)
            location_label.update(f"[bold]位置:[/bold] {self.current_location}")

            # 触发 look
            self.cmd_look()

            return {
                "message": f"你向{dir_map.get(direction, direction)}方走去，来到了{next_location}...",
                "type": "success",
            }
        else:
            return {"message": "这个方向没有路可走", "type": "warning"}

    def cmd_status(self) -> dict:
        """查看状态"""
        status = f"""
[bold]【侠客状态】[/bold]

姓名: 无名侠客
称号: 江湖小虾米
位置: {self.current_location}

[green]气血: 100/100[/green]
[blue]内力: 50/50[/blue]
[yellow]体力: 80/100[/yellow]

武功: 基础拳脚 Lv.10
      基础轻功 Lv.10
"""
        return {"message": status, "type": "info"}

    def cmd_say(self, words=None) -> dict:
        """说话"""
        if words:
            message = " ".join(words)
            return {"message": f'你说道："{message}"', "type": "normal"}
        return {"message": "你要说什么？", "type": "warning"}

    def cmd_quit(self) -> dict:
        """退出"""
        self.exit()
        return {"message": "感谢游玩，江湖再见！", "type": "success"}

    def add_message(self, message: str, msg_type: str = "normal"):
        """添加消息到消息面板"""
        message_panel = self.query_one(MessagePanel)
        message_panel.add_message(message, msg_type)

    def action_clear(self):
        """清屏"""
        message_panel = self.query_one(MessagePanel)
        message_panel.clear()

    def action_history_up(self):
        """历史上翻"""
        if self.command_history and self.history_index > 0:
            self.history_index -= 1
            input_widget = self.query_one("#command-input", Input)
            input_widget.value = self.command_history[self.history_index]

    def action_history_down(self):
        """历史下翻"""
        if self.history_index < len(self.command_history) - 1:
            self.history_index += 1
            input_widget = self.query_one("#command-input", Input)
            input_widget.value = self.command_history[self.history_index]
        else:
            self.history_index = len(self.command_history)
            input_widget = self.query_one("#command-input", Input)
            input_widget.value = ""


def main():
    """启动 Textual MUD"""
    app = MUDTextual()
    app.run()


if __name__ == "__main__":
    main()
