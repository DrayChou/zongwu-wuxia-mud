# -*- coding: utf-8 -*-
"""
MUD文本用户界面 (TUI)
支持自适应分辨率和分区刷新
"""
import contextlib
import os
import queue
import threading
import time
from dataclasses import dataclass

# 尝试导入curses，Windows需要单独处理
try:
    import curses

    HAS_CURSES = True
except ImportError:
    HAS_CURSES = False
    import logging

    logging.getLogger("tui").warning("curses模块不可用，使用简化模式")

# 尝试导入 wcwidth 用于正确处理中文宽度
try:
    from wcwidth import wcswidth, wcwidth
    HAS_WCWIDTH = True
except ImportError:
    HAS_WCWIDTH = False
    # 简化的回退实现
    def wcwidth(char: str) -> int:
        """简化的字符宽度计算，假设ASCII为1，其他为2"""
        if len(char) == 1:
            code = ord(char)
            # CJK字符范围（简化判断）
            if (0x4E00 <= code <= 0x9FFF or  # CJK统一表意文字
                0x3000 <= code <= 0x303F or  # CJK符号和标点
                0xFF00 <= code <= 0xFFEF or  # 全角ASCII/半角片假名
                0x3400 <= code <= 0x4DBF):   # CJK扩展A
                return 2
        return 1 if char else 0
    
    def wcswidth(text: str) -> int:
        """计算字符串的显示宽度"""
        return sum(wcwidth(c) for c in text)


class UISize:
    """UI尺寸配置"""

    # 最小分辨率
    MIN_WIDTH = 40
    MIN_HEIGHT = 20

    # 默认分辨率 (可以设置为小屏幕)
    DEFAULT_WIDTH = 80
    DEFAULT_HEIGHT = 24

    # 小屏幕模式 (手机竖屏)
    MOBILE_WIDTH = 40
    MOBILE_HEIGHT = 60


@dataclass
class UIConfig:
    """UI配置"""

    width: int = 80
    height: int = 24

    # 分区比例
    map_ratio: float = 0.3  # 地图/场景区域占比
    status_ratio: float = 0.25  # 状态区域占比
    output_ratio: float = 0.35  # 输出区域占比
    input_ratio: float = 0.1  # 输入区域占比

    # 颜色配置
    use_color: bool = True

    # 自动刷新间隔(秒)
    refresh_interval: float = 0.5


