"""迷路の生成と最短経路の探索。"""

import random
from collections import deque

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_WALLS = NORTH | EAST | SOUTH | WEST  # 15
PATTERN_42 = (
    "#...###",
    "#.....#",
    "###.###",
    "..#.#..",
    "..#.###",
)


class MazeGenerator:
    """迷路を生成するクラス。"""

    def __init__(
        self,
        width: int,
        height: int,
        entry: tuple[int, int] | None = None,
        exit: tuple[int, int] | None = None,
        seed: int | None = None,
        perfect: bool = False,
    ) -> None:
        """空の迷路(全部のマスに壁がある)を作る.

        Args:
            width: 迷路の幅。
            height: 迷路の高さ。
            entry: 入口の座標 (x, y)。省略すると左上。
            exit: 出口の座標 (x, y)。省略すると右下。
            seed: 乱数のシード。同じ数字なら、同じ迷路ができる。
            perfect: True なら完全迷路。False なら複数のループを作る。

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
        # 全ての内壁を開いた長方形でも、独立なループはこの数が上限。
        if not perfect and (width - 1) * (height - 1) < 2:
            raise ValueError("このサイズでは2つのループを作れません。"
                             "サイズを広げるか PERFECT=True にしてください")
        self.solution = ""  # 最短の道("ESSE" のような文字)
        self.seed = seed
        self.perfect = perfect
        self.pattern_cells = self._place_pattern()
        self._rng = random.Random(seed)
        self.grid: list[list[int]] = [
            [ALL_WALLS] * width for _ in range(height)
        ]

    def _place_pattern(self) -> frozenset[tuple[int, int]]:
        """中央付近に42を置き、余白を取れないときは端も試す。"""
        patterns: list[tuple[str, ...]] = [PATTERN_42]
        if not self.perfect:
            # 「2」のくぼみを2マス幅にすると、その中でも折り返せる。
            top, upper, middle, lower, bottom = PATTERN_42
            tall = (top, upper, upper, middle, lower, lower, bottom)
            patterns.insert(0, tall)
        for margin in (1, 0):
            for pattern in patterns:
                cells = self._fit_pattern(pattern, margin)
                if cells:
                    return cells
        return frozenset()

    def _fit_pattern(
        self, pattern: tuple[str, ...], margin: int
    ) -> frozenset[tuple[int, int]]:
        """指定した字形が収まる位置を中央から順に探す。"""
        width, height = len(pattern[0]), len(pattern)
        max_x = self.width - width - margin
        max_y = self.height - height - margin
        if max_x < margin or max_y < margin:
            return frozenset()

        centre = (self.width // 2, self.height // 2)
        reserved = {self.entry, self.exit}
        if not self.perfect:
            reserved.add(centre)
            reserved.update((x, y) for x in (0, self.width - 1)
                            for y in (0, self.height - 1))
        origin = (centre[0] - width // 2, centre[1] - height // 2)
        queue = deque([origin])
        seen = {origin}
        while queue:
            left, top = queue.popleft()
            cells = frozenset(
                (left + x, top + y)
                for y, row in enumerate(pattern)
                for x, mark in enumerate(row) if mark == "#"
            )
            if cells.isdisjoint(reserved):
                if margin or self._edge_pattern_fits(cells):
                    return cells
            for x, y in ((left - 1, top), (left + 1, top),
                         (left, top - 1), (left, top + 1)):
                if (margin <= x <= max_x and margin <= y <= max_y
                        and (x, y) not in seen):
                    seen.add((x, y))
                    queue.append((x, y))
        return frozenset()

    def _edge_pattern_fits(self, cells: frozenset[tuple[int, int]]) -> bool:
        """端に置いた42が通路を分断せず、必要なループを作れるか調べる。"""
        # 字形から2マス先までを調べる。その外は障害物のない長方形で、
        # 切り詰めた側には丸々2列（または2行）の通路とループが残る。
        xs, ys = zip(*cells)
        columns = range(max(0, min(xs) - 2), min(self.width, max(xs) + 3))
        rows = range(max(0, min(ys) - 2), min(self.height, max(ys) + 3))
        free = {
            (x, y) for y in rows for x in columns if (x, y) not in cells
        }
        start = next(iter(free))
        seen = {start}
        stack = [start]
        degree_sum = 0
        dead_ends = 0
        while stack:
            x, y = stack.pop()
            degree = 0
            for point in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if point in free:
                    degree += 1
                    if point not in seen:
                        seen.add(point)
                        stack.append(point)
            degree_sum += degree
            if degree == 1:
                dead_ends += 1
        if seen != free:
            return False
        # 連結グラフの独立ループ数は辺数 - 頂点数 + 1。
        loops = degree_sum // 2 - len(free) + 1
        return self.perfect or (loops >= 2 and dead_ends <= 2)

    def generate(self, *, next_maze: bool = False) -> None:
        """42を囲む壁を残して生成する。next_maze は同じ乱数列の次を使う。"""
        if not next_maze:
            self._rng.seed(self.seed)
        self.grid = [[ALL_WALLS] * self.width for _ in range(self.height)]
        start = self.entry
        visited = {start} | self.pattern_cells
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
        if not self.perfect:
            self._remove_dead_ends()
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
        # 出口から入口へ、来た道を逆にたどって letters に追加する(向きは逆順になる)
        letters: list[str] = []
        cell = goal
        while cell != start:
            cell, letter = came_from[cell]
            letters.append(letter)
        letters.reverse()  # 入口からの順番に直す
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
            ValueError: 外壁または42のマスの壁を指定した場合。
        """
        # 隣のマスの場所(nx, ny)と、隣で壊す壁の向き(opposite)を決める
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise ValueError("指定されたマスが迷路の外です")
        if direction not in (NORTH, EAST, SOUTH, WEST):
            raise ValueError("方角には NORTH, EAST, SOUTH, WEST を指定してください")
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
        if (x, y) in self.pattern_cells or (nx, ny) in self.pattern_cells:
            raise ValueError("42のマスの壁は壊せません")
        if self.grid[y][x] & direction:
            self.grid[y][x] -= direction
        if self.grid[ny][nx] & opposite:
            self.grid[ny][nx] -= opposite

    def solution_cells(self) -> list[tuple[int, int]]:
        """最短の道が通るマスの座標を、入口から順に返す(display.py,画面に表示する).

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

    def _wall_count(self, x: int, y: int) -> int:
        """マス (x, y) の、壁の枚数を数える.

        Args:
            x: マスの横の位置。
            y: マスの縦の位置。

        Returns:
            壁の枚数(0〜4)。
        """
        cell = self.grid[y][x]
        wall = 0
        for direction in (NORTH, EAST, SOUTH, WEST):
            if cell & direction:
                wall += 1
        return wall

    def dead_end_cells(self) -> list[tuple[int, int]]:
        """行き止まり(壁が3枚のマス)の座標を集める.

        Returns:
            行き止まりのマスの座標のリスト。
        """
        found: list[tuple[int, int]] = []
        for y in range(self.height):
            for x in range(self.width):
                if self._wall_count(x, y) == 3:
                    found.append((x, y))
        return found

    def _is_open_block(self, x0: int, y0: int) -> bool:
        """(x0, y0) を左上とする 3×3 が、広場(内側に壁がない)か調べる.

        Args:
            x0: 3×3 の左上の、横の位置。
            y0: 3×3 の左上の、縦の位置。

        Returns:
            内側に壁が1枚もなければ True。
        """
        for y in (y0, y0 + 1, y0 + 2):
            for x in (x0, x0 + 1, x0 + 2):
                if x < x0 + 2 and self.grid[y][x] & EAST:
                    return False
                if y < y0 + 2 and self.grid[y][x] & SOUTH:
                    return False
        return True

    def has_open_area(self) -> bool:
        """迷路のどこかに、3×3 の広場があるか調べる.

        3×3 のわくを、1マスずつずらしながら、全部の場所で調べる。

        Returns:
            広場が1つでもあれば True。
        """
        for y0 in range(self.height - 2):
            for x0 in range(self.width - 2):
                if self._is_open_block(x0, y0):
                    return True
        return False

    def _closed_neighbours(self, x: int, y: int) -> list[tuple[int, int, int]]:
        """壁で仕切られている、迷路の中の隣のマスを集める.

        Args:
            x: いるマスの横の位置。
            y: いるマスの縦の位置。

        Returns:
            (向き, 隣の x, 隣の y) のリスト。
        """
        found: list[tuple[int, int, int]] = []
        cell = self.grid[y][x]
        if y > 0 and cell & NORTH:
            found.append((NORTH, x, y - 1))
        if x < self.width - 1 and cell & EAST:
            found.append((EAST, x + 1, y))
        if y < self.height - 1 and cell & SOUTH:
            found.append((SOUTH, x, y + 1))
        if x > 0 and cell & WEST:
            found.append((WEST, x - 1, y))
        return found

    def _remove_dead_ends(self) -> None:
        """行き止まりを開き、独立なループを2つ以上作る。"""
        loops = 0  # 穴掘り直後は木。内壁を1枚開くたびにループが1つ増える。
        for x, y in self.dead_end_cells():
            if self._wall_count(x, y) != 3:
                continue  # ↓の処理を飛ばして、次のマスへ
            choices = self._closed_neighbours(x, y)
            self._rng.shuffle(choices)
            for direction, nx, ny in choices:
                if (nx, ny) in self.pattern_cells:
                    continue
                self.open_wall(x, y, direction)
                loops += 1
                break

        if loops < 2:
            for y in range(self.height):
                for x in range(self.width):
                    if (x, y) in self.pattern_cells:
                        continue
                    for direction, nx, ny in self._closed_neighbours(x, y):
                        if (nx, ny) not in self.pattern_cells:
                            self.open_wall(x, y, direction)
                            loops += 1
                            if loops == 2:
                                return
            raise ValueError("通路に2つのループを配置できません")

        # 3×3の広場だけを分割する。中央とその北隣には他の通路が
        # それぞれ3本・2本以上残り、左右からも迂回できる。
        for top in range(self.height - 2):
            for left in range(self.width - 2):
                if self._is_open_block(left, top):
                    self.grid[top + 1][left + 1] |= NORTH
                    self.grid[top][left + 1] |= SOUTH
