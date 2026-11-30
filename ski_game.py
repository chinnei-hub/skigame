"""ASCIIスキー：リアルタイム入力とスクロールを学ぶ教材。Windows端末用。"""
import os
import random
import sys
import time

WIDTH = 29
HEIGHT = 16
START_INTERVAL = 0.32
MIN_INTERVAL = 0.085
DIFFICULTIES = {
    "1": {"name": "簡単", "obstacle": 0.7, "speed": 0.8},
    "2": {"name": "普通", "obstacle": 1.0, "speed": 1.0},
    "3": {"name": "難しい", "obstacle": 1.4, "speed": 1.2}
}

def get_key():
    """Windowsの非ブロッキングキー入力。通常のターミナルで動作させる。"""
    import msvcrt
    if not msvcrt.kbhit():
        return None
    key = msvcrt.getwch()
    if key in ("\x00", "\xe0"):
        special = msvcrt.getwch()
        return "left" if special == "K" else "right" if special == "M" else None
    return key.lower()


def start_game():
    print("難易度を選択してください")
    print("1: 簡単  2: 普通  3: 難しい")

    choice = input("選択: ")

    if choice not in DIFFICULTIES:
        choice = "2"

    difficulty = DIFFICULTIES[choice]
    return {"player_x": WIDTH // 2, "direction": 1, "distance": 0,
            "speed": START_INTERVAL, "alive": True, "running": False,
            "field": [" " * WIDTH for _ in range(HEIGHT)], "score": 0, "bullets": [], "shoot_timer": 0,"shoot_interval": 3,
"bullet_count": 1,
"shield": False,
"difficulty": difficulty,}


def make_row(distance, difficulty):
    row = [" "] * WIDTH

    chance = min(
        0.65,
        (0.10 + distance / 800) * difficulty["obstacle"]
    )

    if random.random() < chance:
        row[random.randrange(WIDTH)] = random.choice(("A", "A", "*"))

    if random.random() < chance:
        pos = random.randrange(WIDTH)
        if row[pos] == " ":
            row[pos] = "A"

    # 隨機生成寶箱
    if random.random() < 0.03:
        empty = []

        for i in range(WIDTH):
            if row[i] == " ":
                empty.append(i)

        if empty:
            row[random.choice(empty)] = "C"

    return "".join(row)

def shoot(game):
    if game["running"] and game["alive"]:
        count = game["bullet_count"]

        for i in range(count):
            offset = i - count // 2
            x = game["player_x"] + offset

            if 0 <= x < WIDTH:
                game["bullets"].append({
                    "x": x,
                    "y": HEIGHT - 2
                })

def update_bullets(game):
    remaining = []

    for bullet in game["bullets"]:
        bullet["y"] -= 1

        x = bullet["x"]
        y = bullet["y"]

        if y < 0:
            continue

        hit = False

        for check_x in range(max(0, x - 1), min(WIDTH, x + 2)):
            if game["field"][y][check_x] in ("A", "*"):
                row = list(game["field"][y])
                row[check_x] = " "
                game["field"][y] = "".join(row)
                hit = True

        if hit:
            continue

        remaining.append(bullet)

    game["bullets"] = remaining


def update_game(game):
    if not game["running"] or not game["alive"]:
        return

    # 玩家移動
    nx = game["player_x"] + game["direction"]

    if nx < 0 or nx >= WIDTH:
        game["alive"] = False
        return

    game["player_x"] = nx

    # 更新地形
    game["field"].pop()
    game["field"].insert(
    0,
    make_row(game["distance"], game["difficulty"])
)

    # 撿取寶箱
    x = game["player_x"]
    y = HEIGHT - 1

    if game["field"][y][x] == "C":
        row = list(game["field"][y])
        row[x] = " "
        game["field"][y] = "".join(row)

        rewards = ["speed", "bullet", "clear", "bonus"]

        if not game["shield"]:
            rewards.append("shield")

        reward = random.choice(rewards)

        if reward == "speed":
            game["shoot_interval"] = max(
                1, game["shoot_interval"] - 1
            )
            print("射擊速度提升！")

        elif reward == "bullet":
            game["bullet_count"] += 1
            print("彈丸數量增加！")

        elif reward == "shield":
            game["shield"] = True
            print("獲得一次性護盾！")

        elif reward == "clear":
            game["field"] = [" " * WIDTH for _ in range(HEIGHT)]
            print("障害物をすべて除去！")

        elif reward == "bonus":
            game["distance"] += 1
            game["score"] += 10
            print("ボーナススコア +500！")

    # 更新子彈
    update_bullets(game)

    # 自動射擊
    game["shoot_timer"] += 1

    if game["shoot_timer"] >= game["shoot_interval"]:
        shoot(game)
        game["shoot_timer"] = 0

    # 更新距離與分數
    game["distance"] += 1
    game["score"] = game["distance"] * 10

    # 加速
    game["speed"] = max(
    MIN_INTERVAL / game["difficulty"]["speed"],
    (START_INTERVAL - game["distance"] * 0.001)
    / game["difficulty"]["speed"]
)

    # 碰撞判定
    cell = game["field"][HEIGHT - 1][game["player_x"]]

    if cell in ("A", "*"):
        if game["shield"]:
            game["shield"] = False

            row = list(game["field"][HEIGHT - 1])
            row[game["player_x"]] = " "
            game["field"][HEIGHT - 1] = "".join(row)

        else:
            game["alive"] = False

    

def draw_game(game):
    # ANSIのカーソル移動で画面を上書きする。Windows Terminal/VS Code推奨。
    sys.stdout.write("\x1b[H")
    print("=== ASCII SKI ===".ljust(WIDTH + 2))
    for y in range(HEIGHT):
        line = list(game["field"][y])
        for bullet in game["bullets"]:
            if bullet["y"] == y:
                line[bullet["x"]] = "^"
        if y == HEIGHT - 1:
            line[game["player_x"]] = "O" if game["alive"] else "X"
        print("|" + "".join(line) + "|")
    print("+" + "-" * WIDTH + "+")
    print(f"距離 {game['distance']:<5} 得点 {game['score']:<6} 速度 {1/game['speed']:.1f}行/秒    ")
    status = ("ゲームオーバー [R]でリスタート" if not game["alive"]
              else "滑走中" if game["running"] else "[Space]でスタート")
    print(status.ljust(WIDTH + 22))
    print("← →:方向変更  J:発射  Space:開始/停止  R:再開  Q:終了".ljust(WIDTH + 22))
    sys.stdout.flush()
    print(
    f"射擊間隔: {game['shoot_interval']} "
    f"彈丸數: {game['bullet_count']} "
    f"護盾: {'有' if game['shield'] else '無'}"
)


def main():
    if os.name != "nt":
        print("この版のスキーゲームはWindowsのVS Codeターミナル用です。")
        return
    # Windows 10/11のVS Code内蔵ターミナルを想定
    os.system("")
    game = start_game()
    sys.stdout.write("\x1b[2J\x1b[?25l")
    try:
        while True:
            key = get_key()
            if key in ("q", "\x1b"):
                break
            if key == "r":
                game = start_game()
            elif key == " ":
                if game["alive"]:
                    game["running"] = not game["running"]
            elif key in ("left", "a"):
                game["direction"] = -1
            elif key in ("right", "d"):
                game["direction"] = 1
            elif key == "j":
                shoot(game)
            if game["running"]:
                update_game(game)
            draw_game(game)
            time.sleep(game["speed"] if game["running"] else 0.08)
    finally:
        sys.stdout.write("\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
