# -*- coding: utf-8 -*-
"""
任务编辑器

可视化编辑任务流程
"""

import json
import os
from typing import Any
from dataclasses import dataclass, field, asdict
from enum import Enum


class ObjectiveType(Enum):
    """目标类型"""
    KILL = "击杀"
    COLLECT = "收集"
    TALK = "对话"
    DELIVER = "递送"
    EXPLORE = "探索"
    DEFEAT = "击败"
    PROTECT = "保护"


class QuestType(Enum):
    """任务类型"""
    MAIN = "主线"
    SIDE = "支线"
    DAILY = "日常"
    CHAIN = "连锁"


@dataclass
class QuestObjective:
    """任务目标"""
    type: ObjectiveType
    target: str
    count: int = 1
    description: str = ""
    location: str = ""


@dataclass
class QuestReward:
    """任务奖励"""
    exp: int = 0
    money: int = 0
    items: list[dict] = field(default_factory=list)
    reputation: dict = field(default_factory=dict)
    title: str = ""


@dataclass
class QuestData:
    """任务数据结构"""
    id: str = ""
    name: str = ""
    description: str = ""
    quest_type: QuestType = QuestType.SIDE
    
    # 发布者
    giver: str = ""  # NPC ID
    location: str = ""
    
    # 目标
    objectives: list[QuestObjective] = field(default_factory=list)
    
    # 奖励
    reward: QuestReward = field(default_factory=QuestReward)
    
    # 前置条件
    prerequisites: dict = field(default_factory=dict)
    
    # 后续任务
    next_quests: list[str] = field(default_factory=list)
    
    # 任务链
    chain_id: str = ""  # 所属任务链
    chain_position: int = 0
    
    def validate(self) -> list[str]:
        """验证数据"""
        errors = []
        
        if not self.id:
            errors.append("ID不能为空")
        if not self.name:
            errors.append("名称不能为空")
        if not self.objectives:
            errors.append("至少需要一个目标")
        
        return errors
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "quest_type": self.quest_type.value,
            "giver": self.giver,
            "location": self.location,
            "objectives": [
                {
                    "type": obj.type.value,
                    "target": obj.target,
                    "count": obj.count,
                    "description": obj.description,
                    "location": obj.location,
                }
                for obj in self.objectives
            ],
            "reward": asdict(self.reward),
            "prerequisites": self.prerequisites,
            "next_quests": self.next_quests,
            "chain_id": self.chain_id,
            "chain_position": self.chain_position,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "QuestData":
        """从字典创建"""
        quest = cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            description=data.get("description", ""),
            quest_type=QuestType(data.get("quest_type", "支线")),
            giver=data.get("giver", ""),
            location=data.get("location", ""),
            prerequisites=data.get("prerequisites", {}),
            next_quests=data.get("next_quests", []),
            chain_id=data.get("chain_id", ""),
            chain_position=data.get("chain_position", 0),
        )
        
        # 解析目标
        for obj_data in data.get("objectives", []):
            quest.objectives.append(QuestObjective(
                type=ObjectiveType(obj_data.get("type", "击杀")),
                target=obj_data.get("target", ""),
                count=obj_data.get("count", 1),
                description=obj_data.get("description", ""),
                location=obj_data.get("location", ""),
            ))
        
        # 解析奖励
        reward_data = data.get("reward", {})
        quest.reward = QuestReward(
            exp=reward_data.get("exp", 0),
            money=reward_data.get("money", 0),
            items=reward_data.get("items", []),
            reputation=reward_data.get("reputation", {}),
            title=reward_data.get("title", ""),
        )
        
        return quest


