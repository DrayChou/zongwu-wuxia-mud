# 综武MUD 玩家体验设计

> 本文档详细描述如何打造沉浸式的武侠游戏体验。
> 
> 最后更新：2026-03-08

---

## 1. 体验愿景

### 1.1 核心体验

让玩家感受到**真实的江湖**：
- 每一个选择都有意义
- 每一个NPC都记得你
- 每一段故事都独一无二
- 每一次冒险都充满惊喜

### 1.2 情感曲线

```
成就感
  ▲
  │                    ★巅峰体验
  │                   ╱  (门派大比夺魁)
  │      ★          ╱
  │     ╱          ╱  ★  
  │    ╱    ★─────    ╱  (自创武功)
  │   ╱    ╱           ╱
  │  ╱    ╱      ★────  (拜师学艺)
  │ ╱    ╱      ╱
  │╱    ╱      ╱
  ★────╱─────╱──────────► 时间
 (新手)
```

---

## 2. 新手引导设计

### 2.1 自适应引导系统

```python
# core/tutorial/adaptive.py
class AdaptiveTutorial:
    """
    自适应新手引导
    根据玩家行为自动调整引导方式
    """
    
    def __init__(self, player: Player):
        self.player = player
        self.learning_style = self._detect_style()
        self.completed_steps = set()
        self.hints_shown = []
    
    def _detect_style(self) -> LearningStyle:
        """
        通过观察玩家早期行为检测学习风格
        """
        # 收集玩家前5分钟的行为数据
        actions = self.player.initial_actions
        
        # 探索型：喜欢到处走动、尝试命令
        exploration_score = actions.count("move") + actions.count("look")
        
        # 战斗型：喜欢找战斗
        combat_score = actions.count("fight") + actions.count("attack")
        
        # 社交型：喜欢与NPC对话
        social_score = actions.count("talk") + actions.count("ask")
        
        # 目标型：喜欢跟随任务
        quest_score = actions.count("quest") + actions.count("follow")
        
        scores = {
            LearningStyle.EXPLORER: exploration_score,
            LearningStyle.FIGHTER: combat_score,
            LearningStyle.SOCIALIZER: social_score,
            LearningStyle.ACHIEVER: quest_score,
        }
        
        return max(scores, key=scores.get)
    
    def get_hint(self, situation: str) -> Hint | None:
        """
        获取情境化提示
        """
        if self._should_show_hint(situation):
            return self._generate_style_appropriate_hint(situation)
        return None
    
    def _generate_style_appropriate_hint(self, situation: str) -> Hint:
        """
        根据学习风格生成提示
        """
        hints = {
            LearningStyle.EXPLORER: {
                "movement": "北方的山林似乎藏着什么秘密...",
                "combat": "听说城西的树林常有野兽出没",
                "social": "酒馆里总有有趣的传闻",
            },
            LearningStyle.FIGHTER: {
                "movement": "使用 'go 北' 向北方移动",
                "combat": "输入 'fight 野兽' 开始战斗！",
                "social": "强者才配得到尊重，先证明自己",
            },
            LearningStyle.SOCIALIZER: {
                "movement": "佟掌柜似乎有事想找人帮忙",
                "combat": "白展堂武功不错，可以向他请教",
                "social": "试试 'talk 佟湘玉' 与她对话",
            },
            LearningStyle.ACHIEVER: {
                "movement": "前往 [七侠镇] 开始你的旅程",
                "combat": "完成 [首次战斗] 任务获得奖励",
                "social": "接受 [初识同福] 任务了解大家",
            },
        }
        
        style_hints = hints.get(self.learning_style, hints[LearningStyle.EXPLORER])
        return Hint(
            text=style_hints.get(situation, ""),
            priority="low",  # 不强制
            dismissible=True
        )
```

### 2.2 里程碑庆祝系统

