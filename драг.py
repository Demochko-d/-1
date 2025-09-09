import pygame
import sys
import math
import random

# ---- Константы физики ----
rho = 1.225
g = 9.81
Crr = 0.015
mu = 0.45
BRAKE_DECEL = 85.0  # замедление после финиша (м/с²)

FPS = 120
dt = 1.0 / FPS   # фиксированный шаг для физики

# ---- Мини БД ----
#  двигатели: название, обьем, мощность
engines = [
    ("L4", 1.6, 92),
    ("L4", 2.0, 125),
    ("L5", 2.5, 200),
    ("V6", 3.0, 275),
    ("V8", 4.0, 380),
    ("V8 turbo", 4.4, 490),
    ("V10", 5.0, 570),
    ("V10 turbo", 5.5, 700),
    ("V12 turbo", 6.6, 880),
    ("W12 dual turbo", 6.7, 985),
    ("W16 dual turbo", 8.0, 1270),
    ("W16 quad turbo", 8.8, 1580),
    ("V10 DRAG", 9.0, 1910),
    ("V12 DRAG", 10.5, 2580),
    ("W16 DRAG", 14.0, 3180),
    ("V10 nitro", 12.0, 3890),
    ("V12 nitro", 14.0, 4620),
    ("L1", 0.15, 11),
    ("V2 moto", 0.4, 26),
    ("L2", 0.6, 37),
    ("L3", 1.2, 64),
]
#  кузова: название, масса, лобовое сопротивление, название пнг, размер, коректировка по высоте
bodies = [
    ("Седан", 1500, 0.80, "sedan.png", 1, +0),
    ("Хэтчбэк", 1200, 0.94, "hatch.png", 0.91, +5),
    ("Мини", 750, 1.15, 'mini.png', 0.66, +30),
    ("Универсал", 1650, 1.03, 'uni.png', 1.17, +0),
    ("Внедорожник", 2100, 1.27, 'v.png', 1.23, -30),
    ("Микроавтобус", 3900, 1.68, 'bus.png', 1.78, -25),
    ("Спорткар", 1400, 0.67, 'sport.png', 1.03, +35),
    ("Гоночный авто", 1300, 0.58, 'g.png', 1.45, +45),
    ("Паравоз", 22000, 2.61, 'p.png', 2.4, -30),
    ("Болид", 950, 0.44, 'B.png', 1.1, +35),
]
#  шины: название, зацеп
tires = [
    ("Стандартные", 0.37),
    ("Динамические", 0.44),
    ("Полу-спорт", 0.53),
    ("Спортивные", 0.60),
    ("Гоночные", 0.69),
    ("Полу-трэк", 0.80),
    ("Трэк", 0.88),
    ("Полу-слики", 1.01),
    ("Слики", 1.10),
    ("Полу-драг", 1.26),
    ("Драг", 1.40),
    ("Драг+", 1.53),
    ("Драг++", 1.66),
    ("Драг+++", 1.79),
    ("Липкие слики", 1.96),
    ("Липкие драг", 2.19),
    ("Липкие драг+", 2.38),
    ("Липкие драг++", 2.64),
    ("Липкие драг+++", 2.71),
    ("Внедорожные", 0.29)
]

# ---- Функция загрузки спрайта с сохранением пропорций ----
def load_car_sprite(path, scale_factor=1.0, base_width=200):
    sprite = pygame.image.load(path).convert_alpha()
    orig_w, orig_h = sprite.get_size()
    scale = (base_width * scale_factor) / orig_w
    sprite = pygame.transform.smoothscale(
        sprite,
        (int(orig_w * scale), int(orig_h * scale))

    )
    return sprite

