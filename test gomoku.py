from pathlib import Path
import pytest
from gomoku import Desk, EMPTY, check_line


@pytest.mark.parametrize(
    "win_len, line, expected",
    [
        (4, f" X{EMPTY}XXXX{EMPTY}X", True),
        (5, f" X{EMPTY}XXXX{EMPTY}X", False),
        (5, f"{EMPTY}XOOOOOX{EMPTY}", True),
        (5, f"{EMPTY}{EMPTY}{EMPTY}{EMPTY}OOOOXXXXX", True),
        (3, f"XXX{EMPTY}{EMPTY}", True),
        (3, f"{EMPTY}OO{EMPTY}OO{EMPTY}", False),
        (4, "OOOO", True),
        (5, "XXXXXX", True),
        (5, f"{EMPTY * 10}", False),
        (3, "XO", False),
        (4, "XOOOXOOOX", False),
        (3, f"{EMPTY}X{EMPTY}OOO{EMPTY}", True),
    ],
)
qdef test_logic_1(win_len: int, line: str, expected: bool) -> None:
    assert check_line(line, win_len) is expected


def test_logic_2(tmp_path: Path) -> None:
    cases = [
        (
            "case_vertical_win.json",
            {"size": 5, "win_len": 3, "moves": [("c3", "X"), ("b2", "O"), ("c4", "X")]},
            "c5",
            "X",
            "Победа! Цепочка (X): C5, C4, C3",
        ),
        (
            "case_occupied.json",
            {"size": 5, "win_len": 3, "moves": [("c3", "X"), ("a1", "O"), ("d4", "X"), ("b2", "O")]},
            "c3",
            "X",
            "Ошибка: Ячейка C3 уже занята.",
        ),
        (
            "case_horizontal_win.json",
            {"size": 5, "win_len": 3, "moves": [("c3", "X"), ("a5", "O"), ("d4", "X"), ("b5", "O")]},
            "c5",
            "O",
            "Победа! Цепочка (O): A5, B5, C5",
        ),
        (
            "case_main_diag_win.json",
            {"size": 5, "win_len": 4, "moves": [("c3", "X"), ("a1", "O"), ("b2", "X"), ("d4", "X")]},
            "e5",
            "X",
            "Победа! Цепочка (X): E5, D4, C3, B2",
        ),
        (
            "case_continue.json",
            {"size": 5, "win_len": 4, "moves": [("c3", "X"), ("a1", "O"), ("b4", "X")]},
            "d2",
            "X",
            "Ход продолжен",
        ),
        (
            "case_anti_diag_win.json",
            {"size": 3, "win_len": 3, "moves": [("b2", "X"), ("a3", "O"), ("a1", "X")]},
            "c3",
            "X",
            "Победа! Цепочка (X): C3, B2, A1",
        ),
    ]

    for filename, state, coord, stone, expected_msg in cases:
        save_path = tmp_path / filename
        setup_desk = Desk(size=state["size"], win_len=state["win_len"])
        setup_desk.grid = [[EMPTY] * setup_desk.size for _ in range(setup_desk.size)]
        setup_desk.history = []
        for m_coord, m_stone in state["moves"]:
            setup_desk.move(m_coord, m_stone)
        setup_desk.save(save_path)

        desk = Desk.load(save_path)
        try:
            desk.move(coord, stone)
            win_chain = desk.find_win_line()
            if win_chain:
                coords = ", ".join(desk.from_coords(item.row, item.col) for item in win_chain)
                msg = f"Победа! Цепочка ({win_chain[0].stone}): {coords}"
            else:
                msg = "Ход продолжен"
        except Exception as err:
            msg = f"Ошибка: {err}"

        assert msg == expected_msg