class MUDTUI:
    """MUD文本用户界面"""

    def __init__(self, config: UIConfig | None = None):
        self.config = config or UIConfig()
        self.stdscr = None
        self.running = False

        # 窗口组件
        self.map_win = None  # 地图/场景窗口
        self.status_win = None  # 状态窗口
        self.output_win = None  # 输出窗口
        self.input_win = None  # 输入窗口
        self.command_win = None  # 命令提示窗口

        # 内容缓冲区
        self.output_buffer: list[str] = []
        self.max_buffer_lines = 1000
        self.visible_output_lines = []

        # 分页显示状态
        self.paginating = False  # 是否处于分页模式
        self.pagination_lines: list[tuple[str, int]] = []  # 分页内容 [(行文本, 颜色)]
        self.pagination_page = 0  # 当前页码
        self.pagination_total_pages = 0  # 总页数
        self.pagination_title = ""  # 分页标题

        # 输入处理
        self.input_buffer = ""
        self.input_history: list[str] = []
        self.history_index = 0
        self.cursor_pos = 0
        self.utf8_buffer = bytearray()  # UTF-8多字节缓冲

        # 消息队列
        self.message_queue = queue.Queue()

        # 屏幕尺寸
        self.screen_height = 0
        self.screen_width = 0

        # 自适应模式
        self.is_mobile_mode = False

    def init_screen(self, stdscr):
        """初始化屏幕"""
        self.stdscr = stdscr

        # 设置curses模式
        curses.cbreak()  # 即时输入模式
        curses.noecho()  # 不回显输入
        self.stdscr.keypad(True)  # 启用功能键
        self.stdscr.nodelay(True)  # 非阻塞输入

        # 启用UTF-8支持（如果可用）
        with contextlib.suppress(AttributeError, curses.error):
            curses.set_escdelay(25)  # 减少ESC键延迟

        # 设置locale支持UTF-8
        import locale

        with contextlib.suppress(locale.Error):
            locale.setlocale(locale.LC_ALL, "")

        # 初始化颜色
        if curses.has_colors() and self.config.use_color:
            curses.start_color()
            self._init_colors()

        # 获取屏幕尺寸
        self._update_screen_size()

        # 创建窗口
        self._create_windows()

        self.running = True

    def _init_colors(self):
        """初始化颜色对"""
        # 定义颜色对 (前景色, 背景色)
        curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_BLACK)  # 默认
        curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)  # 成功/生命
        curses.init_pair(3, curses.COLOR_YELLOW, curses.COLOR_BLACK)  # 警告/金币
        curses.init_pair(4, curses.COLOR_RED, curses.COLOR_BLACK)  # 危险/敌人
        curses.init_pair(5, curses.COLOR_CYAN, curses.COLOR_BLACK)  # 信息/NPC
        curses.init_pair(6, curses.COLOR_MAGENTA, curses.COLOR_BLACK)  # 特殊
        curses.init_pair(7, curses.COLOR_BLUE, curses.COLOR_BLACK)  # 地点

        # 高亮颜色
        curses.init_pair(8, curses.COLOR_BLACK, curses.COLOR_WHITE)  # 选中/高亮

    def _update_screen_size(self):
        """更新屏幕尺寸"""
        self.screen_height, self.screen_width = self.stdscr.getmaxyx()

        # 检查是否小屏幕模式
        self.is_mobile_mode = self.screen_width < 60

        # 确保最小尺寸
        if self.screen_height < UISize.MIN_HEIGHT:
            self.screen_height = UISize.MIN_HEIGHT
        if self.screen_width < UISize.MIN_WIDTH:
            self.screen_width = UISize.MIN_WIDTH

    def _create_windows(self):
        """创建分区窗口"""
        h = self.screen_height
        w = self.screen_width

        if self.is_mobile_mode:
            # 手机竖屏模式 - 简化布局
            # 上半部分: 场景描述
            # 下半部分: 输入
            map_h = h // 2
            self.map_win = curses.newwin(map_h, w, 0, 0)

            # 状态栏在底部
            status_h = 3
            self.status_win = curses.newwin(status_h, w, h - status_h - 1, 0)

            # 输入区
            self.input_win = curses.newwin(1, w, h - 1, 0)

            # 输出区嵌入场景区
            self.output_win = None

        else:
            # 桌面模式 - 完整布局
            # 左侧面板: 地图/场景 (30%宽度)
            left_w = int(w * self.config.map_ratio)
            map_h = h - 3
            self.map_win = curses.newwin(map_h, left_w, 0, 0)

            # 右上面板: 状态 (25%高度)
            status_h = int(h * self.config.status_ratio)
            self.status_win = curses.newwin(status_h, w - left_w, 0, left_w)

            # 右中面板: 输出 (剩余高度 - 输入区)
            input_h = 2
            output_h = h - status_h - input_h
            self.output_win = curses.newwin(output_h, w - left_w, status_h, left_w)

            # 底部: 输入区
            self.input_win = curses.newwin(input_h, w, h - input_h, 0)

        # 启用滚动
        if self.map_win:
            self.map_win.scrollok(True)
        if self.output_win:
            self.output_win.scrollok(True)

    def _draw_borders(self):
        """绘制边框"""
        try:
            if self.map_win and not self.is_mobile_mode:
                self.map_win.box()
                self.map_win.addstr(0, 2, " 场景 ", curses.color_pair(5))

            if self.status_win:
                self.status_win.box()
                self.status_win.addstr(0, 2, " 状态 ", curses.color_pair(2))

            if self.output_win:
                self.output_win.box()
                self.output_win.addstr(0, 2, " 消息 ", curses.color_pair(3))
        except curses.error:
            pass

    def refresh_all(self):
        """刷新所有窗口"""
        try:
            self._draw_borders()

            if self.map_win:
                self.map_win.noutrefresh()
            if self.status_win:
                self.status_win.noutrefresh()
            if self.output_win:
                self.output_win.noutrefresh()
            if self.input_win:
                self.input_win.noutrefresh()

            curses.doupdate()
        except curses.error:
            pass

    def update_scene(self, text: str):
        """更新场景显示"""
        if not self.map_win:
            return

        try:
            self.map_win.erase()
            self.map_win.box()
            self.map_win.addstr(0, 2, " 场景 ", curses.color_pair(5))

            # 分割文本为多行
            lines = text.split("\n")
            y = 1
            for line in lines[: self.map_win.getmaxyx()[0] - 2]:
                if y < self.map_win.getmaxyx()[0] - 1:
                    # 截断过长行（使用 wcswidth 正确处理中文）
                    max_x = self.map_win.getmaxyx()[1] - 2
                    if wcswidth(line) > max_x:
                        # 逐字符截断直到宽度合适
                        truncated = ""
                        width = 0
                        for char in line:
                            char_width = wcwidth(char)
                            if width + char_width > max_x - 3:
                                break
                            truncated += char
                            width += char_width
                        line = truncated + "..."
                    with contextlib.suppress(curses.error):
                        self.map_win.addstr(y, 1, line)
                    y += 1

            self.map_win.noutrefresh()
        except Exception:
            pass

    def update_status(self, player):
        """更新状态显示"""
        if not self.status_win:
            return

        try:
            self.status_win.erase()
            self.status_win.box()
            self.status_win.addstr(0, 2, " 状态 ", curses.color_pair(2))

            # 简化状态显示
            lines = [
                f"{player.name}",
                f"气血:{player.hp}/{player.max_hp}",
                f"内力:{player.mp}/{player.max_mp}",
                f"体力:{player.stamina}/{player.max_stamina}",
                f"银两:{player.money}",
            ]

            y = 1
            for line in lines[: self.status_win.getmaxyx()[0] - 2]:
                with contextlib.suppress(curses.error):
                    self.status_win.addstr(y, 1, line[: self.status_win.getmaxyx()[1] - 2])
                y += 1

            self.status_win.noutrefresh()
        except curses.error:
            pass

    def add_output(self, text: str, color: int = 1):
        """添加输出消息"""
        # 添加到缓冲区
        lines = text.split("\n")
        for line in lines:
            self.output_buffer.append((line, color))

        # 限制缓冲区大小
        if len(self.output_buffer) > self.max_buffer_lines:
            self.output_buffer = self.output_buffer[-self.max_buffer_lines :]

        # 更新显示
        self._update_output_display()

    def _update_output_display(self):
        """更新输出显示"""
        if not self.output_win:
            # 在移动模式下，输出到场景窗口底部
            return

        # 如果处于分页模式，显示分页内容
        if self.paginating:
            self._display_pagination_page()
            return

        try:
            self.output_win.erase()
            self.output_win.box()
            self.output_win.addstr(0, 2, " 消息 ", curses.color_pair(3))

            # 显示最近的消息
            h, w = self.output_win.getmaxyx()
            visible_lines = h - 2

            recent_lines = self.output_buffer[-visible_lines:]

            y = 1
            for line, color in recent_lines:
                try:
                    # 截断过长行（使用 wcswidth 正确处理中文）
                    if wcswidth(line) > w - 3:
                        # 逐字符截断
                        truncated = ""
                        width = 0
                        for char in line:
                            char_width = wcwidth(char)
                            if width + char_width > w - 3:
                                break
                            truncated += char
                            width += char_width
                        display_line = truncated
                    else:
                        display_line = line
                    self.output_win.addstr(y, 1, display_line, curses.color_pair(color))
                    y += 1
                except curses.error:
                    pass

            self.output_win.noutrefresh()
        except curses.error:
            pass

    def show_paginated(self, text: str, title: str = " 内容 ", color: int = 1):
        """分页显示长文本内容

        Args:
            text: 要显示的文本内容
            title: 窗口标题
            color: 默认文本颜色
        """
        if not self.output_win:
            # 没有输出窗口时直接添加到普通缓冲区
            self.add_output(text, color)
            return

        # 准备分页内容
        self.pagination_lines = []
        self.pagination_title = title

        # 获取窗口尺寸
        h, w = self.output_win.getmaxyx()
        page_content_lines = h - 3  # 减去边框和提示行

        # 将文本按行分割，处理长行换行（使用 wcswidth 正确处理中文）
        raw_lines = text.split("\n")
        for line in raw_lines:
            # 处理超长行的自动换行
            current_line = line
            while wcswidth(current_line) > w - 3:
                # 逐字符截取直到宽度合适
                truncated = ""
                width = 0
                for char in current_line:
                    char_width = wcwidth(char)
                    if width + char_width > w - 3:
                        break
                    truncated += char
                    width += char_width
                self.pagination_lines.append((truncated, color))
                current_line = current_line[len(truncated):]
            self.pagination_lines.append((current_line, color))

        # 计算总页数
        total_lines = len(self.pagination_lines)
        self.pagination_total_pages = max(
            1, (total_lines + page_content_lines - 1) // page_content_lines
        )
        self.pagination_page = 0
        self.paginating = True

        # 显示第一页
        self._display_pagination_page()

    def _display_pagination_page(self):
        """显示当前分页页面"""
        if not self.output_win or not self.paginating:
            return

        try:
            self.output_win.erase()
            self.output_win.box()

            # 显示标题和页码
            h, w = self.output_win.getmaxyx()
            page_info = f" [{self.pagination_page + 1}/{self.pagination_total_pages}] "
            title_str = f" {self.pagination_title.strip()} "

            # 标题显示在左侧，页码显示在右侧
            self.output_win.addstr(0, 2, title_str, curses.color_pair(3))
            self.output_win.addstr(0, w - wcswidth(page_info) - 2, page_info, curses.color_pair(6))

            # 计算当前页显示的内容行数（留一行给提示）
            content_lines = h - 3  # 减去上下边框和提示行

            # 获取当前页的内容
            start_idx = self.pagination_page * content_lines
            end_idx = min(start_idx + content_lines, len(self.pagination_lines))
            page_lines = self.pagination_lines[start_idx:end_idx]

            # 显示内容
            y = 1
            for line, line_color in page_lines:
                try:
                    # 确保不超出窗口宽度（使用 wcswidth 正确处理中文）
                    if wcswidth(line) > w - 3:
                        truncated = ""
                        width = 0
                        for char in line:
                            char_width = wcwidth(char)
                            if width + char_width > w - 3:
                                break
                            truncated += char
                            width += char_width
                        display_line = truncated
                    else:
                        display_line = line
                    self.output_win.addstr(y, 1, display_line, curses.color_pair(line_color))
                    y += 1
                except curses.error:
                    pass

            # 在底部显示操作提示
            hint = " 空格下一页 | B上一页 | Q退出 "
            if self.pagination_page < self.pagination_total_pages - 1:
                hint += "▼"
            # 使用 wcswidth 确保提示不超出宽度
            if wcswidth(hint) > w - 2:
                truncated = ""
                width = 0
                for char in hint:
                    char_width = wcwidth(char)
                    if width + char_width > w - 2:
                        break
                    truncated += char
                    width += char_width
                hint = truncated
            try:
                hint_y = h - 2
                # 使用高亮背景显示提示
                self.output_win.addstr(hint_y, 1, hint, curses.color_pair(8))
            except curses.error:
                pass

            self.output_win.noutrefresh()
        except curses.error:
            pass

    def _exit_pagination(self):
        """退出分页模式"""
        self.paginating = False
        self.pagination_lines = []
        self.pagination_page = 0
        self.pagination_total_pages = 0
        self._update_output_display()

    def _next_page(self):
        """下一页"""
        if self.pagination_page < self.pagination_total_pages - 1:
            self.pagination_page += 1
            self._display_pagination_page()

    def _prev_page(self):
        """上一页"""
        if self.pagination_page > 0:
            self.pagination_page -= 1
            self._display_pagination_page()

    def update_input(self):
        """更新输入显示"""
        if not self.input_win:
            return

        try:
            self.input_win.clear()

            # 显示输入提示和当前输入
            prompt = "> "
            display_text = prompt + self.input_buffer

            # 截断以适应屏幕
            max_len = self.input_win.getmaxyx()[1] - 1
            if wcswidth(display_text) > max_len:
                # 从后向前截取，确保宽度合适
                truncated = ""
                width = 0
                for char in reversed(display_text):
                    char_width = wcwidth(char)
                    if width + char_width > max_len:
                        break
                    truncated = char + truncated
                    width += char_width
                display_text = truncated

            self.input_win.addstr(0, 0, display_text)

            # 移动光标到正确位置（使用 wcswidth 正确处理中文）
            cursor_x = wcswidth(prompt) + sum(wcwidth(self.input_buffer[i]) for i in range(self.cursor_pos))
            if cursor_x < max_len:
                with contextlib.suppress(curses.error):
                    self.input_win.move(0, cursor_x)

            self.input_win.noutrefresh()
        except curses.error:
            pass

    def handle_input(self, key: int) -> str | None:
        """处理键盘输入，返回完整命令"""
        # 分页模式优先处理翻页键
        if self.paginating:
            if key == ord(" ") or key == ord("n") or key == ord("N"):
                # 空格或 N - 下一页
                self._next_page()
                return None
            elif key == ord("b") or key == ord("B"):
                # B - 上一页
                self._prev_page()
                return None
            elif key == ord("q") or key == ord("Q") or key == 27:  # Q 或 ESC
                # 退出分页模式
                self._exit_pagination()
                return None
            elif key == ord("\n") or key == ord("\r"):
                # 回车 - 下一页或退出
                if self.pagination_page < self.pagination_total_pages - 1:
                    self._next_page()
                else:
                    self._exit_pagination()
                return None
            elif key == curses.KEY_DOWN or key == curses.KEY_RIGHT:
                # 下/右键 - 下一页
                self._next_page()
                return None
            elif key == curses.KEY_UP or key == curses.KEY_LEFT:
                # 上/左键 - 上一页
                self._prev_page()
                return None
            # 分页模式下其他键直接忽略
            return None

        # 普通模式处理
        if key == ord("\n") or key == ord("\r"):
            # 回车 - 提交命令
            command = self.input_buffer.strip()
            if command:
                self.input_history.append(command)
                self.history_index = len(self.input_history)
            self.input_buffer = ""
            self.cursor_pos = 0
            return command

        elif key == 27:  # ESC
            # 清空输入
            self.input_buffer = ""
            self.cursor_pos = 0

        elif key == curses.KEY_BACKSPACE or key == 127:
            # 退格
            if self.cursor_pos > 0:
                self.input_buffer = (
                    self.input_buffer[: self.cursor_pos - 1] + self.input_buffer[self.cursor_pos :]
                )
                self.cursor_pos -= 1

        elif key == curses.KEY_DC:
            # 删除键
            if self.cursor_pos < len(self.input_buffer):
                self.input_buffer = (
                    self.input_buffer[: self.cursor_pos] + self.input_buffer[self.cursor_pos + 1 :]
                )

        elif key == curses.KEY_LEFT:
            # 左移光标
            if self.cursor_pos > 0:
                self.cursor_pos -= 1

        elif key == curses.KEY_RIGHT:
            # 右移光标
            if self.cursor_pos < len(self.input_buffer):
                self.cursor_pos += 1

        elif key == curses.KEY_UP:
            # 历史记录上翻
            if self.input_history and self.history_index > 0:
                self.history_index -= 1
                self.input_buffer = self.input_history[self.history_index]
                self.cursor_pos = len(self.input_buffer)

        elif key == curses.KEY_DOWN:
            # 历史记录下翻
            if self.history_index < len(self.input_history) - 1:
                self.history_index += 1
                self.input_buffer = self.input_history[self.history_index]
                self.cursor_pos = len(self.input_buffer)
            else:
                self.history_index = len(self.input_history)
                self.input_buffer = ""
                self.cursor_pos = 0

        elif key == curses.KEY_HOME:
            # 行首
            self.cursor_pos = 0

        elif key == curses.KEY_END:
            # 行尾
            self.cursor_pos = len(self.input_buffer)

        elif key == curses.KEY_F5:
            # F5 - 快速存档
            return "__F5__"

        elif key == curses.KEY_F6:
            # F6 - 快速读档
            return "__F6__"

        elif key == curses.KEY_RESIZE:
            # 窗口大小改变
            self._handle_resize()

        elif 32 <= key < 127:
            # ASCII可打印字符
            char = chr(key)
            self.input_buffer = (
                self.input_buffer[: self.cursor_pos] + char + self.input_buffer[self.cursor_pos :]
            )
            self.cursor_pos += 1
            self.utf8_buffer = bytearray()  # 清除UTF-8缓冲

        elif key >= 127:
            # 可能是UTF-8多字节字符的一部分
            self.utf8_buffer.append(key)
            try:
                char = self.utf8_buffer.decode("utf-8")
                # 成功解码，添加到输入
                self.input_buffer = (
                    self.input_buffer[: self.cursor_pos]
                    + char
                    + self.input_buffer[self.cursor_pos :]
                )
                self.cursor_pos += 1
                self.utf8_buffer = bytearray()  # 重置缓冲
            except UnicodeDecodeError:
                # 还需要更多字节，继续等待
                pass

        return None

    def _handle_resize(self):
        """处理窗口大小改变"""
        self._update_screen_size()
        self._create_windows()
        self.refresh_all()

    def cleanup(self):
        """清理资源"""
        self.running = False
        if self.stdscr:
            curses.nocbreak()
            self.stdscr.keypad(False)
            curses.echo()
            curses.endwin()

    def get_input(self) -> str | None:
        """获取输入，阻塞模式"""
        if not self.stdscr:
            return None

        try:
            key = self.stdscr.getch()
            if key != -1:
                return self.handle_input(key)
        except curses.error:
            pass

        return None

    def run(self, game_logic):
        """运行主循环"""

        def wrapper(stdscr):
            self.init_screen(stdscr)

            # 启动游戏逻辑线程
            game_thread = threading.Thread(target=game_logic, args=(self,))
            game_thread.daemon = True
            game_thread.start()

            # 输入循环
            while self.running:
                try:
                    command = self.get_input()
                    if command:
                        self.message_queue.put(("command", command))

                    # 处理消息队列
                    while not self.message_queue.empty():
                        msg_type, msg_data = self.message_queue.get_nowait()
                        if msg_type == "output":
                            self.add_output(msg_data)

                    self.update_input()
                    curses.doupdate()
                    time.sleep(0.05)

                except KeyboardInterrupt:
                    break
                except Exception as e:
                    self.add_output(f"错误: {e}", 4)

        curses.wrapper(wrapper)


