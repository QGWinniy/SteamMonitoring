import os
import re
import requests
import time
from pathlib import Path


def find_steam_path():
    candidates = [
        Path.home() / ".steam" / "steam",
        Path.home() / ".local" / "share" / "Steam",
        Path("/mnt/c/Program Files (x86)/Steam"),
        Path("/mnt/c/Program Files/Steam"),
    ]
    for path in candidates:
        if (path / "logs" / "content_log.txt").exists():
            return str(path)
    return None


def get_game_name(appid):
    try:
        url = f"https://store.steampowered.com/api/appdetails?appids={appid}"
        resp = requests.get(url, timeout=5)
        data = resp.json()
        if str(appid) in data and data[str(appid)].get("success"):
            return data[str(appid)]["data"]["name"]
    except Exception:
        pass
    return None


def read_log_lines(log_path, tail_n=200):
    try:
        with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            return lines[-tail_n:] if len(lines) > tail_n else lines
    except Exception:
        return []


def is_download_completed(lines):
    for line in reversed(lines):
        if "starting commit" in line.lower() and ("/common/" in line or "\\common\\" in line):
            match = re.search(r"AppID (\d+) starting commit", line, re.IGNORECASE)
            if match:
                return True, match.group(1)
    return False, None


def find_active_appid(lines):
    for i in range(len(lines) - 1, -1, -1):
        if "Current download rate" in lines[i]:
            start = max(0, i - 100)
            for j in range(i, start - 1, -1):
                if "AppID" in lines[j] and (
                    "update started" in lines[j].lower() or
                    "downloading" in lines[j].lower() or
                    "app update changed" in lines[j].lower()
                ):
                    match = re.search(r"AppID (\d+)", lines[j])
                    if match:
                        return match.group(1)

    for line in reversed(lines):
        match = re.search(r"AppID (\d+).*?(?:update started|downloading)", line, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def get_download_speed(lines):
    for line in reversed(lines):
        match = re.search(r"Current download rate: ([\d.]+)\s*(Mbps|MB/s|KB/s)", line, re.IGNORECASE)
        if match:
            return f"{match.group(1)} {match.group(2)}"
    return None

def print_completed(appid):
    name = get_game_name(appid)
    game = f"{name} (AppID: {appid})" if name else f"AppID: {appid}"
    print(f"ЗАВЕРШЕНО: {game}")


def print_active(active_appid, lines):
    name = get_game_name(active_appid)
    game = f"{name} (AppID: {active_appid})" if name else f"AppID: {active_appid}"
    speed = get_download_speed(lines)
    status = f"Скорость: {speed}" if speed else "Скорость: —"
    print(f"АКТИВНО: {game} | {status}")


def print_no_activity():
    print("Нет активных загрузок")


def main():
    steam_path = find_steam_path()
    if not steam_path:
        print("Ошибка: Steam не найден или logs/content_log.txt отсутствует.")
        return

    log_path = os.path.join(steam_path, "logs", "content_log.txt")
    print(f"Steam найден: {steam_path}")
    print("Мониторинг загрузок каждую минуту... (Ctrl+C для остановки)\n")

    iteration = 0
    start_time = time.time()

    try:
        while True:
            iteration += 1
            print(f"--------------------------------------")

            lines = read_log_lines(log_path)

            completed, appid = is_download_completed(lines)
            if completed:
                print_completed(appid)
            else:
                active_appid = find_active_appid(lines)
                if active_appid:
                    print_active(active_appid, lines)
                else:
                    print_no_activity()

            time.sleep(60)

    except KeyboardInterrupt:
        print("\nМониторинг остановлен.")


if __name__ == "__main__":
    main()