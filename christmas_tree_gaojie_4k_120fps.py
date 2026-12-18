# -*- coding: utf-8 -*-
"""
高婕天天开心 · 4K 粉色星河粒子圣诞树
------------------------------------------------
功能：
1) 4K（3840x2160）内部渲染，可缩放显示在普通显示器上
2) 120 FPS 目标帧率（受电脑性能、显卡、显示器刷新率影响）
3) 粉色、玫瑰金、珍珠白三色粒子
4) 底部星河旋涡，粒子逐圈向上汇聚成螺旋圣诞树
5) 粒子拖尾、动态光晕、升起渐变
6) 左侧文字“高婕天天开心”缓缓亮起

安装：
    python -m pip install pygame

运行：
    python christmas_tree_gaojie_4k_120fps.py

快捷键：
    ESC：退出
    SPACE：重新播放升起动画
    F：切换全屏 / 窗口

说明：
4K内部渲染 + 120 FPS 对电脑要求很高。默认采用4K内部画布，
再缩放到窗口预览。若帧率偏低，按 2 切换性能模式。
"""

import math
import random
import sys
import pygame

# ---------------------- 可调整参数 ----------------------
WINDOW_W, WINDOW_H = 1600, 900
RENDER_W, RENDER_H = 3840, 2160   # 真正的4K内部渲染尺寸
TARGET_FPS = 120                 # 目标帧率，不保证所有电脑达到
RISE_SECONDS = 9.0               # 粒子从底部升到树顶的时间
TREE_PARTICLES = 5200
DUST_PARTICLES = 2600
GROUND_PARTICLES = 5200
TRAIL_LENGTH = 5                 # 粒子拖尾长度
SHOW_FPS = True
# -------------------------------------------------------

pygame.init()
pygame.font.init()

screen = pygame.display.set_mode((WINDOW_W, WINDOW_H), pygame.RESIZABLE)
pygame.display.set_caption("高婕天天开心 · 4K Pink Galaxy Christmas Tree")
clock = pygame.time.Clock()

# 使用固定种子，让每次播放的粒子布局保持一致
random.seed(20261218)

def load_chinese_font(size, bold=False):
    """直接尝试常见字体文件，避免 pygame.match_font 在部分 Windows 环境报错。"""
    candidates = []
    if sys.platform.startswith("win"):
        candidates = [
            r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\simkai.ttf",
        ]
    elif sys.platform == "darwin":
        candidates = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
        ]
    else:
        candidates = [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold
            else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        ]
    for path in candidates:
        try:
            return pygame.font.Font(path, size)
        except (OSError, TypeError):
            pass
    return pygame.font.Font(None, size)

font_cn = load_chinese_font(max(28, RENDER_W // 78), True)
font_sub = load_chinese_font(max(18, RENDER_W // 130), False)

# 4K逻辑画布。性能模式切换到2K内部画布。
canvas = pygame.Surface((RENDER_W, RENDER_H)).convert()
glow_surface = pygame.Surface((RENDER_W, RENDER_H), pygame.SRCALPHA)
trail_surface = pygame.Surface((RENDER_W, RENDER_H), pygame.SRCALPHA)

CX = int(RENDER_W * 0.62)
GROUND_Y = int(RENDER_H * 0.865)
TREE_H = int(RENDER_H * 0.55)
TREE_BASE_RADIUS = int(RENDER_W * 0.105)
GROUND_RADIUS = int(RENDER_W * 0.245)

PINK = (255, 105, 190)
ROSE_GOLD = (232, 165, 145)
PEARL = (255, 242, 250)
LAVENDER = (205, 165, 255)

def lerp(a, b, t):
    return a + (b - a) * t

def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)

def mix_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))

def particle_color(kind, pulse=1.0):
    if kind == 0:
        base = PINK
    elif kind == 1:
        base = ROSE_GOLD
    else:
        base = PEARL
    return tuple(max(0, min(255, int(v * pulse))) for v in base)

# 星点背景
stars = []
for _ in range(900):
    stars.append((
        random.randrange(RENDER_W),
        random.randrange(RENDER_H),
        random.choice([1, 1, 1, 2, 2, 3]),
        random.random() * math.tau,
        random.uniform(0.5, 2.5)
    ))

# 地面粒子旋涡
ground = []
for _ in range(GROUND_PARTICLES):
    a = random.random() * math.tau
    r = random.random() ** 0.62 * GROUND_RADIUS
    ground.append((
        a, r, random.uniform(1.0, 3.3),
        random.random(), random.random() * math.tau,
        random.choice([0, 0, 1, 2])
    ))

# 树体螺旋粒子：底部宽、顶部尖
tree = []
for _ in range(TREE_PARTICLES):
    h = random.random()
    a = h * 8.2 * math.tau + random.uniform(-0.16, 0.16)
    r = TREE_BASE_RADIUS * (1.0 - h) ** 0.78
    r += random.gauss(0, RENDER_W * 0.0015)
    tree.append((
        h, a, max(2.0, r),
        random.uniform(1.2, 4.0),
        random.random(), random.random() * math.tau,
        random.choice([0, 0, 1, 1, 2, 2, 2])
    ))

# 树体内部漂浮星尘
dust = []
for _ in range(DUST_PARTICLES):
    h = random.random()
    max_r = TREE_BASE_RADIUS * (1.0 - h) ** 0.78
    a = random.random() * math.tau
    r = math.sqrt(random.random()) * max_r
    dust.append((
        h, a, r,
        random.uniform(0.8, 2.8),
        random.random(), random.random() * math.tau,
        random.choice([0, 1, 2])
    ))

# 预计算螺旋光带路径高度参数
def draw_glow_dot(surface, x, y, radius, color, strength=1.0):
    """分层叠加的软光晕。"""
    x, y = int(x), int(y)
    if x < -50 or y < -50 or x >= RENDER_W + 50 or y >= RENDER_H + 50:
        return
    for factor, alpha in ((3.4, 18), (2.2, 30), (1.35, 52)):
        rr = max(1, int(radius * factor))
        aa = max(0, min(255, int(alpha * strength)))
        pygame.draw.circle(surface, (*color, aa), (x, y), rr)
    pygame.draw.circle(surface, (*color, 235), (x, y), max(1, int(radius)))

def draw_background(t):
    # 深蓝紫渐变底色
    for y in range(0, RENDER_H, 8):
        k = y / RENDER_H
        col = (int(8 + 10*k), int(5 + 2*k), int(23 + 25*k))
        pygame.draw.rect(canvas, col, (0, y, RENDER_W, 8))

    # 星空轻微闪烁
    for x, y, r, phase, speed in stars:
        pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t*speed + phase))
        c = int(85 + 165*pulse)
        color = (c, int(c*0.78), min(255, c+12))
        pygame.draw.circle(canvas, color, (x, y), r)

