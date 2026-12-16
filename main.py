"""桌面宠物：会在屏幕上自由行走，支持拖拽、缩放、喷漆和 Q 动画。"""
import random
import sys
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer, QSize
from PyQt5.QtGui import QMovie, QIcon, QPixmap, QPainter
from PyQt5.QtWidgets import (
    QApplication, QLabel, QWidget,
    QSystemTrayIcon, QMenu, QAction, QActionGroup,
)

ASSET_DIR = Path(__file__).parent / "assets"
SPRAY_DIR = ASSET_DIR / "penq"
SPRAY_SUFFIXES = {".gif", ".webp"}
SPRAY_LIFETIME_MS = 180_000          # 喷漆 3 分钟后自动消失
WALK_INTERVAL_MS = 30                # 行走帧间隔
WALK_SPEED = 2                       # 每帧移动像素
IDLE_MS = (2_000, 5_000)             # 到达目标后停留时间范围
SCALE_MIN, SCALE_MAX, SCALE_STEP = 0.1, 3.0, 0.1
DEFAULT_SCALE = 0.25
SIZE_PRESETS = [("10%", 0.1), ("20%", 0.2), ("30%", 0.3), ("50%", 0.5), ("100%", 1.0)]


def spray_files() -> list[Path]:
    """扫描实际存在的喷漆素材（gif/webp 混排也不会抽到不存在的文件）。"""
    if not SPRAY_DIR.is_dir():
        return []
    return sorted(p for p in SPRAY_DIR.iterdir() if p.suffix.lower() in SPRAY_SUFFIXES)


class SprayWidget(QWidget):
    """喷漆特效窗口：双击关闭，3 分钟后自动消失。"""

    def __init__(self, gif_path: Path, fixed_size: QSize):
        super().__init__(None)  # 不挂在宠物下，宠物移动/退出不影响它
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)

        self.label = QLabel(self)
        self.label.setScaledContents(True)
        self.movie = QMovie(str(gif_path))
        self.label.setMovie(self.movie)
        self.movie.start()

        self.label.setFixedSize(fixed_size)
        self.setFixedSize(fixed_size)
        QTimer.singleShot(SPRAY_LIFETIME_MS, self.close)

    def mouseDoubleClickEvent(self, event):
        self.close()

    def closeEvent(self, event):
        self.movie.stop()
        super().closeEvent(event)