class SimpleTUI:
    """简化版TUI（无curses时使用）"""

    def __init__(self):
        self.input_history = []
        self.output_lines = []

    def clear_screen(self):
        """清屏"""
        os.system("cls" if os.name == "nt" else "clear")

    def print_header(self):
        """打印头部"""
        print("=" * 60)
        print("  综武世界 MUD - 开局七侠镇，美酒换秘籍")
        print("=" * 60)

    def print_status(self, player):
        """打印状态"""
        print(
            f"\n[{player.name}] 气血:{player.hp}/{player.max_hp} 内力:{player.mp}/{player.max_mp} 银两:{player.money}"
        )
        print(f"位置:{player.location} | 状态:{player.state.value}")
        print("-" * 60)

    def print_scene(self, scene_text: str):
        """打印场景"""
        print("\n【场景】")
        print(scene_text)
        print()

    def get_input(self, prompt: str = "> ") -> str:
        """获取输入"""
        try:
            return input(prompt)
        except EOFError:
            return "quit"

    def print_output(self, text: str):
        """打印输出"""
        print(text)

    def show_paginated(self, text: str, title: str = " 内容 ", color: int = 1):
        """分页显示长文本（简化版直接打印）"""
        # 清屏并显示标题
        self.clear_screen()
        print(f"\n{'=' * 60}")
        print(f"  {title.strip()}")
        print(f"{'=' * 60}\n")

        # 打印内容
        print(text)

        # 等待用户按键继续
        print(f"\n{'=' * 60}")
        input("按回车键继续...")