# ---- Класс машины ----
class Car:
    def __init__(self, engine, body, tires, y_pos):

        self.name = f"{engine[0]} {engine[1]}L"
        self.hp = engine[2]
        self.mass = body[1]
        self.CdA = body[2]
        self.tires = tires
        self.mu = tires[1]
        self.y = y_pos
        self.x = 50
        self.v = 0.5
        self.finished = False
        self.v_finish = None
        self.t_100 = None
        self.t_200 = None
        self.t_300 = None
        self.t_400 = None
        self.t_finish = None
        self.time = 0.0
        self.offset_y = body[5]
        self.slip = False

        self.P = self.hp * 735.5
        self.K = 0.5 * rho * self.CdA

        # спрайт зависит от кузова (с сохранением пропорций)
        self.sprite = load_car_sprite(body[3], scale_factor=body[4], base_width=200)

    def update(self):
        if not self.finished:
            self.slip = False
            F_aero = self.K * self.v * self.v
            F_rr = Crr * self.mass * g
            muz = self.mu * self.mass * g + (self.P / max(self.v, 0.25)) * 0.05
            if muz > self.P / max(self.v, 0.25):
                F_drive = self.P / max(self.v, 0.25)
            else:
                F_drive = self.mu * self.mass * g + (self.P / max(self.v, 0.25)) * 0.05
                self.slip = True
            F_net = F_drive - F_aero - F_rr
            a = F_net / self.mass

            self.v = max(0.0, self.v + a * dt)
            self.x += self.v * dt * PIXELS_PER_METER
            self.time += dt

            v_kmh = self.v * 3.6
            if self.t_100 is None and v_kmh >= 100:
                self.t_100 = self.time
            if self.t_200 is None and v_kmh >= 200:
                self.t_200 = self.time
            if self.t_300 is None and v_kmh >= 300:
                self.t_300 = self.time
            if self.t_400 is None and v_kmh >= 400:
                self.t_400 = self.time

            if self.t_finish is None and self.x >= X_FINISH * PIXELS_PER_METER:
                self.t_finish = self.time
                self.v_finish = v_kmh
                self.finished = True
        else:
            if self.v > 0:
                self.v = max(0, self.v - BRAKE_DECEL * dt)
                self.x += self.v * dt * PIXELS_PER_METER

# ---- Утилиты ----
def fmt_time(val):
    return f"{val:.2f}" if val is not None else "-"


def find_index(seq, item, default=0):
    try:
        return seq.index(item)
    except ValueError:
        return default


def draw_multiline_text(screen, text, font, color, x, y, line_height=40):
    for i, line in enumerate(text.split("\n")):
        screen.blit(font.render(line, True, color), (x, y + i * line_height))

def draw_finish_line(screen, camera_offset):
    finish_x = X_FINISH * PIXELS_PER_METER - camera_offset
    square_size = 20
    top = HEIGHT // 2 - 160
    bottom = HEIGHT // 2 + 160

    for i, y in enumerate(range(top, bottom, square_size)):
        color = (0, 0, 0) if i % 2 != 0 else (255, 255, 255)
        pygame.draw.rect(screen, color, (finish_x, y, square_size, square_size))
    for i, y in enumerate(range(top, bottom, square_size)):
        color = (0, 0, 0) if i % 2 == 0 else (255, 255, 255)
        pygame.draw.rect(screen, color, (finish_x + square_size, y, square_size, square_size))
    for i, y in enumerate(range(top, bottom, square_size)):
        color = (0, 0, 0) if i % 2 != 0 else (255, 255, 255)
        pygame.draw.rect(screen, color, (finish_x + square_size * 2, y, square_size, square_size))


def draw_speedometer(screen, x, y, speed, max_speed=900, radius=85):
    pygame.draw.circle(screen, (0, 0, 0), (x, y), radius, 4)
    for s in range(0, 801, 40):
        angle = math.radians(225 - (s / max_speed) * 270)
        dx = math.cos(angle) * (radius - 10)
        dy = -math.sin(angle) * (radius - 10)
        pygame.draw.line(screen, (0, 0, 0), (x + dx * 0.9, y + dy * 0.9), (x + dx, y + dy), 2)
    angle = math.radians(225 - (min(speed, max_speed) / max_speed) * 270)
    dx = math.cos(angle) * (radius - 20)
    dy = -math.sin(angle) * (radius - 20)
    pygame.draw.line(screen, (255, 0, 0), (x, y), (x + dx, y + dy), 5)
    pygame.draw.circle(screen, (0, 0, 0), (x, y), 30)
    font_big = pygame.font.SysFont("Arial", 25, bold=True)
    txt = font_big.render(f"{int(speed)}", True, (255, 255, 255))
    rect = txt.get_rect(center=(x, y))
    screen.blit(txt, rect)