```python
# core/tutorial/milestones.py
class MilestoneSystem:
    """
    玩家里程碑系统
    记录并庆祝玩家的重要时刻
    """
    
    MILESTONES = {
        "first_kill": {
            "name": "首战告捷",
            "description": "击败第一个敌人",
            "celebration": "🗡️ 江湖初试锋芒，你已迈出第一步！",
            "reward": {"exp": 50, "title": "初出茅庐"},
        },
        "first_skill": {
            "name": "初窥门径",
            "description": "学会第一个武功",
            "celebration": "📚 武学之道，今日入门！",
            "reward": {"exp": 100, "item": "武功秘籍残页"},
        },
        "first_friend": {
            "name": "志同道合",
            "description": "与NPC建立友好关系",
            "celebration": "🤝 江湖路远，有朋友相伴更温暖",
            "reward": {"reputation": 10},
        },
        "first_quest": {
            "name": "初露锋芒",
            "description": "完成第一个任务",
            "celebration": "📜 侠客一诺千金，任务完成！",
            "reward": {"money": 50, "fame": 5},
        },
        "first_death": {
            "name": "生死历练",
            "description": "第一次死亡",
            "celebration": "💀 江湖险恶，这次教训要牢记",
            "reward": {"wisdom": "下次战斗前记得准备药品"},
        },
        "level_10": {
            "name": "小有所成",
            "description": "达到10级",
            "celebration": "⭐ 十年磨一剑，你已小有所成！",
            "reward": {"title": "江湖新秀", "skill_points": 1},
        },
        "level_50": {
            "name": "一代宗师",
            "description": "达到50级",
            "celebration": "👑 五十载修为，可开宗立派矣！",
            "reward": {"title": "一代宗师", "can_create_sect": True},
        },
    }
    
    def check_milestone(self, player: Player, event_type: str) -> Milestone | None:
        """检查是否达成里程碑"""
        milestone = self.MILESTONES.get(event_type)
        if milestone and event_type not in player.completed_milestones:
            self._celebrate(player, milestone)
            return milestone
        return None
    
    def _celebrate(self, player: Player, milestone: Milestone):
        """庆祝里程碑"""
        # 发送庆祝消息
        player.notify(f"\n{'='*40}")
        player.notify(f"🎉 达成成就：{milestone['name']}")
        player.notify(f"{milestone['celebration']}")
        player.notify(f"{'='*40}\n")
        
        # 发放奖励
        self._grant_rewards(player, milestone.get('reward', {}))
        
        # 记录完成
        player.completed_milestones.add(milestone['name'])
        
        # 全服广播（重要里程碑）
        if milestone.get('broadcast'):
            self.world.broadcast(
                f"🏆 恭喜 {player.name} 达成「{milestone['name']}」！"
            )
```

---

## 3. 心流体验设计

### 3.1 成长曲线

```python
# core/player/progression.py
class ProgressionCurve:
    """
    玩家成长曲线设计
    确保恰到好处的挑战与成就感
    """
    
    # 等级区间定义
    PHASES = {
        "novice": (1, 10, "新手期"),
        "growth": (11, 30, "成长期"),
        "expert": (31, 60, "高手期"),
        "master": (61, 100, "宗师期"),
    }
    
    def calculate_exp_requirement(self, level: int) -> int:
        """
        计算升级所需经验
        曲线设计：前期快，中期稳，后期慢
        """
        if level <= 10:
            # 新手期：快速升级获得成就感
            return int(100 * (1.2 ** level))
        elif level <= 30:
            # 成长期：稳步提升
            return int(500 * (1.15 ** (level - 10)))
        elif level <= 60:
            # 高手期：需要付出努力
            return int(2000 * (1.1 ** (level - 30)))
        else:
            # 宗师期：每个等级都是成就
            return int(10000 * (1.08 ** (level - 60)))
    
    def get_phase_content(self, level: int) -> PhaseContent:
        """获取当前等级的内容规划"""
        if level <= 10:
            return PhaseContent(
                focus="熟悉游戏，建立基础",
                features=["基础武功", "新手任务", "NPC初识"],
                milestone_interval=2,  # 每2级一个里程碑
            )
        elif level <= 30:
            return PhaseContent(
                focus="深入门派，建立社交",
                features=["门派武功", "师徒系统", "门派任务"],
                milestone_interval=5,
            )
        elif level <= 60:
            return PhaseContent(
                focus="闯荡江湖，建立名声",
                features=["自创武功", "开宗立派", "江湖恩怨"],
                milestone_interval=10,
            )
        else:
            return PhaseContent(
                focus="追求武道极致，影响世界",
                features=["绝世武功", "武林盟主", "改变世界"],
                milestone_interval=20,
            )
```

