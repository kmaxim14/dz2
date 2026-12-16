import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from string import ascii_uppercase
from typing import NamedTuple

EMPTY = chr(183)
STONE_X = "X"
STONE_O = "O"
AUTOSAVE_FILE = Path(".gomoku_autosave.json")

HELP_TEXT = """Доступные команды:
  q         - завершить игру
  sq        - сохранить игру и выйти (автосохранение)
  ?         - показать эту справку
  =         - начать новую игру
  -         - отменить последний ход (кроме центрального X)
  -N        - отменить N последних ходов (кроме центрального X)
  b2        - поставить очередной камень (X или O) в клетку b2
  c3 x      - поставить указанный камень (X или O) в клетку c3
  s <имя>   - сохранить игру в json-файл с указанным именем
  l <имя>   - загрузить игру из json-файла с указанным именем
  l         - показать все доступные сохранения
"""


class Move(NamedTuple):
    row: int
    col: int
    stone: str


def check_line(line: Sequence[str | Move], win_len: int) -> bool:
    count = 0
    prev = ""
    for item in line:
        s = item.stone if isinstance(item, Move) else item
        count = count + 1 if s in (STONE_X, STONE_O) and s == prev else int(s in (STONE_X, STONE_O))
        if count >= win_len:
            return True
        prev = s
    return False


class Desk:
    def __init__(self, size: int = 15, win_len: int = 5):
        if size not in range(3, 26, 2):
            raise ValueError("Размер поля должен быть нечётным числом от 3 до 25.")
        if win_len not in range(3, 6):
            raise ValueError("Длина победной цепочки должна быть от 3 до 5.")
        if win_len > size:
            raise ValueError("Длина победной цепочки не может превышать размер поля.")
        self.size = size
        self.win_len = win_len
        self.grid: list[list[str]] = []
        self.history: list[Move] = []
        self.next_stone = STONE_O
        self.start()

    def start(self) -> None:
        self.grid = [[EMPTY] * self.size for _ in range(self.size)]
        center = self.size // 2
        self.grid[center][center] = STONE_X
        self.history = [Move(center, center, STONE_X)]
        self.next_stone = STONE_O

    def to_coords(self, coord_str: str) -> tuple[int, int]:
        coord_str = coord_str.strip().upper()
        if len(coord_str) < 2 or not coord_str[0].isalpha() or not coord_str[1:].isdigit():
            raise ValueError(f"Некорректные координаты: {coord_str}")
        col_char = coord_str[0]
        if col_char not in ascii_uppercase[:self.size]:
            raise ValueError(f"Столбец вне диапазона: {col_char}")
        col = ascii_uppercase.index(col_char)
        row_num = int(coord_str[1:])
        if not (1 <= row_num <= self.size):
            raise ValueError(f"Строка вне диапазона: {row_num}")
        return self.size - row_num, col

    def from_coords(self, row: int, col: int) -> str:
        return f"{ascii_uppercase[col]}{self.size - row}"

    def show(self) -> None:
        letters = "   " + " ".join(ascii_uppercase[:self.size])
        print(letters)
        for r in range(self.size):
            row_num = self.size - r
            cells = " ".join(self.grid[r])
            print(f"{row_num:2d} {cells} {row_num}")
        print(letters)

    def move(self, coord_str: str, stone: str | None = None) -> Move:
        row, col = self.to_coords(coord_str)
        if self.grid[row][col] != EMPTY:
            raise ValueError(f"Ячейка {coord_str.upper()} уже занята.")
        chosen_stone = stone.upper() if stone else self.next_stone
        if chosen_stone not in (STONE_X, STONE_O):
            raise ValueError(f"Недопустимый символ камня: {chosen_stone}")
        self.grid[row][col] = chosen_stone
        m = Move(row, col, chosen_stone)
        self.history.append(m)
        self.next_stone = STONE_O if chosen_stone == STONE_X else STONE_X
        return m

    def undo(self, steps: int = 1) -> None:
        if steps < 1:
            raise ValueError("Количество отменяемых ходов должно быть положительным.")
        if len(self.history) <= 1:
            raise ValueError("Нельзя отменить первый центральный ход.")
        actual_steps = min(steps, len(self.history) - 1)
        for _ in range(actual_steps):
            last = self.history.pop()
            self.grid[last.row][last.col] = EMPTY
        self.next_stone = STONE_O if self.history[-1].stone == STONE_X else STONE_X

    def find_win_line(self) -> list[Move]:
        if not self.history:
            return []
        last = self.history[-1]
        for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
            r, c = last.row, last.col
            while 0 <= r - dr < self.size and 0 <= c - dc < self.size and self.grid[r - dr][c - dc] == last.stone:
                r -= dr
                c -= dc
            chain: list[Move] = []
            while 0 <= r < self.size and 0 <= c < self.size and self.grid[r][c] == last.stone:
                chain.append(Move(r, c, last.stone))
                r += dr
                c += dc
            if check_line(chain, self.win_len):
                return chain
        return []

    def save(self, filepath: Path) -> None:
        data = {
            "size": self.size,
            "win_len": self.win_len,
            "next_stone": self.next_stone,
            "history": [[m.row, m.col, m.stone] for m in self.history],
        }
        filepath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def load(filepath: Path) -> "Desk":
        if not filepath.exists():
            raise FileNotFoundError(f"Файл {filepath} не найден.")
        data = json.loads(filepath.read_text(encoding="utf-8"))
        desk = Desk(size=data["size"], win_len=data["win_len"])
        desk.grid = [[EMPTY] * desk.size for _ in range(desk.size)]
        desk.history = []
        for r, c, s in data["history"]:
            if not (0 <= r < desk.size and 0 <= c < desk.size) or s not in (STONE_X, STONE_O):
                raise ValueError("Некорректные данные хода в файле сохранения.")
            desk.grid[r][c] = s
            desk.history.append(Move(r, c, s))
        if data["next_stone"] not in (STONE_X, STONE_O):
            raise ValueError("Некорректный символ следующего хода в файле сохранения.")
        desk.next_stone = data["next_stone"]
        return desk


