import random
import sys
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QMovie, QIcon, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QLabel, QWidget,
    QSystemTrayIcon, QMenu, QAction,
)


class SprayWidget(QWidget):
    def __init__(self, gif_path, fixed_size, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.label = QLabel(self)
        self.label.setScaledContents(True)

        self.movie = QMovie(gif_path)
        self.label.setMovie(self.movie)
        self.movie.start()

        self.label.setFixedSize(fixed_size)
        self.setFixedSize(fixed_size)

        # auto-remove after 3 minutes
        QTimer.singleShot(180000, self.close)

    def mouseDoubleClickEvent(self, event):
        self.close()

    def closeEvent(self, event):
        self.movie.stop()


class DesktopPet(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.label = QLabel(self)
        self.label.setScaledContents(True)
        self.drag_position = None
        self.scale_factor = 0.25
        self.original_pixmap_size = None
        self.target_x = 0
        self.target_y = 0
        self.walk_speed = 2

        asset_dir = Path(__file__).parent
        self.asset_dir = asset_dir

        self._load_movie(str(asset_dir / "zoul.gif"))

        ref_pixmap = QPixmap(str(asset_dir / "penq" / "1.gif"))
        self.spray_size = ref_pixmap.size() * 0.7 if not ref_pixmap.isNull() else None

        self.walk_timer = QTimer(self)
        self.walk_timer.timeout.connect(self.walk_step)
        self.walk_timer.start(30)

        self.idle_timer = QTimer(self)
        self.idle_timer.timeout.connect(self.pick_new_target)
        self.idle_timer.setSingleShot(True)
        self.pick_new_target()

        self.setup_tray()

    def _movie_path(self, filename: str) -> str:
        return str(self.asset_dir / filename)

    def apply_scale(self):
        if self.original_pixmap_size is None:
            return
        size = self.original_pixmap_size * self.scale_factor
        self.label.setFixedSize(size)
        self.setFixedSize(size)

    def _load_movie(self, path: str):
        if getattr(self, 'current_path', None) == path and hasattr(self, 'movie'):
            self.movie.stop()
            self.movie.start()
            return

        old_movie = None
        if hasattr(self, 'movie'):
            old_movie = self.movie

        self.current_path = path
        self.movie = QMovie(path)
        self.label.setMovie(self.movie)
        self.movie.start()

        pixmap = QPixmap(path)
        if not pixmap.isNull():
            self.original_pixmap_size = pixmap.size()
            self.apply_scale()

        if old_movie:
            old_movie.stop()
            old_movie.deleteLater()

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.transparent)
        self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("桌面宠物")

        menu = QMenu()
        switch_menu = menu.addMenu("动作")

        spray_action = QAction("喷漆", self)
        spray_action.triggered.connect(self.spray_paint)
        switch_menu.addAction(spray_action)

        q_action = QAction("Q", self)
        q_action.triggered.connect(self.do_q)
        switch_menu.addAction(q_action)

        size_menu = menu.addMenu("大小")
        for label, factor in [("10%", 0.1), ("20%", 0.2), ("30%", 0.3), ("50%", 0.5), ("100%", 1.0)]:
            action = QAction(label, self)
            action.triggered.connect(
                lambda checked, f=factor: self.set_scale(f)
            )
            size_menu.addAction(action)

        menu.addSeparator()
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(QApplication.quit)
        menu.addAction(quit_action)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.show()

    def contextMenuEvent(self, event):
        self.tray_icon.contextMenu().exec_(event.globalPos())

    def spray_paint(self):
        gif_name = f"{random.randint(1, 12)}.gif"
        spray = SprayWidget(str(self.asset_dir / "penq" / gif_name), self.spray_size, self)
        spray.move(self.x() + int(self.width() * 1.2), self.y())
        spray.show()

    def do_q(self):
        self.walk_timer.stop()
        self.idle_timer.stop()
        self.q_original_movie = getattr(self, 'movie', None)

        q_path = str(self.asset_dir / "q_jin.gif")
        self.q_movie = QMovie(q_path)
        self.q_total_frames = self.q_movie.frameCount()

        self.q_movie.frameChanged.connect(self._on_q_frame)
        self.label.setMovie(self.q_movie)
        self.q_movie.start()

    def _on_q_frame(self, frame):
        if self.q_total_frames > 0 and frame >= self.q_total_frames - 1:
            try:
                self.q_movie.frameChanged.disconnect(self._on_q_frame)
            except TypeError:
                pass
            self.q_movie.stop()
            QTimer.singleShot(0, self._on_q_finished)

    def _on_q_finished(self):
        if hasattr(self, 'q_movie') and self.q_movie:
            self.q_movie.deleteLater()
            self.q_movie = None
        if hasattr(self, 'q_original_movie') and self.q_original_movie:
            self.movie = self.q_original_movie
            self.label.setMovie(self.movie)
            self.movie.start()
        self.q_original_movie = None

        self.walk_timer.start()
        self.pick_new_target()

    def set_scale(self, factor: float):
        self.scale_factor = factor
        self.apply_scale()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        step = 0.1 if delta > 0 else -0.1
        self.scale_factor = round(max(0.3, min(3.0, self.scale_factor + step)), 1)
        self.apply_scale()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPos() - self.pos()
            self.walk_timer.stop()
            self.idle_timer.stop()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.walk_timer.start()
            self.pick_new_target()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self.drag_position:
            self.move(event.globalPos() - self.drag_position)

    def pick_new_target(self):
        screen = QApplication.primaryScreen()
        if not screen:
            return
        rect = screen.availableGeometry()
        margin = 20
        self.target_x = random.randint(margin, rect.width() - self.width() - margin)
        self.target_y = random.randint(margin, rect.height() - self.height() - margin)

    def walk_step(self):
        x, y = self.pos().x(), self.pos().y()
        dx = self.target_x - x
        dy = self.target_y - y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist < self.walk_speed:
            self.move(self.target_x, self.target_y)
            self.idle_timer.start(random.randint(2000, 5000))
            return
        step = min(self.walk_speed, dist)
        self.move(
            x + int(dx / dist * step),
            y + int(dy / dist * step),
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = DesktopPet()
    pet.show()
    sys.exit(app.exec_())
