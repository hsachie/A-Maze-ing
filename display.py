"""迷路を文字で画面に出す。"""
from mazegen import MazeGenerator
from mazegen.generator import EAST, SOUTH

RESET = "\033[0m"
ENTRY_COLOUR = 32  # 緑
EXIT_COLOUR = 31  # 赤
PATH_COLOUR = 36  # 水色
WALL_COLOURS = [37, 33, 34, 35, 90]  # 白, 黄, 青, 紫, 灰


def paint(text: str, colour: int) -> str:
    """文字に色を付ける.

    Args:
        text: 色を付けたい文字。
        colour: 色の番号(31=赤, 32=緑 など)。

    Returns:
        色の合図を付けた文字。
    """
    return f"\033[{colour}m{text}{RESET}"


def render_maze(
    gen: MazeGenerator, show_path: bool = False, wall_colour: int = 37
) -> str:
    """迷路を、文字の絵にして返す.

    Args:
        gen: 表示する迷路。
        show_path: True なら最短の道も表示する。
        wall_colour: 壁の色の番号。

    Returns:
        迷路の絵。
    """
    path = set(gen.solution_cells()) if show_path else set()
    lines = [paint("+" + "--+" * gen.width, wall_colour)]
    for y in range(gen.height):
        row = paint("|", wall_colour)
        under = "+"
        for x in range(gen.width):
            if (x, y) == gen.entry:
                inside = paint("IN", ENTRY_COLOUR)
            elif (x, y) == gen.exit:
                inside = paint("EX", EXIT_COLOUR)
            elif (x, y) in gen.pattern_cells:
                inside = "██"
            elif (x, y) in path:
                inside = paint("**", PATH_COLOUR)
            else:
                inside = "  "
            cell = gen.grid[y][x]
            row += inside + (paint("|", wall_colour) if cell & EAST else " ")
            under += ("--" if cell & SOUTH else "  ") + "+"
        lines.append(row)
        lines.append(paint(under, wall_colour))
    return "\n".join(lines)