# ---- Дорога и разметка ----
def draw_road_with_markings(screen, width, height, camera_offset):
    road_top = height // 2 - 140
    road_bottom = height // 2 + 140
    road_height = road_bottom - road_top

    # асфальт
    pygame.draw.rect(screen, (45, 40, 40), (0, road_top, width, road_height))

    # крайние сплошные линии
    pygame.draw.line(screen, (255, 255, 255), (0, road_top), (width, road_top), 4)
    pygame.draw.line(screen, (255, 255, 255), (0, road_bottom), (width, road_bottom), 4)

    # центральная прерывистая
    dash_len = 70
    gap = 60
    period = dash_len + gap
    start_x = - (camera_offset % period)  # чтобы "привязать" к миру, а не к экрану
    y_center = height // 2

    x = start_x
    while x < width:
        pygame.draw.line(screen, (255, 255, 255), (x, y_center), (x + dash_len, y_center), 6)
        x += period


def draw_minimap(screen, car1, car2, width=500, height=60, x_offset=50, y_offset=20):
    pygame.draw.rect(screen, (220, 220, 220), (x_offset, y_offset, width, height))
    pygame.draw.rect(screen, (0, 0, 0), (x_offset, y_offset, width, height), 2)
    scale = width / (X_FINISH * PIXELS_PER_METER)
    finish_x = x_offset + int(X_FINISH * PIXELS_PER_METER * scale)
    car1_x = finish_x if car1.finished else x_offset + int(car1.x * scale)
    car2_x = finish_x if car2.finished else x_offset + int(car2.x * scale)
    pygame.draw.circle(screen, (0, 0, 255), (car1_x, y_offset + height // 3), 6)
    pygame.draw.circle(screen, (255, 0, 0), (car2_x, y_offset + 2 * height // 3), 6)


def draw_slip_status(screen, car, camera_offset, frame_count):
    # текст "Зацеп"
    font_small = pygame.font.SysFont("Arial", 20, bold=True)
    text = font_small.render("Зацеп", True, (0, 0, 0))
    screen.blit(text, (car.x - camera_offset, car.y - 60))

    # мигающий индикатор при пробуксовке
    if car.slip:
        if (frame_count // 12) % 2 == 0:
            color = (255, 0, 0)
        else:
            color = (255, 160, 0)
    else:
        color = (0, 200, 90)

    pygame.draw.rect(screen, color, (car.x - camera_offset + 70, car.y - 58, 20, 20))


# ---- Меню ----
def show_menu(
    car1_engine_index=0, car1_body_index=0, car1_tire_index=0,
    car2_engine_index=0, car2_body_index=0, car2_tire_index=0,
    race_index=None
):
    race_lengths = [20, 50, 100, 200, 400, 1000, 2500, 5000, 12500]
    if race_index is None:
        race_index = race_lengths.index(1000)  # дефолт первый запуск

    while True:
        screen.fill((180, 180, 200))
        font_big = pygame.font.SysFont("Arial", 50, bold=True)
        screen.blit(font_big.render("Выбор машин", True, (0, 0, 0)), (WIDTH//2 - 150, 50))

        # Машина 1
        eng1 = engines[car1_engine_index]
        body1 = bodies[car1_body_index]
        screen.blit(font.render(f"М1: {eng1[0]} {eng1[1]}L {eng1[2]} л.с.", True, (0, 0, 0)), (300, 150))
        screen.blit(font.render(f"Кузов: {body1[0]} ({body1[1]} кг, Лобовое сопротивление: {body1[2]})", True, (0, 0, 0)), (300, 200))
        tire1 = tires[car1_tire_index]
        screen.blit(font.render(f"Шины: {tire1[0]} (Зацеп: {tire1[1]})", True, (0, 0, 0)), (300, 240))
        car1_sprite = load_car_sprite(body1[3], scale_factor=body1[4], base_width=400)
        screen.blit(car1_sprite, (300, 350 + body1[5]))

        # Машина 2
        eng2 = engines[car2_engine_index]
        body2 = bodies[car2_body_index]
        offset_x = WIDTH - 2260
        screen.blit(font.render(f"М2: {eng2[0]} {eng2[1]}L {eng2[2]} л.с.", True, (0, 0, 0)), (offset_x, 630))
        screen.blit(font.render(f"Кузов: {body2[0]} ({body2[1]} кг, Лобовое сопротивление: {body2[2]})", True, (0, 0, 0)), (offset_x, 680))
        tire2 = tires[car2_tire_index]
        screen.blit(font.render(f"Шины: {tire2[0]} (Зацеп: {tire2[1]})", True, (0, 0, 0)), (offset_x, 720))
        car2_sprite = load_car_sprite(body2[3], scale_factor=body2[4], base_width=400)
        screen.blit(car2_sprite, (offset_x, 830 + body2[5]))

        # Дистанция гонки
        race_text = font_big.render(f"Длина заезда: {race_lengths[race_index]} м.", True, (0, 0, 0))
        screen.blit(race_text, (WIDTH//2 - 200, HEIGHT - 200))
        screen.blit(font.render("Z/X: изменить дистанцию", True, (0, 0, 0)), (WIDTH//2 - 180, HEIGHT - 150))

        # Инструкция
        screen.blit(font.render("A/D: двигатель | W/S: кузов | Q/E: шины (М1)", True,(0,0,0)), (100, HEIGHT-160))
        screen.blit(font.render("←/→: двигатель | ↑/↓: кузов | I/P: шины (М2)", True,(0,0,0)), (WIDTH-700, HEIGHT-160))
        screen.blit(font_big.render("Enter = старт", True,(0,0,0)), (WIDTH//2-120, HEIGHT-60))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                # Машина 1
                if event.key == pygame.K_a: car1_engine_index = (car1_engine_index - 1) % len(engines)
                if event.key == pygame.K_d: car1_engine_index = (car1_engine_index + 1) % len(engines)
                if event.key == pygame.K_w: car1_body_index = (car1_body_index - 1) % len(bodies)
                if event.key == pygame.K_s: car1_body_index = (car1_body_index + 1) % len(bodies)
                # Машина 2
                if event.key == pygame.K_LEFT: car2_engine_index = (car2_engine_index - 1) % len(engines)
                if event.key == pygame.K_RIGHT: car2_engine_index = (car2_engine_index + 1) % len(engines)
                if event.key == pygame.K_UP: car2_body_index = (car2_body_index - 1) % len(bodies)
                if event.key == pygame.K_DOWN: car2_body_index = (car2_body_index + 1) % len(bodies)
                # шины
                if event.key == pygame.K_q: car1_tire_index = (car1_tire_index - 1) % len(tires)
                if event.key == pygame.K_e: car1_tire_index = (car1_tire_index + 1) % len(tires)
                if event.key == pygame.K_i: car2_tire_index = (car2_tire_index - 1) % len(tires)
                if event.key == pygame.K_p: car2_tire_index = (car2_tire_index + 1) % len(tires)

                # Длина гонки
                if event.key == pygame.K_z: race_index = (race_index - 1) % len(race_lengths)
                if event.key == pygame.K_x: race_index = (race_index + 1) % len(race_lengths)
                # Старт
                if event.key == pygame.K_RETURN:
                    return (engines[car1_engine_index], bodies[car1_body_index], tires[car1_tire_index],
                            engines[car2_engine_index], bodies[car2_body_index], tires[car2_tire_index],
                            race_lengths[race_index])

# ---- Декор: деревья ----
def generate_trees(total_length_px, height, spacing=220, seed=42):
    rng = random.Random(seed)
    trees = []

    x = -1000
    while x < total_length_px + 22000:
        step = spacing

        # Два ряда: верхний (за дорогой) и нижний (перед дорогой)
        for side in (-1, +1):
            trunk_w = rng.randint(12, 24)
            trunk_h = rng.randint(80, 140)
            crown_r = rng.randint(40, 70)
            crown_dy = rng.randint(-10, 10)
            crown_color = rng.choice([
                (34, 139, 34),   # forest green
                (46, 139, 87),   # sea green
                (0, 128, 0),     # green
                (50, 205, 50)    # lime green
            ])
            trunk_color = (110, 60, 10)

            base_y = height // 2 - 400 if side == -1 else height // 2 + 250
            trees.append({
                "x": x + rng.randint(-20, 20),
                "base_y": base_y,
                "trunk_w": trunk_w,
                "trunk_h": trunk_h,
                "crown_r": crown_r,
                "crown_color": crown_color,
                "trunk_color": trunk_color,
                "crown_dy": crown_dy,
            })

        x += step

    return trees


def draw_trees(screen, camera_offset, trees, width, height):
    for t in trees:
        screen_x = t["x"] - camera_offset
        if -200 < screen_x < width + 200:
            # ствол
            pygame.draw.rect(
                screen,
                t["trunk_color"],
                (screen_x, t["base_y"], t["trunk_w"], t["trunk_h"])
            )
            # крона (чуть смещена вверх относительно вершины ствола)
            pygame.draw.circle(
                screen,
                t["crown_color"],
                (screen_x + t["trunk_w"] // 2, t["base_y"] - 20 + t["crown_dy"]),
                t["crown_r"]
            )

# ---- Инициализация ----
pygame.init()
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
pygame.display.set_caption("Drag race")
font = pygame.font.SysFont("Arial", 30)

# ---- Гонка ----
PIXELS_PER_METER = 60

engine1, body1, tires1, engine2, body2, tires2, X_FINISH = show_menu()
car1 = Car(engine1, body1, tires1, HEIGHT//2 - 200)
car2 = Car(engine2, body2, tires2, HEIGHT//2 + 40)
# Генерим деревья под длину трассы
TREES = generate_trees(X_FINISH * PIXELS_PER_METER, HEIGHT)


clock = pygame.time.Clock()
running = True
frame_count = 0

while running:
    screen.fill((200,200,200))
    leader_x = max(car1.x, car2.x)
    camera_offset = leader_x - WIDTH//3

    car1.update()
    car2.update()
    # Сначала асфальт и разметка
    draw_road_with_markings(screen, WIDTH, HEIGHT, camera_offset)

    # Деревья (фон)
    draw_trees(screen, camera_offset, TREES, WIDTH, HEIGHT)

    # Затем финиш поверх дороги
    draw_finish_line(screen, camera_offset)

    screen.blit(car1.sprite, (car1.x - camera_offset, car1.y + car1.offset_y))
    screen.blit(car2.sprite, (car2.x - camera_offset, car2.y + car2.offset_y - 50))

    # цифровая скорость над машинами
    speed1_text = font.render(f"{car1.v * 3.6:.0f} км/ч", True, (0, 0, 0))
    screen.blit(speed1_text, (car1.x - camera_offset, car1.y - 40))

    speed2_text = font.render(f"{car2.v * 3.6:.0f} км/ч", True, (0, 0, 0))
    screen.blit(speed2_text, (car2.x - camera_offset, car2.y - 40))
    #  пробуксовка трекер
    draw_slip_status(screen, car1, camera_offset, frame_count)
    draw_slip_status(screen, car2, camera_offset, frame_count)
    frame_count += 1

    # характеристики машин
    text1 = f"М1: {car1.name} | {car1.hp} л.с. | {car1.mass} кг. | Лобовое сопротивление: {car1.CdA} | Зацеп: {car1.mu}"
    screen.blit(font.render(text1, True, (0, 0, 0)), (50, 30))

    if car1.t_finish:
        stats1 = (
            f"0-100 км/ч: {fmt_time(car1.t_100)} c. | 0-200 км/ч: {fmt_time(car1.t_200)} c. | 0-300 км/ч: {fmt_time(car1.t_300)} c. | 0-400 км/ч: {fmt_time(car1.t_400)} c.\n"
            f"Время: {fmt_time(car1.t_finish)} c. | Скорость на финише: {car1.v_finish:.1f} км/ч"
        )
    else:
        stats1 = "..."
    draw_multiline_text(screen, stats1, font, (0, 0, 0), 50, 70)

    text2 = f"М2: {car2.name} | {car2.hp} л.с. | {car2.mass} кг. | Лобовое сопротивление: {car2.CdA} | Зацеп: {car2.mu}"
    screen.blit(font.render(text2, True, (0, 0, 0)), (50, HEIGHT - 140))

    if car2.t_finish:
        stats2 = (
            f"0-100 км/ч: {fmt_time(car2.t_100)} c. | 0-200 км/ч: {fmt_time(car2.t_200)} c. | 0-300 км/ч: {fmt_time(car2.t_300)} c. | 0-400 км/ч: {fmt_time(car2.t_400)} c.\n"
            f"Время: {fmt_time(car2.t_finish)} c. | Скорость на финише: {car2.v_finish:.1f} км/ч"
        )
    else:
        stats2 = "..."
    draw_multiline_text(screen, stats2, font, (0, 0, 0), 50, HEIGHT - 100)

    draw_speedometer(screen, WIDTH - 1320, HEIGHT - 1330, car1.v*3.6)
    draw_speedometer(screen, WIDTH - 1320, HEIGHT - 110, car2.v*3.6)
    draw_minimap(screen, car1, car2, width=960, height=70, x_offset=WIDTH - 1000, y_offset=20)

    hint = "Нажмите R для рестарта"
    hint_surf = font.render(hint, True, (0, 0, 0))
    hint_rect = hint_surf.get_rect(bottomright=(WIDTH - 20, HEIGHT - 20))
    screen.blit(hint_surf, hint_rect)

    pygame.display.flip()
    clock.tick(FPS)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            if event.key == pygame.K_r:
                # вычислим индексы текущих выборов
                c1_eng_idx = find_index(engines, engine1)
                c1_body_idx = find_index(bodies, body1)
                c1_tire_idx = find_index(tires, tires1)

                c2_eng_idx = find_index(engines, engine2)
                c2_body_idx = find_index(bodies, body2)
                c2_tire_idx = find_index(tires, tires2)

                # индекс длины трассы
                race_lengths = [20, 50, 100, 200, 400, 1000, 2500, 5000, 12500]
                race_idx = race_lengths.index(X_FINISH) if X_FINISH in race_lengths else race_lengths.index(1000)

                # заново открыть меню, но уже с ПРОШЛЫМИ выборами как стартовыми
                engine1, body1, tires1, engine2, body2, tires2, X_FINISH = show_menu(
                    car1_engine_index=c1_eng_idx, car1_body_index=c1_body_idx, car1_tire_index=c1_tire_idx,
                    car2_engine_index=c2_eng_idx, car2_body_index=c2_body_idx, car2_tire_index=c2_tire_idx,
                    race_index=race_idx
                )

                # пересоздать машины по новому (или прежнему) выбору
                car1 = Car(engine1, body1, tires1, HEIGHT // 2 - 200)
                car2 = Car(engine2, body2, tires2, HEIGHT // 2 + 40)
                TREES = generate_trees(X_FINISH * PIXELS_PER_METER, HEIGHT)

pygame.quit()
sys.exit()
