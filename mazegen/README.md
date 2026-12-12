# mazegen

Python 3.10 以降で使える迷路ジェネレーターです。座標は左上を原点とする `(x, y)` で指定します。

```python
from mazegen import MazeGenerator

maze = MazeGenerator(20, 15, entry=(0, 0), exit=(19, 14), seed=42)
maze.generate()
print(maze.grid[0][0])      # 北=1、東=2、南=4、西=8。立っているビットが壁
print(maze.solution)        # 入口から出口までの最短経路を NESW で表した文字列
print(maze.solution_cells())  # 入口と出口を含む、経路上の座標のリスト
```

`perfect=True` でループのない完全迷路を生成します。既定の `False` は独立なループを2つ以上作ります。入口と出口、または非完全迷路の寸法が不適切な場合は `ValueError` が発生します。

入口と出口を省略すると左上と右下を使います。同じシードの `generate()` は最初の迷路を再現し、`generate(next_maze=True)` は乱数列を進めます。`seed` の省略時は乱数を自動で初期化します。

`pattern_cells` は「42」の座標の集合です。配置できない場合は空集合です。`to_hex_lines()` は1マスを16進数1桁で表した行のリストを返します。
