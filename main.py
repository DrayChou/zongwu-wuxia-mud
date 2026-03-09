#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综武MUD游戏 - 启动脚本
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.game_v2 import GameV2


def main():
    """启动游戏"""
    import argparse

    parser = argparse.ArgumentParser(description='综武世界 MUD')
    parser.add_argument('--simple', action='store_true', help='使用简化模式（无TUI）')
    parser.add_argument('--mobile', action='store_true', help='手机竖屏模式（40x60）')

    args = parser.parse_args()

    print("正在启动综武MUD...")

    # 创建游戏实例
    game = GameV2(use_tui=not args.simple, mobile_mode=args.mobile)
    game.initialize()

    if args.mobile:
        game.start_mobile()
    else:
        game.start()


if __name__ == "__main__":
    main()
