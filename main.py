"""
黑曜桌宠 V2.0 - 桌面宠物应用
基于 PyQt5 的透明窗口桌面宠物，支持多角色换肤、粒子特效、程序化动画
"""

import sys
import os
import time
import random

from PyQt5.QtWidgets import (
    QApplication, QWidget, QSystemTrayIcon, QMenu,
    QMessageBox, QAction
)
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QSize
from PyQt5.QtGui import QPainter, QPixmap, QIcon, QColor, QPen, QFont, QPainterPath

# 确保能导入 core 和 characters 模块
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.animation_engine import AnimationEngine
from core.particle_system import ParticleSystem
from core.state_machine import (
    StateMachine, IdleState, WalkingState, InteractionState, DragState,
    PoseState, SitState, LookUpState, StretchState, TurnAroundState
)
from characters.registry import CharacterRegistry
from characters.hei_yao.character import HeiYaoCharacter
from characters.qing_ci.character import QingCiCharacter


# ============================================================
# 配置
# ============================================================

CHARACTERS_DIR = os.path.join(BASE_DIR, 'characters')
CONFIG_DIR = os.path.join(BASE_DIR, 'config')
SETTINGS_PATH = os.path.join(CONFIG_DIR, 'settings.json')

# 60fps 刷新
FPS = 60
FRAME_INTERVAL = int(1000 / FPS)


# ============================================================
# 主窗口
# ============================================================

