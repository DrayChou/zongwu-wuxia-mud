# -*- coding: utf-8 -*-
"""
NPC编辑器

可视化编辑NPC属性和行为
"""

import json
import os
from typing import Any
from dataclasses import dataclass, field, asdict


@dataclass
class NPCData:
    """NPC数据结构"""
    id: str = ""
    name: str = ""
    title: str = ""
    age: int = 30
    gender: str = "男"
    pinyin: str = ""
    
    # 势力
    country: str = ""
    sect: str = ""
    position: str = "散人"
    
    # 属性
    strength: int = 50
    agility: int = 50
    constitution: int = 50
    intelligence: int = 50
    charm: int = 50
    
    # 武功
    skills: dict = field(default_factory=dict)
    internal_skill: str = "基础内功"
    internal_level: int = 1
    
    # 性格
    personality: dict = field(default_factory=lambda: {
        "正义": 50,
        "勇敢": 50,
        "贪婪": 50,
        "忠诚": 50,
        "智慧": 50,
        "社交": 50,
    })
    
    # 其他
    description: str = ""
    backstory: str = ""
    
    def validate(self) -> list[str]:
        """验证数据"""
        errors = []
        
        if not self.id:
            errors.append("ID不能为空")
        if not self.name:
            errors.append("名称不能为空")
        if self.age < 0 or self.age > 150:
            errors.append("年龄必须在0-150之间")
        
        for attr in ["strength", "agility", "constitution", "intelligence", "charm"]:
            value = getattr(self, attr)
            if value < 1 or value > 100:
                errors.append(f"{attr}必须在1-100之间")
        
        return errors
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "NPCData":
        """从字典创建"""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


