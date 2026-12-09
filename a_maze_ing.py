"""A-Maze-ing: メインプログラム。"""

import sys

from config_parser import ConfigError, load_config
from mazegen import MazeGenerator   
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
    gen = MazeGenerator(config.width, config.height, config.entry,config.exit)
    gen.generate()
    write_output(gen, config.output_file)  
    print("\n".join(gen.to_hex_lines()))
    print(gen.solution)
    return 0


if __name__ == "__main__":
    sys.exit(main())