### 3.2 难度动态调整

```python
# core/difficulty/dynamic.py
class DynamicDifficulty:
    """
    动态难度调整系统
    确保玩家始终处于"心流通道"
    """
    
    def __init__(self, player: Player):
        self.player = player
        self.recent_combat_results = []
        self.optimal_challenge_rate = 0.7  # 70%胜率是最佳状态
    
    def adjust_encounter(self, enemy: Enemy) -> Enemy:
        """
        根据玩家表现调整遭遇的敌人
        """
        player_strength = self._calculate_player_strength()
        
        # 计算最近胜率
        if len(self.recent_combat_results) >= 3:
            recent_win_rate = sum(self.recent_combat_results[-5:]) / 5
            
            # 胜率太高：增加难度
            if recent_win_rate > 0.8:
                enemy = self._buff_enemy(enemy, 1.2)
            
            # 胜率太低：降低难度
            elif recent_win_rate < 0.5:
                enemy = self._nerf_enemy(enemy, 0.9)
        
        return enemy
    
    def suggest_content(self) -> list[ContentSuggestion]:
        """
        根据玩家状态推荐适合的内容
        """
        suggestions = []
        
        # 检测玩家可能的困扰
        if self._is_grinding_too_much():
            suggestions.append(ContentSuggestion(
                type="diversification",
                message="你已经连续战斗很久了，不妨尝试其他玩法",
                alternatives=[
                    "去酒馆听听江湖传闻",
                    "找NPC聊聊天",
                    "尝试采集一些药材",
                ],
                bonus="切换玩法获得双倍经验加成（1小时）"
            ))
        
        if self._is_stuck_on_quest():
            suggestions.append(ContentSuggestion(
                type="hint",
                message="某个任务似乎困扰着你",
                action="查看任务提示"
            ))
        
        if self._is_socially_isolated():
            suggestions.append(ContentSuggestion(
                type="social",
                message="江湖路远，有朋友相伴会更精彩",
                alternatives=[
                    "寻找师父",
                    "结交侠侣",
                    "加入门派",
                ]
            ))
        
        return suggestions
```

---

## 4. 社交系统设计

### 4.1 师徒系统

```python
# core/social/master_disciple.py
class MasterDiscipleSystem:
    """
    深度师徒系统
    模拟武侠小说中师徒关系的羁绊
    """
    
    def establish_relation(self, master: Player, disciple: Player) -> Relation:
        """建立师徒关系"""
        
        # 条件检查
        if not self._can_be_master(master):
            raise SocialError("你尚未达到收徒条件")
        
        if disciple.level > master.level * 0.8:
            raise SocialError("弟子修为不能与你相近")
        
        # 创建关系
        relation = MasterDiscipleRelation(
            master=master.name,
            disciple=disciple.name,
            start_time=now(),
            master_oath="倾囊相授，护徒周全",
            disciple_oath="尊师重道，传承衣钵",
            special_abilities=[
                MutualAbility(
                    name="心意相通",
                    description="战斗中互相感知位置",
                    effect=combat_bonus(0.2)
                ),
                MutualAbility(
                    name="紧急救援",
                    description="危难时可瞬移相助（每日1次）",
                    cooldown=86400
                ),
                MutualAbility(
                    name="武功传承",
                    description="师父可将武功传给弟子",
                    mechanics=self._inheritance_mechanic
                ),
            ]
        )
        
        # 全服公告
        self.world.broadcast(
            f"🎉 {master.name} 收 {disciple.name} 为徒，「{relation.master_oath}」！"
        )
        
        # 触发拜师任务链
        self._start_master_disciple_quests(master, disciple)
        
        return relation
    
    def transfer_skill(self, master: Player, disciple: Player, skill: str):
        """师父传功给弟子"""
        relation = self.get_relation(master.name, disciple.name)
        
        if not relation:
            raise SocialError("你们不是师徒关系")
        
        if skill not in master.skills:
            raise SocialError("你不会这门武功")
        
        # 传功消耗
        master_skill_level = master.skills[skill]
        master.skills[skill] -= 10  # 师父降低一些熟练度
        
        # 弟子获得
        if skill not in disciple.skills:
            disciple.skills[skill] = 0
        
        gain = min(50, master_skill_level * 0.5)
        disciple.skills[skill] += gain
        
        # 情感事件
        self._record_special_moment(
            relation,
            f"{master.name}将{skill}传授给{disciple.name}，毫无保留"
        )
```

