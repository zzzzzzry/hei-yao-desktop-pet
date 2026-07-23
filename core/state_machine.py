# -*- coding: utf-8 -*-
"""
状态机系统 V2 - 管理角色的各种行为状态
新增：摆架势、坐下、抬头看天、伸懒腰、转身等多步行为
让桌宠"更像活的"而不是"一帧一帧晃一晃"
"""

import time
import random
import math
from abc import ABC, abstractmethod


class BaseState(ABC):
    """状态基类"""

    name = 'base'

    def __init__(self, context):
        self.context = context
        self.enter_time = 0

    def enter(self):
        self.enter_time = time.time()

    def update(self, dt):
        pass

    def exit(self):
        pass

    @abstractmethod
    def handle_event(self, event_type, **kwargs):
        pass

    def elapsed(self):
        return time.time() - self.enter_time


class IdleState(BaseState):
    """待机状态 - 随机触发各种丰富行为"""

    name = 'idle'

    def enter(self):
        super().enter()
        self.context.anim.set_state('idle')
        self._next_action_time = time.time() + random.uniform(8, 18)

    def update(self, dt):
        if time.time() < self._next_action_time:
            return None

        now = time.time()
        char = self.context.character

        # 检查散步冷却
        can_walk = (now - self.context.last_walk_end_time) > 30

        r = random.random()

        if can_walk and r < 0.08:
            # 8%: 去散步（概率很低）
            return WalkingState(self.context)
        elif r < 0.28:
            # 20%: 坐下休息（最主要的行为）
            return SitState(self.context)
        elif r < 0.40:
            # 12%: 摆架势
            return PoseState(self.context)
        elif r < 0.50:
            # 10%: 抬头看天
            return LookUpState(self.context)
        elif r < 0.60:
            # 10%: 伸懒腰
            return StretchState(self.context)
        elif r < 0.68:
            # 8%: 转身
            return TurnAroundState(self.context)
        elif r < 0.80:
            # 12%: 发呆变体
            self.context.anim.set_state('idle-variant')
            self.context.show_speech_for_state('idle-variant')
        elif r < 0.88:
            # 8%: 环顾四周
            self.context.anim.set_state('review')
            self.context.show_speech_for_state('review')
        else:
            # 12%: 思考或保持idle
            self.context.anim.set_state('waiting')
            self.context.show_speech_for_state('waiting')

        # 重置计时
        self._next_action_time = time.time() + random.uniform(10, 20)
        return None

    def _emit_sparkle(self):
        self.context.particles.emit_sparkle(
            self.context.width() * 0.65,
            self.context.height() * 0.4,
            count=10
        )

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            region = kwargs.get('region', 'body')
            self.context.handle_click_interaction(region)
            return InteractionState(self.context)
        elif event_type == 'hover':
            if random.random() < 0.15:
                self.context.anim.set_state('idle-variant')
                self.context.show_speech_text("...？")
        return None


