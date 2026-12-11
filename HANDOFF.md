# 引き継ぎメモ（A-Maze-ing）

2026-12-11 時点の状況です。課題文（A-Maze-ing v2.3）に沿って進めています。
**このファイルは引き継ぎ用です。提出前に消してください。**

---

## 1. まず動かしてみる

```sh
python3 a_maze_ing.py config.txt
```

迷路とメニューが出ます（`1` 作り直し、`2` 最短経路、`3` 壁の色、`4` 終了）。

チェックは次のコマンドで、今はどちらもエラーなしです。

```sh
make lint    # flake8 と mypy
```

ファイルを書き出さずに迷路だけ見たいときは、これが便利です。

```sh
python -c "from mazegen import MazeGenerator; from display import render_maze; g = MazeGenerator(20, 15, seed=1); g.generate(); print(render_maze(g, show_path=True))"
```

---

## 2. 全体の流れ

```
config.txt
   │  load_config()                      … config_parser.py
   ▼
config（Config のインスタンス）
   │  MazeGenerator(config.width, ..., perfect=..., seed=...)
   ▼
gen（MazeGenerator のインスタンス）       … mazegen/generator.py
   │  gen.generate()
   │    ├─ 穴掘り法で完全迷路を作る
   │    ├─ PERFECT=False なら _remove_dead_ends()
   │    └─ solve() で最短経路を探して gen.solution に入れる
   ▼
write_output(gen, ...)  → maze.txt     … a_maze_ing.py
   ▼
interactive(gen, ...)   → メニュー        … a_maze_ing.py
   │  render_maze(gen, show_path, 壁の色) … display.py
   ▼
画面
```

---

## 3. ファイルと関数の説明

### `a_maze_ing.py`（メイン）
| 関数・定数 | 何をするか |
|---|---|
| `MENU` | メニューの文字 |
| `write_output(gen, path)` | `to_hex_lines()` の行 + 空行 + 入口 + 出口 + 経路 を書き出す。全部の行が `\n` で終わる |
| `interactive(gen, output_file)` | `while True` で「表示 → 入力待ち → 状態を変える」をくり返す。Ctrl+C でも静かに終わる |
| `main()` | 引数チェック → 設定を読む（`ConfigError` を受け止める）→ 迷路を作る → 書き出す → メニュー |

### `config_parser.py`（設定ファイル）
| 関数 | 何をするか |
|---|---|
| `Config` | 設定の入れ物（dataclass）。`width` `height` `entry` `exit` `output_file` `perfect` `seed` |
| `read_pairs(path)` | 1行ずつ読んで `{"WIDTH": "20", ...}` の辞書にする。`#` の行と空行は飛ばす |
| `check_keys(pairs)` | 必須キー（`MANDATORY_KEYS`）がそろっているか |
| `parse_int` / `parse_coord` / `parse_bool` | 文字を整数・座標・True/False に直す。直せなければ `ConfigError` |
| `load_config(path)` | 上を全部使って `Config` を作る。幅・高さが1以上か、入口・出口が範囲内か、同じ場所でないかもチェック |

決めたこと：
- `PERFECT` は必須キー。ないとエラー（初期値 True にはしない）
- `SEED` は任意。書いてなければ `None`（毎回違う迷路）
- 知らないキーがあってもエラーにはしていない

### `mazegen/generator.py`（迷路生成・再利用するパッケージ）
定数：`NORTH = 1`、`EAST = 2`、`SOUTH = 4`、`WEST = 8`、`ALL_WALLS = 15`

| メソッド | 何をするか |
|---|---|
| `__init__(width, height, entry, exit, seed, perfect)` | 値を `self` に保存し、全部のマスを 15（壁4枚）にする。入口・出口が範囲外か同じ場所なら `ValueError` |
| `generate()` | grid を 15 に戻す → 穴掘り法 → PERFECT=False なら `_remove_dead_ends()` → `solve()` |
| `_unvisited_neighbours(x, y, visited)` | 穴掘り法用。迷路の中で、まだ行っていない隣のマス `(向き, nx, ny)` のリスト |
| `open_wall(x, y, 向き)` | 壁を壊す。**隣のマスの反対側の壁も一緒に壊す**ので、データの一貫性が保たれる |
| `solve()` | 幅優先探索（BFS）で最短経路を `"ESSE..."` の文字にする。出口に行けなければ `ValueError` |
| `_open_neighbours(x, y)` | `solve()` 用。壁がなくて行ける隣 `(文字, nx, ny)` のリスト |
| `solution_cells()` | `solution` の文字をたどって、通るマスの座標のリストにする（表示で使う） |
| `to_hex_lines()` | grid を16進数1桁ずつの行にする |
| `_wall_count(x, y)` | そのマスの壁の枚数（0〜4） |
| `dead_end_cells()` | 壁が3枚のマス（行き止まり）の座標のリスト |
| `_is_open_block(x0, y0)` / `has_open_area()` | 3×3 の広場（内側に壁がない）が1つでもあるか |
| `_closed_neighbours(x, y)` | 迷路の中で、壁で仕切られている隣のマス。外周の壁は候補に入らない |
| `_remove_dead_ends()` | 行き止まりのマスごとに、壊せる壁をランダムな順に試す。壊して 3×3 の広場ができたら元に戻して次を試し、できなければ確定 |

