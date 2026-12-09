"""迷路生成モジュール(作成中)。"""

import random
from collections import deque

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_WALLS = NORTH | EAST | SOUTH | WEST  # 15


class MazeGenerator:
    """迷路を生成するクラス。"""

    def __init__(
        self,
        width: int,
        height: int,
        entry: tuple[int, int] | None = None,
        exit: tuple[int, int] | None = None,
        seed: int | None = None,
    ) -> None:
        """空の迷路(全部のマスに壁がある)を作る.

        Args:
            width: 迷路の幅。
            height: 迷路の高さ。
            entry: 入口の座標 (x, y)。省略すると左上。
            exit: 出口の座標 (x, y)。省略すると右下。
            seed: 乱数のシード。同じ数字なら、同じ迷路ができる。

        Raises:
            ValueError: 入口か出口が迷路の外にある、または同じ場所の場合。
        """
        self.width = width
        self.height = height
        self.entry = entry if entry is not None else (0, 0)
        self.exit = exit if exit is not None else (width - 1, height - 1)
        for x, y in (self.entry, self.exit):
            if not (0 <= x < width and 0 <= y < height):
                raise ValueError(f"入口か出口が迷路の外です: {x},{y}")
        if self.entry == self.exit:
            raise ValueError("入口と出口は別の座標にしてください")
        self.solution = ""  # 最短の道("ESSE" のような文字)
        self.seed = seed
        self._rng = random.Random(seed)
        self.grid: list[list[int]] = [
            [ALL_WALLS] * width for _ in range(height)
        ]

    def generate(self) -> None:
        """壁を壊して、全部のマスに行ける迷路を作る(穴掘り法)."""
        self.grid = [[ALL_WALLS] * self.width for _ in range(self.height)]
        start = self.entry
        visited = {start}  # 行ったマス
        stack = [start]  # 戻る道
        while stack:
            x, y = stack[-1]  # いるマス(戻る道の一番後ろ)
            choices = self._unvisited_neighbours(x, y, visited)
            if choices:
                # 行ける隣がある:ランダムに1つ選んで、壁を壊して進む
                direction, nx, ny = self._rng.choice(choices)
                self.open_wall(x, y, direction)
                visited.add((nx, ny))
                stack.append((nx, ny))
            else:
                # 行き止まり:1つ前のマスに戻る
                stack.pop()
        self.solution = self.solve()

    def solve(self) -> str:
        """入口から出口までの、いちばん短い道を探す.

        Returns:
            進む向きを N, E, S, W の文字でつないだもの。例: "ESSE"。

        Raises:
            ValueError: 出口に行けない場合。
        """
        start = self.entry
        goal = self.exit
        # came_from[マス] = (そのマスに来る前のマス, 進んだ向きの文字)
        came_from: dict[tuple[int, int], tuple[tuple[int, int], str]] = {}
        seen = {start}  # もう調べたマス
        queue = deque([start])  # これから調べるマス(近い順)
        while queue:
            x, y = queue.popleft()
            if (x, y) == goal:
                break
            for letter, nx, ny in self._open_neighbours(x, y):
                if (nx, ny) not in seen:
                    seen.add((nx, ny))
                    came_from[(nx, ny)] = ((x, y), letter)
                    queue.append((nx, ny))
        if goal not in came_from:
            raise ValueError("出口に行けません")
        # 出口から入口へ、来た道を逆にたどる
        letters: list[str] = []
        cell = goal
        while cell != start:
            cell, letter = came_from[cell]
            letters.append(letter)
        letters.reverse()
        return "".join(letters)

    def _open_neighbours(
        self, x: int, y: int
    ) -> list[tuple[str, int, int]]:
        """壁がなくて、行ける隣のマスを集める.

        Args:
            x: いるマスの横の位置。
            y: いるマスの縦の位置。

        Returns:
            (向きの文字, 隣の x, 隣の y) のリスト。
        """
        found: list[tuple[str, int, int]] = []
        cell = self.grid[y][x]
        if not cell & NORTH:
            found.append(("N", x, y - 1))
        if not cell & EAST:
            found.append(("E", x + 1, y))
        if not cell & SOUTH:
            found.append(("S", x, y + 1))
        if not cell & WEST:
            found.append(("W", x - 1, y))
        return found

    def _unvisited_neighbours(
        self, x: int, y: int, visited: set[tuple[int, int]]
    ) -> list[tuple[int, int, int]]:
        """まだ行っていない隣のマスを集める.

        Args:
            x: いるマスの横の位置。
            y: いるマスの縦の位置。
            visited: もう行ったマスの一覧。

        Returns:
            (向き, 隣の x, 隣の y) のリスト。
        """
        found: list[tuple[int, int, int]] = []
        if y > 0 and (x, y - 1) not in visited:
            found.append((NORTH, x, y - 1))
        if x < self.width - 1 and (x + 1, y) not in visited:
            found.append((EAST, x + 1, y))
        if y < self.height - 1 and (x, y + 1) not in visited:
            found.append((SOUTH, x, y + 1))
        if x > 0 and (x - 1, y) not in visited:
            found.append((WEST, x - 1, y))
        return found

    def to_hex_lines(self) -> list[str]:
        """出力ファイル形式(1マス=16進1桁)の行を返す.

        Returns:
            各行が16進数の文字列になったリスト。
        """
        return [
            "".join(f"{value:x}" for value in row) for row in self.grid
        ]

    def open_wall(self, x: int, y: int, direction: int) -> None:
        """マス (x, y) の、指定した向きの壁を壊す.

        隣のマスの、向かい側の壁も一緒に壊す。

        Args:
            x: マスの横の位置。
            y: マスの縦の位置。
            direction: 壊す壁の向き(NORTH, EAST, SOUTH, WEST)。

        Raises:
            ValueError: 隣のマスが迷路の外にある場合。
        """
        # 隣のマスの場所(nx, ny)と、隣で壊す壁の向き(opposite)を決める
        nx = x
        ny = y
        if direction == EAST:
            nx = x + 1
            opposite = WEST
        elif direction == WEST:
            nx = x - 1
            opposite = EAST
        elif direction == SOUTH:
            ny = y + 1
            opposite = NORTH
        else:
            ny = y - 1
            opposite = SOUTH
        if not (0 <= nx < self.width and 0 <= ny < self.height):
            raise ValueError("迷路の外の壁は壊せません")
        if self.grid[y][x] & direction:
            self.grid[y][x] -= direction
        if self.grid[ny][nx] & opposite:
            self.grid[ny][nx] -= opposite

    def solution_cells(self) -> list[tuple[int, int]]:
        """最短の道が通るマスの座標を、入口から順に返す.

        Returns:
            入口から出口までの座標のリスト。
        """
        x, y = self.entry
        cells = [(x, y)]
        for letter in self.solution:
            if letter == "N":
                y -= 1
            elif letter == "E":
                x += 1
            elif letter == "S":
                y += 1
            else:
                x -= 1
            cells.append((x, y))
        return cells

    def _dead_end(self, x: int, y: int) -> bool:
        """マス (x, y) が行き止まりか調べる(不完全迷路用).

        行き止まりとは、壁が3枚あるマスのこと。

        Args:
            x: マスの横の位置。
            y: マスの縦の位置。

        Returns:
            行き止まりなら True、そうでなければ False。
        """
        cell = self.grid[y][x]  # マスの値(壁の情報)を取り出す
        walls = 0
        for direction in (NORTH, EAST, SOUTH, WEST):
            if cell & direction:
                walls += 1
        return walls == 3

    def _open_area(self, x0: int, y0: int) -> bool:
        """(x0, y0) を左上とする3×3が、開けた場所(中に壁がない)か調べる.

        Args:
            x0: 3×3の左上のマスの横の位置。
            y0: 3×3の左上のマスの縦の位置。

        Returns:
            開けた場所なら True、そうでなければ False。
        """
        for y in range(y0, y0 + 3):
            for x in range(x0, x0 + 3):
                if not (0 <= x < self.width and 0 <= y < self.height):
                    return False
                cell = self.grid[y][x]
                if x < x0 + 2 and cell & EAST:
                    return False
                if y < y0 + 2 and cell & SOUTH:
                    return False
        return True
