# -*- coding: utf-8 -*-
"""
音效系统
支持游戏音效播放、背景音乐、音量控制
由于MUD游戏主要在终端运行，提供多种输出方式
"""
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional


class AudioOutputType(Enum):
    """音频输出类型"""

    BEEP = "beep"  # 终端蜂鸣声
    VISUAL = "visual"  # 视觉提示（闪烁等）
    EXTERNAL = "external"  # 外部播放器
    DISABLED = "disabled"  # 禁用


@dataclass
class SoundEffect:
    """音效定义"""

    id: str
    name: str
    description: str
    frequency: int = 1000  # 蜂鸣频率(Hz)
    duration: float = 0.1  # 持续时间(秒)
    visual_indicator: str = ""  # 视觉提示字符


class AudioManager:
    """音频管理器"""

    def __init__(self, audio_path: str = "./data/audio"):
        self.audio_path = Path(audio_path)
        self.enabled = True
        self.volume = 50  # 0-100
        self.output_type = AudioOutputType.BEEP

        # 音效库
        self.sounds: dict[str, SoundEffect] = {}
        self._init_sounds()

        # 背景音乐配置
        self.bgm_enabled = False
        self.current_bgm = None

        # 检查平台支持
        self._check_platform_support()

    def _check_platform_support(self):
        """检查平台支持的音频输出方式"""
        import sys

        if sys.platform == "win32":
            # Windows支持winsound
            import importlib.util

            if importlib.util.find_spec("winsound"):
                self.output_type = AudioOutputType.BEEP
            else:
                self.output_type = AudioOutputType.VISUAL
        elif sys.platform == "darwin":
            # macOS支持osascript或say
            self.output_type = AudioOutputType.BEEP
        else:
            # Linux使用print或外部播放器
            self.output_type = AudioOutputType.VISUAL

    def _init_sounds(self):
        """初始化音效库"""
        sound_configs = [
            ("attack", "攻击", "攻击音效", 800, 0.1, "⚔️"),
            ("hit", "受击", "受到伤害", 400, 0.2, "💥"),
            ("crit", "暴击", "暴击音效", 1200, 0.15, "💫"),
            ("heal", "治疗", "恢复生命", 600, 0.3, "💚"),
            ("level_up", "升级", "等级提升", 1500, 0.5, "🆙"),
            ("item_get", "获得物品", "捡到物品", 900, 0.2, "📦"),
            ("equip", "装备", "穿戴装备", 700, 0.15, "🛡️"),
            ("money", "金钱", "获得金钱", 1000, 0.15, "💰"),
            ("quest_complete", "任务完成", "完成任务", 1400, 0.4, "✅"),
            ("achievement", "成就", "解锁成就", 1600, 0.5, "🏆"),
            ("error", "错误", "操作错误", 200, 0.3, "❌"),
            ("warning", "警告", "警告提示", 300, 0.2, "⚠️"),
            ("step", "脚步", "移动脚步", 100, 0.05, "👣"),
            ("wind", "风声", "环境风声", 50, 0.5, "🍃"),
        ]

        for config in sound_configs:
            sound = SoundEffect(*config)
            self.sounds[sound.id] = sound

    def play(self, sound_id: str, visual_only: bool = False) -> str:
        """
        播放音效
        返回视觉提示（如果有）
        """
        if not self.enabled or self.output_type == AudioOutputType.DISABLED:
            return ""

        sound = self.sounds.get(sound_id)
        if not sound:
            return ""

        # 播放实际音效（根据平台）
        if not visual_only and self.output_type == AudioOutputType.BEEP:
            self._play_beep(sound.frequency, sound.duration)

        # 返回视觉提示
        return sound.visual_indicator

    def _play_beep(self, frequency: int, duration: float):
        """播放蜂鸣声"""
        import sys

        if sys.platform == "win32":
            try:
                import winsound

                winsound.Beep(frequency, int(duration * 1000))
            except (ImportError, RuntimeError):
                pass
        elif sys.platform == "darwin":
            # macOS使用say命令
            import contextlib
            import os

            # 简单的系统提示音
            with contextlib.suppress(OSError):
                os.system("afplay /System/Library/Sounds/Tink.aiff &")

    def play_with_message(self, sound_id: str, message: str = "") -> str:
        """播放音效并返回格式化的消息"""
        indicator = self.play(sound_id)

        if indicator:
            if message:
                return f"{indicator} {message}"
            return indicator
        return message

    def set_volume(self, volume: int):
        """设置音量 0-100"""
        self.volume = max(0, min(100, volume))

    def enable(self):
        """启用音效"""
        self.enabled = True

    def disable(self):
        """禁用音效"""
        self.enabled = False

    def toggle(self) -> bool:
        """切换音效开关，返回新状态"""
        self.enabled = not self.enabled
        return self.enabled

    def play_bgm(self, bgm_name: str) -> bool:
        """
        播放背景音乐
        在终端MUD中，这实际上是显示当前"氛围"
        """
        self.current_bgm = bgm_name
        self.bgm_enabled = True
        return True

    def stop_bgm(self):
        """停止背景音乐"""
        self.bgm_enabled = False
        self.current_bgm = None

    def get_status(self) -> str:
        """获取音频系统状态"""
        status = "【音效系统】\n"
        status += f"状态: {'启用' if self.enabled else '禁用'}\n"
        status += f"输出方式: {self.output_type.value}\n"
        status += f"音量: {self.volume}%\n"

        if self.bgm_enabled and self.current_bgm:
            status += f"当前氛围: {self.current_bgm}\n"

        status += f"\n可用音效: {len(self.sounds)}种"
        return status

    def list_sounds(self) -> str:
        """列出所有音效"""
        lines = ["【音效列表】"]
        for sound in self.sounds.values():
            lines.append(f"  {sound.visual_indicator} {sound.name} - {sound.description}")
        return "\n".join(lines)


# 全局音频管理器
_audio_manager: Optional["AudioManager"] = None


def get_audio_manager() -> "AudioManager":
    """获取全局音频管理器"""
    global _audio_manager
    if _audio_manager is None:
        _audio_manager = AudioManager()
    return _audio_manager


def play_sound(sound_id: str, message: str = "") -> str:
    """便捷函数：播放音效"""
    return get_audio_manager().play_with_message(sound_id, message)


def toggle_audio() -> bool:
    """便捷函数：切换音效开关"""
    return get_audio_manager().toggle()