### `display.py`（表示）
| 関数・定数 | 何をするか |
|---|---|
| `ENTRY_COLOUR` `EXIT_COLOUR` `PATH_COLOUR` `WALL_COLOURS` | ANSI の色番号（32 緑、31 赤、36 水色、壁は 37/33/34/35/90） |
| `paint(text, colour)` | ANSI の合図で文字に色を付ける |
| `render_maze(gen, show_path, wall_colour)` | 1マスを横3文字で描く。各マスは東と南の壁だけ描く（北と西は隣のマスが描く） |

---

## 4. できていること

| 課題の項目 | 状態 | 場所 |
|---|---|---|
| 設定ファイルの読み込み・チェック | ✅ | `config_parser.py` |
| 穴掘り法で迷路を生成 | ✅ | `generate()` |
| `SEED` で同じ迷路を再現 | ✅ | `self._rng = random.Random(seed)` |
| `PERFECT=True`：完全迷路 | ✅ | `generate()` |
| `PERFECT=False`：行き止まりをなくしてループを作る | ✅ | `_remove_dead_ends()` |
| 3×3 の広場を作らない | ✅ | `has_open_area()` |
| 外周の壁を壊さない | ✅ | `_unvisited_neighbours()` / `_closed_neighbours()` の範囲チェック |
| 隣り合うマスの壁の一貫性 | ✅ | `open_wall()` が両側を壊す |
| 最短経路（BFS） | ✅ | `solve()` |
| 出力ファイル | ✅ | `write_output()`、`to_hex_lines()` |
| ターミナル表示（色付き） | ✅ | `display.py` |
| メニュー（作り直し・経路の表示切り替え・壁の色） | ✅ | `interactive()` |
| ボーナス：行き止まり0個 | ✅ | `_remove_dead_ends()` |
| README.md / LICENSE.md | 下書き | ルート |

`PERFECT=False` で seed 0〜4 を試した結果（20×15）：行き止まり 0 個、ループ 26〜33 個、3×3 の広場なし。

### 壁のデータの持ち方
- `grid[y][x]` に、そのマスに**残っている**壁の合計が入っている（**y が先**なので注意）
- 北 = 1、東 = 2、南 = 4、西 = 8。全部ある状態が 15、全部ないのが 0
- `cell & NORTH` で「北の壁があるか」を調べる（0 なら壁なし）
- 座標 `(x, y)` はマス1つを指す。`(0, 0)` が左上、x は右へ、y は下へ増える

---

## 5. 残っていること（優先順）

### ① 「42」の模様【必須】（課題 IV.4）

**課題の条件**
- 完全に閉じたマス（壁4枚 = 15）の集まりで「42」が見えること
- 「42」のマスは孤立していてよい（連結性のチェックから除く）
- 迷路が小さくて描けないときは省略してよいが、**コンソールにエラーメッセージを出す**

**作り方の案**
1. 「4」と「2」の形を定数で決める（`X` が閉じたマス、それぞれ幅3 × 高さ5、間に1列あける → 全体で幅7 × 高さ5）
   ```python
   GLYPH_4 = ("X.X", "X.X", "XXX", "..X", "..X")
   GLYPH_2 = ("XXX", "..X", "XXX", "X..", "XXX")
   ```
2. 「42」のマスの座標を集める関数を作る。迷路の真ん中に置く
   - 左上：`left = width // 2 - 3`、`top = height // 2 - 2`
   - こうすると「4」と「2」の間の列が、ちょうど迷路の真ん中の列になる（→ ③の「中央が通路」の条件を満たしやすい）
   - 周りに1マスずつ余白がほしいので、幅 9・高さ 7 より小さければ「描けない」として空にする
3. `__init__` で、入口・出口が「42」のマスに重なっていたら `ValueError` にする
4. `generate()` で、穴掘り法を始める前に「42」のマスを `visited` に入れておく
   ```python
   visited = {start} | self.pattern_cells
   ```
   → `_unvisited_neighbours()` が「42」のマスを選ばなくなる。壁を1枚も壊さないので 15 のまま残る
5. `_closed_neighbours()` で、隣が「42」のマスなら候補に入れない
   → これをしないと `_remove_dead_ends()` が「42」の壁を壊してしまう
6. 描けなかったときのメッセージは、`mazegen` の中で `print` せずに、`self.pattern_omitted = True` のような目印を持たせて、`a_maze_ing.py` 側で表示するのがおすすめ（`mazegen` は再利用するパッケージなので、画面への出力は持たないほうがいい）
7. `display.py` で「42」のマスに色を付ける（任意：メニューに「42」の色を変える項目を足す）

