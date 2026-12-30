"""Главное меню: Играть, Настройки, Выйти. Вызывается из start.py."""
import json
import math
import random
import sys

import pygame

from main import SCREEN_H, SCREEN_W

SETTINGS_FILE = "settings.json"
# действие, подпись, клавиша по умолчанию (её ждёт код игры), имя клавиши
ACTIONS = [
    ("up", "Вверх", pygame.KSCAN_W, "W"),
    ("down", "Вниз", pygame.KSCAN_S, "S"),
    ("left", "Влево", pygame.KSCAN_A, "A"),
    ("right", "Вправо", pygame.KSCAN_D, "D"),
    ("talk", "Разговор", pygame.KSCAN_E, "E"),
    ("hit", "Удар", pygame.KSCAN_F, "F"),
    ("loot", "Обыск", pygame.KSCAN_R, "R"),
    ("weapon", "Оружие", pygame.KSCAN_Q, "Q"),
    ("bag", "Инвентарь", pygame.KSCAN_I, "I"),
    ("map", "Карта", pygame.KSCAN_M, "M"),
    ("fish", "Рыбалка", pygame.KSCAN_SPACE, "SPACE"),
]
# Esc, цифры ответов в диалогах и T (перемотка) не переназначаются
RESERVED = {pygame.KSCAN_ESCAPE, pygame.KSCAN_1, pygame.KSCAN_2,
            pygame.KSCAN_3, pygame.KSCAN_T}


def default_keys():
    return {action: [code, name] for action, _, code, name in ACTIONS}


settings = {"fullscreen": False, "keys": default_keys()}
original_set_mode = pygame.display.set_mode
original_get = None


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as file:
            data = json.load(file)
        settings["fullscreen"] = bool(data.get("fullscreen", False))
        keys = default_keys()
        for action, value in data.get("keys", {}).items():
            if action in keys:
                keys[action] = [int(value[0]), str(value[1])]
        settings["keys"] = keys
    except (OSError, ValueError, TypeError, AttributeError, IndexError, KeyError):
        pass  # файла нет или он повреждён: настройки по умолчанию


def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file)
    except OSError as error:
        print(f"Не удалось сохранить настройки: {error}")


def rebind(action, code, name):
    """Если клавиша занята, действия меняются клавишами."""
    keys = settings["keys"]
    for other, value in keys.items():
        if other != action and value[0] == code:
            keys[other] = keys[action]
    keys[action] = [code, name]
    save_settings()


def mapped_get(*args, **kwargs):
    """Переводит клавиши игрока в те, что ждёт код игры."""
    events = original_get(*args, **kwargs)
    table = {code: 0 for _, _, code, _ in ACTIONS}
    for action, _, code, _ in ACTIONS:
        table[settings["keys"][action][0]] = code
    pressed = set()
    for event in events:
        if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
            continue
        if not getattr(event, "mapped", False):  # рыбалка возвращает события
            event.scancode = table.get(event.scancode, event.scancode)
            event.mapped = True
        if event.type == pygame.KEYDOWN:
            pressed.add(event.scancode)
    fight = sys.modules.get("fight")  # боёвка запоминает клавиши отдельно
    if fight is not None and hasattr(fight, "pressed"):
        fight.pressed.clear()
        fight.pressed.update(pressed)
    return events


def set_mode(size, *args, **kwargs):
    """Игра тоже открывает окно, поэтому режим экрана подставляем здесь."""
    flags = pygame.SCALED
    if settings["fullscreen"]:
        flags |= pygame.FULLSCREEN
    return original_set_mode(size, flags)


def open_window():
    pygame.display.quit()  # чистое переключение оконный/полный экран
    pygame.display.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Деревня")
    return screen


# ---------- фон: ночная битва ----------


def make_glow(radius, color):
    glow = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -3):
        k = (1 - r / radius) ** 1.4
        pygame.draw.circle(glow, [int(c * k) for c in color], (radius, radius), r)
    return glow


def draw_castle(surf, x, flag):
    stone, edge = (75, 75, 95), (40, 40, 55)
    wall = pygame.Rect(x, 270, 230, 150)
    towers = [pygame.Rect(x - 15, 200, 60, 220), pygame.Rect(x + 185, 200, 60, 220)]
    for part in [wall] + towers:
        pygame.draw.rect(surf, stone, part)
        for px in range(part.x, part.right - 8, 22):
            pygame.draw.rect(surf, stone, (px, part.y - 12, 13, 12))
        for py in range(part.y + 14, part.bottom, 18):
            pygame.draw.line(surf, edge, (part.x, py), (part.right - 1, py))
    pygame.draw.rect(surf, (35, 22, 18), (x + 88, 345, 54, 75), border_top_left_radius=27,
                     border_top_right_radius=27)
    for tower in towers:
        pygame.draw.rect(surf, (255, 190, 80), (tower.centerx - 6, 240, 12, 20))
        pygame.draw.line(surf, edge, (tower.centerx, 188), (tower.centerx, 135), 4)
        pygame.draw.polygon(surf, flag, [(tower.centerx, 135), (tower.centerx + 45, 147),
                                         (tower.centerx, 162)])


