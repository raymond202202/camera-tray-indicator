#!/usr/bin/env python3
"""摄像头托盘指示器 — 显示摄像头状态，支持一键开关（联想 camera_power）"""

import sys
import os
import subprocess
import time
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QAction, QPen, QBrush
from PyQt6.QtCore import QTimer, Qt, QPoint

VIDEO_DEVICE = "/dev/video0"
HELPER = "/usr/local/bin/camera-toggle-helper"


class CameraIndicator:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setApplicationName("camera-tray-indicator")

        self.tray = QSystemTrayIcon()
        self.tray.setToolTip("摄像头指示器")

        self.menu = QMenu()
        self.status_action = QAction("检测中…")
        self.status_action.setEnabled(False)
        self.menu.addAction(self.status_action)
        self.menu.addSeparator()

        self.toggle_action = QAction("关闭摄像头")
        self.toggle_action.triggered.connect(self.toggle_camera)
        self.menu.addAction(self.toggle_action)

        self.menu.addSeparator()
        quit_action = QAction("退出")
        quit_action.triggered.connect(self.app.quit)
        self.menu.addAction(quit_action)

        self.tray.setContextMenu(self.menu)

        self.timer = QTimer()
        self.timer.timeout.connect(self.check_status)
        self.timer.start(2000)

        self.camera_enabled = True
        self.camera_active = False
        self._last_icon_color = None

        self.update_icon()
        self.tray.show()

    def _make_icon(self, color_hex):
        pix = QPixmap(64, 64)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        base = QColor(color_hex)
        dark = base.darker(130)

        p.setBrush(QBrush(base))
        p.setPen(QPen(dark, 2))
        p.drawRoundedRect(6, 14, 42, 32, 6, 6)

        p.setBrush(QBrush(QColor(255, 255, 255, 200)))
        p.setPen(QPen(dark, 1.5))
        p.drawEllipse(QPoint(27, 30), 10, 10)

        p.setBrush(QBrush(dark))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPoint(27, 30), 5, 5)

        p.setBrush(QBrush(base))
        p.setPen(QPen(dark, 2))
        triangle = [QPoint(48, 18), QPoint(58, 10), QPoint(58, 38), QPoint(48, 38)]
        p.drawPolygon(*triangle)

        p.end()
        return QIcon(pix)

    def update_icon(self):
        if not self.camera_enabled:
            color = "#888888"
            tip = "摄像头已关闭"
        elif self.camera_active:
            color = "#ff4444"
            tip = "摄像头使用中"
        else:
            color = "#44bb44"
            tip = "摄像头待机"

        if color != self._last_icon_color:
            self.tray.setIcon(self._make_icon(color))
            self._last_icon_color = color
        self.tray.setToolTip(tip)

    def check_status(self):
        self.camera_enabled = os.path.exists(VIDEO_DEVICE)

        if self.camera_enabled:
            try:
                r = subprocess.run(
                    ["fuser", VIDEO_DEVICE],
                    capture_output=True, text=True, timeout=3,
                )
                self.camera_active = bool(r.stdout.strip())
            except Exception:
                self.camera_active = False
        else:
            self.camera_active = False

        self.update_icon()

        if self.camera_enabled:
            state = "使用中 🔴" if self.camera_active else "待机 🟢"
            self.status_action.setText(f"摄像头: {state}")
            self.toggle_action.setText("关闭摄像头")
        else:
            self.status_action.setText("摄像头: 已关闭 ⚫")
            self.toggle_action.setText("开启摄像头")

    def toggle_camera(self):
        if self.camera_enabled:
            subprocess.run(["pkexec", HELPER, "off"], timeout=15)
        else:
            subprocess.run(["pkexec", HELPER, "on"], timeout=15)
        time.sleep(0.8)
        self.check_status()

    def run(self):
        self.app.exec()


if __name__ == "__main__":
    indicator = CameraIndicator()
    indicator.run()
