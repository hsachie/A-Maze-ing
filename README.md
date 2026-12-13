*This project has been created as part of the 42 curriculum by hsachie, bshoda.*

# A-Maze-ing

## Description

設定ファイルを読み込んで迷路を生成し、16進数の壁データとしてファイルに書き出す、Python 製の迷路ジェネレーターです。
生成した迷路はターミナルに表示でき、メニューから作り直し・最短経路の表示切り替え・壁の色の変更ができます。

- `PERFECT=True`：完全迷路（入口から出口までの道が1本だけ。ループなし）
- `PERFECT=False`：行き止まりを減らした、ループのある迷路（パックマンのようなボード）
- 同じ `SEED` を指定すると、毎回同じ迷路が生成されます

迷路を生成する部分は `mazegen` パッケージ（`MazeGenerator` クラス）として独立しており、ほかのプロジェクトから再利用できます。

## Instructions

### 必要なもの
- Python 3.10 以降

### インストール
```sh
python3 -m venv .venv
. .venv/bin/activate
make install
```
開発用ツール（flake8、mypy、build、setuptools）をインストールします。迷路の実行だけなら Python の標準ライブラリだけで動作します。

### 実行
```sh
python3 a_maze_ing.py config.txt
# または
make run
```

実行すると迷路とメニューが表示されます。

```
=== A-Maze-ing ===
1. Re-generate a new maze（迷路を作り直す）
2. Show / Hide the shortest path（最短の道を表示/非表示）
3. Rotate the wall colours（壁の色を変える）
4. Quit（終了）
Choice? (1-4):
```

| 表示 | 意味 |
|---|---|
| `IN`（緑） | 入口 |
| `EX`（赤） | 出口 |
| `**`（水色） | 最短経路 |
| `██` | 「42」を描く、四方に壁があるマス（出力ファイルでは `f`） |
| `+` `--` `\|` | 壁 |

### その他の Makefile のルール
| コマンド | 内容 |
|---|---|
| `make debug` | pdb でデバッグ実行する |
| `make lint` | flake8 と mypy でチェックする |
| `make lint-strict` | flake8 と `mypy --strict` でチェックする |
| `make clean` | キャッシュなどの一時ファイルを削除する |

## 設定ファイルの形式

1行に1つ `KEY=VALUE` の形で書きます。キーの大文字・小文字は区別しません。空行と `#` で始まる行は読み飛ばします。

| キー | 必須 | 説明 | 例 |
|---|---|---|---|
| `WIDTH` | ○ | 迷路の幅（マスの数、1以上） | `WIDTH=20` |
| `HEIGHT` | ○ | 迷路の高さ（マスの数、1以上） | `HEIGHT=15` |
| `ENTRY` | ○ | 入口の座標 `x,y` | `ENTRY=0,0` |
| `EXIT` | ○ | 出口の座標 `x,y`（入口と別の場所） | `EXIT=19,14` |
| `OUTPUT_FILE` | ○ | 出力ファイル名 | `OUTPUT_FILE=maze.txt` |
| `PERFECT` | ○ | 完全迷路にするか（`True` / `False`） | `PERFECT=False` |
| `SEED` | | 乱数のシード（整数）。省略すると毎回違う迷路になる | `SEED=42` |

必須キーがない、値の形がおかしい、入口・出口が迷路の外にある、などの場合はエラーメッセージを表示して終了します。
非完全迷路では独立なループを2つ作るため、少なくとも縦2×横3または縦3×横2の広さが必要です。`OUTPUT_FILE` の相対パスは実行時のディレクトリが基準です。

### 出力ファイルの形式
- 1マスを16進数1桁で表し、1行に横1列分を書きます。
- 各ビットは閉じている壁を表します：北 = 1、東 = 2、南 = 4、西 = 8。
- 空行のあとに、入口の座標・出口の座標・最短経路（`N` `E` `S` `W`）を1行ずつ書きます。

## 迷路生成のアルゴリズム

### 選んだアルゴリズム：穴掘り法（再帰的バックトラッキング）
1. すべてのマスが壁で囲まれた状態から始める。「42」のマスは掘らずに残す。
2. 入口のマスから、まだ行っていない隣のマスをランダムに選び、間の壁を壊して進む。
3. 行ける隣がなくなったら、1つ前のマスに戻る（スタックを使う）。
4. すべての通路のマスを訪れたら終わり。

「42」は横7×縦5マスで、周囲に通路を1マス確保します。非完全迷路では、スペースがあれば縦7マスに伸ばして「2」のくぼみでも折り返せるようにします。中央付近を優先し、入口と出口、非完全迷路の中央の通路を避けます。幅9・高さ7に満たない場合や配置場所がない場合は、コンソールに理由を表示して迷路の生成を続けます。

