# -*- coding: utf-8 -*-
"""
预定义的游戏事件类型

所有事件类型常量定义在这里，方便统一管理和查找
"""

# ============================================
# 玩家相关事件
# ============================================

# 玩家生命周期
PLAYER_CREATED = "player.created"           # 玩家创建
PLAYER_LOGIN = "player.login"               # 玩家登录
PLAYER_LOGOUT = "player.logout"             # 玩家登出
PLAYER_DEATH = "player.died"                # 玩家死亡
PLAYER_RESPAWN = "player.respawn"           # 玩家复活

# 玩家成长
PLAYER_LEVEL_UP = "player.level_up"         # 玩家升级
PLAYER_EXP_GAIN = "player.exp_gain"         # 获得经验
PLAYER_SKILL_UP = "player.skill_up"         # 武功提升
PLAYER_TITLE_CHANGE = "player.title_change" # 称号变更

# 玩家状态变化
PLAYER_MOVED = "player.moved"               # 玩家移动
PLAYER_STATE_CHANGE = "player.state_change" # 状态变化
PLAYER_HP_CHANGE = "player.hp_change"       # 气血变化
PLAYER_MP_CHANGE = "player.mp_change"       # 内力变化

# 玩家行为
PLAYER_ATTACK = "player.attack"             # 玩家攻击
PLAYER_ITEM_GET = "player.item.get"         # 获得物品
PLAYER_ITEM_USE = "player.item.use"         # 使用物品
PLAYER_ITEM_DROP = "player.item.drop"       # 丢弃物品
PLAYER_ITEM_EQUIP = "player.item.equip"     # 装备物品
PLAYER_TALK = "player.talk"                 # 玩家说话

# ============================================
# 战斗相关事件
# ============================================

COMBAT_STARTED = "combat.started"           # 战斗开始
COMBAT_ENDED = "combat.ended"               # 战斗结束
COMBAT_VICTORY = "combat.victory"           # 战斗胜利
COMBAT_DEFEAT = "combat.defeat"             # 战斗失败
COMBAT_FLED = "combat.fled"                 # 战斗逃跑
COMBAT_TURN = "combat.turn"                 # 战斗回合
COMBAT_DAMAGE = "combat.damage"             # 造成伤害

# ============================================
# NPC相关事件
# ============================================

NPC_SPAWNED = "npc.spawned"                 # NPC生成
NPC_DIED = "npc.died"                       # NPC死亡
NPC_MOVED = "npc.moved"                     # NPC移动
NPC_TALKED = "npc.talked"                   # NPC对话
NPC_STATE_CHANGE = "npc.state_change"       # NPC状态变化

# ============================================
# 世界相关事件
# ============================================

WORLD_TIME_CHANGED = "world.time_changed"           # 时间变化
WORLD_WEATHER_CHANGED = "world.weather_changed"     # 天气变化
WORLD_SEASON_CHANGE = "world.season_change"         # 季节变化

LOCATION_ENTERED = "location.entered"               # 进入地点
LOCATION_LEFT = "location.left"                     # 离开地点
LOCATION_ITEM_SPAWNED = "location.item_spawned"     # 地点生成物品
LOCATION_ITEM_REMOVED = "location.item_removed"     # 地点物品被拾取

# ============================================
# 任务相关事件
# ============================================

QUEST_ACCEPTED = "quest.accepted"           # 接受任务
QUEST_COMPLETED = "quest.completed"         # 完成任务
QUEST_FAILED = "quest.failed"               # 任务失败
QUEST_ABANDONED = "quest.abandoned"         # 放弃任务
QUEST_OBJECTIVE_UPDATED = "quest.objective_updated" # 任务目标更新
QUEST_REWARD_CLAIMED = "quest.reward_claimed"       # 领取奖励

# ============================================
# 社交相关事件
# ============================================

RELATIONSHIP_CHANGED = "relationship.changed"       # 关系值变化
REPUTATION_CHANGED = "reputation.changed"           # 声望变化
FACTION_REPUTATION_CHANGED = "faction.reputation_changed" # 势力声望变化

