"""
黑曜角色 - 冷艳黑长直少女桌宠
"""

import random
from characters.base_character import BaseCharacter


class HeiYaoCharacter(BaseCharacter):
    """黑曜角色"""

    character_id = 'hei_yao'
    display_name = '黑曜'
    description = '冷艳黑长直少女桌宠，红瞳黑光环，神秘气质。'

    cell_size = (192, 208)
    display_scale = 1.3

    head_end_ratio = 0.35
    body_end_ratio = 0.70

    @property
    def speech_lines(self):
        return {
            'idle': ['...', '嗯', ''],
            'idle-variant': ['发呆中~', '好无聊', '看看天空'],
            'waving': ['你好呀~', 'Hey!', '来玩啊'],
            'jumping': ['嘿!', '跳!'],
            'failed': ['啊...', '失败了', '呜'],
            'waiting': ['等着你呢', '...', '快点啦'],
            'review': ['让我看看', '嗯...', '检查一下'],
            'running': ['工作中', '忙忙忙', '加油'],
            'running-right': ['走走走', '散步~'],
            'running-left': ['走走走', '散步~'],
        }

    def _get_combo_reaction(self, region):
        """连击反应"""
        return (
            'failed',
            random.choice(["够了！", "别戳了！", "生气了哦"]),
            'smoke',
            None
        )

    def _get_head_click_reaction(self):
        """点头部反应"""
        return (
            'jumping',
            random.choice(["别碰我头！", "哇！", "干嘛啦！", "光环歪了...", "别摸！"]),
            'starlight',
            None
        )

    def _get_body_click_reaction(self):
        """点身体反应"""
        state = random.choice(['waving', 'review'])
        text = random.choice(["你好呀~", "嗯？", "什么事？", "别戳我", "在的~"])
        effect = 'sparkle' if state == 'waving' else None
        return (state, text, effect, None)

    def _get_legs_click_reaction(self):
        """点腿部反应"""
        return (
            'failed',
            random.choice(["那里不行！", "别碰！", "走开！", "害羞了...", "哼！"]),
            None,
            'dodge'
        )

    @property
    def particle_effects(self):
        return {
            'idle_ambient': None,
            'petal_color': (200, 100, 150, 200),  # 粉色花瓣
            'sparkle_color': (255, 200, 220, 255),  # 粉光
            'smoke_color': (80, 60, 100, 150),  # 紫烟
            'starlight_color': (200, 150, 255, 255),  # 紫光
        }
