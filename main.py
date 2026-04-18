import pyautogui
import time
import os
import sys
import ctypes
from ctypes import wintypes
from datetime import datetime
import configparser
import keyboard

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


class Point:
    """简单的点类，用于表示坐标"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
    
    def __iter__(self):
        return iter((self.x, self.y))
    
    def __repr__(self):
        return f"Point(x={self.x}, y={self.y})"
    
    def __getitem__(self, index):
        if index == 0:
            return self.x
        elif index == 1:
            return self.y
        else:
            raise IndexError("Point index out of range")
    
    def to_tuple(self):
        return (self.x, self.y)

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

def parse_coordinate(coord_str):
    """解析坐标字符串，支持 (x, y) 和 Point(x=..., y=...) 格式"""
    coord_str = coord_str.strip()
    
    try:
        # 尝试直接eval（适用于 (x, y) 格式）
        return eval(coord_str)
    except NameError:
        # 如果是 Point(x=..., y=...) 格式，手动解析
        import re
        match = re.match(r'Point\s*\(\s*x\s*=\s*(\d+)\s*,\s*y\s*=\s*(\d+)\s*\)', coord_str)
        if match:
            x = int(match.group(1))
            y = int(match.group(2))
            return Point(x, y)
        else:
            raise ValueError(f"无法解析坐标格式: {coord_str}")


# 获取配置
scroll_distance = int(config["Settings"].get("滚动距离", -500))
screenshot_area_top_left = parse_coordinate(config["Settings"].get("截图区域（左上）", "(0, 0)"))
screenshot_area_bottom_right = parse_coordinate(config["Settings"].get("截图区域（右下）", "(1920, 1080)"))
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

def get_mouse_position():
    """获取当前鼠标位置"""
    return pyautogui.position()


def set_screenshot_area():
    """通过点击设置截图区域"""
    print("\n" + "=" * 50)
    print("设置截图区域")
    print("=" * 50)
    
    # 获取左上角坐标
    print("\n请将鼠标移动到截图区域的【左上角】，然后按【空格键】确认...")
    print("（提示：可以使用鼠标点击目标位置）")
    while True:
        current_pos = get_mouse_position()
        print(f"\r当前鼠标位置: {current_pos}", end="", flush=True)
        time.sleep(0.05)
        
        # 检测空格键
        if keyboard.is_pressed('space'):
            top_left = current_pos
            print(f"\n✓ 左上角坐标已设置: {top_left}")
            break
    
    time.sleep(0.5)
    
    # 获取右下角坐标
    print("\n请将鼠标移动到截图区域的【右下角】，然后按【空格键】确认...")
    print("（提示：可以使用鼠标点击目标位置）")
    while True:
        current_pos = get_mouse_position()
        print(f"\r当前鼠标位置: {current_pos}", end="", flush=True)
        time.sleep(0.05)
        
        # 检测空格键
        if keyboard.is_pressed('space'):
            bottom_right = current_pos
            print(f"\n✓ 右下角坐标已设置: {bottom_right}")
            break
    
    # 验证坐标
    if bottom_right[0] <= top_left[0] or bottom_right[1] <= top_left[1]:
        print("\n✗ 坐标设置错误：右下角坐标必须大于左上角坐标！")
        return None, None
    
    # 更新配置文件
    config["Settings"]["截图区域（左上）"] = str(top_left)
    config["Settings"]["截图区域（右下）"] = str(bottom_right)
    
    with open(config_path, 'w', encoding='utf-8') as f:
        config.write(f)
    
    print(f"\n✓ 坐标配置已更新到 config.ini")
    print(f"  左上角: {top_left}")
    print(f"  右下角: {bottom_right}")
    
    return top_left, bottom_right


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

def show_beginner_guide():
    """显示面向电脑小白的使用说明"""
    print("\n" + "=" * 60)
    print("欢迎使用 语迹 (ChatShot) - 聊天记录自动保存工具")
    print("=" * 60)
    print("\n【这个工具是做什么的？】")
    print("  → 自动帮您保存聊天记录，不用手动截图")
    print("  → 适合保存微信、QQ等聊天软件的记录")
    print("  → 保存的图片可以整理成PDF文档")
    
    print("\n【如何使用？】")
    print("  1️⃣  先打开您要保存的聊天窗口")
    print("  2️⃣  按照提示设置截图区域（选择要保存的区域）")
    print("  3️⃣  确认后程序会自动滚动并截图")
    print("  4️⃣  想要停止时，按 Ctrl + C 键")
    print("  4️⃣  可以通过调整config文件中滚动距离参数来改变每次滚动的幅度")
    
    print("\n【注意事项】")
    print("  ⚠️  程序运行期间，不要切换到其他窗口")
    print("  ⚠️  请确保聊天窗口在屏幕上可见")
    print("  ⚠️  保存的图片会存放在程序所在文件夹中")
    
    print("\n【温馨提示】")
    print("  💡 第一次使用建议先测试一下效果")
    print("  💡 可以调整滚动距离和截图区域")
    print("  💡 保存的图片可以用来制作聊天记录文档")
    
    print("\n" + "=" * 60)
    print("请仔细阅读以上说明，5秒后自动继续...")
    print("=" * 60)
    
    # 强制等待5秒，让用户有时间阅读说明
    for i in range(5, 0, -1):
        print(f"\r倒计时: {i} 秒...", end="", flush=True)
        time.sleep(1)
    
    print("\r倒计时: 0 秒...        ", end="", flush=True)
    print("\n✓ 说明阅读完成，继续运行程序...\n")


if __name__ == "__main__":
    # 显示使用说明
    show_beginner_guide()
    
    print("=" * 50)
    print("语迹 (ChatShot) - 聊天记录自动保存工具")
    print("=" * 50)
    
    # 显示当前配置
    print(f"\n当前配置信息:")
    print(f"  滚动距离: {scroll_distance}")
    print(f"  截图区域: {screenshot_area_top_left} 到 {screenshot_area_bottom_right}")
    print(f"  保存路径: {output_dir}")
    print(f"  间隔时间: {time_interval}秒")
    print(f"  循环次数: {loop_count if loop_count != -1 else '无限循环'}")
    
    # 询问用户是否使用当前配置或重新设置坐标
    print("\n" + "=" * 50)
    print("请选择坐标配置方式:")
    print("=" * 50)
    print("1. 使用当前配置（直接使用 config.ini 中的坐标）")
    print("2. 重新设置坐标（通过点击屏幕设置新的截图区域）")
    print("=" * 50)
    
    choice = input("\n请输入选项 (1 或 2): ").strip()
    
    if choice == "2":
        print("\n正在进入坐标设置模式...")
        new_top_left, new_bottom_right = set_screenshot_area()
        
        if new_top_left is not None and new_bottom_right is not None:
            screenshot_area_top_left = new_top_left
            screenshot_area_bottom_right = new_bottom_right
            print("\n✓ 新坐标已应用！")
        else:
            print("\n✗ 坐标设置失败，将使用原有配置")
    elif choice == "1":
        print("\n✓ 使用当前配置")
    else:
        print("\n✗ 无效选项，将使用当前配置")
    
    print("\n" + "=" * 50)
    print("最终配置信息:")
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