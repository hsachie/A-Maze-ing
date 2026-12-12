"""A-Maze-ing: メインプログラム。"""

import sys

from config_parser import ConfigError, load_config
from display import WALL_COLOURS, render_maze
from mazegen import MazeGenerator


MENU = """=== A-Maze-ing ===
1. Re-generate a new maze（迷路を作り直す）
2. Show / Hide the shortest path（最短の道を表示/非表示）
3. Rotate the wall colours（壁の色を変える）
4. Quit（終了）"""


def write_output(gen: MazeGenerator, path: str) -> None:
    """迷路を出力ファイルに書き出す.

    Args:
        gen: 書き出す迷路。
        path: 出力ファイルのパス。
    """

    lines = gen.to_hex_lines()
    lines.append("")
    lines.append(f"{gen.entry[0]},{gen.entry[1]}")
    lines.append(f"{gen.exit[0]},{gen.exit[1]}")
    lines.append(gen.solution)
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(lines) + "\n")


def interactive(gen: MazeGenerator, output_file: str) -> None:
    """迷路とメニューを表示し、入力された番号に合わせて動く.

    Args:
        gen: 表示する迷路。
        output_file: 作り直したときに書き出すファイル名。
    """
    show_path = False
    wall_index = 0
    while True:
        print(render_maze(gen, show_path, WALL_COLOURS[wall_index]))
        print(MENU)
        try:
            choice = input("Choice? (1-4): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if choice == "1":
            gen.generate()
            write_output(gen, output_file)
        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            wall_index = (wall_index + 1) % len(WALL_COLOURS)
        elif choice == "4":
            return
        else:
            print("1〜4 の数字を入力してください")


def main() -> int:
    """プログラムの入口。

    Returns:
        終了コード(成功なら0)。
    """
    if len(sys.argv) != 2:
        print("使い方: python3 a_maze_ing.py config.txt")
        return 1
    try:
        config = load_config(sys.argv[1])
    except ConfigError as err:
        print(f"設定エラー: {err}")
        return 1
    print(config)
    gen = MazeGenerator(
        config.width,
        config.height,
        config.entry,
        config.exit,
        perfect=config.perfect,
        seed=config.seed,
    )
    gen.generate()
    if not gen.pattern_cells:
        print(
            "配置エラー: この迷路の大きさと入口・出口の位置では"
            "「42」を配置できないため、省略します。",
            file=sys.stderr,
        )
    write_output(gen, config.output_file)
    interactive(gen, config.output_file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