def resolve_save_path(name: str) -> Path:
    return Path(name if name.lower().endswith(".json") else f"{name}.json")


def list_saves() -> list[str]:
    return sorted(p.stem for p in Path(".").glob("*.json") if p.name != AUTOSAVE_FILE.name)


def format_prompt(desk: Desk) -> str:
    last = desk.history[-1]
    return f"[Ход: {desk.from_coords(last.row, last.col)} ({last.stone})] > "


def main(size_arg: int | None = None, win_arg: int | None = None) -> None:
    desk: Desk | None = None
    if size_arg is None and win_arg is None and AUTOSAVE_FILE.exists():
        try:
            desk = Desk.load(AUTOSAVE_FILE)
            print("Восстановлено автосохранение.")
        except Exception as err:
            print(f"Не удалось загрузить автосохранение: {err}")
        finally:
            AUTOSAVE_FILE.unlink(missing_ok=True)
    else:
        AUTOSAVE_FILE.unlink(missing_ok=True)

    if desk is None:
        desk = Desk(size=size_arg or 15, win_len=win_arg or 5)

    while True:
        desk.show()
        try:
            raw = input(format_prompt(desk)).strip()
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()

            if cmd == "q":
                break
            elif cmd == "sq":
                desk.save(AUTOSAVE_FILE)
                print("Игра сохранена. Выход.")
                break
            elif cmd == "?":
                print(HELP_TEXT)
            elif cmd == "=":
                desk.start()
            elif cmd.startswith("-"):
                steps = 1 if cmd == "-" else int(cmd[1:])
                desk.undo(steps)
            elif cmd == "s" and len(parts) == 2:
                path = resolve_save_path(parts[1])
                desk.save(path)
                print(f"Сохранено в {path}")
            elif cmd == "l":
                if len(parts) == 1:
                    saves = list_saves()
                    print("Доступные сохранения:", ", ".join(saves) if saves else "нет")
                elif len(parts) == 2:
                    desk = Desk.load(resolve_save_path(parts[1]))
                else:
                    print("Неверный формат команды загрузки.")
            else:
                if len(parts) > 2:
                    raise ValueError("Неизвестная команда или лишние параметры.")
                stone = parts[1] if len(parts) == 2 else None
                desk.move(parts[0], stone)
                win_chain = desk.find_win_line()
                if win_chain:
                    coords = ", ".join(desk.from_coords(item.row, item.col) for item in win_chain)
                    print(f"Победа! Цепочка ({win_chain[0].stone}): {coords}")
        except Exception as err:
            print(f"Ошибка: {err}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Консольная игра Гомоку")
    parser.add_argument("-s", type=int, default=None, help="Размер поля (нечетное от 3 до 25)")
    parser.add_argument("-w", type=int, default=None, help="Длина победной цепочки (от 3 до 5)")
    args = parser.parse_args()
    main(size_arg=args.s, win_arg=args.w)
