"""
酷家乐3D全景效果图存档
- 直接操控 Three.js camera.rotation.y 精确旋转
- 1个初始场景 + N个户型导航点
- 每个场景截取 45°×8 = 360° 全覆盖
"""
import asyncio
import os
import math
import re
import sys
from playwright.async_api import async_playwright
from datetime import datetime

ANGLES = [0, 45, 90, 135, 180, 225, 270, 315]


async def get_viewer(page):
    return await page.evaluate("""
        () => {
            const v = window.sdk_instance?.viewer || window.sdk_instance?.panoCore?.viewer;
            return v ? 'ok' : 'none';
        }
    """)


async def get_room_name(page):
    try:
        el = await page.query_selector('[class*="room-name"], .index-module__room-name-container')
        if el:
            text = (await el.text_content()).strip()
            if text:
                return text
    except:
        pass
    return "未知"


async def get_camera_y(page):
    return await page.evaluate("""
        () => {
            const viewer = window.sdk_instance?.viewer || window.sdk_instance?.panoCore?.viewer;
            return viewer?.camera?.rotation?.y;
        }
    """)


async def rotate_to(page, target_y):
    await page.evaluate("""
        (targetY) => {
            const viewer = window.sdk_instance?.viewer || window.sdk_instance?.panoCore?.viewer;
            const cam = viewer?.camera;
            if (!cam) return;
            cam.rotation.y = targetY;
            cam.updateMatrixWorld();
            if (viewer.view) {
                viewer.view.hlookat = targetY * 180 / Math.PI;
            }
        }
    """, target_y)


async def capture_8_angles(page, prefix, output_dir, timestamp):
    base_y = await get_camera_y(page)
    if base_y is None:
        print("    [WARN] 无camera，跳过")
        return 0

    count = 0
    for angle_deg in ANGLES:
        angle_rad = angle_deg * math.pi / 180
        target_y = (base_y + angle_rad) % (2 * math.pi)
        if target_y > math.pi:
            target_y -= 2 * math.pi

        await rotate_to(page, target_y)
        await asyncio.sleep(0.6)

        safe_prefix = re.sub(r'[<>:"/\\|?*]', '_', prefix)
        fname = f"{safe_prefix}_角度{angle_deg:03d}_{timestamp}.png"
        fpath = os.path.join(output_dir, fname)
        await page.screenshot(path=fpath, full_page=False)
        count += 1

    print(f"      OK {count}张")
    return count


def scan_viewpoints(all_pts):
    """从DOM元素中提取有效视角点（只取DIV且有有效bounding box）"""
    result = []
    for el in all_pts:
        tag = el.evaluate("el => el.tagName")
        if tag != 'DIV':
            continue
        box = el.bounding_box()
        if box and box['width'] > 0 and box['height'] > 0:
            result.append({
                'x': box['x'] + box['width'] / 2,
                'y': box['y'] + box['height'] / 2,
            })
    return result


async def main():
    # ---- 配置区 ----
    URL = "https://pano.kujiale.com/cloud/design/3FO3B6HKJSUW/airoaming?friendid=3FO4G1E04IU1&fromqrcode=true&min=minpic&needmplogin=1"
    OUTPUT_BASE = r"d:\Trea"

    # 支持命令行参数
    if len(sys.argv) >= 2:
        URL = sys.argv[1]
    if len(sys.argv) >= 3:
        OUTPUT_BASE = sys.argv[2]

    # 提取方案ID
    m = re.search(r'/design/(\w+)/', URL)
    design_id = m.group(1) if m else 'unknown'

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_time = datetime.now().strftime("%Y年%m月%d日%H时%M分")
    temp_dir = os.path.join(OUTPUT_BASE, f"_kujiale_capture_{timestamp}")
    os.makedirs(temp_dir, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl',
                  '--ignore-gpu-blocklist', '--no-sandbox', '--window-size=1920,1080']
        )
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36',
        )
        page = await context.new_page()

        print("=" * 60)
        print(f"  酷家乐3D全景截图 - 方案ID: {design_id}")
        print("=" * 60)
        print("打开页面...")
        await page.goto(URL, wait_until='networkidle', timeout=90000)
        print("等待3D场景加载...")
        await asyncio.sleep(25)

        vok = await get_viewer(page)
        print(f"viewer: {vok}")

        # ---- Scene 00: 初始默认场景 ----
        print("\n>>> Scene 00: 初始默认场景")
        room = await get_room_name(page)
        print(f"  房间: {room}")
        total = await capture_8_angles(page, f"scene00_{room}_默认", temp_dir, timestamp)

        # ---- 激活户型导航 ----
        print("\n激活户型导航...")
        menu_buttons = await page.query_selector_all('.mainMenu-button')
        for btn in menu_buttons:
            text = (await btn.text_content()).strip()
            if '户型' in text or '导航' in text:
                class_val = await btn.get_attribute('class') or ''
                if 'highlight' not in class_val:
                    await btn.click()
                    await asyncio.sleep(3)
                break
        await asyncio.sleep(2)

        # ---- 收集视角点 ----
        all_pts = await page.query_selector_all('[class*="floorplan-guider-point"]')
        viewpoints = scan_viewpoints(all_pts)
        print(f"有效视角点: {len(viewpoints)} 个")

        # ---- 识别每个视角点的房间名 ----
        print("\n识别视角点归属...")
        vp_info = []
        for i, vp in enumerate(viewpoints):
            await page.mouse.click(vp['x'], vp['y'])
            await asyncio.sleep(3)
            room = await get_room_name(page)
            vp_info.append({'idx': i + 1, 'room': room, 'x': vp['x'], 'y': vp['y']})
            print(f"  视角点 {i+1}: {room}")

        total_vp = len(vp_info)
        print(f"\n预计: 初始8 + {total_vp}点x8 = {8 + total_vp * 8} 张")

        # ---- 逐一截图 ----
        print("\n" + "=" * 60)
        print("开始截图")
        print("=" * 60)

        for i, vp in enumerate(vp_info):
            prefix = f"scene{(i+1):02d}_{vp['room']}_视角{vp['idx']}"
            print(f"\n  [{i+1}/{total_vp}] {prefix}")

            await page.mouse.click(vp['x'], vp['y'])
            await asyncio.sleep(4)
            actual = await get_room_name(page) or vp['room']
            final_prefix = f"scene{(i+1):02d}_{actual}_视角{vp['idx']}"
            total += await capture_8_angles(page, final_prefix, temp_dir, timestamp)

        await browser.close()

    # ---- 重命名为规范文件夹名 ----
    final_dir = os.path.join(OUTPUT_BASE, f"酷家乐3D全景效果图-方案ID{design_id}-留底时间{folder_time}")
    os.rename(temp_dir, final_dir)

    files = [f for f in os.listdir(final_dir) if f.endswith('.png')]
    total_size = sum(os.path.getsize(os.path.join(final_dir, f)) for f in files)

    print(f"\n{'=' * 60}")
    print(f"  完成！")
    print(f"  文件夹: {os.path.basename(final_dir)}")
    print(f"  场景数: {total_vp + 1}")
    print(f"  截图数: {len(files)} 张")
    print(f"  总大小: {total_size / 1024 / 1024:.1f} MB")
    print(f"{'=' * 60}")


if __name__ == '__main__':
    asyncio.run(main())
