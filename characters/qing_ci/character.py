# -*- coding: utf-8 -*-
"""
青瓷角色 V2 - 御姐风格动态立绘
银白长发 + 青花瓷旗袍 + 清冷气质
新增：架势/坐下/抬头/伸懒腰/转身 等丰富行为台词
"""
import os
import random
from characters.base_character import BaseCharacter


class QingCiCharacter(BaseCharacter):
    """青瓷 - 御姐风格桌宠"""

    character_id = 'qing_ci'
    display_name = '青瓷'
    description = '银白长发的清冷御姐，身着青花瓷改良旗袍，气质优雅疏离'

    # 角色配置
    spritesheet_filename = 'spritesheet.png'
    base_image_filename = 'base.png'

    # 精灵图单元格尺寸（青瓷更高挑，15行扩展版）
    cell_size = (192, 256)
    display_scale = 1.1

    # 颜色主题
    theme_color = (100, 150, 200)
    theme_color_light = (180, 210, 235)

    # 身体区域比例
    head_ratio = 0.28
    body_ratio = 0.42
    legs_ratio = 0.30
    head_end_ratio = 0.28
    body_end_ratio = 0.70

    # 程序化动画强度
    breathing_amplitude = 2.0
    breathing_frequency = 0.15
    hair_sway_amplitude = 4.0
    hair_sway_frequency = 0.2
    blink_interval = 5.0

    # 走路参数
    walk_speed = 50

    # 架势粒子效果
    pose_particle = 'ice'

    def __init__(self, characters_dir):
        super().__init__(characters_dir)

    @property
    def base_image_path(self):
        return os.path.join(self.char_dir, self.base_image_filename)

    # ============================================================
    # 台词系统 - 御姐风格（大幅扩充）
    # ============================================================

    @property
    def speech_lines(self):
        """各状态台词库"""
        return {
            'idle': ['……', '嗯。', '……无聊。'],
            'idle-variant': ['发什么呆。', '……', '你在看什么？'],
            'waving': ['有事？', '说。', '……嗯。'],
            'jumping': ['！', '——！'],
            'failed': ['啧。', '……', '真麻烦。'],
            'waiting': ['……', '在想事情。', '别吵。'],
            'review': ['……嗯？', '什么声音？', '……'],
            'running-right': ['走走吧。', '闲着也是闲着。'],
            'running-left': ['换个方向。', '……'],
            'running': ['嗯——', '伸个懒腰……', '乏了。'],
        }

    # --- 新增行为的专属台词 ---

    pose_lines = [
        "……来吧。",
        "让你三招。",
        "不自量力。",
        "退下，免得受伤。",
        "哼，摆个架势而已，紧张什么？",
        "这一招，够你受的。",
    ]

    sit_lines = [
        "……坐会儿。",
        "站累了。",
        "你也坐下？……我随便说说。",
        "难得清静。",
        "……别盯着我看。",
    ]

    look_up_lines = [
        "……今天的云，倒是好看。",
        "天很高啊。",
        "……在想一些事。",
        "你也在看？",
        "……罢了。",
    ]

    stretch_lines = [
        "嗯——",
        "乏了……",
        "……舒服。",
        "别看。",
    ]

    turn_lines = [
        "……嗯？",
        "后面有什么？",
        "……",
    ]

    # ============================================================
    # 点击交互反应
    # ============================================================

    def _get_head_click_reaction(self):
        """点击头部 - 不跳跃，改为嫌弃地摆架势或坐下"""
        r = random.random()
        if r < 0.35:
            return ('pose', random.choice([
                "……不得无礼。",
                "手放错地方了。",
                "再碰，别怪我。",
            ]), 'ice', None)
        elif r < 0.65:
            return ('sit', random.choice([
                "……别碰头。",
                "头发弄乱了。",
                "真没规矩。",
            ]), None, None)
        else:
            return ('review', random.choice([
                "你的手，放错地方了。",
                "……嗯？",
            ]), None, None)

    def _get_body_click_reaction(self):
        """点击身体 - 坐下/打招呼/环顾，不跳跃"""
        r = random.random()
        if r < 0.35:
            return ('sit', random.choice([
                "……坐下说。",
                "你站着累不累？",
                "坐吧。",
            ]), 'sparkle', None)
        elif r < 0.65:
            return ('waving', random.choice([
                "有何贵干？",
                "有事便说。",
                "……我在听。",
            ]), 'sparkle', None)
        else:
            return ('review', random.choice([
                "你倒是闲得很。",
                "想说什么？",
                "……说重点。",
            ]), None, None)

    def _get_legs_click_reaction(self):
        """点击腿部 - 转身回避或摆架势，不跳跃"""
        r = random.random()
        if r < 0.40:
            return ('turn-around', random.choice([
                "放肆。",
                "眼神放干净点。",
            ]), None, None)
        elif r < 0.70:
            return ('pose', random.choice([
                "……你胆子不小。",
                "退后。",
                "成何体统。",
            ]), 'ice', None)
        else:
            return ('sit', random.choice([
                "……成何体统。",
                "别看了。",
            ]), None, 'dodge')

    def _get_combo_reaction(self, region):
        """连击反应 - 御姐摆出架势"""
        return ('pose', random.choice([
            "你是故意的？",
            "看来你需要点教训。",
            "不知好歹。",
            "哼，不知所谓。",
            "……够了。",
        ]), 'ice', None)

    def get_greeting(self):
        lines = [
            "……你来了。",
            "又是新的一天。",
            "别浪费时间。",
            "……站在那里发什么呆。",
        ]
        return random.choice(lines)

    def get_farewell(self):
        lines = [
            "……走好。",
            "退下吧。",
            "别让我等太久。",
            "……嗯，去吧。",
        ]
        return random.choice(lines)

    # ============================================================
    # 走路行为
    # ============================================================

    def should_start_walking(self, idle_time):
        if idle_time < 15:
            return False
        return random.random() < 0.15

    # ============================================================
    # 粒子效果
    # ============================================================

    def get_idle_particle_type(self):
        r = random.random()
        if r < 0.3:
            return 'blue_petal'
        elif r < 0.5:
            return 'sparkle'
        return None

    @property
    def auto_behavior_config(self):
        """自动行为配置 - 青瓷更安静但行为更丰富"""
        return {
            'idle_min_seconds': 8,
            'idle_max_seconds': 18,
            'walk_cooldown': 20,
            'walk_chance': 0.20,
        }