class QuestEditor:
    """任务编辑器"""
    
    def __init__(self, data_path: str = "./data"):
        self.data_path = data_path
        self.quests_dir = os.path.join(data_path, "quests")
        self.current_quest: QuestData | None = None
        self._ensure_directories()
    
    def _ensure_directories(self):
        """确保目录存在"""
        os.makedirs(self.quests_dir, exist_ok=True)
    
    def create_new(self, quest_id: str = "", name: str = "") -> QuestData:
        """创建新任务"""
        self.current_quest = QuestData(id=quest_id, name=name)
        return self.current_quest
    
    def load_quest(self, quest_id: str) -> QuestData | None:
        """加载任务"""
        filepath = os.path.join(self.quests_dir, f"{quest_id}.json")
        
        if not os.path.exists(filepath):
            return None
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.current_quest = QuestData.from_dict(data)
            return self.current_quest
        except Exception as e:
            print(f"加载任务失败: {e}")
            return None
    
    def save_quest(self, quest_data: QuestData | None = None) -> tuple[bool, str]:
        """保存任务"""
        quest = quest_data or self.current_quest
        
        if not quest:
            return False, "没有可保存的任务数据"
        
        errors = quest.validate()
        if errors:
            return False, f"验证失败: {', '.join(errors)}"
        
        filepath = os.path.join(self.quests_dir, f"{quest.id}.json")
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(quest.to_dict(), f, ensure_ascii=False, indent=2)
            return True, f"已保存到 {filepath}"
        except Exception as e:
            return False, f"保存失败: {e}"
    
    def delete_quest(self, quest_id: str) -> bool:
        """删除任务"""
        filepath = os.path.join(self.quests_dir, f"{quest_id}.json")
        
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False
    
    def list_quests(self) -> list[dict]:
        """列出所有任务"""
        quests = []
        
        if not os.path.exists(self.quests_dir):
            return quests
        
        for filename in os.listdir(self.quests_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.quests_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    quests.append({
                        "id": data.get("id", ""),
                        "name": data.get("name", ""),
                        "type": data.get("quest_type", ""),
                        "giver": data.get("giver", ""),
                    })
                except Exception:
                    pass
        
        return quests
    
    def quick_create(
        self,
        name: str,
        quest_type: QuestType = QuestType.SIDE,
        level: int = 1
    ) -> QuestData:
        """快速创建任务"""
        import random
        
        quest_id = f"quest_{random.randint(1000, 9999)}"
        
        quest = QuestData(
            id=quest_id,
            name=name,
            quest_type=quest_type,
            reward=QuestReward(
                exp=level * 100,
                money=level * 50,
            )
        )
        
        self.current_quest = quest
        return quest
    
    def create_quest_chain(
        self,
        chain_name: str,
        chain_id: str,
        quest_count: int = 3
    ) -> list[QuestData]:
        """创建任务链"""
        quests = []
        
        for i in range(quest_count):
            quest = QuestData(
                id=f"{chain_id}_{i+1}",
                name=f"{chain_name} - 第{i+1}部分",
                chain_id=chain_id,
                chain_position=i+1,
                quest_type=QuestType.CHAIN,
                reward=QuestReward(
                    exp=(i+1) * 200,
                    money=(i+1) * 100,
                )
            )
            
            # 设置后续任务
            if i < quest_count - 1:
                quest.next_quests = [f"{chain_id}_{i+2}"]
            
            quests.append(quest)
        
        return quests
    
    def export_to_game(self, quest_id: str) -> bool:
        """导出到游戏"""
        quest = self.load_quest(quest_id)
        if not quest:
            return False
        
        game_quests_path = os.path.join(self.data_path, "quests.json")
        
        try:
            if os.path.exists(game_quests_path):
                with open(game_quests_path, 'r', encoding='utf-8') as f:
                    all_quests = json.load(f)
            else:
                all_quests = []
            
            updated = False
            for i, existing in enumerate(all_quests):
                if existing.get("id") == quest.id:
                    all_quests[i] = quest.to_dict()
                    updated = True
                    break
            
            if not updated:
                all_quests.append(quest.to_dict())
            
            with open(game_quests_path, 'w', encoding='utf-8') as f:
                json.dump(all_quests, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"导出失败: {e}")
            return False


def interactive_editor():
    """交互式编辑器"""
    editor = QuestEditor()
    
    print("="*50)
    print("任务编辑器")
    print("="*50)
    
    while True:
        print("\n1. 创建新任务")
        print("2. 加载任务")
        print("3. 列出所有任务")
        print("4. 快速创建")
        print("5. 创建任务链")
        print("6. 导出到游戏")
        print("0. 退出")
        
        choice = input("\n选择: ").strip()
        
        if choice == "1":
            name = input("任务名称: ").strip()
            quest_id = input("任务ID (留空自动生成): ").strip()
            
            if not quest_id:
                quest_id = name
            
            quest = editor.create_new(quest_id, name)
            
            print("\n输入任务信息:")
            desc = input(f"描述: ").strip()
            if desc:
                quest.description = desc
            
            giver = input(f"发布者NPC: ").strip()
            if giver:
                quest.giver = giver
            
            # 添加目标
            print("\n添加目标 (直接回车结束):")
            while True:
                obj_desc = input("目标描述: ").strip()
                if not obj_desc:
                    break
                
                quest.objectives.append(QuestObjective(
                    type=ObjectiveType.TALK,
                    target=obj_desc,
                    description=obj_desc,
                ))
            
            # 设置奖励
            exp = input("经验奖励 [100]: ").strip()
            quest.reward.exp = int(exp) if exp else 100
            
            success, msg = editor.save_quest(quest)
            print(msg)
        
        elif choice == "2":
            quest_id = input("任务ID: ").strip()
            quest = editor.load_quest(quest_id)
            if quest:
                print(f"\n已加载: {quest.name}")
                print(f"目标数: {len(quest.objectives)}")
                print(f"奖励: {quest.reward.exp}经验")
            else:
                print("任务不存在")
        
        elif choice == "3":
            quests = editor.list_quests()
            print(f"\n共 {len(quests)} 个任务:")
            for quest in quests:
                print(f"  {quest['id']}: {quest['name']} [{quest['type']}]")
        
        elif choice == "4":
            name = input("任务名称: ").strip()
            level = input("等级 [1]: ").strip()
            
            quest = editor.quick_create(name, level=int(level) if level else 1)
            success, msg = editor.save_quest(quest)
            print(msg)
            if success:
                print(f"ID: {quest.id}")
        
        elif choice == "5":
            name = input("任务链名称: ").strip()
            chain_id = input("任务链ID: ").strip()
            count = input("任务数量 [3]: ").strip() or "3"
            
            quests = editor.create_quest_chain(name, chain_id, int(count))
            for quest in quests:
                editor.save_quest(quest)
            
            print(f"已创建 {len(quests)} 个任务")
        
        elif choice == "6":
            quest_id = input("要导出的任务ID: ").strip()
            if editor.export_to_game(quest_id):
                print("导出成功")
            else:
                print("导出失败")
        
        elif choice == "0":
            break


if __name__ == "__main__":
    interactive_editor()
