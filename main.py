"""
黑曜桌宠 - 桌面宠物应用
基于 PyQt5 的透明窗口桌面宠物
加载 Codex V2 格式 spritesheet，支持多状态动画、拖拽、交互、系统托盘
"""

import sys
import os
import json
import time
import random
from PyQt5.QtWidgets import (
    QApplication, QWidget, QSystemTrayIcon, QMenu,
    QMessageBox, QAction
)
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QSize
from PyQt5.QtGui import QPainter, QPixmap, QIcon, QColor, QPen, QFont, QPainterPath
from PyQt5.QtSvg import QSvgRenderer


# ============================================================
# 配置
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PET_DIR = os.path.join(BASE_DIR, 'pet')
SPRITESHEET_PATH = os.path.join(PET_DIR, 'spritesheet.png')  # PNG 兼容性更好
PET_JSON_PATH = os.path.join(PET_DIR, 'pet.json')

# 动画配置
CELL_W, CELL_H = 192, 208
COLS, ROWS = 8, 11

# 显示配置
DISPLAY_SCALE = 1.3  # 显示放大倍数
DISPLAY_W = int(CELL_W * DISPLAY_SCALE)  # ~250
DISPLAY_H = int(CELL_H * DISPLAY_SCALE)  # ~270


# ============================================================
# 加载 pet.json 配置
# ============================================================

