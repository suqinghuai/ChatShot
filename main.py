import pyautogui
import time
import os
import sys
import ctypes
from ctypes import wintypes
from datetime import datetime
import configparser
import keyboard
from colorama import init, Fore, Back, Style

# 初始化colorama
init(autoreset=True)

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


class ColorPrinter:
    """彩色输出工具类"""
    
    @staticmethod
    def title(text):
        """标题 - 蓝色加粗"""
        print(f"{Fore.BLUE}{Style.BRIGHT}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def header(text):
        """标题栏 - 青色"""
        print(f"{Fore.CYAN}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def section(text):
        """章节标题 - 黄色"""
        print(f"{Fore.YELLOW}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def info(text):
        """信息 - 绿色"""
        print(f"{Fore.GREEN}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def warning(text):
        """警告 - 黄色"""
        print(f"{Fore.YELLOW}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def error(text):
        """错误 - 红色"""
        print(f"{Fore.RED}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def success(text):
        """成功 - 绿色加粗"""
        print(f"{Fore.GREEN}{Style.BRIGHT}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def tip(text):
        """提示 - 青色"""
        print(f"{Fore.CYAN}{text}{Style.RESET_ALL}")
    
    @staticmethod
    def separator(length=60):
        """分隔线 - 蓝色"""
        print(f"{Fore.BLUE}{'=' * length}{Style.RESET_ALL}")
    
    @staticmethod
    def print(text):
        """普通输出"""
        print(text)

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
    ColorPrinter.separator(70)
    ColorPrinter.title("设置截图区域")
    ColorPrinter.separator(70)
    
    # 获取左上角坐标
    ColorPrinter.info("\n请将鼠标移动到截图区域的【左上角】，然后按【空格键】确认...")
    ColorPrinter.tip("（提示：可以使用鼠标点击目标位置）")
    while True:
        current_pos = get_mouse_position()
        print(f"\r{Fore.CYAN}当前鼠标位置: {current_pos}{Style.RESET_ALL}", end="", flush=True)
        time.sleep(0.05)
        
        # 检测空格键
        if keyboard.is_pressed('space'):
            top_left = current_pos
            ColorPrinter.success(f"\n✓ 左上角坐标已设置: {top_left}")
            break
    
    time.sleep(0.5)
    
    # 获取右下角坐标
    ColorPrinter.info("\n请将鼠标移动到截图区域的【右下角】，然后按【空格键】确认...")
    ColorPrinter.tip("（提示：可以使用鼠标点击目标位置）")
    while True:
        current_pos = get_mouse_position()
        print(f"\r{Fore.CYAN}当前鼠标位置: {current_pos}{Style.RESET_ALL}", end="", flush=True)
        time.sleep(0.05)
        
        # 检测空格键
        if keyboard.is_pressed('space'):
            bottom_right = current_pos
            ColorPrinter.success(f"\n✓ 右下角坐标已设置: {bottom_right}")
            break
    
    # 验证坐标
    if bottom_right[0] <= top_left[0] or bottom_right[1] <= top_left[1]:
        ColorPrinter.error("\n✗ 坐标设置错误：右下角坐标必须大于左上角坐标！")
        return None, None
    
    # 更新配置文件
    config["Settings"]["截图区域（左上）"] = str(top_left)
    config["Settings"]["截图区域（右下）"] = str(bottom_right)
    
    with open(config_path, 'w', encoding='utf-8') as f:
        config.write(f)
    
    ColorPrinter.success(f"\n✓ 坐标配置已更新到 config.ini")
    ColorPrinter.print(f"  左上角: {Fore.CYAN}{top_left}{Style.RESET_ALL}")
    ColorPrinter.print(f"  右下角: {Fore.CYAN}{bottom_right}{Style.RESET_ALL}")
    
    return top_left, bottom_right


def scroll_and_screenshot():
    screenshot_count = 0
    while loop_count == -1 or screenshot_count < loop_count:
        # 模拟鼠标滚动（真正的像素级滚动）
        ColorPrinter.info(f"正在滚动屏幕，滚动距离: {scroll_distance} 单位...")
        
        try:
            scroll_by_pixels(scroll_distance)
            ColorPrinter.success(f"✓ 滚动执行成功")
        except Exception as e:
            ColorPrinter.error(f"✗ 滚动失败: {e}")
        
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

        ColorPrinter.success(f"截图已保存: {filepath}")

        # 增加序号
        screenshot_count += 1

        # 等待一段时间，避免过快循环
        time.sleep(time_interval)
    
    return screenshot_count

def show_beginner_guide():
    """显示面向电脑小白的使用说明"""
    ColorPrinter.separator(70)
    ColorPrinter.title("欢迎使用 语迹 (ChatShot) - 聊天记录自动保存工具")
    ColorPrinter.separator(70)
    
    ColorPrinter.section("\n【这个工具是做什么的？】")
    ColorPrinter.print("  → 自动帮您保存聊天记录，不用手动截图")
    ColorPrinter.print("  → 适合保存微信、QQ等聊天软件的记录")
    ColorPrinter.print("  → 保存的图片可以整理成PDF文档")
    
    ColorPrinter.section("\n【如何使用？】")
    ColorPrinter.print("  1️⃣  先打开您要保存的聊天窗口")
    ColorPrinter.print("  2️⃣  按照提示设置截图区域（选择要保存的区域）")
    ColorPrinter.print("  3️⃣  确认后程序会自动滚动并截图")
    ColorPrinter.print("  4️⃣  想要停止时，按 Ctrl + C 键")
    ColorPrinter.print("  5️⃣  可以通过调整config文件中滚动距离参数来改变每次滚动的幅度")
    
    ColorPrinter.warning("\n【注意事项】")
    ColorPrinter.print("  ⚠️  程序运行期间，不要切换到其他窗口")
    ColorPrinter.print("  ⚠️  请确保聊天窗口在屏幕上可见")
    ColorPrinter.print("  ⚠️  保存的图片会存放在程序所在文件夹中")
    
    ColorPrinter.tip("\n【温馨提示】")
    ColorPrinter.print("  💡 第一次使用建议先测试一下效果")
    ColorPrinter.print("  💡 可以调整滚动距离和截图区域")
    ColorPrinter.print("  💡 保存的图片可以用来制作聊天记录文档")
    ColorPrinter.print("  💡 开发者联系方式（微信）：dawn10370108")
    
    ColorPrinter.separator(70)
    ColorPrinter.info("请仔细阅读以上说明，5秒后自动继续...")
    ColorPrinter.separator(70)
    
    # 强制等待5秒，让用户有时间阅读说明
    for i in range(5, 0, -1):
        print(f"\r{Fore.YELLOW}倒计时: {i} 秒...{Style.RESET_ALL}", end="", flush=True)
        time.sleep(1)
    
    print(f"\r{Fore.GREEN}倒计时: 0 秒...{Style.RESET_ALL}        ", end="", flush=True)
    ColorPrinter.success("\n✓ 说明阅读完成，继续运行程序...\n")


if __name__ == "__main__":
    # 显示使用说明
    show_beginner_guide()
    
    ColorPrinter.separator(70)
    ColorPrinter.title("语迹 (ChatShot) - 聊天记录自动保存工具")
    ColorPrinter.separator(70)
    
    # 显示当前配置
    ColorPrinter.section("\n当前配置信息:")
    ColorPrinter.print(f"  滚动距离: {Fore.CYAN}{scroll_distance}{Style.RESET_ALL}")
    ColorPrinter.print(f"  截图区域: {Fore.CYAN}{screenshot_area_top_left}{Style.RESET_ALL} 到 {Fore.CYAN}{screenshot_area_bottom_right}{Style.RESET_ALL}")
    ColorPrinter.print(f"  保存路径: {Fore.CYAN}{output_dir}{Style.RESET_ALL}")
    ColorPrinter.print(f"  间隔时间: {Fore.CYAN}{time_interval}{Style.RESET_ALL}秒")
    ColorPrinter.print(f"  循环次数: {Fore.CYAN}{loop_count if loop_count != -1 else '无限循环'}{Style.RESET_ALL}")
    
    # 询问用户是否使用当前配置或重新设置坐标
    ColorPrinter.separator(70)
    ColorPrinter.title("请选择坐标配置方式:")
    ColorPrinter.separator(70)
    ColorPrinter.print("1. 使用当前配置（直接使用 config.ini 中的坐标）")
    ColorPrinter.print("2. 重新设置坐标（通过点击屏幕设置新的截图区域）")
    ColorPrinter.separator(70)
    
    choice = input(f"\n{Fore.YELLOW}请输入选项 (1 或 2): {Style.RESET_ALL}").strip()
    
    if choice == "2":
        ColorPrinter.info("\n正在进入坐标设置模式...")
        new_top_left, new_bottom_right = set_screenshot_area()
        
        if new_top_left is not None and new_bottom_right is not None:
            screenshot_area_top_left = new_top_left
            screenshot_area_bottom_right = new_bottom_right
            ColorPrinter.success("\n✓ 新坐标已应用！")
        else:
            ColorPrinter.error("\n✗ 坐标设置失败，将使用原有配置")
    elif choice == "1":
        ColorPrinter.success("\n✓ 使用当前配置")
    else:
        ColorPrinter.warning("\n✗ 无效选项，将使用当前配置")
    
    ColorPrinter.separator(70)
    ColorPrinter.section("最终配置信息:")
    ColorPrinter.print(f"  滚动距离: {Fore.CYAN}{scroll_distance}{Style.RESET_ALL}")
    ColorPrinter.print(f"  截图区域: {Fore.CYAN}{screenshot_area_top_left}{Style.RESET_ALL} 到 {Fore.CYAN}{screenshot_area_bottom_right}{Style.RESET_ALL}")
    ColorPrinter.print(f"  保存路径: {Fore.CYAN}{output_dir}{Style.RESET_ALL}")
    ColorPrinter.print(f"  间隔时间: {Fore.CYAN}{time_interval}{Style.RESET_ALL}秒")
    ColorPrinter.print(f"  循环次数: {Fore.CYAN}{loop_count if loop_count != -1 else '无限循环'}{Style.RESET_ALL}")
    ColorPrinter.separator(70)
    ColorPrinter.warning("\n请确保目标聊天窗口已打开并处于活动状态！")
    ColorPrinter.info("3秒后开始运行...\n")
    
    # 给用户3秒时间切换到目标窗口
    time.sleep(3)
    
    try:
        total_screenshots = scroll_and_screenshot()
        if loop_count != -1:
            ColorPrinter.success(f"\n截图完成！共保存了 {total_screenshots} 张截图。")
            ColorPrinter.info("按任意键退出...")
            input()
    except KeyboardInterrupt:
        ColorPrinter.warning("\n程序已停止。")
        ColorPrinter.info("按任意键退出...")
        input()
    except Exception as e:
        ColorPrinter.error(f"\n程序运行出错: {e}")
        ColorPrinter.info("按任意键退出...")
        input()