# ============================================
# 经济相关事件
# ============================================

MONEY_CHANGED = "money.changed"             # 金钱变化
TRANSACTION = "transaction"                 # 交易发生
ITEM_BOUGHT = "item.bought"                 # 购买物品
ITEM_SOLD = "item.sold"                     # 出售物品

# ============================================
# 存档相关事件
# ============================================

GAME_SAVED = "game.saved"                   # 游戏保存
GAME_LOADED = "game.loaded"                 # 游戏加载
AUTO_SAVE = "game.auto_save"                # 自动存档

# ============================================
# 成就相关事件
# ============================================

ACHIEVEMENT_UNLOCKED = "achievement.unlocked"       # 解锁成就
RANKING_CHANGED = "ranking.changed"                 # 排名变化

# ============================================
# 系统相关事件
# ============================================

ERROR_OCCURRED = "system.error"             # 发生错误
PERFORMANCE_WARNING = "system.perf_warning" # 性能警告


# 事件分类（用于统计和过滤）
EVENT_CATEGORIES = {
    "player": [
        PLAYER_CREATED, PLAYER_LOGIN, PLAYER_LOGOUT, PLAYER_DEATH, PLAYER_RESPAWN,
        PLAYER_LEVEL_UP, PLAYER_EXP_GAIN, PLAYER_SKILL_UP, PLAYER_TITLE_CHANGE,
        PLAYER_MOVED, PLAYER_STATE_CHANGE, PLAYER_HP_CHANGE, PLAYER_MP_CHANGE,
        PLAYER_ATTACK, PLAYER_ITEM_GET, PLAYER_ITEM_USE, PLAYER_ITEM_DROP,
        PLAYER_ITEM_EQUIP, PLAYER_TALK,
    ],
    "combat": [
        COMBAT_STARTED, COMBAT_ENDED, COMBAT_VICTORY, COMBAT_DEFEAT,
        COMBAT_FLED, COMBAT_TURN, COMBAT_DAMAGE,
    ],
    "npc": [
        NPC_SPAWNED, NPC_DIED, NPC_MOVED, NPC_TALKED, NPC_STATE_CHANGE,
    ],
    "world": [
        WORLD_TIME_CHANGED, WORLD_WEATHER_CHANGED, WORLD_SEASON_CHANGE,
        LOCATION_ENTERED, LOCATION_LEFT, LOCATION_ITEM_SPAWNED, LOCATION_ITEM_REMOVED,
    ],
    "quest": [
        QUEST_ACCEPTED, QUEST_COMPLETED, QUEST_FAILED, QUEST_ABANDONED,
        QUEST_OBJECTIVE_UPDATED, QUEST_REWARD_CLAIMED,
    ],
    "social": [
        RELATIONSHIP_CHANGED, REPUTATION_CHANGED, FACTION_REPUTATION_CHANGED,
    ],
    "economy": [
        MONEY_CHANGED, TRANSACTION, ITEM_BOUGHT, ITEM_SOLD,
    ],
    "system": [
        GAME_SAVED, GAME_LOADED, AUTO_SAVE,
        ACHIEVEMENT_UNLOCKED, RANKING_CHANGED,
        ERROR_OCCURRED, PERFORMANCE_WARNING,
    ],
}


def get_category(event_type: str) -> str:
    """
    获取事件类型所属的分类
    
    Args:
        event_type: 事件类型
        
    Returns:
        分类名称
    """
    for category, events in EVENT_CATEGORIES.items():
        if event_type in events:
            return category
    return "unknown"


def list_events(category: str = None) -> list[str]:
    """
    列出事件类型
    
    Args:
        category: 如果指定，只返回该分类的事件
        
    Returns:
        事件类型列表
    """
    if category:
        return EVENT_CATEGORIES.get(category, [])
    
    all_events = []
    for events in EVENT_CATEGORIES.values():
        all_events.extend(events)
    return all_events
