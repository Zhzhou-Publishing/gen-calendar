import datetime
import os
import argparse
from PIL import Image, ImageDraw, ImageFont
from chinese_calendar import get_holiday_detail, is_workday
from borax.calendars.lunardate import LunarDate

# --- 常量配置 ---
WIDTH, HEIGHT = 3508, 2480  # A4 横版 300 DPI
BG_COLOR = (255, 255, 255)
LINE_COLOR = (200, 200, 200)
TEXT_COLOR = (0, 0, 0)
RED_COLOR = (200, 0, 0)

# 字体路径：请根据系统修改 (Windows: "simhei.ttf", macOS: "/System/Library/Fonts/STHeiti Light.ttc")
FONT_PATH = "simhei.ttf"

def get_calendar_data(year, month):
    """获取当月日历矩阵数据"""
    first_day = datetime.date(year, month, 1)
    # 转换周日为 0，周六为 6
    start_weekday = (first_day.weekday() + 1) % 7 
    
    days = []
    for _ in range(start_weekday):
        days.append(None)
    
    current_day = first_day
    while current_day.month == month:
        days.append(current_day)
        current_day += datetime.timedelta(days=1)
    return days

def draw_calendar(year, month, output_dir):
    """生成日历图片"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    output_file = os.path.join(output_dir, f"calendar_{year}_{month:02d}.png")
    
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)
    
    try:
        title_font = ImageFont.truetype(FONT_PATH, 120)
        week_font = ImageFont.truetype(FONT_PATH, 60)
        day_font = ImageFont.truetype(FONT_PATH, 100)
        lunar_font = ImageFont.truetype(FONT_PATH, 42)
    except OSError:
        print(f"错误：找不到字体文件 {FONT_PATH}，请检查字体路径。")
        return

    # 1. 标题绘制
    draw.text((WIDTH//2, 150), f"{year}年{month}月", fill=TEXT_COLOR, font=title_font, anchor="mm")

    # 2. 表头绘制（周日 ~ 周六）
    week_names = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"]
    margin_x, margin_top = 100, 300
    grid_w = (WIDTH - 2 * margin_x) // 7
    grid_h = (HEIGHT - margin_top - 100) // 6

    for i, name in enumerate(week_names):
        color = RED_COLOR if (i == 0 or i == 6) else TEXT_COLOR
        draw.text((margin_x + i * grid_w + grid_w//2, margin_top), name, fill=color, font=week_font, anchor="mm")

    # 3. 日历主体绘制
    days = get_calendar_data(year, month)
    start_y = margin_top + 60
    
    CHINESE_HOLIDAYS = {
        "New Year's Day": "元旦", "Spring Festival": "春节", "Tomb-sweeping Day": "清明节",
        "Labour Day": "劳动节", "Dragon Boat Festival": "端午节", "Mid-autumn Festival": "中秋节",
        "National Day": "国庆节"
    }

    for idx, date_obj in enumerate(days):
        if date_obj is None: continue
            
        row, col = idx // 7, idx % 7
        x, y = margin_x + col * grid_w, start_y + row * grid_h
        
        # 绘制格子边框
        draw.rectangle([x, y, x + grid_w, y + grid_h], outline=LINE_COLOR, width=2)
        
        # --- 节假日及调休判断 ---
        workday_status = is_workday(date_obj)
        h_info = get_holiday_detail(date_obj)
        is_official = h_info[0]
        holiday_eng_name = h_info[1]

        # 判定标红逻辑：(是周末 或 是法定节假日) 且 不是调休上班日
        is_weekend = (col == 0 or col == 6)
        if (is_weekend or is_official) and not workday_status:
            text_color = RED_COLOR
        else:
            text_color = TEXT_COLOR

        # 判定节日名称显示逻辑（仅第一天）
        display_holiday_name = None
        if is_official and holiday_eng_name:
            yesterday = date_obj - datetime.timedelta(days=1)
            y_info = get_holiday_detail(yesterday)
            if not (y_info[0] is True and y_info[1] == holiday_eng_name):
                display_holiday_name = CHINESE_HOLIDAYS.get(holiday_eng_name, holiday_eng_name)

        # --- 绘制内容 ---
        # 1. 公历数字
        draw.text((x + 30, y + 30), str(date_obj.day), fill=text_color, font=day_font)
        
        # 2. 农历/节日文字
        lunar = LunarDate.from_solar_date(date_obj.year, date_obj.month, date_obj.day)
        
        if display_holiday_name:
            lunar_text = display_holiday_name
        elif lunar.term:
            lunar_text = lunar.term
        elif lunar.day == 1:
            # 修正：通过强制获取月份名称并确保带“月”字
            m_name = lunar.strftime('%M')
            lunar_text = m_name if '月' in m_name else f"{m_name}月"
        else:
            lunar_text = lunar.strftime('%D')
            
        draw.text((x + grid_w - 30, y + 45), lunar_text, fill=text_color, font=lunar_font, anchor="ra")

    img.save(output_file)
    print(f"成功生成台历: {output_file}")

def main():
    parser = argparse.ArgumentParser(description="生成 A4 横版台历图片")
    parser.add_argument("-y", "--year", type=int, help="年份 (如 2026)")
    parser.add_argument("-m", "--month", type=int, help="月份 (1-12)")
    parser.add_argument("-o", "--output-dir", default="output", help="输出目录 (默认: output)")
    
    args = parser.parse_args()

    if (args.year is None) != (args.month is None):
        parser.error("--year (-y) 和 --month (-m) 必须同时提供，或者都不提供。")

    if args.year is None:
        now = datetime.datetime.now()
        year, month = now.year, now.month
    else:
        year, month = args.year, args.month

    draw_calendar(year, month, args.output_dir)

if __name__ == "__main__":
    main()
