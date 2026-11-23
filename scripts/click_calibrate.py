#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
click_calibrate.py —— 鼠标 / 坐标 / DPI 校准工具

用途：让"能操作电脑的 AI"在动手点任何东西之前，先确认自己的坐标系统是准的。

用法：
    python click_calibrate.py            # 体检 + 截图 + 校准点击测试
    python click_calibrate.py --shot a.png   # 只截图，不点击
    python click_calibrate.py --no-click     # 不做点击测试

依赖：pip install pyautogui pillow
输出：屏幕真实分辨率、DPI 缩放、截图尺寸、截图→屏幕换算比例、点击偏差。
"""

import sys
import os
import argparse

def dpi_aware():
    """Windows 下开启 DPI 感知，否则截图像素和屏幕坐标会不一致。"""
    if sys.platform != "win32":
        return None
    import ctypes
    try:
        # 2 = PROCESS_PER_MONITOR_DPI_AWARE
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return "per-monitor-v2"
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
            return "system-aware"
        except Exception:
            return "failed"


def get_system_scale():
    """读取 Windows 显示缩放比例（100% -> 1.0）"""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        user32 = ctypes.windll.user32
        dc = user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)  # LOGPIXELSX
        user32.ReleaseDC(0, dc)
        return round(dpi / 96.0, 3)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="calibrate.png", help="截图输出文件名")
    ap.add_argument("--no-click", action="store_true", help="跳过点击测试")
    args = ap.parse_args()

    mode = dpi_aware()
    try:
        import pyautogui
    except ImportError:
        print("[FAIL] 没装 pyautogui。先执行：")
        print("       pip install pyautogui pillow")
        return 2

    pyautogui.FAILSAFE = True   # 鼠标撞左上角就抛异常，防止失控
    pyautogui.PAUSE = 0.2

    w, h = pyautogui.size()
    scale = get_system_scale()
    print("=" * 56)
    print("屏幕真实分辨率 : %d x %d" % (w, h))
    print("DPI 感知模式   : %s" % (mode or "非 Windows，跳过"))
    print("系统显示缩放   : %s" % (("%s (%d%%)" % (scale, round(scale * 100))) if scale else "未知"))
    print("=" * 56)

    shot_path = os.path.abspath(args.shot)
    img = pyautogui.screenshot(shot_path)
    iw, ih = img.size
    rx, ry = w / float(iw), h / float(ih)
    print("截图文件       : %s" % shot_path)
    print("截图尺寸       : %d x %d" % (iw, ih))
    print("换算比例       : x * %.4f , y * %.4f" % (rx, ry))
    if abs(rx - 1.0) > 0.01:
        print("!! 截图与屏幕不等比：所有从截图量来的坐标都必须乘以上面的比例再点击")
    else:
        print("OK 截图与屏幕 1:1，坐标可直接使用")

    if args.no_click:
        print("\n[SKIP] 按要求跳过点击测试")
        return 0

    # 点击测试：移到 (100,100) 后回读真实位置
    print("\n开始点击测试：鼠标将移动到 (100, 100)，请勿移动鼠标 …")
    pyautogui.moveTo(100, 100, duration=0.4)
    actual = pyautogui.position()
    dx, dy = actual.x - 100, actual.y - 100
    print("目标坐标       : (100, 100)")
    print("实际到达       : (%d, %d)" % (actual.x, actual.y))
    print("偏差           : (%+d, %+d)" % (dx, dy))
    if abs(dx) <= 2 and abs(dy) <= 2:
        print("结论           : PASS —— 坐标系统可用，可以开始执行安装流程")
        rc = 0
    elif abs(dx) < 50 and abs(dy) < 50:
        print("结论           : WARN —— 有轻微偏差，落在 2~50px，尽量点元素中心而不是边缘")
        rc = 0
    else:
        print("结论           : FAIL —— 偏差过大。检查：多显示器 / 截图比例 / DPI 感知是否开启")
        rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