### 4.2 侠侣系统

```python
# core/social/couple.py
class CoupleSystem:
    """
    侠侣/婚姻系统
    双人情缘，共闯江湖
    """
    
    def propose(self, proposer: Player, proposee: Player) -> Proposal:
        """求婚"""
        
        # 检查条件
        if not self._meets_requirements(proposer, proposee):
            raise SocialError("尚未满足结缘条件")
        
        # 检查关系值
        relation = proposer.get_relationship_with(proposee.name)
        if relation.value < 80:
            raise SocialError("你们的关系还不够深厚")
        
        proposal = Proposal(
            proposer=proposer.name,
            proposee=proposee.name,
            message=f"{proposee.name}，愿与我共闯江湖，白头偕老否？",
            timeout=86400  # 24小时考虑时间
        )
        
        proposee.notify(f"💌 {proposer.name}向你求婚！输入 'accept {proposer.name}' 接受")
        
        return proposal
    
    def marry(self, player1: Player, player2: Player) -> Marriage:
        """结为侠侣"""
        
        marriage = Marriage(
            partner1=player1.name,
            partner2=player2.name,
            wedding_date=now(),
            wedding_location=player1.location,
            couple_skills=[
                CoupleSkill(
                    name="双剑合璧",
                    description="共同战斗时伤害+50%",
                    condition=lambda: self._are_together(player1, player2)
                ),
                CoupleSkill(
                    name="心有灵犀",
                    description="可传送至对方身边（冷却1小时）",
                    cooldown=3600
                ),
                CoupleSkill(
                    name="同生共死",
                    description="一方死亡时可牺牲自己复活对方",
                    one_time_per_day=True
                ),
            ],
            shared_quest_line=self._generate_couple_quests(player1, player2)
        )
        
        # 举办婚礼
        self._hold_wedding_ceremony(player1, player2)
        
        # 全服公告
        self.world.broadcast(
            f"🎊 恭喜 {player1.name} 与 {player2.name} 结为侠侣，永结同心！"
        )
        
        return marriage
```

---

## 5. 反枯燥设计

### 5.1 玩法多样性引导

```python
# core/anti_burnout/diversity.py
class GameplayDiversity:
    """
    鼓励玩家尝试多种玩法
    防止单一玩法的枯燥
    """
    
    ACTIVITIES = {
        "combat": {"name": "战斗", "icon": "⚔️"},
        "exploration": {"name": "探索", "icon": "🗺️"},
        "social": {"name": "社交", "icon": "🗣️"},
        "crafting": {"name": "制造", "icon": "⚒️"},
        "trading": {"name": "交易", "icon": "💰"},
        "questing": {"name": "任务", "icon": "📜"},
        "meditation": {"name": "修炼", "icon": "🧘"},
    }
    
    def track_activity(self, player: Player, activity_type: str):
        """追踪玩家活动"""
        today = date.today()
        key = f"activities:{today}"
        
        if key not in player.daily_stats:
            player.daily_stats[key] = {}
        
        player.daily_stats[key][activity_type] = \
            player.daily_stats[key].get(activity_type, 0) + 1
    
    def calculate_diversity_bonus(self, player: Player) -> float:
        """计算玩法多样性加成"""
        today = date.today()
        key = f"activities:{today}"
        activities = player.daily_stats.get(key, {})
        
        # 参与的玩法种类
        variety = len(activities)
        
        # 计算熵值（分布均匀度）
        total = sum(activities.values())
        if total == 0:
            return 1.0
        
        entropy = -sum(
            (count/total) * math.log(count/total)
            for count in activities.values()
            if count > 0
        )
        
        # 最多样化时获得2倍加成
        max_entropy = math.log(len(self.ACTIVITIES))
        bonus = 1.0 + (entropy / max_entropy)
        
        return min(bonus, 2.0)
    
    def suggest_alternative(self, player: Player) -> Suggestion | None:
        """建议尝试其他玩法"""
        today = date.today()
        key = f"activities:{today}"
        activities = player.daily_stats.get(key, {})
        
        # 找出玩得最多的
        if not activities:
            return None
        
        dominant = max(activities, key=activities.get)
        dominant_ratio = activities[dominant] / sum(activities.values())
        
        # 如果单一玩法超过70%，建议换换
        if dominant_ratio > 0.7:
            # 找出没玩过的
            not_tried = set(self.ACTIVITIES.keys()) - set(activities.keys())
            
            if not_tried:
                suggestion = random.choice(list(not_tried))
                activity_info = self.ACTIVITIES[suggestion]
                
                return Suggestion(
                    title=f"试试{activity_info['name']}吧！",
                    description=f"{activity_info['icon']} 今天还没尝试过{activity_info['name']}呢",
                    bonus="切换玩法获得20%经验加成",
                    action=f"输入 'guide {suggestion}' 了解如何开始"
                )
        
        return None
```