class WalkingState(BaseState):
    """散步状态 - 走到目标位置，中间偶尔停顿"""

    name = 'walking'

    def enter(self):
        super().enter()
        self._setup_walk()
        self._pause_timer = 0
        self._is_pausing = False

    def _setup_walk(self):
        from PyQt5.QtWidgets import QApplication
        screen = QApplication.desktop().screenGeometry()
        current_x = self.context.x()

        target_x = random.randint(
            max(20, screen.x() + 20),
            min(screen.width() - self.context.width() - 20,
                screen.x() + screen.width() - self.context.width() - 20)
        )

        if target_x > current_x:
            self.direction = 'right'
            state = 'running-right'
        else:
            self.direction = 'left'
            state = 'running-left'

        self.target_x = target_x
        self.speed = self._get_walk_speed()
        self.context.anim.set_state(state)
        self.context.show_speech_for_state(state)
        self._dust_timer = 0.0

    def _get_walk_speed(self):
        """角色专属走路速度"""
        char = self.context.character
        if hasattr(char, 'walk_speed'):
            return char.walk_speed / 30.0  # 像素/帧
        return 2.0

    def update(self, dt):
        # 偶尔停顿看风景
        if not self._is_pausing and random.random() < 0.003:
            self._is_pausing = True
            self._pause_timer = random.uniform(1.0, 2.5)
            self.context.anim.set_state('review')
            self.context.show_speech_text("……")

        if self._is_pausing:
            self._pause_timer -= dt
            if self._pause_timer <= 0:
                self._is_pausing = False
                state = f'running-{self.direction}'
                self.context.anim.set_state(state)
            return None

        current_x = self.context.x()
        reached = False

        if self.direction == 'right':
            if current_x < self.target_x:
                self.context.move(int(current_x + self.speed), self.context.y())
            else:
                reached = True
        else:
            if current_x > self.target_x:
                self.context.move(int(current_x - self.speed), self.context.y())
            else:
                reached = True

        # 脚底尘土
        self._dust_timer += dt
        if self._dust_timer > 0.25:
            self._dust_timer = 0
            foot_y = self.context.height() * 0.9
            foot_x = self.context.width() * 0.5
            self.context.particles.emit_dust(foot_x, foot_y, count=2)

        if reached:
            self.context.last_walk_end_time = time.time()
            # 到达后偶尔触发其他行为
            r = random.random()
            if r < 0.3:
                return PoseState(self.context)
            elif r < 0.5:
                return LookUpState(self.context)
            return IdleState(self.context)

        return None

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            self.context.last_walk_end_time = time.time()
            self.context.show_speech_text("干嘛？我在散步呢")
            return IdleState(self.context)
        return None


class PoseState(BaseState):
    """摆架势 - 摆出战斗姿态，持续几秒后恢复"""

    name = 'pose'

    def enter(self):
        super().enter()
        self.context.anim.set_state('pose')
        self.duration = random.uniform(3.0, 5.0)
        # 摆架势时的台词
        char = self.context.character
        if hasattr(char, 'pose_lines'):
            self.context.show_speech_text(random.choice(char.pose_lines))
        else:
            self.context.show_speech_text("……")
        # 架势粒子效果
        self._emit_pose_effect()

    def _emit_pose_effect(self):
        """架势时的气场效果"""
        cx = self.context.width() * 0.5
        cy = self.context.height() * 0.5
        char = self.context.character
        effect = getattr(char, 'pose_particle', 'sparkle')
        if effect == 'ice':
            self.context.particles.emit_ice(cx, cy, count=15)
        else:
            self.context.particles.emit_sparkle(cx, cy, count=12)

    def update(self, dt):
        if self.elapsed() > self.duration:
            return IdleState(self.context)
        # 持续散发微弱粒子
        if random.random() < 0.02:
            cx = self.context.width() * 0.5 + random.uniform(-20, 20)
            cy = self.context.height() * 0.3 + random.uniform(-10, 10)
            self.context.particles.emit_sparkle(cx, cy, count=1)
        return None

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            region = kwargs.get('region', 'body')
            self.context.handle_click_interaction(region)
            return InteractionState(self.context)
        return None


class SitState(BaseState):
    """坐下 - 优雅地坐下休息，持续较长时间"""

    name = 'sit'

    def enter(self):
        super().enter()
        self.context.anim.set_state('sit')
        self.duration = random.uniform(5.0, 10.0)
        char = self.context.character
        if hasattr(char, 'sit_lines'):
            self.context.show_speech_text(random.choice(char.sit_lines))
        else:
            self.context.show_speech_text("……")

    def update(self, dt):
        if self.elapsed() > self.duration:
            return IdleState(self.context)
        # 偶尔有环境粒子飘落
        if random.random() < 0.005:
            char = self.context.character
            effect_type = getattr(char, 'idle_particle_type', None)
            if effect_type and callable(effect_type):
                effect_type = effect_type()
            if effect_type == 'blue_petal':
                cx = self.context.width() * 0.5
                self.context.particles.emit_blue_petal(cx, 0, count=2)
            elif effect_type == 'petal':
                cx = self.context.width() * 0.5
                self.context.particles.emit_petal(cx, 0, count=2)
        return None

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            region = kwargs.get('region', 'body')
            self.context.handle_click_interaction(region)
            return InteractionState(self.context)
        return None