def draw_ground_vortex(t):
    glow_surface.fill((0, 0, 0, 0))

    # 地面椭圆旋涡：粒子从外圈向中心缓慢旋转
    for a, r, size, bright, phase, kind in ground:
        angle = a + t*(0.22 + 0.15*bright) + r*0.0009
        # 缓慢内外呼吸
        rr = r * (0.94 + 0.06*math.sin(t*0.8 + phase))
        x = CX + math.cos(angle)*rr
        y = GROUND_Y + math.sin(angle)*rr*0.22
        pulse = 0.45 + 0.55*(0.5 + 0.5*math.sin(t*2.2 + phase))
        color = particle_color(kind, 0.78 + 0.22*pulse)
        draw_glow_dot(glow_surface, x, y, size*(0.65+0.45*pulse),
                      color, 0.30 + 0.65*bright)

    canvas.blit(glow_surface, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

    # 地面环形光轨
    rings = pygame.Surface((RENDER_W, RENDER_H), pygame.SRCALPHA)
    for ring in range(7):
        points = []
        for i in range(280):
            a = i / 279 * math.tau
            r = (90 + ring*54) + 10*math.sin(a*4 + t*1.4 + ring)
            x = CX + math.cos(a + t*0.12)*r
            y = GROUND_Y + math.sin(a + t*0.12)*r*0.22
            points.append((int(x), int(y)))
        pygame.draw.lines(rings, (255, 165, 220, 34 + ring*3), True, points, 3)
    canvas.blit(rings, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

def draw_rising_tree(t):
    # 逐圈生长：先出现底部，随后螺旋逐渐向树顶延伸
    p = min(1.0, max(0.0, t / RISE_SECONDS))
    reveal = smoothstep(p)

    glow_surface.fill((0, 0, 0, 0))
    trail_surface.fill((0, 0, 0, 0))

    # 主螺旋光带：沿高度逐渐绘制
    for strand in range(2):
        points = []
        steps = max(2, int(1500 * reveal))
        for i in range(steps):
            h = (i / 1499) * reveal
            angle = h * 8.2 * math.tau + strand*math.pi - t*0.35
            radius = TREE_BASE_RADIUS * (1-h)**0.78
            x = CX + math.cos(angle)*radius
            y = GROUND_Y - h*TREE_H
            points.append((int(x), int(y)))
        if len(points) > 1:
            pygame.draw.lines(glow_surface, (255, 120, 195, 95), False, points, 12)
            pygame.draw.lines(glow_surface, (255, 215, 240, 190), False, points, 4)

    # 树体粒子及拖尾
    for h, a, r, size, bright, phase, kind in tree:
        if h > reveal:
            continue
        angle = a - t*0.35
        x = CX + math.cos(angle)*r
        y = GROUND_Y - h*TREE_H

        pulse = 0.42 + 0.58*(0.5 + 0.5*math.sin(t*3.0 + phase))
        # 升起前沿的渐变亮度
        front_distance = reveal - h
        front_glow = math.exp(-front_distance * 22.0)
        strength = min(1.0, 0.28 + 0.72*bright + 0.35*front_glow)
        color = particle_color(kind, 0.75 + 0.25*pulse)
        radius = size*(0.75 + 0.55*pulse)

        # 多段拖尾，方向沿螺旋切线略微偏移
        for trail_i in range(TRAIL_LENGTH, 0, -1):
            fade = (TRAIL_LENGTH - trail_i + 1) / (TRAIL_LENGTH + 1)
            ta = angle - trail_i*0.018
            tx = CX + math.cos(ta)*r
            ty = y + trail_i*size*2.4
            alpha = int(90*fade*strength)
            pygame.draw.circle(trail_surface, (*color, alpha),
                               (int(tx), int(ty)), max(1, int(radius*0.72)))

        draw_glow_dot(glow_surface, x, y, radius, color,
                      strength*(0.55 + 0.45*pulse))

    # 内部星尘从底部渐进显现
    for h, a, r, size, bright, phase, kind in dust:
        if h > reveal:
            continue
        angle = a + math.sin(t*0.6 + phase)*0.08 - t*0.10
        x = CX + math.cos(angle)*r
        y = GROUND_Y - h*TREE_H
        pulse = 0.35 + 0.65*(0.5 + 0.5*math.sin(t*2.4 + phase))
        color = particle_color(kind, 0.65 + 0.35*pulse)
        pygame.draw.circle(glow_surface, (*color, int(70+130*bright*pulse)),
                           (int(x), int(y)), max(1, int(size)))

    canvas.blit(trail_surface, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    canvas.blit(glow_surface, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

    # 树顶星芒在生长完成后亮起
    if reveal > 0.995:
        star_x, star_y = CX, GROUND_Y - TREE_H - 12
        pulse = 1.0 + 0.25*math.sin(t*4.0)
        star_layer = pygame.Surface((RENDER_W, RENDER_H), pygame.SRCALPHA)
        draw_glow_dot(star_layer, star_x, star_y, 10*pulse, PEARL, 1.0)
        # 十字星芒
        pygame.draw.line(star_layer, (255, 225, 245, 210),
                         (star_x-42, star_y), (star_x+42, star_y), 3)
        pygame.draw.line(star_layer, (255, 225, 245, 210),
                         (star_x, star_y-42), (star_x, star_y+42), 3)
        canvas.blit(star_layer, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

def draw_text(t):
    # 文字在动画开始后缓缓亮起
    alpha = int(255 * smoothstep((t-1.2)/3.2))
    if alpha <= 0:
        return

    title = font_cn.render("高婕天天开心", True, (255, 225, 242))
    subtitle = font_sub.render("MAY YOUR DAYS SHINE", True, (255, 190, 220))

    title.set_alpha(alpha)
    subtitle.set_alpha(int(alpha*0.78))

    x = int(RENDER_W*0.075)
    y = int(RENDER_H*0.43)

    # 粉色柔光文字阴影
    shadow = font_cn.render("高婕天天开心", True, (255, 90, 175))
    shadow.set_alpha(int(alpha*0.35))
    for dx, dy in [(-3,0), (3,0), (0,-3), (0,3)]:
        canvas.blit(shadow, (x+dx, y+dy))
    canvas.blit(title, (x, y))
    canvas.blit(subtitle, (x+3, y + title.get_height() + 26))

def main():
    global screen, canvas, glow_surface, trail_surface, RENDER_W, RENDER_H
    running = True
    fullscreen = False
    start_ticks = pygame.time.get_ticks()

    while running:
        clock.tick(TARGET_FPS)
        t = (pygame.time.get_ticks() - start_ticks)/1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    start_ticks = pygame.time.get_ticks()
                elif event.key == pygame.K_f:
                    fullscreen = not fullscreen
                    if fullscreen:
                        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        screen = pygame.display.set_mode((WINDOW_W, WINDOW_H), pygame.RESIZABLE)

        # 更新布局中心，兼容切换分辨率
        CX = int(RENDER_W*0.62)
        GROUND_Y = int(RENDER_H*0.865)
        TREE_H = int(RENDER_H*0.55)
        TREE_BASE_RADIUS = int(RENDER_W*0.105)
        GROUND_RADIUS = int(RENDER_W*0.245)

        draw_background(t)
        draw_ground_vortex(t)
        draw_rising_tree(t)
        draw_text(t)

        # 缩放4K画布到当前窗口大小显示
        win_w, win_h = screen.get_size()
        preview = pygame.transform.smoothscale(canvas, (win_w, win_h))
        screen.blit(preview, (0, 0))

        if SHOW_FPS:
            fps_value = clock.get_fps()
            label = pygame.font.Font(None, 28).render(
                f"FPS: {fps_value:.1f} / TARGET {TARGET_FPS}  |  4K RENDER",
                True, (255, 225, 242)
            )
            screen.blit(label, (18, 16))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
