# -*- coding: utf-8 -*-
"""
创作工具主入口

整合所有编辑器的命令行界面
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.npc_editor import interactive_editor as npc_editor
from tools.quest_editor import interactive_editor as quest_editor
from tools.world_editor import interactive_editor as world_editor


def show_banner():
    """显示标题"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║            综武世界 - 创作工具集                              ║
║                                                              ║
║     创建属于你自己的武侠世界                                   ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
""")


def show_menu():
    """显示主菜单"""
    print("\n" + "="*50)
    print("主菜单")
    print("="*50)
    print("1. NPC编辑器")
    print("   - 创建和编辑NPC角色")
    print("   - 设置属性和武功")
    print("   - 快速生成功能")
    print()
    print("2. 任务编辑器")
    print("   - 创建任务流程")
    print("   - 设计任务链")
    print("   - 设置奖励")
    print()
    print("3. 世界编辑器")
    print("   - 编辑世界配置")
    print("   - 导入/导出世界包")
    print("   - 管理游戏数据")
    print()
    print("0. 退出")
    print("="*50)


def main():
    """主函数"""
    show_banner()
    
    while True:
        show_menu()
        
        choice = input("\n请选择: ").strip()
        
        if choice == "1":
            print("\n启动NPC编辑器...\n")
            npc_editor()
        
        elif choice == "2":
            print("\n启动任务编辑器...\n")
            quest_editor()
        
        elif choice == "3":
            print("\n启动世界编辑器...\n")
            world_editor()
        
        elif choice == "0":
            print("\n感谢使用，再见！")
            break
        
        else:
            print("\n无效的选择，请重试。")


if __name__ == "__main__":
    main()