def load_pet_config():
    """加载 pet.json 获取状态配置"""
    if os.path.exists(PET_JSON_PATH):
        with open(PET_JSON_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    # 默认配置
    return {
        "displayName": "黑曜",
        "description": "桌宠",
        "states": {
            "idle":          {"row": 0, "frames": 8, "fps": 6},
            "running-right": {"row": 1, "frames": 8, "fps": 10},
            "running-left":  {"row": 2, "frames": 8, "fps": 10},
            "waving":        {"row": 3, "frames": 8, "fps": 8},
            "jumping":       {"row": 4, "frames": 8, "fps": 12},
            "failed":        {"row": 5, "frames": 8, "fps": 6},
            "waiting":       {"row": 6, "frames": 8, "fps": 4},
            "running":       {"row": 7, "frames": 8, "fps": 8},
            "review":        {"row": 8, "frames": 8, "fps": 5},
            "idle-variant":  {"row": 9, "frames": 8, "fps": 4},
            "directional":   {"row": 10, "frames": 8, "fps": 6}
        }
    }


# ============================================================
# 桌面宠物主窗口
# ============================================================

class DesktopPet(QWidget):
    """透明窗口桌面宠物"""

    def __init__(self):
        super().__init__()

        # 加载配置
        self.config = load_pet_config()
        self.pet_name = self.config.get('displayName', '桌宠')
        self.states_config = self.config.get('states', {})

        # 加载精灵图
        self.spritesheet = QPixmap()
        if os.path.exists(SPRITESHEET_PATH):
            self.spritesheet.load(SPRITESHEET_PATH)
        elif os.path.exists(SPRITESHEET_PATH.replace('.png', '.webp')):
            self.spritesheet.load(SPRITESHEET_PATH.replace('.png', '.webp'))

        if self.spritesheet.isNull():
            print(f"ERROR: Cannot load spritesheet from {SPRITESHEET_PATH}")
            sys.exit(1)

        # 动画状态
        self.current_state = 'idle'
        self.current_frame = 0
        self.state_start_time = time.time()

        # 行走状态
        self.walk_timer = None
        self.walk_target_x = 0
        self.walk_direction = 'right'

        # 交互状态
        self.dragging = False
        self.drag_offset = QPoint(0, 0)
        self.press_time = 0
        self._click_start_pos = None

        # 连击检测
        self.click_history = []  # [(timestamp, region), ...]
        self.last_walk_end_time = 0  # 上次散步结束时间

        # 身体区域定义（按窗口高度比例）
        self.HEAD_END = int(DISPLAY_H * 0.35)
        self.BODY_END = int(DISPLAY_H * 0.70)

        # 气泡
        self.speech_text = ''
        self.speech_alpha = 0

        # 初始化
        self._init_window()
        self._init_animation()
        self._init_auto_behavior()
        self._init_tray()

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

        # 窗口大小
        self.setFixedSize(DISPLAY_W, DISPLAY_H)

        # 初始位置：屏幕中间偏右
        screen = QApplication.desktop().screenGeometry()
        self.move(
            screen.width() // 2 + 200,
            screen.height() // 2 - 100
        )
        # 确保置顶
        self.raise_()
        self.activateWindow()

    # ============================================================
    # 动画系统
    # ============================================================

    def _init_animation(self):
        """初始化动画定时器"""
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._advance_frame)
        self._set_state('idle')

    def _set_state(self, state_name, direction=None):
        """切换动画状态"""
        if state_name not in self.states_config:
            return

        self.current_state = state_name
        self.current_frame = 0
        self.state_start_time = time.time()

        config = self.states_config[state_name]
        fps = config.get('fps', 6)
        interval = max(50, int(1000 / fps))

        self.anim_timer.start(interval)
        self.update()

    def _advance_frame(self):
        """推进动画帧"""
        config = self.states_config.get(self.current_state, {})
        total_frames = config.get('frames', 8)

        self.current_frame = (self.current_frame + 1) % total_frames

        # 气泡淡出
        if self.speech_alpha > 0:
            self.speech_alpha = max(0, self.speech_alpha - 8)

        self.update()

    def _get_current_source_rect(self):
        """获取当前帧在精灵图中的裁剪区域"""
        config = self.states_config.get(self.current_state, {})
        row = config.get('row', 0)
        col = self.current_frame
        return QRect(col * CELL_W, row * CELL_H, CELL_W, CELL_H)

    # ============================================================
    # 绘制
    # ============================================================

    def paintEvent(self, event):
        """绘制：从精灵图裁剪当前帧并绘制到窗口"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.Antialiasing)

        # 从精灵图裁剪当前帧
        src_rect = self._get_current_source_rect()
        cropped = self.spritesheet.copy(src_rect)
        # 缩放绘制到窗口
        painter.drawPixmap(
            0, 0, DISPLAY_W, DISPLAY_H,
            cropped
        )

        # 绘制气泡
        if self.speech_alpha > 0 and self.speech_text:
            self._draw_speech_bubble(painter)

        painter.end()

    def _draw_speech_bubble(self, painter):
        """绘制文字气泡"""
        alpha = min(255, int(self.speech_alpha))
        font = QFont("Microsoft YaHei", 9)
        painter.setFont(font)
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(self.speech_text)
        th = fm.height()

        bx = DISPLAY_W - tw - 30
        by = 5
        bw = tw + 20
        bh = th + 10

        # 气泡背景
        painter.setBrush(QColor(255, 255, 255, alpha))
        painter.setPen(QPen(QColor(74, 144, 217, alpha), 2))
        painter.drawRoundedRect(bx, by, bw, bh, 8, 8)

        # 三角箭头
        painter.setBrush(QColor(255, 255, 255, alpha))
        painter.setPen(Qt.NoPen)
        path = QPainterPath()
        tx = bx + 15
        path.moveTo(tx, by + bh)
        path.lineTo(tx + 6, by + bh + 7)
        path.lineTo(tx + 12, by + bh)
        painter.drawPath(path)

        # 文字
        painter.setPen(QColor(51, 51, 51, alpha))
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

        # 状态切换子菜单
        state_menu = menu.addMenu("切换状态")

        state_actions = [
            ('idle', '待机'),
            ('running-right', '向右走'),
            ('running-left', '向左走'),
            ('waving', '打招呼'),
            ('jumping', '跳跃'),
            ('failed', '失败'),
            ('waiting', '等待'),
            ('running', '工作中'),
            ('review', '审查'),
            ('idle-variant', '发呆'),
        ]

        for state_key, state_label in state_actions:
            act = state_menu.addAction(state_label)
            act.triggered.connect(
                lambda checked, s=state_key: self._force_state(s)
            )

        menu.addSeparator()

        # 随机散步
        act_walk = menu.addAction("随机散步")
        act_walk.triggered.connect(lambda: self._start_walking())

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

        # 从精灵图裁剪 idle 第一帧作为图标
        src = QRect(0, 0, CELL_W, CELL_H)
        # 先裁剪到临时 pixmap，再缩放绘制
        cropped = self.spritesheet.copy(src)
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
        if self.walk_timer:
            self.walk_timer.stop()
            self.walk_timer = None
        self._set_state(state)
        self._show_speech(state)

    def _show_about(self):
        QMessageBox.about(
            self, f"关于 {self.pet_name}",
            f"{self.pet_name} 桌宠 v1.0\n\n"
            f"基于 PyQt5 的透明窗口桌面宠物\n"
            f"支持多状态动画、拖拽、交互\n\n"
            f"右键托盘图标可切换状态"
        )

    def _quit(self):
        if self.walk_timer:
            self.walk_timer.stop()
        self.tray.hide()
        QApplication.quit()

    # ============================================================
    # 自动行为
    # ============================================================

    def _init_auto_behavior(self):
        """自动行为定时器"""
        self.auto_timer = QTimer(self)
        self.auto_timer.timeout.connect(self._auto_behavior)
        self.auto_timer.start(3000)  # 每3秒检查

    def _auto_behavior(self):
        """根据当前状态自动切换行为"""
        elapsed = time.time() - self.state_start_time
        now = time.time()

        if self.current_state == 'idle':
            # 待机 15-30 秒后随机切换
            if elapsed > random.uniform(15, 30):
                # 检查散步冷却
                if now - self.last_walk_end_time > 20:
                    r = random.random()
                    if r < 0.35:
                        self._start_walking()
                    elif r < 0.55:
                        self._set_state('idle-variant')
                        self._show_speech('idle-variant')
                    elif r < 0.70:
                        self._set_state('waving')
                        self._show_speech('waving')
                    elif r < 0.85:
                        self._set_state('review')
                        self._show_speech('review')
                    elif r < 0.95:
                        self._set_state('waiting')
                        self._show_speech('waiting')
                    else:
                        self.state_start_time = time.time()
                else:
                    # 冷却中，不散步，选其他行为
                    r = random.random()
                    if r < 0.35:
                        self._set_state('idle-variant')
                        self._show_speech('idle-variant')
                    elif r < 0.60:
                        self._set_state('waving')
                        self._show_speech('waving')
                    elif r < 0.80:
                        self._set_state('review')
                        self._show_speech('review')
                    else:
                        self.state_start_time = time.time()

        elif self.current_state == 'idle-variant':
            if elapsed > 15:
                self._set_state('idle')

        elif self.current_state == 'waving':
            if elapsed > 3:
                self._set_state('idle')

        elif self.current_state == 'jumping':
            if elapsed > 1:
                self._set_state('idle')

        elif self.current_state == 'failed':
            if elapsed > 3:
                self._set_state('idle')

        elif self.current_state == 'waiting':
            if elapsed > 20:
                self._set_state('idle')

        elif self.current_state == 'review':
            if elapsed > 15:
                self._set_state('idle')

    def _show_speech(self, state):
        """显示状态对应的气泡文字"""
        speeches = {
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
        if state in speeches:
            self.speech_text = random.choice(speeches[state])
            self.speech_alpha = 255

    def _show_speech_text(self, text):
        """直接显示指定文字"""
        self.speech_text = text
        self.speech_alpha = 255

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
        """被碰到腿部时向后躲避"""
        screen = QApplication.desktop().screenGeometry()
        current_x = self.x()
        if current_x > screen.width() // 2:
            new_x = current_x - 30
        else:
            new_x = current_x + 30
        new_x = max(0, min(screen.width() - DISPLAY_W, new_x))
        self.move(new_x, self.y())

    # ============================================================
    # 点击互动（分区响应）
    # ============================================================

    def _handle_click(self, click_pos=None):
        """根据点击位置触发不同互动"""
        if self.walk_timer:
            self._stop_walking()
            self._show_speech_text("干嘛？我在散步呢")
            return

        region = 'body'
        if click_pos:
            region = self._get_click_region(click_pos.y())

        # 记录点击历史
        now = time.time()
        self.click_history.append((now, region))
        self.click_history = [(t, r) for t, r in self.click_history if now - t < 5]

        # 检查同区域连击
        same_region_clicks = sum(1 for t, r in self.click_history if r == region)

        if same_region_clicks >= 3:
            self._set_state('failed')
            self._show_speech_text(random.choice(["够了！", "别戳了！", "生气了哦"]))
            return

        # 根据区域触发不同反应
        if region == 'head':
            self._set_state('jumping')
            self._show_speech_text(random.choice([
                "别碰我头！", "哇！", "干嘛啦！", "光环歪了...", "别摸！"
            ]))
        elif region == 'body':
            reaction = random.choice(['waving', 'review'])
            self._set_state(reaction)
            self._show_speech_text(random.choice([
                "你好呀~", "嗯？", "什么事？", "别戳我", "在的~"
            ]))
        elif region == 'legs':
            self._set_state('failed')
            self._show_speech_text(random.choice([
                "那里不行！", "别碰！", "走开！", "害羞了...", "哼！"
            ]))
            self._dodge_backward()

    # ============================================================
    # 行走
    # ============================================================

    def _start_walking(self):
        """开始随机散步"""
        if self.walk_timer:
            self.walk_timer.stop()

        screen = QApplication.desktop().screenGeometry()
        current_x = self.x()

        # 随机目标
        target_x = random.randint(
            max(20, screen.x() + 20),
            min(screen.width() - DISPLAY_W - 20, screen.x() + screen.width() - DISPLAY_W - 20)
        )

        if target_x > current_x:
            direction = 'right'
            state = 'running-right'
        else:
            direction = 'left'
            state = 'running-left'

        self.walk_target_x = target_x
        self.walk_direction = direction

        self._set_state(state)
        self._show_speech(state)

        # 行走定时器
        self.walk_timer = QTimer(self)
        self.walk_timer.timeout.connect(self._walking_step)
        self.walk_timer.start(50)

    def _walking_step(self):
        """行走一步"""
        speed = 2

        if self.walk_direction == 'right':
            if self.x() < self.walk_target_x:
                self.move(self.x() + speed, self.y())
            else:
                self._stop_walking()
        else:
            if self.x() > self.walk_target_x:
                self.move(self.x() - speed, self.y())
            else:
                self._stop_walking()

    def _stop_walking(self):
        """停止行走"""
        if self.walk_timer:
            self.walk_timer.stop()
            self.walk_timer = None
        self.last_walk_end_time = time.time()
        self._set_state('idle')
        # 30% 概率说句话（根据散步方向区分台词）
        if random.random() < 0.3:
            if self.walk_direction == 'right':
                self._show_speech_text(random.choice(["到了~", "呼", "这边不错"]))
            else:
                self._show_speech_text(random.choice(["到了~", "呼", "那边无聊"]))

    # ============================================================
    # 鼠标交互
    # ============================================================

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # 先检查散步打断（不记录点击位置，避免释放时双重响应）
            if self.walk_timer:
                self._stop_walking()
                self._show_speech_text("干嘛？我在散步呢")
                self._click_start_pos = None
                self.dragging = False
                return
            # 正常点击：记录拖拽起点和点击位置
            self.dragging = True
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.press_time = time.time()
            self._click_start_pos = event.pos()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton and self.dragging:
            # 拖拽时切换为跑步状态（根据移动方向）
            if self.current_state not in ('running-right', 'running-left'):
                direction = 'right' if (event.globalPos().x() >= self.x() + DISPLAY_W // 2) else 'left'
                self._set_state(f'running-{direction}')
            self.move(event.globalPos() - self.drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            elapsed = time.time() - self.press_time
            if elapsed < 0.3 and self._click_start_pos is not None:
                # 快速点击：传递位置触发分区互动
                self._handle_click(self._click_start_pos)
            else:
                # 拖拽结束：回到待机
                self._set_state('idle')
            self.dragging = False
            self._click_start_pos = None

    def mouseDoubleClickEvent(self, event):
        """双击：根据区域区分行为"""
        region = self._get_click_region(event.pos().y())
        if region == 'legs':
            # 双击脚部 → 散步
            self._start_walking()
        else:
            # 其他区域 → 跳跃
            self._set_state('jumping')
            self._show_speech_text("嘿！")

    def enterEvent(self, event):
        """鼠标悬停时微反应"""
        if self.current_state == 'idle' and random.random() < 0.15:
            self._set_state('idle-variant')
            self._show_speech_text("...？")
        super().enterEvent(event)

    def contextMenuEvent(self, event):
        """右键菜单"""
        menu = QMenu(self)

        act_wave = menu.addAction("打招呼")
        act_wave.triggered.connect(lambda: self._force_state('waving'))

        act_jump = menu.addAction("跳跃")
        act_jump.triggered.connect(lambda: self._force_state('jumping'))

        act_walk = menu.addAction("散步")
        act_walk.triggered.connect(self._start_walking)

        act_review = menu.addAction("审查")
        act_review.triggered.connect(lambda: self._force_state('review'))

        act_wait = menu.addAction("等待")
        act_wait.triggered.connect(lambda: self._force_state('waiting'))

        act_fail = menu.addAction("失败")
        act_fail.triggered.connect(lambda: self._force_state('failed'))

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
        f"{pet.pet_name}已启动！\n拖拽可以移动，点击有惊喜\n右键可切换状态",
        QSystemTrayIcon.Information, 3000
    )

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