**気をつけること**
- 「42」のマスは壁が4枚なので、`dead_end_cells()`（壁3枚を探す）や `has_open_area()` には引っかからない。`solve()` も入れないので問題なし
- 「4」の上の真ん中（`X.X` の `.`）と、「2」の2行目・4行目の `.` の部分は、三方を「42」に囲まれた**くぼみ**になる。ここは壊せる壁がないので、**行き止まりが残る**。課題の分析スクリプトは「『42』のパターン以外に行き止まりがない」かを見るので、評価ではここをどう扱うか確認しておく
- 「42」を置いたことで、迷路が2つに分かれていないか（すべてのマスに行けるか）を確かめる。真ん中に置いて周りに余白があれば、分かれることはないはず

### ② PERFECT=False の条件の確認（課題 IV.4）
「42」を入れたあとに、もう一度確かめる。
- 四隅と真ん中が通路になっている（「42」のマスでない）
- ループが2つ以上ある（数え方：壁のない内側の境目の数 −（「42」以外のマスの数 − 1））
- 行き止まりが少ない（2、3個までなら OK。0個ならボーナス）

### ③ エラー処理（課題 IV.2・III.1：決してクラッシュしない）
今まだクラッシュする場所：
- `maze.txt` に書き込めないとき（フォルダがない、書き込み禁止など）の `OSError`。`write_output` は `main()` と `interactive()` の両方で呼んでいる
- `MazeGenerator(...)` や `generate()` が出す `ValueError`（「42」と入口が重なった、など）

例：
```python
    try:
        gen = MazeGenerator(...)
        gen.generate()
        write_output(gen, config.output_file)
    except ValueError as err:
        print(f"迷路エラー: {err}", file=sys.stderr)
        return 1
    except OSError as err:
        print(f"ファイルエラー: {err}", file=sys.stderr)
        return 1
```
`interactive()` の「1」の中も同じように `try` / `except` で囲む（こちらは `return` せずにメッセージだけ出す）。

### ④ パッケージ化（課題 VI）
1. ルートに `pyproject.toml` を作る（例）
   ```toml
   [build-system]
   requires = ["setuptools>=77"]
   build-backend = "setuptools.build_meta"

   [project]
   name = "mazegen"
   version = "1.0.0"
   description = "Reusable maze generator"
   readme = "README.md"
   requires-python = ">=3.10"
   license = "MIT"
   license-files = ["LICENSE.md"]

   [tool.setuptools]
   packages = ["mazegen"]
   ```
2. `pip install build` → `python3 -m build` で `dist/` に `.whl` と `.tar.gz` ができる
3. できたファイルを**リポジトリのルートにコピー**する（例：`mazegen-1.0.0-py3-none-any.whl`）。課題で「ルートに置く」と決まっている
4. Makefile の `install` に `build` を足し、`build` のルールを作る
   ```make
   build:
   	$(PYTHON) -m build
   	cp dist/mazegen-*.whl dist/mazegen-*.tar.gz .
   ```
5. 新しい virtualenv で `pip install mazegen-1.0.0-py3-none-any.whl` して、`from mazegen import MazeGenerator` が動くか確かめる（評価で、ソースから作り直すように言われる）

### ⑤ README の仕上げ（課題 VII）
`README.md` の中に `<!-- TODO -->` の目印があります。
- 「42」の説明、パッケージのビルドとインストールの方法を足す
- 「メンバーと役割」と「チームとプロジェクト管理」の欄（計画の変化、うまくいったこと、改善点）を自分たちの言葉で書く
- 「AI の使い方」を、実際に使った内容に合わせて直す

### ⑥ 細かいところ
- `a_maze_ing.py` の `main()` にある `print(config)` は確認用なので消す
- メニューで 1〜4 以外を入れたときのメッセージが、迷路の描き直しで上に流れて見えにくい（課題違反ではない。画面を消してから描く、などで直せる）
- テストプログラム（pytest や unittest）は採点対象外だけど、課題で作るように書かれている

---

## 6. 確認のしかた（チェックリスト）

| 確かめること | やり方 | 期待する結果 |
|---|---|---|
| lint | `make lint` | 何も出ない |
| 同じ SEED で同じ迷路 | `config.txt` に `SEED=42` を書いて2回実行 | 2回とも同じ |
| SEED なしで毎回違う | `SEED` の行を消して2回実行 | 毎回違う |
| 行き止まり0個 | `PERFECT=False` で下のコマンド | `0` |
| 設定エラー | `WIDTH=abc`、`PERFECT` の行を消す、`EXIT` を範囲外にする、など | エラーメッセージで終わる（Traceback が出ない） |
| ファイルがない | `python3 a_maze_ing.py nofile.txt` | エラーメッセージで終わる |
| メニュー | `2` `3` `1` `x` `4`、Ctrl+C | どれでもクラッシュしない |

行き止まりの数を見るコマンド：
```sh
python -c "from mazegen import MazeGenerator; g = MazeGenerator(20, 15, perfect=False); g.generate(); print(len(g.dead_end_cells()))"
```

課題に付いてくる `maze_analyzer.py` に `maze.txt` を渡すと、壁の一貫性・完全迷路かどうか・行き止まりの数をチェックできます（ボーナスの確認は `--max-dead-ends 0`）。
