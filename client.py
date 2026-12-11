from pygame import *
import socket
import json
from threading import Thread

# --- ПУГАМЕ НАЛАШТУВАННЯ ---
WIDTH, HEIGHT = 800, 600
init()
# УРОК 4: вмикаємо модуль mixer — без нього Pygame не вміє працювати зі звуком
mixer.init()
screen = display.set_mode((WIDTH, HEIGHT))
clock = time.Clock()
display.set_caption("Пінг-Понг")

# --- СЕРВЕР ---
def connect_to_server():
    while True:
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect(('localhost', 5050))  # ---- Підключення до сервера
            buffer = ""
            game_state = {}
            my_id = int(client.recv(24).decode())
            return my_id, game_state, buffer, client
        except:
            pass


def receive():
    global buffer, game_state, game_over
    while not game_over:
        try:
            data = client.recv(1024).decode()
            buffer += data
            while "\n" in buffer:
                packet, buffer = buffer.split("\n", 1)
                if packet.strip():
                    game_state = json.loads(packet)
        except:
            game_state["winner"] = -1
            break


# --- ШРИФТИ ---
font_win = font.Font(None, 72)
font_main = font.Font(None, 36)

# --- ЗОБРАЖЕННЯ ----

# --- ЗВУКИ ---
# УРОК 4: завантажуємо фонову музику з файлу (music — для довгих треків, вантажиться потоком)
mixer.music.load("sounds/music.ogg")
# УРОК 4: гучність музики 0.3 (30%), щоб вона не заглушала ефекти (діапазон від 0 до 1)
mixer.music.set_volume(0.3)
# УРОК 4: запускаємо музику; -1 означає "повторювати без кінця"
mixer.music.play(-1)

# УРОК 4: завантажуємо звук відбиття м'яча від стіни заздалегідь (так він відтворюється швидше)
wall_sound = mixer.Sound("sounds/wall.wav")
# УРОК 4: завантажуємо звук відбиття м'яча від платформи
hit_sound = mixer.Sound("sounds/hit.wav")
# УРОК 4: завантажуємо звук забитого очка
point_sound = mixer.Sound("sounds/point.wav")
# УРОК 4: завантажуємо звук кінця гри (перемога або поразка)
win_sound = mixer.Sound("sounds/win.wav")
# УРОК 4: окрема гучність для кожного ефекту (теж від 0 до 1)
wall_sound.set_volume(0.5)
hit_sound.set_volume(0.7)
point_sound.set_volume(0.6)
win_sound.set_volume(0.8)

# --- ГРА ---
game_over = False
winner = None
you_winner = None
# УРОК 4: запам'ятовуємо суму очок з минулого кадру, щоб помітити момент, коли хтось забив
last_total = 0

my_id, game_state, buffer, client = connect_to_server()
Thread(target=receive, daemon=True).start()
while True:
    for e in event.get():
        if e.type == QUIT:
            exit()
        # УРОК 4: перевіряємо, чи натиснули клавішу M
        if e.type == KEYDOWN and e.key == K_m:
            # УРОК 4: get_busy() каже, чи грає музика зараз
            if mixer.music.get_busy():
                # УРОК 4: ставимо музику на паузу
                mixer.music.pause()
            else:
                # УРОК 4: продовжуємо музику з того ж місця
                mixer.music.unpause()

    if "countdown" in game_state and game_state["countdown"] > 0:
        screen.fill((0, 0, 0))
        countdown_text = font.Font(None, 72).render(str(game_state["countdown"]), True, (255, 255, 255))
        screen.blit(countdown_text, (WIDTH // 2 - 20, HEIGHT // 2 - 30))
        display.update()
        continue  # Не малюємо гру до завершення відліку

    if "winner" in game_state and game_state["winner"] is not None:
        screen.fill((20, 20, 20))

        if you_winner is None:  # Встановлюємо тільки один раз
            # УРОК 4: зупиняємо фонову музику, коли гра закінчилась
            mixer.music.stop()
            # УРОК 4: граємо звук кінця гри ОДИН раз (тут, бо цей блок виконується лише раз)
            win_sound.play()
            if game_state["winner"] == my_id:
                you_winner = True
            else:
                you_winner = False

        if you_winner:
            text = "Ти переміг!"
        else:
            text = "Пощастить наступним разом!"

        win_text = font_win.render(text, True, (255, 215, 0))
        text_rect = win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        screen.blit(win_text, text_rect)

        text = font_win.render('К - рестарт', True, (255, 215, 0))
        text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 120))
        screen.blit(text, text_rect)

        display.update()
        continue  # Блокує гру після перемоги

    if game_state:
        screen.fill((30, 30, 30))
        draw.rect(screen, (0, 255, 0), (20, game_state['paddles']['0'], 20, 100))
        draw.rect(screen, (255, 0, 255), (WIDTH - 40, game_state['paddles']['1'], 20, 100))
        draw.circle(screen, (255, 255, 255), (game_state['ball']['x'], game_state['ball']['y']), 10)
        score_text = font_main.render(f"{game_state['scores'][0]} : {game_state['scores'][1]}", True, (255, 255, 255))
        screen.blit(score_text, (WIDTH // 2 - 25, 20))

        # УРОК 4: рахуємо суму очок обох гравців
        total = game_state['scores'][0] + game_state['scores'][1]
        # УРОК 4: якщо сума стала більшою за минулу — хтось забив гол
        if total > last_total:
            # УРОК 4: граємо звук очка
            point_sound.play()
        # УРОК 4: оновлюємо суму для наступного кадру
        last_total = total

        if game_state['sound_event']:
            if game_state['sound_event'] == 'wall_hit':
                # звук відбиття м'ячика від стін
                # УРОК 4: граємо звук стіни
                wall_sound.play()
            if game_state['sound_event'] == 'platform_hit':
                # звук відбиття м'ячика від платформи
                # УРОК 4: граємо звук платформи
                hit_sound.play()
            # УРОК 4 (дебаг): скидаємо подію, щоб той самий звук не зіграв двічі
            game_state['sound_event'] = None

    else:
        wating_text = font_main.render(f"Очікування гравців...", True, (255, 255, 255))
        screen.blit(wating_text, (WIDTH // 2 - 25, 20))

    display.update()
    clock.tick(60)

    keys = key.get_pressed()
    if keys[K_w]:
        client.send(b"UP")
    elif keys[K_s]:
        client.send(b"DOWN")