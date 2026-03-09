#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
更新武功秘籍和物品数据

基于小说《综武美酒换秘籍》分析结果更新MUD数据库
"""

import json
import os

DATA_DIR = "/Users/dray/Code/my/demo/综武MUD/data"
SKILLS_FILE = os.path.join(DATA_DIR, "skills/skills.json")
ITEMS_FILE = os.path.join(DATA_DIR, "items/items.json")

# 完整的武功秘籍列表（基于小说分析）
ALL_SKILLS = [
    # ===== 内功心法类 =====
    {"name": "九阳神功", "type": "内功", "source": "倚天屠龙记", "level": 10, "description": "至刚至阳内功，百毒不侵，生生不息"},
    {"name": "九阴真经", "type": "内功", "source": "射雕英雄传", "level": 10, "description": "道家武学总纲"},
    {"name": "易筋经", "type": "内功", "source": "少林", "level": 10, "description": "少林镇寺之宝，佛门绝学"},
    {"name": "洗髓经", "type": "内功", "source": "少林", "level": 10, "description": "少林绝学，脱胎换骨"},
    {"name": "先天功", "type": "内功", "source": "全真教", "level": 9, "description": "全真教镇教神功"},
    {"name": "小无相功", "type": "内功", "source": "逍遥派", "level": 9, "description": "逍遥派绝学，可模拟天下武学"},
    {"name": "北冥神功", "type": "内功", "source": "逍遥派", "level": 9, "description": "吸取他人内力"},
    {"name": "八荒六合唯我独尊功", "type": "内功", "source": "逍遥派", "level": 10, "description": "天山童姥所练，阳气极盛"},
    {"name": "逍遥御风", "type": "内功", "source": "逍遥派", "level": 10, "description": "逍遥派至高心法"},
    {"name": "长生诀", "type": "内功", "source": "大唐双龙传", "level": 10, "description": "广成子所创，道家至宝"},
    {"name": "慈航剑典", "type": "内功", "source": "大唐双龙传", "level": 10, "description": "慈航静斋镇派武学"},
    {"name": "战神图录", "type": "内功", "source": "大唐双龙传", "level": 10, "description": "武林至高武学"},
    {"name": "天魔策", "type": "内功", "source": "大唐双龙传", "level": 10, "description": "阴癸派镇派神功"},
    {"name": "嫁衣神功", "type": "内功", "source": "绝代双骄", "level": 9, "description": "武道禅宗，内力如火"},
    {"name": "明玉功", "type": "内功", "source": "绝代双骄", "level": 9, "description": "移花宫绝学"},
    {"name": "神照经", "type": "内功", "source": "连城诀", "level": 9, "description": "疗伤心法，可起死回生"},
    {"name": "葵花宝典", "type": "内功", "source": "笑傲江湖", "level": 10, "description": "葵花老祖所创"},
    {"name": "葵花心法", "type": "内功", "source": "笑傲江湖", "level": 8, "description": "葵花宝典心法部分"},
    {"name": "吸星大法", "type": "内功", "source": "笑傲江湖", "level": 8, "description": "吸取他人内力"},
    {"name": "罗汉伏魔神功", "type": "内功", "source": "侠客行", "level": 8, "description": "少林绝学"},
    {"name": "太玄经", "type": "内功", "source": "侠客行", "level": 10, "description": "侠客岛绝世神功"},
    {"name": "纯阳无极功", "type": "内功", "source": "武当", "level": 9, "description": "武当张三丰所创"},
    {"name": "天罡童子功", "type": "内功", "source": "东厂", "level": 7, "description": "东厂曹正淳所练"},
    {"name": "金刚童子功", "type": "内功", "source": "东厂", "level": 7, "description": "东厂魏忠贤所练"},
    {"name": "吸功大法", "type": "内功", "source": "天下第一", "level": 8, "description": "朱无视所练"},
    {"name": "天魔功", "type": "内功", "source": "大唐双龙传", "level": 9, "description": "阴癸派武功"},
    {"name": "道心种魔大法", "type": "内功", "source": "大唐双龙传", "level": 10, "description": "圣极宗绝学"},
    {"name": "不死印法", "type": "内功", "source": "大唐双龙传", "level": 9, "description": "石之轩所创"},
    {"name": "天地阴阳录", "type": "内功", "source": "原创", "level": 8, "description": "男女皆可修炼"},
    {"name": "玉女心经", "type": "内功", "source": "古墓派", "level": 8, "description": "古墓派绝学"},
    {"name": "少林九阳功", "type": "内功", "source": "少林", "level": 7, "description": "少林九阳功"},
    {"name": "峨眉九阳功", "type": "内功", "source": "峨眉", "level": 7, "description": "峨眉九阳功"},
    {"name": "武当九阳功", "type": "内功", "source": "武当", "level": 7, "description": "武当九阳功"},
    {"name": "血刀经", "type": "内功", "source": "血刀门", "level": 7, "description": "血刀门武功"},
    {"name": "龙象般若功", "type": "内功", "source": "密宗", "level": 9, "description": "密宗绝学，龙象之力"},

    # ===== 剑法类 =====
    {"name": "独孤九剑", "type": "剑法", "source": "笑傲江湖", "level": 10, "description": "剑法总决，破尽天下武功"},
    {"name": "六脉神剑", "type": "剑法", "source": "天龙八部", "level": 10, "description": "大理段氏绝学，无形剑气"},
    {"name": "辟邪剑法", "type": "剑法", "source": "笑傲江湖", "level": 9, "description": "速成剑法"},
    {"name": "全真剑法", "type": "剑法", "source": "全真教", "level": 7, "description": "全真教剑法"},
    {"name": "玉女剑法", "type": "剑法", "source": "古墓派", "level": 8, "description": "古墓派剑法"},
    {"name": "玉女素心剑法", "type": "剑法", "source": "古墓派", "level": 9, "description": "古墓派绝学"},
    {"name": "神剑诀", "type": "剑法", "source": "绝代双骄", "level": 10, "description": "燕南天所创剑法"},
    {"name": "玉箫剑法", "type": "剑法", "source": "桃花岛", "level": 8, "description": "黄药师剑法"},
    {"name": "落英神剑", "type": "剑法", "source": "桃花岛", "level": 8, "description": "黄药师剑法"},
    {"name": "达摩剑法", "type": "剑法", "source": "少林", "level": 8, "description": "少林七十二绝技"},
    {"name": "太极剑", "type": "剑法", "source": "武当", "level": 9, "description": "张三丰所创"},
    {"name": "段家剑法", "type": "剑法", "source": "大理", "level": 7, "description": "大理段氏剑法"},
    {"name": "龙城剑法", "type": "剑法", "source": "姑苏慕容", "level": 7, "description": "慕容氏剑法"},
    {"name": "玄阴剑法", "type": "剑法", "source": "原创", "level": 7, "description": "阴柔剑法"},
    {"name": "纯阳剑法", "type": "剑法", "source": "原创", "level": 7, "description": "阳刚剑法"},
    {"name": "名剑八式", "type": "剑法", "source": "武当", "level": 8, "description": "张三丰剑法"},
    {"name": "万剑诀", "type": "剑法", "source": "武当", "level": 8, "description": "张三丰剑法"},
    {"name": "飞仙剑法", "type": "剑法", "source": "原创", "level": 8, "description": "飞仙剑法"},
    {"name": "剑罡同流", "type": "剑法", "source": "魔门", "level": 8, "description": "真传道剑法"},
    {"name": "回风舞柳剑", "type": "剑法", "source": "原创", "level": 7, "description": "柳叶剑法"},

    # ===== 刀法类 =====
    {"name": "火焰刀", "type": "刀法", "source": "密宗", "level": 9, "description": "鸠摩智绝学"},
    {"name": "燃木刀法", "type": "刀法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "降魔刀法", "type": "刀法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "慈悲刀", "type": "刀法", "source": "少林", "level": 6, "description": "少林七十二绝技"},
    {"name": "破戒刀法", "type": "刀法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "血刀刀法", "type": "刀法", "source": "血刀门", "level": 8, "description": "血刀门刀法"},
    {"name": "飞仙刀法", "type": "刀法", "source": "原创", "level": 7, "description": "飞仙刀法"},
    {"name": "五虎断门刀", "type": "刀法", "source": "江湖", "level": 6, "description": "江湖常见刀法"},
    {"name": "疯魔杖法", "type": "刀法", "source": "少林", "level": 7, "description": "少林杖法"},

    # ===== 掌法/拳法类 =====
    {"name": "降龙十八掌", "type": "掌法", "source": "丐帮", "level": 10, "description": "天下第一掌法"},
    {"name": "天山六阳掌", "type": "掌法", "source": "逍遥派", "level": 9, "description": "逍遥派绝学"},
    {"name": "般若掌", "type": "掌法", "source": "少林", "level": 8, "description": "少林七十二绝技"},
    {"name": "大金刚掌", "type": "掌法", "source": "少林", "level": 8, "description": "少林七十二绝技"},
    {"name": "南天神拳", "type": "拳法", "source": "绝代双骄", "level": 10, "description": "燕南天所创"},
    {"name": "移花接玉", "type": "掌法", "source": "绝代双骄", "level": 9, "description": "移花宫掌法"},
    {"name": "白虹掌力", "type": "掌法", "source": "逍遥派", "level": 8, "description": "李秋水绝学"},
    {"name": "七伤拳", "type": "拳法", "source": "崆峒派", "level": 8, "description": "一拳七伤"},
    {"name": "玄冥神掌", "type": "掌法", "source": "玄冥二老", "level": 8, "description": "阴寒掌法"},
    {"name": "太极拳", "type": "拳法", "source": "武当", "level": 9, "description": "张三丰所创"},
    {"name": "空明拳", "type": "拳法", "source": "全真教", "level": 8, "description": "周伯通所创"},
    {"name": "黯然销魂掌", "type": "掌法", "source": "神雕侠侣", "level": 9, "description": "杨过所创"},
    {"name": "蛤蟆功", "type": "掌法", "source": "白驼山", "level": 9, "description": "欧阳锋绝学"},
    {"name": "降魔掌", "type": "掌法", "source": "少林", "level": 7, "description": "少林绝技"},
    {"name": "大悲掌", "type": "掌法", "source": "少林", "level": 7, "description": "了结大师绝学"},
    {"name": "飞凤穿心掌", "type": "掌法", "source": "峨眉", "level": 7, "description": "峨眉掌法"},
    {"name": "铁砂掌", "type": "掌法", "source": "江湖", "level": 5, "description": "江湖常见掌法"},
    {"name": "霹雳手", "type": "掌法", "source": "昆仑", "level": 7, "description": "昆仑掌法"},
    {"name": "千手如来掌", "type": "掌法", "source": "少林", "level": 8, "description": "少林绝技"},
    {"name": "七杀拳法", "type": "拳法", "source": "原创", "level": 7, "description": "杀伐拳法"},
    {"name": "飞仙拳法", "type": "拳法", "source": "原创", "level": 7, "description": "飞仙拳法"},

    # ===== 指法类 =====
    {"name": "一阳指", "type": "指法", "source": "大理", "level": 9, "description": "大理段氏指法"},
    {"name": "参合指", "type": "指法", "source": "姑苏慕容", "level": 8, "description": "慕容氏绝学"},
    {"name": "拈花指", "type": "指法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "摩诃指", "type": "指法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "无相劫指", "type": "指法", "source": "少林", "level": 8, "description": "少林七十二绝技"},
    {"name": "金刚指", "type": "指法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "大力金刚指", "type": "指法", "source": "少林", "level": 8, "description": "少林绝技"},
    {"name": "弹指神通", "type": "指法", "source": "桃花岛", "level": 8, "description": "黄药师绝学"},
    {"name": "幻阴指", "type": "指法", "source": "原创", "level": 7, "description": "阴寒指法"},
    {"name": "葵花千裂手", "type": "指法", "source": "葵花老祖", "level": 8, "description": "葵花点穴手"},
    {"name": "灵犀一指", "type": "指法", "source": "陆小凤", "level": 9, "description": "陆小凤绝技"},

    # ===== 轻功/身法类 =====
    {"name": "凌波微步", "type": "轻功", "source": "逍遥派", "level": 9, "description": "逍遥派轻功"},
    {"name": "乾坤无影步", "type": "轻功", "source": "葵花老祖", "level": 8, "description": "葵花轻功"},
    {"name": "踏雪无痕", "type": "轻功", "source": "原创", "level": 7, "description": "踏雪不留痕"},
    {"name": "九幽步", "type": "轻功", "source": "四大名捕", "level": 7, "description": "阴九幽轻功"},
    {"name": "浮尘步", "type": "轻功", "source": "少林", "level": 6, "description": "少林轻功"},
    {"name": "金雁功", "type": "轻功", "source": "全真教", "level": 7, "description": "全真轻功"},
    {"name": "凤舞九天", "type": "轻功", "source": "陆小凤", "level": 8, "description": "陆小凤轻功"},
    {"name": "梯云纵", "type": "轻功", "source": "武当", "level": 8, "description": "张三丰轻功"},
    {"name": "一苇渡江", "type": "轻功", "source": "少林", "level": 8, "description": "达摩轻功"},
    {"name": "幻魔身法", "type": "轻功", "source": "大唐双龙传", "level": 8, "description": "石之轩身法"},
    {"name": "剑影步", "type": "轻功", "source": "独孤求败", "level": 8, "description": "独孤身法"},
    {"name": "飞仙身法", "type": "轻功", "source": "原创", "level": 7, "description": "飞仙身法"},

    # ===== 爪法/擒拿类 =====
    {"name": "天山折梅手", "type": "爪法", "source": "逍遥派", "level": 9, "description": "逍遥派绝学"},
    {"name": "龙爪手", "type": "爪法", "source": "少林", "level": 8, "description": "少林七十二绝技"},
    {"name": "鹰爪功", "type": "爪法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "千蛛万毒手", "type": "爪法", "source": "倚天屠龙记", "level": 7, "description": "毒爪功"},
    {"name": "寂灭爪", "type": "爪法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "因陀罗抓", "type": "爪法", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "阴风搜魂手", "type": "爪法", "source": "四大名捕", "level": 7, "description": "阴九幽爪法"},

    # ===== 防御类 =====
    {"name": "金刚不坏神功", "type": "防御", "source": "少林", "level": 9, "description": "少林绝学"},
    {"name": "铁布衫", "type": "防御", "source": "江湖", "level": 5, "description": "横练功夫"},
    {"name": "金钟罩", "type": "防御", "source": "江湖", "level": 6, "description": "横练功夫"},

    # ===== 特殊武学 =====
    {"name": "生死符", "type": "特殊", "source": "逍遥派", "level": 8, "description": "天山童姥绝学"},
    {"name": "斗转星移", "type": "特殊", "source": "姑苏慕容", "level": 9, "description": "借力打力"},
    {"name": "乾坤大挪移", "type": "特殊", "source": "明教", "level": 9, "description": "明教绝学"},
    {"name": "左右互搏", "type": "特殊", "source": "周伯通", "level": 8, "description": "一心二用"},
    {"name": "擒龙功", "type": "特殊", "source": "丐帮", "level": 8, "description": "乔峰绝学"},
    {"name": "狮吼功", "type": "特殊", "source": "少林", "level": 7, "description": "少林绝技"},
    {"name": "天罗地网势", "type": "特殊", "source": "古墓派", "level": 7, "description": "古墓派武功"},
    {"name": "袈裟伏魔功", "type": "特殊", "source": "少林", "level": 7, "description": "少林七十二绝技"},
    {"name": "飞刀绝技", "type": "特殊", "source": "小李飞刀", "level": 10, "description": "李寻欢绝学"},
    {"name": "唐门暗器手法", "type": "特殊", "source": "唐门", "level": 8, "description": "唐门绝学"},
    {"name": "螺旋九影", "type": "特殊", "source": "九阴真经", "level": 8, "description": "九阴真经武功"},

    # ===== 少林七十二绝技补充 =====
    {"name": "罗汉拳", "type": "拳法", "source": "少林", "level": 5, "description": "少林入门拳法"},
    {"name": "韦陀掌", "type": "掌法", "source": "少林", "level": 5, "description": "少林入门掌法"},
    {"name": "伏虎拳", "type": "拳法", "source": "少林", "level": 6, "description": "少林拳法"},
    {"name": "如影随形腿", "type": "腿法", "source": "少林", "level": 7, "description": "少林腿法"},
    {"name": "须弥山掌", "type": "掌法", "source": "少林", "level": 8, "description": "少林绝技"},
    {"name": "袖里乾坤", "type": "特殊", "source": "少林", "level": 8, "description": "少林绝技"},

    # ===== 古龙小说武功补充 =====
    {"name": "灵犀一指", "type": "指法", "source": "陆小凤", "level": 9, "description": "陆小凤绝技"},
    {"name": "天外飞仙", "type": "剑法", "source": "陆小凤", "level": 10, "description": "叶孤城绝学"},
    {"name": "一剑西来", "type": "剑法", "source": "陆小凤", "level": 10, "description": "叶孤城剑法"},
    {"name": "吹雪剑法", "type": "剑法", "source": "陆小凤", "level": 10, "description": "西门吹雪剑法"},
    {"name": "快活剑法", "type": "剑法", "source": "武林外史", "level": 8, "description": "快活城剑法"},
    {"name": "夺命十三剑", "type": "剑法", "source": "三少爷的剑", "level": 10, "description": "燕十三剑法"},
    {"name": "小李飞刀", "type": "暗器", "source": "多情剑客", "level": 10, "description": "李寻欢绝学"},
    {"name": "阿飞快剑", "type": "剑法", "source": "多情剑客", "level": 9, "description": "阿飞剑法"},
    {"name": "嵩阳铁剑", "type": "剑法", "source": "多情剑客", "level": 9, "description": "郭嵩阳剑法"},
    {"name": "天机棒法", "type": "棍法", "source": "多情剑客", "level": 9, "description": "天机老人棒法"},
    {"name": "金钱镖法", "type": "暗器", "source": "多情剑客", "level": 8, "description": "上官金虹武功"},
]

# 完整的物品列表（基于小说分析）
ALL_ITEMS = [
    # ===== 丹药类 =====
    {"name": "洗髓丹", "type": "丹药", "source": "唐门", "description": "伐筋洗髓、脱胎换骨", "effect": "增强体质，修炼事半功倍"},
    {"name": "大还丹", "type": "丹药", "source": "少林", "description": "少林疗伤神药", "effect": "治疗内外伤，增加功力"},
    {"name": "小还丹", "type": "丹药", "source": "少林", "description": "少林疗伤药", "effect": "治疗内伤"},
    {"name": "黑玉断续膏", "type": "丹药", "source": "西域金刚门", "description": "治疗筋骨断裂", "effect": "接驳经脉"},
    {"name": "生生造化丹", "type": "丹药", "source": "原创", "description": "周行自创", "effect": "治愈内伤、增长功力、百毒不侵"},
    {"name": "无极仙丹", "type": "丹药", "source": "神州奇侠", "description": "始皇帝时期研制", "effect": "增一甲子功力"},
    {"name": "朱睛冰蟾", "type": "丹药", "source": "碧血剑", "description": "解百毒神物", "effect": "吸取天下剧毒，治疗刀伤内伤"},
    {"name": "九花玉露丸", "type": "丹药", "source": "桃花岛", "description": "黄药师研制", "effect": "疗伤解毒"},
    {"name": "天王保命丹", "type": "丹药", "source": "江湖", "description": "疗伤圣药", "effect": "保命疗伤"},

    # ===== 珍稀药材类 =====
    {"name": "千年冰蚕", "type": "药材", "source": "天龙八部", "description": "珍稀药材", "effect": "万毒不侵，内力阴寒"},
    {"name": "天山雪莲", "type": "药材", "source": "武侠通用", "description": "珍稀药材", "effect": "洗精伐髓，增长功力"},
    {"name": "千年人参", "type": "药材", "source": "武侠通用", "description": "珍稀药材", "effect": "炼丹良材，增长功力"},
    {"name": "千年何首乌", "type": "药材", "source": "武侠通用", "description": "珍稀药材", "effect": "炼丹良材"},
    {"name": "千年太岁", "type": "药材", "source": "武侠通用", "description": "极其珍贵", "effect": "切割后可缓慢再生"},
    {"name": "菩斯曲蛇蛇胆", "type": "药材", "source": "神雕侠侣", "description": "神雕侠侣中", "effect": "增长气力"},
    {"name": "九尾灵狐", "type": "药材", "source": "神雕侠侣", "description": "鲜血可治疗内伤", "effect": "以药材进食，鲜血可再生"},
    {"name": "七心海棠", "type": "药材", "source": "飞狐外传", "description": "最毒植物", "effect": "无色无味杀人"},
    {"name": "优昙仙花", "type": "药材", "source": "大唐双龙传", "description": "阴癸派至宝", "effect": "养颜驻容，改善根骨"},
    {"name": "天心石", "type": "药材", "source": "武林外史", "description": "昆仑绝巅所得", "effect": "增长功力"},
    {"name": "寒星石", "type": "药材", "source": "武林外史", "description": "消除天心石热毒", "effect": "与天心石同服增二十年功力"},

    # ===== 毒药类 =====
    {"name": "鸩羽千夜", "type": "毒药", "source": "唐门", "description": "天下至毒", "effect": "金蚕与其他毒药结合"},
    {"name": "三尸脑神丹", "type": "毒药", "source": "笑傲江湖", "description": "日月神教控制手下", "effect": "端阳节午夜发作"},
    {"name": "金波旬花", "type": "毒药", "source": "连城诀", "description": "剧毒花朵", "effect": "有味道难以遮掩"},
    {"name": "十香软筋散", "type": "毒药", "source": "倚天屠龙记", "description": "软筋散", "effect": "使人内力尽失"},
    {"name": "悲酥清风", "type": "毒药", "source": "天龙八部", "description": "无形毒气", "effect": "使人浑身酥软"},
    {"name": "化尸粉", "type": "毒药", "source": "鹿鼎记", "description": "剧毒", "effect": "触之即化"},
    {"name": "豹胎易筋丸", "type": "毒药", "source": "鹿鼎记", "description": "神龙教毒药", "effect": "一年后发作"},

    # ===== 武器类 =====
    {"name": "倚天剑", "type": "武器", "source": "倚天屠龙记", "description": "神兵利器", "effect": "削铁如泥"},
    {"name": "屠龙刀", "type": "武器", "source": "倚天屠龙记", "description": "武林至宝", "effect": "号令天下"},
    {"name": "玄铁重剑", "type": "武器", "source": "神雕侠侣", "description": "重剑无锋", "effect": "大巧不工"},
    {"name": "君子剑", "type": "武器", "source": "神雕侠侣", "description": "杨过佩剑", "effect": "锋利无比"},
    {"name": "淑女剑", "type": "武器", "source": "神雕侠侣", "description": "小龙女佩剑", "effect": "锋利无比"},
    {"name": "金蛇剑", "type": "武器", "source": "碧血剑", "description": "金蛇郎君佩剑", "effect": "诡异剑法"},
    {"name": "水寒剑", "type": "武器", "source": "秦时明月", "description": "高渐离佩剑", "effect": "剑格处可生寒冰"},
    {"name": "小李飞刀", "type": "武器", "source": "多情剑客", "description": "李寻欢飞刀", "effect": "例不虚发"},
    {"name": "割鹿刀", "type": "武器", "source": "萧十一郎", "description": "神刀", "effect": "削铁如泥"},
    {"name": "圆月弯刀", "type": "武器", "source": "圆月弯刀", "description": "魔教神刀", "effect": "诡异刀法"},
    {"name": "霸王枪", "type": "武器", "source": "七种武器", "description": "重型长枪", "effect": "刚猛霸道"},
    {"name": "孔雀翎", "type": "武器", "source": "七种武器", "description": "暗器之王", "effect": "大范围杀伤"},
    {"name": "离别钩", "type": "武器", "source": "七种武器", "description": "奇特兵器", "effect": "钩法诡异"},

    # ===== 暗器类 =====
    {"name": "暴雨梨花针", "type": "暗器", "source": "唐门", "description": "暗器之王", "effect": "一次二十七枚淬毒梨花针"},
    {"name": "含沙射影", "type": "暗器", "source": "唐门", "description": "唐门暗器", "effect": "一次三十六枚钢针"},
    {"name": "子母追魂夺命胆", "type": "暗器", "source": "唐门", "description": "唐门暗器", "effect": "母球释放毒雾，子球发射化骨针"},
    {"name": "龙须针", "type": "暗器", "source": "唐门", "description": "唐门暗器", "effect": "细如发丝"},
    {"name": "无声袖箭", "type": "暗器", "source": "唐门", "description": "唐门暗器", "effect": "出其不意"},
    {"name": "诸葛神弩", "type": "暗器", "source": "唐门", "description": "机关连弩", "effect": "连发弩箭"},
    {"name": "佛怒唐莲", "type": "暗器", "source": "唐门", "description": "唐门绝学", "effect": "大范围杀伤"},

    # ===== 宝物类 =====
    {"name": "邪帝舍利", "type": "宝物", "source": "大唐双龙传", "description": "魔门至宝", "effect": "蕴含魔门精髓"},
    {"name": "和氏璧", "type": "宝物", "source": "历史", "description": "传国玉玺", "effect": "皇权象征"},
    {"name": "战神图录", "type": "秘籍", "source": "大唐双龙传", "description": "武林至高武学", "effect": "绝世神功"},
    {"name": "九阴真经", "type": "秘籍", "source": "射雕英雄传", "description": "道家武学总纲", "effect": "绝世内功"},
    {"name": "九阳真经", "type": "秘籍", "source": "倚天屠龙记", "description": "至刚至阳内功", "effect": "百毒不侵"},
    {"name": "葵花宝典", "type": "秘籍", "source": "笑傲江湖", "description": "葵花老祖所创", "effect": "绝世武功"},
    {"name": "易筋经", "type": "秘籍", "source": "少林", "description": "少林镇寺之宝", "effect": "脱胎换骨"},
    {"name": "洗髓经", "type": "秘籍", "source": "少林", "description": "少林绝学", "effect": "脱胎换骨"},
    {"name": "独孤九剑剑谱", "type": "秘籍", "source": "笑傲江湖", "description": "剑法总决", "effect": "破尽天下武功"},
    {"name": "辟邪剑谱", "type": "秘籍", "source": "笑傲江湖", "description": "速成剑法", "effect": "剑法诡异"},
    {"name": "六脉神剑剑谱", "type": "秘籍", "source": "天龙八部", "description": "大理段氏绝学", "effect": "无形剑气"},
    {"name": "降龙十八掌掌谱", "type": "秘籍", "source": "射雕英雄传", "description": "天下第一掌法", "effect": "刚猛掌法"},
    {"name": "打狗棒法秘籍", "type": "秘籍", "source": "丐帮", "description": "丐帮绝学", "effect": "棒法精妙"},
    {"name": "太极拳经", "type": "秘籍", "source": "武当", "description": "张三丰所创", "effect": "以柔克刚"},
    {"name": "乾坤大挪移心法", "type": "秘籍", "source": "明教", "description": "明教不传之秘", "effect": "移花接木"},
    {"name": "北冥神功秘籍", "type": "秘籍", "source": "逍遥派", "description": "逍遥派绝学", "effect": "吸取内力"},
    {"name": "凌波微步秘籍", "type": "秘籍", "source": "逍遥派", "description": "逍遥派轻功", "effect": "身法绝伦"},
    {"name": "长生诀", "type": "秘籍", "source": "大唐双龙传", "description": "道家至宝", "effect": "长生不老"},
    {"name": "天魔策", "type": "秘籍", "source": "大唐双龙传", "description": "阴癸派镇派神功", "effect": "魔门至高"},
    {"name": "慈航剑典", "type": "秘籍", "source": "大唐双龙传", "description": "慈航静斋镇派武学", "effect": "剑道至高"},
    {"name": "怜花宝鉴", "type": "秘籍", "source": "多情剑客", "description": "王怜花所著", "effect": "武学杂记"},
    {"name": "血刀经", "type": "秘籍", "source": "连城诀", "description": "血刀门武功", "effect": "邪派武功"},

    # ===== 特殊物品 =====
    {"name": "神雕", "type": "特殊", "source": "神雕侠侣", "description": "独孤求败伙伴", "effect": "协助修炼"},
    {"name": "玉蜂", "type": "特殊", "source": "神雕侠侣", "description": "古墓派毒蜂", "effect": "毒蜂攻击"},
    {"name": "莽牯朱蛤", "type": "特殊", "source": "天龙八部", "description": "万毒之王", "effect": "吞服后百毒不侵"},
]

def update_skills():
    """更新武功数据"""
    with open(SKILLS_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    existing_names = {s["name"] for s in data.get("skills", [])}
    added = 0

    for skill in ALL_SKILLS:
        if skill["name"] not in existing_names:
            skill_entry = {
                "id": skill["name"].lower().replace(" ", "_"),
                "name": skill["name"],
                "type": skill["type"],
                "source": skill["source"],
                "level": skill["level"],
                "description": skill["description"],
                "requirements": {},
                "effects": skill.get("effect", skill["description"])
            }
            data["skills"].append(skill_entry)
            existing_names.add(skill["name"])
            added += 1

    data["version"] = "2.0"
    data["description"] = "综武世界武功配置 - 包含18部武侠小说的完整武功"

    with open(SKILLS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return added, len(data["skills"])

def update_items():
    """更新物品数据"""
    with open(ITEMS_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    existing_names = {i["name"] for i in data.get("items", [])}
    added = 0

    for item in ALL_ITEMS:
        if item["name"] not in existing_names:
            item_entry = {
                "id": item["name"].lower().replace(" ", "_"),
                "name": item["name"],
                "type": item["type"],
                "source": item["source"],
                "description": item["description"],
                "effect": item.get("effect", ""),
                "value": 100,
                "weight": 1
            }
            data["items"].append(item_entry)
            existing_names.add(item["name"])
            added += 1

    data["version"] = "2.0"
    data["description"] = "综武世界物品配置 - 包含18部武侠小说的完整物品"

    with open(ITEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return added, len(data["items"])

if __name__ == "__main__":
    print("开始更新武功和物品数据...")

    skills_added, skills_total = update_skills()
    print(f"武功：新增 {skills_added}，总计 {skills_total}")

    items_added, items_total = update_items()
    print(f"物品：新增 {items_added}，总计 {items_total}")

    print("\n更新完成！")
