"""
动画引擎 - 精灵图动画 + 程序化修饰器
支持：帧动画、呼吸效果、头发飘动、眨眼、状态过渡
"""

import math
import time
import os
from PyQt5.QtGui import QPixmap, QPainter, QColor
from PyQt5.QtCore import QRect, QPointF


class BreathingModifier:
    """呼吸动画修饰器 - 正弦函数驱动的微小起伏"""

    def __init__(self):
        self.amplitude = 2.5  # 呼吸振幅（像素）
        self.frequency = 0.25  # 呼吸频率（Hz，每秒次数的倒数周期）
        self.phase = 0.0  # 相位
        self.intensity = 1.0  # 强度系数（不同状态调整）

    def update(self, dt):
        self.phase += dt * self.frequency * 2 * math.pi

    def get_y_offset(self):
        return math.sin(self.phase) * self.amplitude * self.intensity

    def get_scale(self):
        """呼吸时的微小缩放（x方向几乎不变，y方向微调）"""
        s = 1.0 + math.sin(self.phase) * 0.005 * self.intensity
        return s, s


class HairSwayModifier:
    """头发飘动修饰器 - 多层正弦叠加模拟自然飘动"""

    def __init__(self):
        self.amplitude = 1.5  # 基础飘动幅度
        self.frequency = 0.8  # 基础频率
        self.phase1 = 0.0  # 整体大波浪
        self.phase2 = 2.0  # 中层波浪
        self.phase3 = 4.5  # 碎发小波浪
        self.intensity = 0.3  # 强度（待机时低，移动时高）

    def update(self, dt):
        self.phase1 += dt * self.frequency * 2 * math.pi
        self.phase2 += dt * self.frequency * 1.7 * 2 * math.pi
        self.phase3 += dt * self.frequency * 2.5 * 2 * math.pi

    def get_sway_offset(self):
        """返回飘动的 x 偏移量"""
        s = (
            math.sin(self.phase1) * 0.5 +
            math.sin(self.phase2) * 0.3 +
            math.sin(self.phase3) * 0.2
        ) * self.amplitude * self.intensity
        return s


class BlinkModifier:
    """眨眼修饰器 - 随机间隔的眨眼动画"""

    def __init__(self):
        self.base_interval = 4.0  # 基础眨眼间隔（秒）
        self.next_blink_time = time.time() + 3.0
        self.blink_start = 0
        self.blink_duration = 0.2  # 眨眼持续时间（秒）
        self.is_blinking = False
        self.blink_count = 0  # 连续眨眼次数
        self.blink_interval = 0.15  # 多次眨眼间隔
        self.intensity = 0.0  # 当前闭眼程度 (0-1)
        self.eye_height_ratio = 1.0  # 当前眼睛高度比例（1=全睁，0=全闭）

    def update(self, dt):
        now = time.time()

        if self.is_blinking:
            elapsed = now - self.blink_start
            if elapsed < self.blink_duration:
                # 眨眼过程：用 sin 曲线模拟闭合-睁开
                t = elapsed / self.blink_duration
                self.eye_height_ratio = abs(math.cos(t * math.pi))
            else:
                # 一次眨眼结束
                self.blink_count -= 1
                if self.blink_count > 0:
                    # 还有下一次眨眼
                    self.blink_start = now + self.blink_interval
                    self.eye_height_ratio = 1.0
                else:
                    # 全部眨完
                    self.is_blinking = False
                    self.eye_height_ratio = 1.0
                    self._schedule_next_blink()
        else:
            if now >= self.next_blink_time:
                self.start_blink(1)

    def _schedule_next_blink(self):
        import random
        # 以 base_interval 为中心，±50% 随机
        interval = self.base_interval * random.uniform(0.5, 1.5)
        self.next_blink_time = time.time() + interval

    def start_blink(self, count=1):
        """触发眨眼"""
        if self.is_blinking:
            return
        self.is_blinking = True
        self.blink_start = time.time()
        self.blink_count = count

    def get_eye_scale_y(self):
        return self.eye_height_ratio


class TransitionModifier:
    """状态过渡修饰器 - 淡入淡出"""

    def __init__(self):
        self.active = False
        self.progress = 1.0  # 0=完全旧状态, 1=完全新状态
        self.duration = 0.2  # 过渡时长（秒）
        self.old_state_pixmap = None
        self.new_state_pixmap = None

    def start_transition(self, old_pixmap):
        self.active = True
        self.progress = 0.0
        self.old_state_pixmap = old_pixmap

    def update(self, dt):
        if self.active:
            self.progress += dt / self.duration
            if self.progress >= 1.0:
                self.progress = 1.0
                self.active = False
                self.old_state_pixmap = None

    @property
    def old_alpha(self):
        return max(0.0, 1.0 - self.progress)

    @property
    def new_alpha(self):
        return min(1.0, self.progress)