class LookUpState(BaseState):
    """抬头看天 - 仰望天空，陷入遐想"""

    name = 'look-up'

    def enter(self):
        super().enter()
        self.context.anim.set_state('look-up')
        self.duration = random.uniform(4.0, 7.0)
        char = self.context.character
        if hasattr(char, 'look_up_lines'):
            self.context.show_speech_text(random.choice(char.look_up_lines))
        else:
            self.context.show_speech_text("……")

    def update(self, dt):
        if self.elapsed() > self.duration:
            return IdleState(self.context)
        # 微风吹拂，花瓣/光点飘落
        if random.random() < 0.01:
            cx = self.context.width() * 0.5 + random.uniform(-30, 30)
            self.context.particles.emit_blue_petal(cx, 0, count=1)
        return None

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            self.context.show_speech_text("……别打扰我")
            return IdleState(self.context)
        return None


class StretchState(BaseState):
    """伸懒腰 - 拉伸身体"""

    name = 'stretch'

    def enter(self):
        super().enter()
        self.context.anim.set_state('running')  # running 行现在是伸懒腰动画
        self.duration = random.uniform(2.0, 3.5)
        char = self.context.character
        if hasattr(char, 'stretch_lines'):
            self.context.show_speech_text(random.choice(char.stretch_lines))
        else:
            self.context.show_speech_text("嗯——")

    def update(self, dt):
        if self.elapsed() > self.duration:
            return IdleState(self.context)
        return None

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            self.context.show_speech_text("别碰，我在伸懒腰")
            return IdleState(self.context)
        return None


class TurnAroundState(BaseState):
    """转身 - 转一圈"""

    name = 'turn-around'

    def enter(self):
        super().enter()
        self.context.anim.set_state('turn-around')
        self.duration = 2.0
        char = self.context.character
        if hasattr(char, 'turn_lines'):
            self.context.show_speech_text(random.choice(char.turn_lines))
        else:
            self.context.show_speech_text("……")

    def update(self, dt):
        if self.elapsed() > self.duration:
            return IdleState(self.context)
        return None

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            return IdleState(self.context)
        return None


class InteractionState(BaseState):
    """交互状态（被点击后的反应，保持较长时间）"""

    name = 'interaction'

    def __init__(self, context, state_name='sit', duration=3.5):
        super().__init__(context)
        self.interaction_state = state_name
        self.duration = duration

    def enter(self):
        super().enter()
        self.context.anim.set_state(self.interaction_state)

    def update(self, dt):
        if self.elapsed() > self.duration:
            return IdleState(self.context)
        return None

    def handle_event(self, event_type, **kwargs):
        if event_type == 'click':
            region = kwargs.get('region', 'body')
            self.context.handle_click_interaction(region)
            return InteractionState(
                self.context,
                state_name=self.context.last_interaction_state,
                duration=3.5
            )
        return None


class DragState(BaseState):
    """拖拽状态"""

    name = 'drag'

    def __init__(self, context, direction='right'):
        super().__init__(context)
        self.direction = direction

    def enter(self):
        super().enter()
        state = f'running-{self.direction}'
        self.context.anim.set_state(state)

    def update(self, dt):
        pass

    def handle_event(self, event_type, **kwargs):
        if event_type == 'drag_end':
            self.context.last_walk_end_time = time.time()
            return IdleState(self.context)
        return None


class StateMachine:
    """状态机管理器"""

    def __init__(self, context):
        self.context = context
        self.current_state = None

    def change_state(self, state_class, **kwargs):
        if self.current_state:
            self.current_state.exit()
        self.current_state = state_class(self.context, **kwargs)
        self.current_state.enter()

    def update(self, dt):
        if self.current_state:
            result = self.current_state.update(dt)
            if result is not None:
                self.change_to_instance(result)

    def change_to_instance(self, state_instance):
        if self.current_state:
            self.current_state.exit()
        self.current_state = state_instance
        self.current_state.enter()

    def handle_event(self, event_type, **kwargs):
        if self.current_state:
            result = self.current_state.handle_event(event_type, **kwargs)
            if result is not None:
                self.change_to_instance(result)

    @property
    def state_name(self):
        return self.current_state.name if self.current_state else 'none'
