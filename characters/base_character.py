"""
角色基类 - 定义所有角色必须实现的接口
"""

import os
import json
import random


class BaseCharacter:
    """角色抽象基类"""

    # 元信息
    character_id = 'base'
    display_name = '桌宠'
    description = ''

    # 资源配置
    spritesheet_filename = 'spritesheet.png'
    config_filename = 'pet.json'
    cell_size = (192, 208)
    display_scale = 1.3

    # 身体分区比例
    head_end_ratio = 0.35
    body_end_ratio = 0.70

    def __init__(self, characters_dir):
        self.char_dir = os.path.join(characters_dir, self.character_id)
        self._load_config()

    def _load_config(self):
        """加载 pet.json 状态配置"""
        config_path = os.path.join(self.char_dir, self.config_filename)
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.states = data.get('states', {})
            self.display_name = data.get('displayName', self.display_name)
        else:
            self.states = {}

    @property
    def spritesheet_path(self):
        """精灵图完整路径"""
        return os.path.join(self.char_dir, self.spritesheet_filename)

    @property
    def display_size(self):
        """显示尺寸 (w, h)"""
        return (
            int(self.cell_size[0] * self.display_scale),
            int(self.cell_size[1] * self.display_scale)
        )

    # ===== 台词库 =====
    def get_speech(self, state):
        """获取指定状态的随机台词"""
        speeches = self.speech_lines.get(state, [''])
        return random.choice(speeches)

    @property
    def speech_lines(self):
        """各状态台词库，子类重写"""
        return {
            'idle': ['...'],
            'idle-variant': ['...'],
            'waving': ['你好~'],
            'jumping': ['嘿!'],
            'failed': ['啊...'],
            'waiting': ['...'],
            'review': ['嗯...'],
            'running': ['...'],
            'running-right': ['走走'],
            'running-left': ['走走'],
        }

    # ===== 点击反应 =====
    def get_click_reaction(self, region, combo_count=1):
        """
        根据点击区域和连击数返回反应
        返回: (state_name, speech_text, effect_name, extra_action)
        """
        if combo_count >= 3:
            return self._get_combo_reaction(region)

        if region == 'head':
            return self._get_head_click_reaction()
        elif region == 'body':
            return self._get_body_click_reaction()
        elif region == 'legs':
            return self._get_legs_click_reaction()
        return ('waving', '嗯？', None, None)

    def _get_combo_reaction(self, region):
        """连击反应"""
        return ('failed', '够了！', 'smoke', None)

    def _get_head_click_reaction(self):
        """点头部反应"""
        return ('jumping', '别碰我头！', 'starlight', None)

    def _get_body_click_reaction(self):
        """点身体反应"""
        state = random.choice(['waving', 'review'])
        return (state, '你好呀~', 'sparkle' if state == 'waving' else None, None)

    def _get_legs_click_reaction(self):
        """点腿部反应"""
        return ('failed', '那里不行！', None, 'dodge')

    # ===== 自动行为配置 =====
    @property
    def auto_behavior_config(self):
        """自动行为配置"""
        return {
            'idle_min_seconds': 15,
            'idle_max_seconds': 30,
            'walk_cooldown': 20,
            'walk_chance': 0.35,
        }

    # ===== 粒子特效配置 =====
    @property
    def particle_effects(self):
        """角色专属粒子特效配置"""
        return {
            'idle_ambient': None,  # 待机氛围特效
            'petal_color': (140, 180, 210, 200),
            'sparkle_color': (200, 230, 255, 255),
        }