### 5.2 收益递减机制

```python
# core/anti_burnout/diminishing_returns.py
class DiminishingReturns:
    """
    防止玩家过度刷怪/刷经验
    """
    
    def calculate_reward(
        self,
        player: Player,
        activity: str,
        base_reward: int
    ) -> Reward:
        """
        计算实际奖励（考虑收益递减）
        """
        count_today = self._get_activity_count_today(player, activity)
        
        # 递减曲线
        if count_today < 10:
            multiplier = 1.0
            message = None
        elif count_today < 20:
            multiplier = 0.8
            message = "你已经很努力了，休息一下会更好"
        elif count_today < 30:
            multiplier = 0.5
            message = "过度劳累会影响修炼效果"
        elif count_today < 50:
            multiplier = 0.2
            message = "你需要好好休息"
        else:
            multiplier = 0.05
            message = "身心俱疲，建议彻底休息"
        
        actual_reward = int(base_reward * multiplier)
        
        return Reward(
            amount=actual_reward,
            message=message,
            suggestion=self._suggest_alternative_activity(activity)
        )
```

---

## 6. 玩家反馈系统

```python
# core/feedback/player_feedback.py
class PlayerFeedback:
    """
    收集和分析玩家反馈
    持续改进游戏体验
    """
    
    def collect_feedback(self, player: Player, context: str):
        """收集玩家反馈"""
        
        prompt = f"""
        亲爱的{player.name}，
        
        你刚刚经历了：{context}
        
        请花10秒告诉我们：
        1. 这个体验有趣吗？（1-5分）
        2. 有什么让你困惑的地方？
        3. 你希望有什么改进？
        
        输入 'skip' 跳过，您的意见对我们很重要！
        """
        
        player.send_message(prompt)
    
    def analyze_sentiment(self, feedback: str) -> SentimentAnalysis:
        """分析玩家反馈情感"""
        # 使用简单关键词分析
        positive_words = ["好玩", "有趣", "喜欢", "棒", "爽", "不错"]
        negative_words = ["无聊", "难", "困惑", "不好", "差", "烦"]
        
        positive_count = sum(1 for w in positive_words if w in feedback)
        negative_count = sum(1 for w in negative_words if w in feedback)
        
        if positive_count > negative_count:
            return SentimentAnalysis.POSITIVE
        elif negative_count > positive_count:
            return SentimentAnalysis.NEGATIVE
        else:
            return SentimentAnalysis.NEUTRAL
```

---

## 7. 实施检查清单

### 新手体验
- [ ] 自适应引导系统
- [ ] 里程碑庆祝系统
- [ ] 首次死亡保护
- [ ] 新手专属频道

### 成长体验
- [ ] 成长曲线调优
- [ ] 动态难度调整
- [ ] 阶段内容规划
- [ ] 技能树可视化

### 社交体验
- [ ] 师徒系统
- [ ] 侠侣系统
- [ ] 门派活动
- [ ] 好友系统

### 反枯燥
- [ ] 玩法多样性追踪
- [ ] 收益递减机制
- [ ] 每日玩法推荐
- [ ] 疲劳度系统

---

## 8. 相关文档

- [开发路线图](../roadmap/DEVELOPMENT_ROADMAP.md) - 整体开发计划
- [AI深度集成](../ai-integration/AI_DEEP_INTEGRATION.md) - AI方案设计