class PetLabel(QLabel):
    """绘制宠物动画的标签：可水平镜像，往左走时不用第二份素材。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.flipped = False

    def setMovie(self, movie):
        super().setMovie(movie)
        if movie is not None:
            movie.frameChanged.connect(self.update)

    def paintEvent(self, event):
        movie = self.movie()
        if movie is None:
            return super().paintEvent(event)
        pixmap = movie.currentPixmap()
        if pixmap.isNull():
            return
        painter = QPainter(self)
        if self.flipped:
            painter.translate(self.width(), 0)
            painter.scale(-1, 1)
        painter.drawPixmap(self.rect(), pixmap)


class DesktopPet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.label = PetLabel(self)
        self.drag_position = None
        self.scale_factor = DEFAULT_SCALE
        self.original_size: QSize | None = None
        self.target_x = self.target_y = 0
        self._walking = False      # 是否正在前往目标（避免停留时反复触发）
        self._busy = False         # Q 动画播放中，禁止重入
        self._sprays: list[SprayWidget] = []
        self._facing_left = False

        self._load_movie(ASSET_DIR / "zoul.gif")

        ref = QPixmap(str(SPRAY_DIR / "1.gif"))
        self.spray_size = ref.size() * 0.7 if not ref.isNull() else QSize(200, 200)

        self.walk_timer = QTimer(self)
        self.walk_timer.timeout.connect(self.walk_step)

        self.idle_timer = QTimer(self)
        self.idle_timer.setSingleShot(True)
        self.idle_timer.timeout.connect(self.pick_new_target)

        self.setup_tray()
        self.pick_new_target()

    # ---------- 动画 ----------
    def _load_movie(self, path: Path):
        if getattr(self, "current_path", None) == path:
            self.movie.stop()
            self.movie.start()
            return
        old = getattr(self, "movie", None)
        self.current_path = path
        self.movie = QMovie(str(path))
        self.label.setMovie(self.movie)
        self.movie.start()
        pixmap = QPixmap(str(path))
        if not pixmap.isNull():
            self.original_size = pixmap.size()
            self.apply_scale()
        if old is not None:
            old.stop()
            old.deleteLater()

    def do_q(self):
        if self._busy:
            return
        self._busy = True
        self.walk_timer.stop()
        self.idle_timer.stop()
        self._walking = False

        self.q_movie = QMovie(str(ASSET_DIR / "q_jin.gif"))
        self.q_movie.setCacheMode(QMovie.CacheAll)
        total = self.q_movie.frameCount()
        if total <= 0:  # 读不到帧数就用时长兜底，避免卡在 Q 动画
            QTimer.singleShot(3_000, self._on_q_finished)
        else:
            self.q_movie.frameChanged.connect(
                lambda frame: frame >= total - 1 and self._on_q_finished()
            )
        self.label.setMovie(self.q_movie)
        self.q_movie.start()

    def _on_q_finished(self):
        if not self._busy:
            return
        self._busy = False
        self.q_movie.stop()
        self.q_movie.deleteLater()
        self.label.setMovie(self.movie)
        self.movie.start()
        self.pick_new_target()

    def spray_paint(self):
        files = spray_files()
        if not files:
            return
        spray = SprayWidget(random.choice(files), self.spray_size)
        spray.move(self.x() + int(self.width() * 1.2), self.y())
        spray.destroyed.connect(lambda: self._sprays.remove(spray) if spray in self._sprays else None)
        self._sprays.append(spray)
        spray.show()

    # ---------- 缩放 ----------
    def apply_scale(self):
        if self.original_size is None:
            return
        size = self.original_size * self.scale_factor
        self.label.setFixedSize(size)
        self.setFixedSize(size)

    def set_scale(self, factor: float):
        self.scale_factor = max(SCALE_MIN, min(SCALE_MAX, factor))
        self.apply_scale()
        for action, preset in getattr(self, "_size_actions", []):
            action.setChecked(abs(preset - self.scale_factor) < 1e-9)

    def wheelEvent(self, event):
        step = SCALE_STEP if event.angleDelta().y() > 0 else -SCALE_STEP
        self.set_scale(round(self.scale_factor + step, 2))

    # ---------- 托盘 / 菜单 ----------
    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        icon_pixmap = QPixmap(str(ASSET_DIR / "zoul.gif"))
        if icon_pixmap.isNull():  # 素材缺失时给个可见的占位，别用全透明图标
            icon_pixmap = QPixmap(32, 32)
            icon_pixmap.fill(Qt.gray)
        self.tray_icon.setIcon(QIcon(icon_pixmap))
        self.tray_icon.setToolTip("桌面宠物")

        menu = QMenu()
        action_menu = menu.addMenu("动作")
        spray_action = QAction("喷漆", self)
        spray_action.triggered.connect(self.spray_paint)
        action_menu.addAction(spray_action)
        q_action = QAction("Q", self)
        q_action.triggered.connect(self.do_q)
        action_menu.addAction(q_action)

        size_menu = menu.addMenu("大小")
        group = QActionGroup(self)
        group.setExclusive(True)
        self._size_actions = []
        for label, factor in SIZE_PRESETS:
            action = QAction(label, self, checkable=True)
            action.setChecked(abs(factor - self.scale_factor) < 1e-9)
            action.triggered.connect(lambda checked, f=factor: self.set_scale(f))
            group.addAction(action)
            size_menu.addAction(action)
            self._size_actions.append((action, factor))

        menu.addSeparator()
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(QApplication.quit)
        menu.addAction(quit_action)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.show()
        self._menu = menu  # 保持引用，防止被回收

    def contextMenuEvent(self, event):
        self._menu.exec_(event.globalPos())

    # ---------- 拖拽 ----------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPos() - self.pos()
            self.walk_timer.stop()
            self.idle_timer.stop()
            self._walking = False
            if not self._busy:
                self.movie.setPaused(True)  # 拖拽时定格

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = None
            if not self._busy:
                self.idle_timer.start(random.randint(*IDLE_MS))

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self.drag_position is not None:
            self.move(event.globalPos() - self.drag_position)

    # ---------- 行走 ----------
    def pick_new_target(self):
        screen = QApplication.screenAt(self.pos()) or QApplication.primaryScreen()
        if not screen:
            return
        rect = screen.availableGeometry()  # 含 x/y 偏移，多显示器也对
        margin = 20
        max_x = rect.x() + rect.width() - self.width() - margin
        max_y = rect.y() + rect.height() - self.height() - margin
        self.target_x = random.randint(rect.x() + margin, max(rect.x() + margin, max_x))
        self.target_y = random.randint(rect.y() + margin, max(rect.y() + margin, max_y))
        self._walking = True
        if not self._busy:
            self.movie.setPaused(False)  # 开始走才播放行走动画
        self.walk_timer.start(WALK_INTERVAL_MS)

    def walk_step(self):
        if not self._walking:
            return
        dx = self.target_x - self.x()
        dy = self.target_y - self.y()
        dist = (dx * dx + dy * dy) ** 0.5
        if dist < WALK_SPEED:
            self.move(self.target_x, self.target_y)
            self._walking = False
            self.walk_timer.stop()  # 停留期间停掉定时器，不再空转
            self.movie.setPaused(True)  # 停下就定格，不再原地踏步
            self.idle_timer.start(random.randint(*IDLE_MS))
            return
        # 朝向跟随移动方向：往左走换镜像动画，往右走换回来
        if abs(dx) > 4 and (dx < 0) != self._facing_left:
            self._facing_left = dx < 0
            self.label.flipped = self._facing_left
            self.label.update()
        step = min(WALK_SPEED, dist)
        self.move(self.x() + int(dx / dist * step), self.y() + int(dy / dist * step))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = DesktopPet()
    pet.show()
    sys.exit(app.exec_())