class DesktopPet(QWidget):
    """透明窗口桌面宠物 - V2.0 架构"""

    def __init__(self):
        super().__init__()

        # 初始化角色注册表
        CharacterRegistry.set_characters_dir(CHARACTERS_DIR)
        CharacterRegistry.register('hei_yao', HeiYaoCharacter)
        CharacterRegistry.register('qing_ci', QingCiCharacter)

        # 加载用户配置（默认角色）
        self.current_char_id = self._load_default_character()

        # 加载当前角色
        self._load_character(self.current_char_id)

        # 窗口
        self._init_window()

        # 动画引擎
        self.anim = AnimationEngine(
            self.character.spritesheet_path,
            self.character.states,
            self.character.cell_size[0],
            self.character.cell_size[1]
        )
        # 应用角色专属动画配置
        self._apply_character_anim_config()

        # 粒子系统
        self.particles = ParticleSystem()

        # 状态机
        self.state_machine = StateMachine(self)

        # 交互状态
        self.dragging = False
        self.drag_offset = QPoint(0, 0)
        self.press_time = 0
        self._click_start_pos = None
        self.click_history = []  # [(timestamp, region), ...]
        self.last_walk_end_time = 0
        self.last_interaction_state = 'sit'

        # 气泡
        self.speech_text = ''
        self.speech_alpha = 0
        self.speech_show_time = 0

        # 身体分区定义
        self.HEAD_END = int(self.display_h * self.character.head_end_ratio)
        self.BODY_END = int(self.display_h * self.character.body_end_ratio)

        # 初始化
        self._init_timer()
        self._init_tray()

        # 启动状态机
        self.state_machine.change_state(IdleState)

    # ============================================================
    # 角色加载
    # ============================================================

    def _apply_character_anim_config(self):
        """应用角色专属的动画配置到动画引擎"""
        char = self.character
        config = {}
        if hasattr(char, 'breathing_amplitude'):
            config['breathing_amplitude'] = char.breathing_amplitude
        if hasattr(char, 'breathing_frequency'):
            config['breathing_frequency'] = char.breathing_frequency
        if hasattr(char, 'hair_sway_amplitude'):
            config['hair_sway_amplitude'] = char.hair_sway_amplitude
        if hasattr(char, 'hair_sway_frequency'):
            config['hair_sway_frequency'] = char.hair_sway_frequency
        if hasattr(char, 'blink_interval'):
            config['blink_interval'] = char.blink_interval
        if config:
            self.anim.apply_character_config(config)

    def _load_character(self, char_id):
        """加载指定角色"""
        self.character = CharacterRegistry.get(char_id)
        self.current_char_id = char_id
        self.display_w, self.display_h = self.character.display_size
        self.pet_name = self.character.display_name

    def _load_default_character(self):
        """从配置加载默认角色"""
        import json
        if os.path.exists(SETTINGS_PATH):
            try:
                with open(SETTINGS_PATH, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                char_id = data.get('current_character', 'hei_yao')
                # 验证角色是否可用
                if char_id in dict(CharacterRegistry.list_available()):
                    return char_id
            except Exception:
                pass
        return CharacterRegistry.first() or 'hei_yao'

    def _save_settings(self):
        """保存用户配置"""
        import json
        os.makedirs(CONFIG_DIR, exist_ok=True)
        data = {
            'current_character': self.current_char_id,
        }
        with open(SETTINGS_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def switch_character(self, char_id):
        """切换角色"""
        if char_id == self.current_char_id:
            return

        self._load_character(char_id)

        # 重新初始化动画引擎
        self.anim = AnimationEngine(
            self.character.spritesheet_path,
            self.character.states,
            self.character.cell_size[0],
            self.character.cell_size[1]
        )
        # 应用角色专属动画配置
        self._apply_character_anim_config()

        # 重新计算分区
        self.HEAD_END = int(self.display_h * self.character.head_end_ratio)
        self.BODY_END = int(self.display_h * self.character.body_end_ratio)

        # 调整窗口大小
        self.setFixedSize(self.display_w, self.display_h)

        # 重置状态机
        self.state_machine.change_state(IdleState)

        # 重置点击历史
        self.click_history = []

        # 更新托盘
        self.tray.setIcon(self._create_tray_icon())
        self.tray.setToolTip(f"{self.pet_name} - 双击显示/隐藏")

        # 保存配置
        self._save_settings()

        # 欢迎语
        self.show_speech_text(f"我是{self.pet_name}。")

    # ============================================================
    # 窗口初始化
    # ============================================================

    def _init_window(self):
        """初始化透明窗口"""
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(self.display_w, self.display_h)

        # 初始位置
        screen = QApplication.desktop().screenGeometry()
        self.move(
            screen.width() // 2 + 200,
            screen.height() // 2 - 100
        )
        self.raise_()
        self.activateWindow()

    def _init_timer(self):
        """主循环定时器（60fps）"""
        self.main_timer = QTimer(self)
        self.main_timer.timeout.connect(self._main_loop)
        self.main_timer.start(FRAME_INTERVAL)
        self.last_frame_time = time.time()

    def _main_loop(self):
        """主循环"""
        now = time.time()
        dt = now - self.last_frame_time
        self.last_frame_time = now

        # 限制 dt 避免跳帧
        dt = min(dt, 0.1)

        # 更新状态机
        self.state_machine.update(dt)

        # 更新动画引擎
        self.anim.update(dt)

        # 更新粒子
        self.particles.update(dt)

        # 气泡显示/隐藏计时（不透明，不淡出）
        if self.speech_alpha > 0:
            self.speech_show_time += dt
            if self.speech_show_time > 3.0:
                self.speech_alpha = 0  # 3秒后直接隐藏

        self.update()

    # ============================================================
    # 绘制
    # ============================================================

    def paintEvent(self, event):
        """绘制"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.Antialiasing)

        # 绘制角色（动画引擎负责所有变换）
        self.anim.draw(painter, self.display_w, self.display_h)

        # 绘制粒子
        self.particles.draw(painter)

        # 绘制气泡
        if self.speech_alpha > 0 and self.speech_text:
            self._draw_speech_bubble(painter)

        painter.end()

    def _draw_speech_bubble(self, painter):
        """绘制文字气泡 - 不透明"""
        font = QFont("Microsoft YaHei", 9)
        painter.setFont(font)
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(self.speech_text)
        th = fm.height()

        bx = self.display_w - tw - 30
        by = 5
        bw = tw + 20
        bh = th + 10

        # 气泡背景 - 不透明白色
        painter.setBrush(QColor(255, 255, 255, 255))
        painter.setPen(QPen(QColor(74, 144, 217, 255), 2))
        painter.drawRoundedRect(bx, by, bw, bh, 8, 8)

        # 三角箭头
        painter.setBrush(QColor(255, 255, 255, 255))
        painter.setPen(Qt.NoPen)
        path = QPainterPath()
        tx = bx + 15
        path.moveTo(tx, by + bh)
        path.lineTo(tx + 6, by + bh + 7)
        path.lineTo(tx + 12, by + bh)
        painter.drawPath(path)

        # 文字
        painter.setPen(QColor(51, 51, 51, 255))
        painter.drawText(bx + 10, by + bh - 4, self.speech_text)

    # ============================================================
    # 系统托盘
    # ============================================================

    def _init_tray(self):
        """创建系统托盘"""
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(self._create_tray_icon())
        self.tray.setToolTip(f"{self.pet_name} - 双击显示/隐藏")

        menu = QMenu()

        # 显示/隐藏
        act_toggle = menu.addAction("显示 / 隐藏")
        act_toggle.triggered.connect(self._toggle_visible)

        menu.addSeparator()

        # 切换角色子菜单
        char_menu = menu.addMenu("切换角色")
        for cid, cname in CharacterRegistry.list_available():
            act = char_menu.addAction(cname)
            act.setCheckable(True)
            if cid == self.current_char_id:
                act.setChecked(True)
            act.triggered.connect(
                lambda checked, c=cid: self.switch_character(c)
            )

        menu.addSeparator()

        # 状态切换
        state_menu = menu.addMenu("切换状态")
        state_actions = [
            ('idle', '待机'),
            ('running-right', '向右走'),
            ('running-left', '向左走'),
            ('waving', '打招呼'),
            ('jumping', '跳跃'),
            ('failed', '受惊'),
            ('waiting', '思考'),
            ('running', '伸懒腰'),
            ('review', '环顾'),
            ('idle-variant', '发呆'),
            ('pose', '摆架势'),
            ('sit', '坐下'),
            ('look-up', '抬头看天'),
            ('turn-around', '转身'),
        ]
        for state_key, state_label in state_actions:
            act = state_menu.addAction(state_label)
            act.triggered.connect(
                lambda checked, s=state_key: self._force_state(s)
            )

        menu.addSeparator()

        # 互动动作子菜单
        action_menu = menu.addMenu("互动动作")
        act_pose = action_menu.addAction("摆架势")
        act_pose.triggered.connect(lambda: self.state_machine.change_state(PoseState))
        act_sit = action_menu.addAction("坐下休息")
        act_sit.triggered.connect(lambda: self.state_machine.change_state(SitState))
        act_lookup = action_menu.addAction("抬头看天")
        act_lookup.triggered.connect(lambda: self.state_machine.change_state(LookUpState))
        act_stretch = action_menu.addAction("伸懒腰")
        act_stretch.triggered.connect(lambda: self.state_machine.change_state(StretchState))
        act_turn = action_menu.addAction("转身")
        act_turn.triggered.connect(lambda: self.state_machine.change_state(TurnAroundState))

        menu.addSeparator()

        # 随机散步
        act_walk = menu.addAction("随机散步")
        act_walk.triggered.connect(lambda: self.state_machine.change_state(WalkingState))

        menu.addSeparator()

        # 关于
        act_about = menu.addAction("关于")
        act_about.triggered.connect(self._show_about)

        # 退出
        act_quit = menu.addAction("退出")
        act_quit.triggered.connect(self._quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _create_tray_icon(self):
        """绘制托盘图标"""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        # 从精灵图取 idle 第一帧
        if hasattr(self, 'anim') and not self.anim.spritesheet.isNull():
            rect = QRect(0, 0, self.character.cell_size[0], self.character.cell_size[1])
            cropped = self.anim.spritesheet.copy(rect)
            painter.drawPixmap(0, 0, 64, 64, cropped)

        painter.end()
        return QIcon(pixmap)

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self._toggle_visible()

    def _toggle_visible(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
            self.activateWindow()

    def _force_state(self, state):
        """强制切换状态"""
        self.anim.set_state(state)
        self.show_speech_for_state(state)

    def _show_about(self):
        QMessageBox.about(
            self, f"关于 {self.pet_name}",
            f"{self.pet_name} 桌宠 v2.0\n\n"
            f"基于 PyQt5 的透明窗口桌面宠物\n"
            f"支持多角色换肤、粒子特效、程序化动画\n\n"
            f"右键托盘图标可切换角色和状态"
        )

    def _quit(self):
        self._save_settings()
        self.tray.hide()
        QApplication.quit()

    # ============================================================
    # 气泡
    # ============================================================

    def show_speech_for_state(self, state):
        """显示状态对应的台词"""
        text = self.character.get_speech(state)
        if text:
            self.speech_text = text
            self.speech_alpha = 255
            self.speech_show_time = 0

    def show_speech_text(self, text):
        """直接显示指定文字"""
        self.speech_text = text
        self.speech_alpha = 255
        self.speech_show_time = 0

    # ============================================================
    # 身体分区检测
    # ============================================================

    def _get_click_region(self, y):
        """根据 Y 坐标判断点击的身体区域"""
        if y < self.HEAD_END:
            return 'head'
        elif y < self.BODY_END:
            return 'body'
        else:
            return 'legs'

    def _dodge_backward(self):
        """向后躲避"""
        screen = QApplication.desktop().screenGeometry()
        current_x = self.x()
        if current_x > screen.width() // 2:
            new_x = current_x - 30
        else:
            new_x = current_x + 30
        new_x = max(0, min(screen.width() - self.display_w, new_x))
        self.move(new_x, self.y())

    # ============================================================
    # 点击互动
    # ============================================================

    def handle_click_interaction(self, region):
        """处理分区点击互动（供状态机调用）"""
        # 记录点击历史
        now = time.time()
        self.click_history.append((now, region))
        self.click_history = [(t, r) for t, r in self.click_history if now - t < 5]

        # 检查同区域连击
        same_region_clicks = sum(1 for t, r in self.click_history if r == region)

        # 获取角色反应
        state, text, effect, extra = self.character.get_click_reaction(
            region, combo_count=same_region_clicks
        )
        self.last_interaction_state = state

        # 设置动画状态
        self.anim.set_state(state)

        # 显示台词
        if text:
            self.show_speech_text(text)

        # 粒子特效
        if effect:
            self._trigger_effect(effect, region)

        # 额外动作
        if extra == 'dodge':
            self._dodge_backward()

    def _trigger_effect(self, effect_name, region):
        """触发粒子特效"""
        cx = self.display_w // 2
        if region == 'head':
            cy = self.HEAD_END // 2
        elif region == 'body':
            cy = (self.HEAD_END + self.BODY_END) // 2
        else:
            cy = (self.BODY_END + self.display_h) // 2

        if effect_name == 'sparkle':
            self.particles.emit_sparkle(cx, cy, count=15)
        elif effect_name == 'smoke':
            self.particles.emit_smoke(cx, cy - 20, count=10)
        elif effect_name == 'starlight':
            self.particles.emit_starlight(cx, cy, count=12)
        elif effect_name == 'petal':
            self.particles.emit_petal(cx, cy, count=8)
        elif effect_name == 'ice':
            self.particles.emit_ice(cx, cy, count=15)
        elif effect_name == 'blue_petal':
            self.particles.emit_blue_petal(cx, cy, count=8)

    # ============================================================
    # 鼠标交互
    # ============================================================

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # 先检查散步打断
            if isinstance(self.state_machine.current_state, WalkingState):
                self.state_machine.handle_event('click')
                self._click_start_pos = None
                self.dragging = False
                return

            # 正常点击
            self.dragging = True
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.press_time = time.time()
            self._click_start_pos = event.pos()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton and self.dragging:
            # 拖拽时切换为跑步状态
            if not isinstance(self.state_machine.current_state, DragState):
                direction = 'right' if (event.globalPos().x() >= self.x() + self.display_w // 2) else 'left'
                self.state_machine.change_to_instance(DragState(self, direction))
            self.move(event.globalPos() - self.drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            elapsed = time.time() - self.press_time
            if elapsed < 0.3 and self._click_start_pos is not None:
                # 点击
                region = self._get_click_region(self._click_start_pos.y())
                self.state_machine.handle_event('click', region=region)
            elif isinstance(self.state_machine.current_state, DragState):
                # 拖拽结束
                self.state_machine.handle_event('drag_end')
            self.dragging = False
            self._click_start_pos = None

    def mouseDoubleClickEvent(self, event):
        """双击"""
        region = self._get_click_region(event.pos().y())
        if region == 'legs':
            # 双击腿部 → 散步
            self.state_machine.change_state(WalkingState)
        else:
            # 其他区域 → 坐下
            self.handle_click_interaction(region)

    def enterEvent(self, event):
        """鼠标悬停时微反应"""
        self.state_machine.handle_event('hover')
        super().enterEvent(event)

    def contextMenuEvent(self, event):
        """右键菜单"""
        menu = QMenu(self)

        act_wave = menu.addAction("打招呼")
        act_wave.triggered.connect(lambda: self._force_state('waving'))

        act_sit = menu.addAction("坐下")
        act_sit.triggered.connect(lambda: self._force_state('sit'))

        act_walk = menu.addAction("散步")
        act_walk.triggered.connect(lambda: self.state_machine.change_state(WalkingState))

        act_review = menu.addAction("审查")
        act_review.triggered.connect(lambda: self._force_state('review'))

        act_wait = menu.addAction("等待")
        act_wait.triggered.connect(lambda: self._force_state('waiting'))

        act_fail = menu.addAction("失败")
        act_fail.triggered.connect(lambda: self._force_state('failed'))

        menu.addSeparator()

        # 切换角色子菜单
        char_menu = menu.addMenu("切换角色")
        for cid, cname in CharacterRegistry.list_available():
            act = char_menu.addAction(cname)
            act.setCheckable(True)
            if cid == self.current_char_id:
                act.setChecked(True)
            act.triggered.connect(
                lambda checked, c=cid: self.switch_character(c)
            )

        menu.addSeparator()

        act_hide = menu.addAction("隐藏")
        act_hide.triggered.connect(self.hide)

        act_quit = menu.addAction("退出")
        act_quit.triggered.connect(self._quit)

        menu.exec_(event.globalPos())

    # ============================================================
    # 窗口事件
    # ============================================================

    def closeEvent(self, event):
        """关闭时隐藏到托盘"""
        event.ignore()
        self.hide()
        self.tray.showMessage(
            self.pet_name,
            f"{self.pet_name}已隐藏到系统托盘，双击图标可以重新显示",
            QSystemTrayIcon.Information, 3000
        )


# ============================================================
# 主入口
# ============================================================

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    pet = DesktopPet()
    pet.show()

    # 启动通知
    pet.tray.showMessage(
        pet.pet_name,
        f"{pet.pet_name}已启动！\n拖拽可以移动，点击有惊喜\n右键可切换角色",
        QSystemTrayIcon.Information, 3000
    )

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
