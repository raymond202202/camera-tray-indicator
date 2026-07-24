# 摄像头托盘指示器 (Camera Tray Indicator)

KDE Plasma 6 系统托盘中的摄像头状态指示器，支持一键开关摄像头。

![绿色](https://img.shields.io/badge/status-stable-brightgreen) ![PyQt6](https://img.shields.io/badge/PyQt-6-blue) ![KDE](https://img.shields.io/badge/KDE-Plasma%206-1d99f3)

## 功能

- 🔌 **系统托盘图标**：在 KDE 任务栏显示实时摄像头状态
- 🟢 **状态可视化**：
  - 🟢 **绿色** — 摄像头待机，未被占用
  - 🔴 **红色** — 摄像头正在被某进程使用
  - ⚫ **灰色** — 摄像头已关闭（电源关闭）
- 🎯 **一键开关**：右键菜单中直接开关摄像头（物理电源级）
- 📡 **实时检测**：每 2 秒检测 `/dev/video0` 存在性 + `fuser` 占用情况

## 适用条件

- **系统**：Linux + KDE Plasma 6（Wayland）
- **硬件**：联想笔记本（ideapad_laptop 驱动，VPC2004 ACPI 设备）
- **依赖**：PyQt6、`fuser`（psmisc 包）、`pkexec`（polkit）

> 该项目依赖联想笔记本特有的 `VPC2004` ACPI 设备的 `camera_power` sysfs 接口实现物理电源级开关。
> 如果你的笔记本不支持此接口，可参考[替代方案](#替代方案)部分。

## 架构

```
camera-tray-indicator.py (PyQt6 托盘程序)
    ├── 每 2 秒检测 /dev/video0 是否存在 + fuser 占用
    ├── 右键菜单：状态显示 / 开关摄像头 / 退出
    └── 开关操作 → pkexec → camera-toggle-helper → camera_power sysfs
```

### 摄像头开关原理

联想笔记本通过 `VPC2004` ACPI 设备在 sysfs 中暴露摄像头电源控制：

```
/sys/devices/pci0000:00/0000:00:14.3/PNP0C09:00/VPC2004:00/camera_power
```

- `0` — 关闭摄像头（`/dev/video*` 设备消失）
- `1` — 开启摄像头

这与 Fn 快捷键是同一套硬件控制机制，比 USB unbind/bind 更可靠。

## 文件清单

| 文件 | 路径 | 用途 |
|------|------|------|
| `camera-tray-indicator.py` | `~/.local/bin/camera-tray-indicator.py` | PyQt6 系统托盘主程序 |
| `camera-toggle-helper` | `/usr/local/bin/camera-toggle-helper` | pkexec 调用的开关脚本 |
| `99-camera-toggle.rules` | `/etc/polkit-1/rules.d/99-camera-toggle.rules` | wheel 组免密授权规则 |
| `com.camera-indicator.camera-toggle.policy` | `/usr/share/polkit-1/actions/com.camera-indicator.camera-toggle.policy` | polkit 动作定义 |
| `camera-tray-indicator.desktop` | `~/.config/autostart/camera-tray-indicator.desktop` | KDE 开机自启 |

## 安装

### 1. 安装依赖

```bash
# Fedora
sudo dnf install python3-pyqt6 psmisc polkit

# 其他发行版
# sudo apt install python3-pyqt6 psmisc policykit-1   # Debian/Ubuntu
# sudo pacman -S python-pyqt6 psmisc polkit            # Arch
```

### 2. 部署文件

```bash
# 主程序
install -Dm755 camera-tray-indicator.py ~/.local/bin/camera-tray-indicator.py

# 开关辅助脚本（需要 root）
sudo install -Dm755 camera-toggle-helper /usr/local/bin/camera-toggle-helper

# polkit 规则
sudo install -Dm644 99-camera-toggle.rules /etc/polkit-1/rules.d/99-camera-toggle.rules

# polkit 动作定义
sudo install -Dm644 com.camera-indicator.camera-toggle.policy \
    /usr/share/polkit-1/actions/com.camera-indicator.camera-toggle.policy

# 开机自启
install -Dm644 camera-tray-indicator.desktop ~/.config/autostart/camera-tray-indicator.desktop
```

### 3. 启动

```bash
~/.local/bin/camera-tray-indicator.py
```

或注销重新登录（KDE 自启会自动加载）。

> **注意**：首次启动时，如果 `camera_power` sysfs 被意外设为 `0`，摄像头会消失。执行以下命令恢复：
> ```bash
> echo 1 | sudo tee /sys/devices/pci0000:00/0000:00:14.3/PNP0C09:00/VPC2004:00/camera_power
> ```

## 隐私与安全

- 开关操作需要 root 权限，通过 `pkexec` + polkit 实现免密
- polkit 规则限制仅 `wheel` 组成员可免密操作
- 程序不收集任何用户数据，不联网

## 卸载

```bash
rm ~/.local/bin/camera-tray-indicator.py
sudo rm /usr/local/bin/camera-toggle-helper
sudo rm /etc/polkit-1/rules.d/99-camera-toggle.rules
sudo rm /usr/share/polkit-1/actions/com.camera-indicator.camera-toggle.policy
rm ~/.config/autostart/camera-tray-indicator.desktop
```

## 替代方案

如果您的笔记本没有 `VPC2004` ACPI 设备或 `camera_power` 接口，以下替代方案可用：

1. **USB unbind/bind**：通过 USB 子系统禁用/启用摄像头设备
   ```bash
   # 先找到摄像头 USB 设备 ID
   lsusb
   # 然后禁用
   echo -n "1-2" | sudo tee /sys/bus/usb/drivers/usb/unbind
   # 启用
   echo -n "1-2" | sudo tee /sys/bus/usb/drivers/usb/bind
   ```

2. **`v4l2-ctl` 软开关**：仅可静音/禁用视频流，不切断电源
   ```bash
   sudo v4l2-ctl -d /dev/video0 --set-ctrl=power_line_frequency=0
   ```

3. **物理遮挡**：用摄像头滑盖或贴纸（最安全，无软件依赖）

## 图标

图标由 PyQt6 的 `QPainter` 动态绘制（摄像头 + 镜头 + 指示灯），无需外部图标文件。

## License

MIT


---

## 📷 Camera Tray Indicator (English)

A KDE Plasma 6 system tray indicator that monitors camera status and provides one-click camera toggle.

**Features:**
- **System Tray Icon** — Real-time camera status in KDE taskbar
- **Status Visualization**: 🟢 Standby / 🔴 In Use / ⚫ Powered Off
- **One-Click Toggle** — Physical power-level camera on/off from right-click menu
- **Real-time Detection** — Checks `/dev/video0` existence + `fuser` occupancy every 2 seconds

**Requirements:** Linux + KDE Plasma 6 (Wayland), Lenovo laptop with VPC2004 ACPI device

**Dependencies:** PyQt6, psmisc (fuser), polkit (pkexec)

---

## 🤖 AI 辅助声明

本项目由 AI 智能体（Hermes Agent by Nous Research）辅助开发。从需求分析、驱动程序适配到 PyQt6 UI 设计与文档撰写均由 AI 在人类指导下完成。人工负责需求提出、代码审查和最终发布。

## 🤖 AI Assistance Declaration

This project was developed with assistance from an AI agent (Hermes Agent by Nous Research). From requirements analysis and driver adaptation to PyQt6 UI design and documentation, all work was done by AI under human guidance. Human contributors were responsible for requirements definition, code review, and final release.
