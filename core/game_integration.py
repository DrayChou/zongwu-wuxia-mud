# -*- coding: utf-8 -*-
"""
游戏系统集成模块

将tutorial、gameplay、world_dynamics系统集成到GameV2
"""

import logging
import time
from typing import Any

from core.tutorial import TutorialManager, LearningProfileManager, MilestoneSystem
from core.gameplay import AntiGrindSystem, FlowSystem, SocialSystem
from core.world_dynamics import AIGameMaster, WorldMetrics, FactionDynamics, RumorSystem

logger = logging.getLogger("game_integration")


class GameSystems:
    """
    游戏系统集合
    
    统一管理所有子系统，提供统一的初始化和tick接口
    """
    
    def __init__(self, game: Any):
        self.game = game
        
        # Phase 3: 玩家体验系统
        self.tutorial_manager = TutorialManager()
        self.learning_profile_manager = LearningProfileManager()
        self.milestone_system = MilestoneSystem()
        self.anti_grind_system = AntiGrindSystem()
        self.flow_system = FlowSystem()
        self.social_system = SocialSystem()
        
        # Phase 4: 世界活力系统
        self.ai_gm = AIGameMaster(world=getattr(game, 'world', None))
        self.faction_dynamics = FactionDynamics()
        self.rumor_system = RumorSystem()
        
        # 初始化状态
        self._initialized = False
        self.last_tick = 0
        self.tick_interval = 60  # 每分钟tick一次
    
    def initialize(self):
        """初始化所有系统"""
        if self._initialized:
            return
        
        logger.info("正在初始化游戏子系统...")
        
        # 初始化势力系统（添加默认势力）
        self._init_factions()
        
        # 设置AI GM回调
        self.ai_gm.register_event_callback(self._on_gm_event)
        
        logger.info("✓ 所有子系统初始化完成")
        self._initialized = True
    
    def _init_factions(self):
        """初始化默认势力"""
        from core.world_dynamics.faction_dynamics import Faction, FactionType
        
        default_factions = [
            Faction(id="shaolin", name="少林派", faction_type=FactionType.SECT, power=85, reputation=90),
            Faction(id="wudang", name="武当派", faction_type=FactionType.SECT, power=80, reputation=85),
            Faction(id="gaibang", name="丐帮", faction_type=FactionType.GUILD, power=75, reputation=70),
            Faction(id="mingjiao", name="明教", faction_type=FactionType.SECT, power=70, reputation=50),
            Faction(id="tianying", name="天鹰教", faction_type=FactionType.HERETICAL, power=60, reputation=40),
        ]
        
        for faction in default_factions:
            self.faction_dynamics.add_faction(faction)
        
        # 设置初始关系
        self.faction_dynamics.update_relation("shaolin", "wudang", 30, "正道同盟")
        self.faction_dynamics.update_relation("shaolin", "tianying", -40, "正邪不两立")
        self.faction_dynamics.update_relation("wudang", "mingjiao", -30, "历史恩怨")
        
        logger.info(f"✓ 初始化了 {len(default_factions)} 个势力")
    
    def _on_gm_event(self, event):
        """处理AI GM生成的事件"""
        logger.info(f"[AI GM] 生成事件: {event.name}")
        # 可以在这里广播给所有玩家或添加到世界状态
    
    def tick(self):
        """
        系统心跳
        
        定期更新所有动态系统
        """
        current_time = time.time()
        
        if current_time - self.last_tick < self.tick_interval:
            return
        
        self.last_tick = current_time
        
        # 更新势力动态
        self.faction_dynamics.tick()
        
        # 更新传闻系统
        self.rumor_system.tick()
        
        # AI GM心跳
        if self.game and hasattr(self.game, 'player') and self.game.player:
            # 构建世界指标
            metrics = self._build_world_metrics()
            self.ai_gm.update_world_state(metrics)
            self.ai_gm.tick()
    
    def _build_world_metrics(self) -> WorldMetrics:
        """构建世界指标"""
        metrics = WorldMetrics()
        
        # 从势力系统获取指标
        summary = self.faction_dynamics.get_world_summary()
        if "average_power" in summary:
            metrics.activity_level = summary["average_power"]
        
        # 计算势力平衡
        total_power = 0
        max_power = 0
        for faction in self.faction_dynamics.factions.values():
            total_power += faction.power
            max_power = max(max_power, faction.power)
        
        if total_power > 0 and max_power > 0:
            # 计算势力不平衡度
            avg_power = total_power / len(self.faction_dynamics.factions)
            metrics.faction_balance = (max_power - avg_power) / max_power * 100
        
        # 战争数量影响安全指数
        war_count = sum(
            1 for r in self.faction_dynamics.relations.values()
            if r.relation_type.name == "WAR"
        ) // 2
        metrics.safety_index = max(0, 100 - war_count * 20)
        
        return metrics
    
    # ========== 便捷方法 ==========
    
    def get_player_tutorial(self, player_id: str):
        """获取玩家教程进度"""
        return self.tutorial_manager.get_progress(player_id)
    
    def check_player_milestones(self, player_id: str, player_stats: dict):
        """检查玩家里程碑"""
        return self.milestone_system.check_milestones(player_id, player_stats)
    
    def record_player_activity(self, player_id: str, activity_type: str):
        """记录玩家活动（用于反刷级）"""
        from core.gameplay.anti_grind import ActivityType
        
        type_map = {
            "combat": ActivityType.COMBAT,
            "training": ActivityType.TRAINING,
            "quest": ActivityType.QUEST,
            "exploration": ActivityType.EXPLORATION,
            "social": ActivityType.SOCIAL,
        }
        
        act_type = type_map.get(activity_type, ActivityType.QUEST)
        self.anti_grind_system.start_activity(player_id, act_type)
    
    def get_exp_multiplier(self, player_id: str, activity_type: str) -> float:
        """获取经验倍数（考虑反刷级）"""
        from core.gameplay.anti_grind import ActivityType
        
        type_map = {
            "combat": ActivityType.COMBAT,
            "training": ActivityType.TRAINING,
            "quest": ActivityType.QUEST,
        }
        
        act_type = type_map.get(activity_type, ActivityType.QUEST)
        return self.anti_grind_system.calculate_exp_multiplier(player_id, act_type)
    
    def record_social_interaction(self, player_id: str, npc_id: str, event_type: str):
        """记录社交互动"""
        from core.gameplay.social_system import RelationshipEvent
        
        type_map = {
            "met": RelationshipEvent.MET,
            "talked": RelationshipEvent.TALKED,
            "helped": RelationshipEvent.HELPED,
            "gift": RelationshipEvent.GIFT,
        }
        
        event = type_map.get(event_type, RelationshipEvent.TALKED)
        self.social_system.record_interaction(player_id, npc_id, event)
    
    def create_rumor(self, content: str, rumor_type: str, location: str, npc: str = ""):
        """创建传闻"""
        from core.world_dynamics.rumor_system import RumorType
        
        type_map = {
            "gossip": RumorType.GOSSIP,
            "event": RumorType.EVENT,
            "treasure": RumorType.TREASURE,
            "threat": RumorType.THREAT,
        }
        
        r_type = type_map.get(rumor_type, RumorType.GOSSIP)
        return self.rumor_system.create_rumor(
            content=content,
            rumor_type=r_type,
            origin_location=location,
            origin_npc=npc
        )
    
    def get_world_report(self) -> dict:
        """获取世界状态报告"""
        report = {
            "ai_gm": self.ai_gm.get_world_report(),
            "factions": self.faction_dynamics.get_world_summary(),
            "rumors": self.rumor_system.get_statistics(),
        }
        return report


# 全局实例
game_systems: GameSystems | None = None


def get_game_systems(game: Any = None) -> GameSystems:
    """获取全局游戏系统实例"""
    global game_systems
    if game_systems is None and game is not None:
        game_systems = GameSystems(game)
    return game_systems