これで完全迷路ができます。

`PERFECT=False` のときは、行き止まりの隣の壁を開けてループを作ります。ループが2つに満たなければ内壁を追加で開けます。開き切った3×3の広場では、中央と北隣の間に壁を1枚戻します。その両側から迂回できるため、通路はつながったままです。

最短経路は幅優先探索（BFS）で探しています。

### このアルゴリズムを選んだ理由
- しくみが単純で、スタックを使えば再帰を使わずに書ける
- 必ず完全迷路（すべての通路がつながり、ループがない）になる
- 長く曲がりくねった通路ができ、迷路らしい見た目になる

## 再利用できる部分（mazegen パッケージ）

迷路を生成する `MazeGenerator` クラスは、`mazegen` パッケージとして独立しています。表示やファイル出力のコードには依存していません。

### 基本的な使い方
```python
from mazegen import MazeGenerator

gen = MazeGenerator(20, 15)  # 幅20、高さ15
gen.generate()
```

### パラメーターの渡し方
```python
gen = MazeGenerator(
    20,              # 幅
    15,              # 高さ
    entry=(0, 0),    # 入口（省略すると左上）
    exit=(19, 14),   # 出口（省略すると右下）
    seed=42,         # シード（省略すると毎回違う迷路）
    perfect=False,   # False ならループのある迷路（既定値）
)
gen.generate()
```

### 生成した迷路と解答の取り出し方
```python
gen.grid[y][x]        # マス (x, y) の壁（北=1, 東=2, 南=4, 西=8 の合計）
gen.solution          # 最短経路の文字列（例: "SSEEN..."）
gen.solution_cells()  # 最短経路が通るマスの座標のリスト
gen.dead_end_cells()  # 行き止まりのマスの座標のリスト
gen.to_hex_lines()    # 出力ファイルと同じ16進数の行のリスト
```

### 他のプロジェクトへのインストール

リポジトリのルートで次のコマンドを実行します。配布済みの wheel を使う場合はインストールの行だけで利用できます。

```sh
make package
python3 -m pip install ./mazegen-1.0.0-py3-none-any.whl
```

wheel には生成クラス、使い方の例、MIT ライセンスが含まれます。`generate()` は指定したシードから生成し、メニューの再生成は `generate(next_maze=True)` で同じ乱数列の次の迷路を作ります。

## 追加機能
- `PERFECT=False` のとき、「42」の壁を保ちながら行き止まりを減らす
- 入口・出口・最短経路・壁を色分けして表示する
- `SEED` で迷路を再現できる

## チームとプロジェクト管理

<!-- TODO: 自分たちの内容に書き換える -->

- **メンバーと役割**：
  - hsachie —
  - bshoda —
- **当初の計画と変化**：
- **うまくいったこと**：
- **改善できること**：
- **使用したツール**：Python, flake8, mypy, Make, VS Code, Claude Code

## Resources

- [Maze generation algorithm - Wikipedia](https://en.wikipedia.org/wiki/Maze_generation_algorithm)
- [Breadth-first search - Wikipedia](https://en.wikipedia.org/wiki/Breadth-first_search)
- [Python 公式ドキュメント](https://docs.python.org/ja/3/)
- [PEP 8 – Style Guide for Python Code](https://peps.python.org/pep-0008/)
- [PEP 257 – Docstring Conventions](https://peps.python.org/pep-0257/)
- [mypy documentation](https://mypy.readthedocs.io/)
- [ANSI escape code - Wikipedia](https://en.wikipedia.org/wiki/ANSI_escape_code)
- [Python Packaging User Guide](https://packaging.python.org/)

### AI の使い方
Codex は「42」の配置と表示、入出力のエラー処理、非完全迷路のループと行き止まりの処理、wheel の作成、検証に使いました。

Claude Code（Anthropic）を、主に学習とレビューの補助として使いました。

- **コードの説明**：ビット演算（`cell & NORTH`）、クラスとインスタンス、`__init__`、f文字列、ANSI エスケープコードなど、わからない部分の説明を受けた
- **レビュー**：自分で書いたコードの間違いを指摘してもらった（`grid[x][y]` の添字の逆、インデントのずれ、`append` の引数の誤りなど）
- **手順の提案**：PERFECT・SEED・最短経路の表示・メニュー画面・壁の色の実装手順を提案してもらい、自分で書いた
- **整形**：flake8 の空白・空行に関する指摘の修正
- **文書**：この README.md と LICENSE.md の下書き

AI の提案はすべて、自分で動かして確かめ、説明できる状態にしてから取り入れました。
