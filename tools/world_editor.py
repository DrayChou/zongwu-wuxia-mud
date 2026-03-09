# -*- coding: utf-8 -*-
"""
世界编辑器

编辑世界状态、势力关系、全局事件
"""

import json
import os
from typing import Any
from dataclasses import dataclass, asdict


@dataclass
class WorldConfig:
    """世界配置"""
    name: str = "综武世界"
    description: str = ""
    
    # 时间设置
    time_ratio: float = 10.0  # 1现实秒=10游戏分钟
    start_year: int = 1500
    
    # 全局参数
    exp_multiplier: float = 1.0
    money_multiplier: float = 1.0
    drop_rate_multiplier: float = 1.0
    
    # 事件设置
    auto_event_interval: int = 3600  # 自动生成事件间隔（秒）
    max_active_events: int = 10
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "WorldConfig":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


class WorldEditor:
    """世界编辑器"""
    
    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.config_file = os.path.join(data_path, "world_config.json")
        self.current_config: WorldConfig | None = None
        self._load_config()
    
    def _load_config(self):
        """加载配置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.current_config = WorldConfig.from_dict(data)
            except Exception:
                self.current_config = WorldConfig()
        else:
            self.current_config = WorldConfig()
    
    def save_config(self) -> bool:
        """保存配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.current_config.to_dict(), f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存失败: {e}")
            return False
    
    def get_world_report(self) -> dict:
        """获取世界报告"""
        report = {
            "config": self.current_config.to_dict() if self.current_config else {},
            "files": self._list_data_files(),
        }
        return report
    
    def _list_data_files(self) -> dict:
        """列出数据文件"""
        files = {}
        
        for category in ["npcs", "quests", "locations", "items"]:
            dir_path = os.path.join(self.data_path, category)
            if os.path.exists(dir_path):
                count = len([f for f in os.listdir(dir_path) if f.endswith('.json')])
                files[category] = count
            else:
                files[category] = 0
        
        return files
    
    def reset_world(self, keep_config: bool = True):
        """重置世界"""
        import shutil
        
        # 备份配置
        config_backup = None
        if keep_config and self.current_config:
            config_backup = self.current_config.to_dict()
        
        # 删除数据目录
        for category in ["npcs", "quests"]:
            dir_path = os.path.join(self.data_path, category)
            if os.path.exists(dir_path):
                shutil.rmtree(dir_path)
        
        # 恢复配置
        if config_backup:
            self.current_config = WorldConfig.from_dict(config_backup)
            self.save_config()
        
        print("世界已重置")
    
    def export_world_package(self, output_path: str) -> bool:
        """导出世界包（用于分享）"""
        import zipfile
        
        try:
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for root, dirs, files in os.walk(self.data_path):
                    for file in files:
                        filepath = os.path.join(root, file)
                        arcname = os.path.relpath(filepath, self.data_path)
                        zf.write(filepath, arcname)
            
            return True
        except Exception as e:
            print(f"导出失败: {e}")
            return False
    
    def import_world_package(self, package_path: str) -> bool:
        """导入世界包"""
        import zipfile
        
        try:
            with zipfile.ZipFile(package_path, 'r') as zf:
                zf.extractall(self.data_path)
            
            self._load_config()
            return True
        except Exception as e:
            print(f"导入失败: {e}")
            return False


def interactive_editor():
    """交互式编辑器"""
    editor = WorldEditor()
    
    print("="*50)
    print("世界编辑器")
    print("="*50)
    
    while True:
        print("\n1. 查看世界状态")
        print("2. 编辑世界配置")
        print("3. 重置世界")
        print("4. 导出世界包")
        print("5. 导入世界包")
        print("0. 退出")
        
        choice = input("\n选择: ").strip()
        
        if choice == "1":
            report = editor.get_world_report()
            print("\n" + "="*50)
            print("世界状态")
            print("="*50)
            print(f"名称: {report['config'].get('name', '未命名')}")
            print(f"描述: {report['config'].get('description', '无')}")
            print(f"时间比例: 1秒={report['config'].get('time_ratio', 10)}游戏分钟")
            print("\n数据文件:")
            for category, count in report['files'].items():
                print(f"  {category}: {count}个文件")
        
        elif choice == "2":
            print("\n编辑配置 (直接回车保持原值):")
            
            name = input(f"世界名称 [{editor.current_config.name}]: ").strip()
            if name:
                editor.current_config.name = name
            
            desc = input(f"描述 [{editor.current_config.description}]: ").strip()
            if desc:
                editor.current_config.description = desc
            
            ratio = input(f"时间比例 [{editor.current_config.time_ratio}]: ").strip()
            if ratio:
                editor.current_config.time_ratio = float(ratio)
            
            exp = input(f"经验倍数 [{editor.current_config.exp_multiplier}]: ").strip()
            if exp:
                editor.current_config.exp_multiplier = float(exp)
            
            if editor.save_config():
                print("配置已保存")
            else:
                print("保存失败")
        
        elif choice == "3":
            confirm = input("确定要重置世界吗？这将删除所有数据！(y/n): ").lower().strip()
            if confirm == 'y':
                editor.reset_world()
        
        elif choice == "4":
            path = input("导出路径 (默认: ./world_export.zip): ").strip() or "./world_export.zip"
            if editor.export_world_package(path):
                print(f"已导出到 {path}")
            else:
                print("导出失败")
        
        elif choice == "5":
            path = input("世界包路径: ").strip()
            if os.path.exists(path):
                if editor.import_world_package(path):
                    print("导入成功")
                else:
                    print("导入失败")
            else:
                print("文件不存在")
        
        elif choice == "0":
            break


if __name__ == "__main__":
    interactive_editor()
