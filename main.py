import pyautogui
import time
import os
import sys
import ctypes
from ctypes import wintypes
from datetime import datetime
import configparser

# Windows API 常量
user32 = ctypes.WinDLL("user32", use_last_error=True)
INPUT_MOUSE = 0
MOUSEEVENTF_WHEEL = 0x0800
WHEEL_DELTA = 120  # Windows 标准滚轮单位


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("mi", MOUSEINPUT)
    ]

# 获取脚本所在目录（打包后为 exe 所在目录）
if getattr(sys, 'frozen', False):
    # 打包后的 exe 环境
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # 开发环境
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 读取配置文件
config = configparser.ConfigParser()
config_path = os.path.join(BASE_DIR, "config.ini")
config.read(config_path, encoding="utf-8")

# 获取配置
scroll_distance = int(config["Settings"].get("滚动距离", -500))
screenshot_area_top_left = eval(config["Settings"].get("截图区域（左上）", "(0, 0)"))
screenshot_area_bottom_right = eval(config["Settings"].get("截图区域（右下）", "(1920, 1080)"))
output_dir = os.path.join(BASE_DIR, config["Settings"].get("截图保存路径", "聊天记录保存"))
time_interval = float(config["Settings"].get("间隔时间", 2))
loop_count = int(config["Settings"].get("循环次数", -1))  # -1 表示无限循环

# 创建保存截图的目录
os.makedirs(output_dir, exist_ok=True)

def scroll_wheel(delta):
    """
    使用 Windows API 滚动鼠标滚轮
    delta: 正数向上，负数向下
    数值越大滚动越多，例如 1200 会滚很多
    """
    mi = MOUSEINPUT(
        dx=0,
        dy=0,
        mouseData=delta,
        dwFlags=MOUSEEVENTF_WHEEL,
        time=0,
        dwExtraInfo=None
    )
    inp = INPUT(type=INPUT_MOUSE, mi=mi)
    user32.SendInput(
        1,
        ctypes.byref(inp),
        ctypes.sizeof(inp)
    )


def scroll_by_pixels(pixels):
    """
    模拟滚动指定"像素级"幅度
    pixels 越大滚越多
    """
    step = 120  # 每一步滚动量
    times = abs(pixels) // 5  # 滚动次数，控制总距离
    direction = 1 if pixels > 0 else -1

    for _ in range(times):
        scroll_wheel(step * direction)
        time.sleep(0.002)

def scroll_and_screenshot():
    screenshot_count = 0
    while loop_count == -1 or screenshot_count < loop_count:
        # 模拟鼠标滚动（真正的像素级滚动）
        print(f"正在滚动屏幕，滚动距离: {scroll_distance} 单位...")
        
        try:
            scroll_by_pixels(scroll_distance)
            print(f"✓ 滚动执行成功")
        except Exception as e:
            print(f"✗ 滚动失败: {e}")
        
        # 添加短暂延迟，确保滚动生效
        time.sleep(0.1)

        # 生成文件名，格式为 时间_序号.png
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{screenshot_count}.png"
        filepath = os.path.join(output_dir, filename)

        # 截图并保存
        screenshot = pyautogui.screenshot(region=(
            screenshot_area_top_left[0],
            screenshot_area_top_left[1],
            screenshot_area_bottom_right[0] - screenshot_area_top_left[0],
            screenshot_area_bottom_right[1] - screenshot_area_top_left[1]
        ))
        screenshot.save(filepath)

        print(f"截图已保存: {filepath}")

        # 增加序号
        screenshot_count += 1

        # 等待一段时间，避免过快循环
        time.sleep(time_interval)
    
    return screenshot_count

if __name__ == "__main__":
    print("=" * 50)
    print("语迹 (ChatShot) - 聊天记录自动保存工具")
    print("=" * 50)
    print(f"配置信息:")
    print(f"  滚动距离: {scroll_distance}")
    print(f"  截图区域: {screenshot_area_top_left} 到 {screenshot_area_bottom_right}")
    print(f"  保存路径: {output_dir}")
    print(f"  间隔时间: {time_interval}秒")
    print(f"  循环次数: {loop_count if loop_count != -1 else '无限循环'}")
    print("=" * 50)
    print("\n请确保目标聊天窗口已打开并处于活动状态！")
    print("3秒后开始运行...\n")
    
    # 给用户3秒时间切换到目标窗口
    time.sleep(3)
    
    try:
        total_screenshots = scroll_and_screenshot()
        if loop_count != -1:
            print(f"\n截图完成！共保存了 {total_screenshots} 张截图。")
            print("按任意键退出...")
            input()
    except KeyboardInterrupt:
        print("\n程序已停止。")
        print("按任意键退出...")
        input()
    except Exception as e:
        print(f"\n程序运行出错: {e}")
        print("按任意键退出...")
        input()