class NPCEditor:
    """NPC编辑器"""
    
    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.npcs_dir = os.path.join(data_path, "npcs")
        self.current_npc: NPCData | None = None
        self._ensure_directories()
    
    def _ensure_directories(self):
        """确保目录存在"""
        os.makedirs(self.npcs_dir, exist_ok=True)
    
    def create_new(self, npc_id: str = "", name: str = "") -> NPCData:
        """创建新NPC"""
        self.current_npc = NPCData(id=npc_id, name=name)
        return self.current_npc
    
    def load_npc(self, npc_id: str) -> NPCData | None:
        """加载NPC"""
        filepath = os.path.join(self.npcs_dir, f"{npc_id}.json")
        
        if not os.path.exists(filepath):
            return None
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.current_npc = NPCData.from_dict(data)
            return self.current_npc
        except Exception as e:
            print(f"加载NPC失败: {e}")
            return None
    
    def save_npc(self, npc_data: NPCData | None = None) -> tuple[bool, str]:
        """
        保存NPC
        
        Returns:
            (成功, 消息)
        """
        npc = npc_data or self.current_npc
        
        if not npc:
            return False, "没有可保存的NPC数据"
        
        # 验证
        errors = npc.validate()
        if errors:
            return False, f"验证失败: {', '.join(errors)}"
        
        filepath = os.path.join(self.npcs_dir, f"{npc.id}.json")
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(npc.to_dict(), f, ensure_ascii=False, indent=2)
            return True, f"已保存到 {filepath}"
        except Exception as e:
            return False, f"保存失败: {e}"
    
    def delete_npc(self, npc_id: str) -> bool:
        """删除NPC"""
        filepath = os.path.join(self.npcs_dir, f"{npc_id}.json")
        
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False
    
    def list_npcs(self) -> list[dict]:
        """列出所有NPC"""
        npcs = []
        
        if not os.path.exists(self.npcs_dir):
            return npcs
        
        for filename in os.listdir(self.npcs_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.npcs_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    npcs.append({
                        "id": data.get("id", ""),
                        "name": data.get("name", ""),
                        "sect": data.get("sect", ""),
                    })
                except Exception:
                    pass
        
        return npcs
    
    def generate_random_personality(self) -> dict:
        """生成随机性格"""
        import random
        
        traits = ["正义", "勇敢", "贪婪", "忠诚", "智慧", "社交"]
        return {trait: random.randint(20, 80) for trait in traits}
    
    def quick_create(
        self,
        name: str,
        sect: str = "",
        level: str = "average"  # weak, average, strong, legendary
    ) -> NPCData:
        """
        快速创建NPC
        
        Args:
            name: NPC名称
            sect: 所属门派
            level: 实力等级
        """
        import random
        
        # 根据等级设置属性
        level_attrs = {
            "weak": (20, 40),
            "average": (40, 70),
            "strong": (70, 90),
            "legendary": (85, 100),
        }
        
        attr_range = level_attrs.get(level, (40, 70))
        
        # 生成拼音ID
        pinyin = self._name_to_pinyin(name)
        
        npc = NPCData(
            id=pinyin,
            name=name,
            pinyin=pinyin,
            sect=sect,
            strength=random.randint(*attr_range),
            agility=random.randint(*attr_range),
            constitution=random.randint(*attr_range),
            intelligence=random.randint(*attr_range),
            charm=random.randint(*attr_range),
            personality=self.generate_random_personality(),
        )
        
        self.current_npc = npc
        return npc
    
    def _name_to_pinyin(self, name: str) -> str:
        """简单地将中文名转换为拼音（简化版）"""
        # 实际应该使用pypinyin库
        # 这里使用简单映射作为演示
        common_chars = {
            "李": "li", "王": "wang", "张": "zhang", "刘": "liu",
            "陈": "chen", "杨": "yang", "赵": "zhao", "黄": "huang",
            "周": "zhou", "吴": "wu", "徐": "xu", "孙": "sun",
            "胡": "hu", "朱": "zhu", "高": "gao", "林": "lin",
        }
        
        result = ""
        for char in name[:2]:  # 取前两个字
            result += common_chars.get(char, "x")
        
        # 添加随机数避免重复
        result += f"_{random.randint(100, 999)}"
        return result
    
    def export_to_game(self, npc_id: str) -> bool:
        """导出到游戏数据"""
        npc = self.load_npc(npc_id)
        if not npc:
            return False
        
        # 转换为游戏格式
        game_data = {
            "id": npc.id,
            "name": npc.name,
            "title": npc.title,
            "age": npc.age,
            "gender": npc.gender,
            "pinyin": npc.pinyin,
            "country": npc.country,
            "sect": npc.sect,
            "position": npc.position,
            "attributes": {
                "strength": npc.strength,
                "agility": npc.agility,
                "constitution": npc.constitution,
                "intelligence": npc.intelligence,
                "charm": npc.charm,
            },
            "skills": npc.skills,
            "internal_skill": npc.internal_skill,
            "personality": npc.personality,
        }
        
        # 保存到游戏数据目录
        game_npcs_path = os.path.join(self.data_path, "npcs.json")
        
        try:
            # 读取现有数据
            if os.path.exists(game_npcs_path):
                with open(game_npcs_path, 'r', encoding='utf-8') as f:
                    all_npcs = json.load(f)
            else:
                all_npcs = []
            
            # 更新或添加
            updated = False
            for i, existing in enumerate(all_npcs):
                if existing.get("id") == npc.id:
                    all_npcs[i] = game_data
                    updated = True
                    break
            
            if not updated:
                all_npcs.append(game_data)
            
            # 保存
            with open(game_npcs_path, 'w', encoding='utf-8') as f:
                json.dump(all_npcs, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"导出失败: {e}")
            return False


def interactive_editor():
    """交互式编辑器（命令行版本）"""
    editor = NPCEditor()
    
    print("="*50)
    print("NPC编辑器")
    print("="*50)
    
    while True:
        print("\n1. 创建新NPC")
        print("2. 加载NPC")
        print("3. 列出所有NPC")
        print("4. 快速创建")
        print("5. 导出到游戏")
        print("0. 退出")
        
        choice = input("\n选择: ").strip()
        
        if choice == "1":
            name = input("NPC名称: ").strip()
            npc_id = input("NPC ID (留空自动生成): ").strip()
            
            if not npc_id:
                npc_id = name
            
            npc = editor.create_new(npc_id, name)
            
            # 编辑属性
            print("\n输入属性（直接回车使用默认值）:")
            
            age = input(f"年龄 [{npc.age}]: ").strip()
            if age:
                npc.age = int(age)
            
            sect = input(f"门派 [{npc.sect}]: ").strip()
            if sect:
                npc.sect = sect
            
            print("属性范围1-100:")
            for attr in ["strength", "agility", "constitution", "intelligence", "charm"]:
                current = getattr(npc, attr)
                value = input(f"{attr} [{current}]: ").strip()
                if value:
                    setattr(npc, attr, int(value))
            
            # 保存
            success, msg = editor.save_npc(npc)
            print(msg)
        
        elif choice == "2":
            npc_id = input("NPC ID: ").strip()
            npc = editor.load_npc(npc_id)
            
            if npc:
                print(f"\n已加载: {npc.name}")
                print(f"属性: 力量{npc.strength} 敏捷{npc.agility} 体质{npc.constitution}")
                print(f"门派: {npc.sect}")
            else:
                print("NPC不存在")
        
        elif choice == "3":
            npcs = editor.list_npcs()
            print(f"\n共 {len(npcs)} 个NPC:")
            for npc in npcs:
                print(f"  {npc['id']}: {npc['name']} ({npc['sect']})")
        
        elif choice == "4":
            name = input("NPC名称: ").strip()
            sect = input("门派: ").strip()
            level = input("等级(weak/average/strong/legendary) [average]: ").strip() or "average"
            
            npc = editor.quick_create(name, sect, level)
            success, msg = editor.save_npc(npc)
            print(msg)
            if success:
                print(f"ID: {npc.id}")
        
        elif choice == "5":
            npc_id = input("要导出的NPC ID: ").strip()
            if editor.export_to_game(npc_id):
                print("导出成功")
            else:
                print("导出失败")
        
        elif choice == "0":
            break


if __name__ == "__main__":
    interactive_editor()