class AnimationEngine:
    """动画引擎 - 整合所有动画系统"""

    def __init__(self, spritesheet_path, states_config, cell_w=192, cell_h=208):
        self.cell_w = cell_w
        self.cell_h = cell_h
        self.states_config = states_config

        # 加载精灵图
        self.spritesheet = QPixmap()
        if os.path.exists(spritesheet_path):
            self.spritesheet.load(spritesheet_path)

        # 帧动画状态
        self.current_state = 'idle'
        self.current_frame = 0
        self.frame_time = 0.0
        self.state_start_time = time.time()

        # 程序化修饰器
        self.breathing = BreathingModifier()
        self.hair_sway = HairSwayModifier()
        self.blink = BlinkModifier()
        self.transition = TransitionModifier()

        # 缓存帧 pixmap
        self._frame_cache = {}

    def apply_character_config(self, config):
        """
        应用角色专属的动画配置
        config: dict, 支持的键：
            - breathing_amplitude: 呼吸幅度
            - breathing_frequency: 呼吸频率
            - hair_sway_amplitude: 头发飘动幅度
            - hair_sway_frequency: 头发飘动频率
            - blink_interval: 眨眼间隔（秒）
        """
        if 'breathing_amplitude' in config:
            self.breathing.amplitude = config['breathing_amplitude']
        if 'breathing_frequency' in config:
            self.breathing.frequency = config['breathing_frequency']
        if 'hair_sway_amplitude' in config:
            self.hair_sway.amplitude = config['hair_sway_amplitude']
        if 'hair_sway_frequency' in config:
            self.hair_sway.frequency = config['hair_sway_frequency']
        if 'blink_interval' in config:
            self.blink.base_interval = config['blink_interval']

    def set_state(self, state_name):
        """切换状态"""
        if state_name == self.current_state:
            return

        if state_name not in self.states_config:
            return

        # 捕获旧状态最后一帧用于过渡
        old_frame = self._get_current_frame_pixmap()
        self.transition.start_transition(old_frame)

        self.current_state = state_name
        self.current_frame = 0
        self.frame_time = 0.0
        self.state_start_time = time.time()

        # 根据状态调整修饰器强度
        if state_name in ('idle', 'idle-variant', 'waiting', 'review'):
            self.breathing.intensity = 1.0
            self.hair_sway.intensity = 0.3
        elif state_name in ('running-right', 'running-left', 'walking'):
            self.breathing.intensity = 0.4
            self.hair_sway.intensity = 1.0
        elif state_name in ('jumping', 'failed'):
            self.breathing.intensity = 1.5
            self.hair_sway.intensity = 0.8
            self.blink.start_blink(2)  # 快速眨两下
        else:
            self.breathing.intensity = 0.8
            self.hair_sway.intensity = 0.4

    def update(self, dt):
        """更新所有动画"""
        # 帧动画
        config = self.states_config.get(self.current_state, {})
        fps = config.get('fps', 6)
        frame_duration = 1.0 / fps
        self.frame_time += dt

        if self.frame_time >= frame_duration:
            self.frame_time -= frame_duration
            total_frames = config.get('frames', 8)
            self.current_frame = (self.current_frame + 1) % total_frames

        # 程序化动画
        self.breathing.update(dt)
        self.hair_sway.update(dt)
        self.blink.update(dt)
        self.transition.update(dt)

    def _get_frame_pixmap(self, state, frame):
        """获取指定状态指定帧的 pixmap（带缓存）"""
        key = f"{state}_{frame}"
        if key in self._frame_cache:
            return self._frame_cache[key]

        config = self.states_config.get(state, {})
        row = config.get('row', 0)
        rect = QRect(frame * self.cell_w, row * self.cell_h,
                     self.cell_w, self.cell_h)
        pixmap = self.spritesheet.copy(rect)
        self._frame_cache[key] = pixmap
        return pixmap

    def _get_current_frame_pixmap(self):
        return self._get_frame_pixmap(self.current_state, self.current_frame)

    def get_state_elapsed(self):
        return time.time() - self.state_start_time

    def draw(self, painter, display_w, display_h):
        """绘制当前帧 + 所有修饰效果"""
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.Antialiasing)

        # 计算偏移和变换
        breath_y = self.breathing.get_y_offset()
        sway_x = self.hair_sway.get_sway_offset()
        scale_x, scale_y = self.breathing.get_scale()

        # 当前帧 pixmap
        current_pixmap = self._get_current_frame_pixmap()

        # 绘制过渡中的旧帧
        if self.transition.active and self.transition.old_state_pixmap:
            old_alpha = int(255 * self.transition.old_alpha)
            painter.save()
            painter.setOpacity(old_alpha / 255.0)
            painter.drawPixmap(
                int(sway_x), int(breath_y),
                display_w, display_h,
                self.transition.old_state_pixmap
            )
            painter.restore()

        # 绘制当前帧（带呼吸和飘动偏移）
        new_alpha = int(255 * self.transition.new_alpha) if self.transition.active else 255
        painter.save()
        if new_alpha < 255:
            painter.setOpacity(new_alpha / 255.0)

        # 中心缩放 + 偏移
        center_x = display_w / 2 + sway_x
        center_y = display_h / 2 + breath_y
        draw_w = display_w * scale_x
        draw_h = display_h * scale_y

        painter.drawPixmap(
            int(center_x - draw_w / 2),
            int(center_y - draw_h / 2),
            int(draw_w),
            int(draw_h),
            current_pixmap
        )
        painter.restore()
