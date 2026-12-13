"""A-Maze-ing: メインプログラム。"""

import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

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
    if not os.path.basename(path) or not Path(path).parent.is_dir():
        raise OSError(f"出力ファイルのパスが正しくありません: {path}")
    target = Path(os.path.realpath(path))
    if target.is_symlink():
        raise OSError(f"出力先のリンクが循環しています: {path}")
    if target.exists():
        if not target.is_file():
            raise OSError(f"通常のファイルを指定してください: {path}")
        if not os.access(target, os.W_OK):
            raise PermissionError(f"書き込み権限がありません: {path}")
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            dir=target.parent, delete=False,
        ) as file:
            temporary = Path(file.name)
            file.write("\n".join(lines) + "\n")
        if target.exists():
            temporary.chmod(target.stat().st_mode)
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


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
            gen.generate(next_maze=True)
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
        print("使い方: python3 a_maze_ing.py config.txt", file=sys.stderr)
        return 1
    try:
        config = load_config(sys.argv[1])
        output = Path(os.path.realpath(config.output_file))
        if output.exists() and output.samefile(sys.argv[1]):
            raise ConfigError("OUTPUT_FILE には設定ファイルと別のパスを指定してください")
        gen = MazeGenerator(
            config.width, config.height, config.entry, config.exit,
            perfect=config.perfect, seed=config.seed,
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
    except ConfigError as err:
        print(f"設定エラー: {err}", file=sys.stderr)
    except (OSError, ValueError) as err:
        print(f"実行エラー: {err}", file=sys.stderr)
    except (MemoryError, OverflowError):
        print("迷路が大きすぎます。幅または高さを小さくしてください", file=sys.stderr)
    except KeyboardInterrupt:
        return 130
    else:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
