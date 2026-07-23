"""
粒子系统 - 桌宠特效
支持花瓣、碎光、烟雾、尘土等多种粒子特效
"""

import math
import random
from PyQt5.QtGui import QPainter, QColor, QBrush, QPen
from PyQt5.QtCore import QPointF, QRectF


class Particle:
    """单个粒子"""

    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.ax = 0.0  # 加速度 x
        self.ay = 0.0  # 加速度 y (重力)
        self.life = 0.0  # 当前生命
        self.max_life = 1.0  # 最大生命（秒）
        self.size = 3.0
        self.color = QColor(255, 255, 255, 255)
        self.rotation = 0.0
        self.rotation_speed = 0.0
        self.shape = 'circle'  # circle / star / petal
        self.active = False

    def reset(self, x, y, vx, vy, life, size, color,
              shape='circle', ax=0, ay=0, rot=0, rot_speed=0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.ax = ax
        self.ay = ay
        self.life = life
        self.max_life = life
        self.size = size
        self.color = QColor(color)
        self.rotation = rot
        self.rotation_speed = rot_speed
        self.shape = shape
        self.active = True

    def update(self, dt):
        if not self.active:
            return
        self.vx += self.ax * dt
        self.vy += self.ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rotation += self.rotation_speed * dt
        self.life -= dt
        if self.life <= 0:
            self.active = False

    @property
    def alpha_ratio(self):
        return max(0.0, min(1.0, self.life / self.max_life))

    def draw(self, painter):
        if not self.active:
            return
        alpha = int(255 * self.alpha_ratio)
        c = QColor(self.color)
        c.setAlpha(alpha)

        painter.save()
        painter.translate(self.x, self.y)
        painter.rotate(self.rotation)
        painter.setPen(Qt.NoPen if hasattr(Qt, 'NoPen') else QPen(Qt.NoPen))
        painter.setBrush(QBrush(c))

        if self.shape == 'circle':
            painter.drawEllipse(
                QPointF(0, 0),
                self.size, self.size
            )
        elif self.shape == 'petal':
            # 花瓣形：椭圆 + 尖
            painter.setPen(QPen(c, 0.5))
            painter.drawEllipse(
                QPointF(0, 0),
                self.size * 0.6, self.size * 1.5
            )
        elif self.shape == 'star':
            # 四角星
            s = self.size
            path = QPainterPath()
            path.moveTo(0, -s)
            path.lineTo(s * 0.3, -s * 0.3)
            path.lineTo(s, 0)
            path.lineTo(s * 0.3, s * 0.3)
            path.lineTo(0, s)
            path.lineTo(-s * 0.3, s * 0.3)
            path.lineTo(-s, 0)
            path.lineTo(-s * 0.3, -s * 0.3)
            path.closeSubpath()
            painter.drawPath(path)

        painter.restore()


from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPainterPath


class ParticleSystem:
    """粒子系统管理器 - 对象池模式"""

    MAX_PARTICLES = 80

    def __init__(self):
        self.pool = [Particle() for _ in range(self.MAX_PARTICLES)]
        self.effects = {}  # name -> effect config

    def _get_free_particle(self):
        for p in self.pool:
            if not p.active:
                return p
        return None  # 池满了

    def emit(self, count, x, y, **kwargs):
        """发射一批粒子"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            vx = kwargs.get('vx', random.uniform(-20, 20))
            vy = kwargs.get('vy', random.uniform(-20, 20))
            life = kwargs.get('life', random.uniform(1.0, 3.0))
            size = kwargs.get('size', random.uniform(2, 5))
            color = kwargs.get('color', QColor(255, 255, 255))
            shape = kwargs.get('shape', 'circle')
            ax = kwargs.get('ax', 0)
            ay = kwargs.get('ay', 0)
            rot = kwargs.get('rot', random.uniform(0, 360))
            rot_speed = kwargs.get('rot_speed', random.uniform(-30, 30))

            # 速度变化范围
            vx_var = kwargs.get('vx_var', 0)
            vy_var = kwargs.get('vy_var', 0)
            if vx_var:
                vx += random.uniform(-vx_var, vx_var)
            if vy_var:
                vy += random.uniform(-vy_var, vy_var)

            p.reset(x, y, vx, vy, life, size, color,
                    shape, ax, ay, rot, rot_speed)

    def emit_petal(self, x, y, count=8):
        """青花瓣飘落"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            start_x = x + random.uniform(-40, 40)
            start_y = y - random.uniform(0, 20)
            p.reset(
                x=start_x, y=start_y,
                vx=random.uniform(-8, 8),
                vy=random.uniform(15, 30),
                life=random.uniform(4.0, 7.0),
                size=random.uniform(4, 8),
                color=QColor(140, 180, 210, 200),
                shape='petal',
                ax=random.uniform(-5, 5),
                ay=2,  # 轻微重力
                rot=random.uniform(0, 360),
                rot_speed=random.uniform(-20, 20)
            )

    def emit_sparkle(self, x, y, count=15):
        """碎光闪烁"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(20, 60)
            p.reset(
                x=x, y=y,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                life=random.uniform(0.4, 1.0),
                size=random.uniform(2, 4),
                color=QColor(200, 230, 255, 255),
                shape='star',
                ay=-30,  # 上升减速
                rot=0,
                rot_speed=random.uniform(-60, 60)
            )

    def emit_smoke(self, x, y, count=8):
        """青烟袅袅"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            p.reset(
                x=x + random.uniform(-8, 8),
                y=y,
                vx=random.uniform(-5, 5),
                vy=random.uniform(-25, -15),
                life=random.uniform(2.0, 4.0),
                size=random.uniform(6, 12),
                color=QColor(120, 150, 170, 150),
                shape='circle',
                ax=random.uniform(-3, 3),
                ay=5,  # 上升逐渐减速
                rot=0,
                rot_speed=0
            )

    def emit_dust(self, x, y, count=4):
        """轻尘微步"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            p.reset(
                x=x + random.uniform(-5, 5),
                y=y,
                vx=random.uniform(-10, 10),
                vy=random.uniform(-5, -1),
                life=random.uniform(0.3, 0.6),
                size=random.uniform(2, 4),
                color=QColor(180, 180, 180, 120),
                shape='circle',
                ay=20,  # 快速下落
                rot=0,
                rot_speed=0
            )

    def emit_starlight(self, x, y, count=12):
        """玉碎星光 - 上升闪烁"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            p.reset(
                x=x + random.uniform(-15, 15),
                y=y,
                vx=random.uniform(-10, 10),
                vy=random.uniform(-50, -30),
                life=random.uniform(1.0, 2.0),
                size=random.uniform(3, 5),
                color=QColor(150, 200, 255, 255),
                shape='star',
                ay=20,  # 上升减速
                rot=random.uniform(0, 360),
                rot_speed=random.uniform(-40, 40)
            )

    def emit_ice(self, x, y, count=12):
        """冰晶碎裂 - 御姐角色专属，冰冷锋利的冰晶四散"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            angle = random.uniform(-60, -120)  # 向上扇形散开
            speed = random.uniform(80, 150)
            import math
            p.reset(
                x=x,
                y=y,
                vx=math.cos(math.radians(angle)) * speed,
                vy=math.sin(math.radians(angle)) * speed,
                life=random.uniform(0.8, 1.5),
                size=random.uniform(3, 7),
                color=QColor(120, 180, 220, 230),
                shape='star',
                ay=60,  # 重力下落
                rot=random.uniform(0, 360),
                rot_speed=random.uniform(-120, 120)
            )

    def emit_blue_petal(self, x, y, count=6):
        """青蓝花瓣飘落 - 青瓷角色环境粒子"""
        for _ in range(count):
            p = self._get_free_particle()
            if p is None:
                break
            start_x = x + random.uniform(-30, 30)
            p.reset(
                x=start_x,
                y=y - random.uniform(0, 20),
                vx=random.uniform(-6, 6),
                vy=random.uniform(20, 40),
                life=random.uniform(3.0, 5.0),
                size=random.uniform(5, 9),
                color=QColor(100, 160, 200, 200),
                shape='petal',
                ax=random.uniform(-2, 2),
                ay=5,
                rot=random.uniform(0, 360),
                rot_speed=random.uniform(-30, 30)
            )

    def update(self, dt):
        for p in self.pool:
            if p.active:
                p.update(dt)

    def draw(self, painter, offset_x=0, offset_y=0):
        painter.save()
        painter.translate(offset_x, offset_y)
        painter.setRenderHint(QPainter.Antialiasing)
        for p in self.pool:
            if p.active:
                p.draw(painter)
        painter.restore()

    def active_count(self):
        return sum(1 for p in self.pool if p.active)