def make_backdrop():
    rng = random.Random(5)
    surf = pygame.Surface((SCREEN_W, SCREEN_H))
    for y in range(SCREEN_H):
        k = y / SCREEN_H
        pygame.draw.line(surf, (int(12 + 30 * k), int(16 + 26 * k), int(45 + 30 * k)),
                         (0, y), (SCREEN_W, y))
    for _ in range(140):
        surf.set_at((rng.randrange(SCREEN_W), rng.randrange(250)), (230, 230, 255))
    pygame.draw.circle(surf, (240, 240, 215), (480, 70), 34)
    pygame.draw.circle(surf, (18, 22, 52), (495, 62), 29)
    draw_castle(surf, 20, (200, 45, 50))
    draw_castle(surf, SCREEN_W - 250, (50, 100, 220))
    pygame.draw.rect(surf, (45, 62, 45), (0, 420, SCREEN_W, SCREEN_H - 420))
    for _ in range(1400):
        x, y = rng.randrange(SCREEN_W), rng.randrange(422, SCREEN_H)
        pygame.draw.line(surf, (62, 85, 55), (x, y), (x + 2, y - 5))
    return surf


def make_army():
    rng = random.Random(11)
    army = []
    for i in range(22):
        side = 1 if i % 2 == 0 else -1  # 1: красные слева, -1: синие справа
        x = 480 - side * (18 + (i // 2) * 34 + rng.randrange(-8, 9))
        y = 450 + rng.randrange(0, 160)
        army.append((x, y, side, rng.uniform(0, 6.3), i % 7 in (4, 5)))
    return sorted(army, key=lambda s: s[1])


def draw_torch(screen, glow, x, y, now):
    flick = math.sin(now * 11 + x) * 3
    screen.blit(glow, glow.get_rect(center=(x, y - 6)), special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.line(screen, (110, 72, 40), (x, y), (x, y + 24), 4)
    for color, w, h in (((235, 90, 30), 7, 20), ((255, 195, 55), 4, 13)):
        pygame.draw.polygon(screen, color, [(x - w, y), (x + flick, y - h), (x + w, y)])


def draw_soldier(screen, glow, soldier, now):
    x, y, side, offset, has_torch = soldier
    swing = math.sin(now * 5 + offset)
    x += side * max(0, swing) * 9  # выпад в сторону врага
    color = (185, 45, 50) if side > 0 else (50, 95, 200)
    pygame.draw.ellipse(screen, (25, 35, 28), (x - 15, y - 4, 30, 10))
    for leg in (-6, 6):
        pygame.draw.line(screen, (45, 35, 30), (x, y - 16), (x + leg, y), 5)
    pygame.draw.rect(screen, color, (x - 9, y - 36, 18, 22), border_radius=5)
    pygame.draw.circle(screen, (225, 180, 140), (x, y - 43), 8)
    pygame.draw.circle(screen, (165, 170, 185), (x, y - 45), 9,
                       draw_top_left=True, draw_top_right=True)
    hand = pygame.Vector2(x + side * 13, y - 27)
    tip = hand + pygame.Vector2(0, -28).rotate(side * (30 + swing * 50))
    pygame.draw.line(screen, (225, 230, 240), hand, tip, 3)
    pygame.draw.circle(screen, color, (x - side * 3, y - 26), 9)
    pygame.draw.circle(screen, (215, 180, 90), (x - side * 3, y - 26), 9, 2)
    if swing > 0.97:  # искры от удара
        for angle in range(0, 360, 60):
            end = tip + pygame.Vector2(9, 0).rotate(angle)
            pygame.draw.line(screen, (255, 225, 120), tip, end, 2)
    if has_torch:
        draw_torch(screen, glow, x - side * 16, y - 46, now)


def draw_battle(screen, backdrop, army, glow, small_glow):
    now = pygame.time.get_ticks() / 1000
    screen.blit(backdrop, (0, 0))
    for x in (50, 140, 230, 730, 820, 910):
        draw_torch(screen, glow, x, 320, now)
    for x in (300, 480, 660):
        draw_torch(screen, glow, x, 420, now)
    for soldier in army:
        draw_soldier(screen, small_glow, soldier, now)
    for i in range(10):  # горящие стрелы летят в обе стороны
        life = (now * 0.4 + i * 0.137) % 1
        side = 1 if i % 2 else -1
        x = 480 - side * (350 - 700 * life)
        y = 250 - math.sin(life * math.pi) * (100 + i * 9) + life * 190
        slope = (-math.cos(life * math.pi) * math.pi * (100 + i * 9) + 190) / 700
        direction = pygame.Vector2(side, slope).normalize()
        head = pygame.Vector2(x, y)
        pygame.draw.line(screen, (200, 170, 120), head - direction * 20, head, 2)
        pygame.draw.circle(screen, (255, 150, 40), head, 4)


# ---------- интерфейс ----------


def draw_button(screen, font, rect, text, active=False):
    hover = active or rect.collidepoint(pygame.mouse.get_pos())
    color = (150, 105, 60) if hover else (85, 58, 40)
    pygame.draw.rect(screen, color, rect, border_radius=10)
    pygame.draw.rect(screen, (210, 170, 90), rect, 3, border_radius=10)
    image = font.render(text, True, (255, 240, 210))
    screen.blit(image, image.get_rect(center=rect.center))


from battle import draw_battle


def run_menu():
    """True: начать игру, False: выйти."""
    global original_get
    pygame.init()
    load_settings()
    pygame.display.set_mode = set_mode
    if original_get is None:  # подменяем только один раз
        original_get = pygame.event.get
        pygame.event.get = mapped_get
    screen = open_window()
    clock = pygame.time.Clock()
    title = pygame.font.SysFont("arial", 64, bold=True)
    font = pygame.font.SysFont("arial", 24, bold=True)
    backdrop, army = make_backdrop(), make_army()
    glow = make_glow(95, (150, 85, 30))
    small_glow = make_glow(55, (110, 60, 20))
    shade = pygame.Surface((660, 500), pygame.SRCALPHA)
    pygame.draw.rect(shade, (10, 10, 20, 195), shade.get_rect(), border_radius=18)
    page, waiting = "main", None

    main_buttons = [pygame.Rect(300, 250 + i * 90, 360, 64) for i in range(3)]
    key_buttons = [pygame.Rect(170 + (i % 2) * 320, 180 + (i // 2) * 52, 300, 42)
                   for i in range(len(ACTIONS))]
    full = pygame.Rect(170, 500, 300, 42)
    reset = pygame.Rect(490, 500, 300, 42)
    back = pygame.Rect(330, 558, 300, 42)

    while True:
        # original_get: в меню нужны настоящие клавиши, без перевода
        for event in original_get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if waiting:
                    if event.scancode != pygame.KSCAN_ESCAPE and event.scancode in RESERVED:
                        continue
                    if event.scancode != pygame.KSCAN_ESCAPE:
                        rebind(waiting, event.scancode, pygame.key.name(event.key).upper())
                    waiting = None
                elif event.scancode == pygame.KSCAN_ESCAPE:
                    page = "main"
            if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
                continue
            if page == "main":
                if main_buttons[0].collidepoint(event.pos):
                    return True
                if main_buttons[1].collidepoint(event.pos):
                    page = "settings"
                elif main_buttons[2].collidepoint(event.pos):
                    return False
                continue
            waiting = None
            for (action, *_), rect in zip(ACTIONS, key_buttons):
                if rect.collidepoint(event.pos):
                    waiting = action
            if full.collidepoint(event.pos):
                settings["fullscreen"] = not settings["fullscreen"]
                save_settings()
                screen = open_window()
            elif reset.collidepoint(event.pos):
                settings["keys"] = default_keys()
                save_settings()
            elif back.collidepoint(event.pos):
                page = "main"

        draw_battle(screen, backdrop, army, glow, small_glow)
        if page == "settings":
            screen.blit(shade, (150, 110))
        image = title.render("Деревня" if page == "main" else "Настройки", True,
                             (255, 225, 150))
        screen.blit(image, image.get_rect(center=(SCREEN_W // 2, 140)))

        if page == "main":
            for rect, text in zip(main_buttons, ("Играть", "Настройки", "Выйти")):
                draw_button(screen, font, rect, text)
        else:
            for (action, label, *_), rect in zip(ACTIONS, key_buttons):
                key = "нажми..." if waiting == action else settings["keys"][action][1]
                draw_button(screen, font, rect, f"{label}: {key}", waiting == action)
            mode = "вкл" if settings["fullscreen"] else "выкл"
            draw_button(screen, font, full, f"Полный экран: {mode}")
            draw_button(screen, font, reset, "Сбросить клавиши")
            draw_button(screen, font, back, "Назад")

        pygame.display.flip()
        clock.tick(60)
