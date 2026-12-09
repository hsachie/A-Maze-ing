"""迷路を文字で画面に出す。"""
from mazegen import MazeGenerator
from mazegen.generator import EAST, SOUTH

def render_maze(gen: MazeGenerator) -> str:
    """迷路を、文字の絵にして返す.

    Args:
        gen: 表示する迷路。

    Returns:
        迷路の絵。
    """
    lines = ["+" + "--+" * gen.width]
    for y in range(gen.height):
        row = "|"
        under = "+"
        for x in range(gen.width):
            cell = gen.grid[y][x]
            row += "  " + ("|" if cell & EAST else " ")
            under += ("--" if cell & SOUTH else "  ") + "+"
        lines.append(row)
        lines.append(under)
    return "\n".join(lines)