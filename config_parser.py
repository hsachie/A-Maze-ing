"""設定ファイルの読み込み。"""

from dataclasses import dataclass

MANDATORY_KEYS = (
    "WIDTH",
    "HEIGHT",
    "ENTRY",
    "EXIT",
    "OUTPUT_FILE",
    "PERFECT",
)


class ConfigError(Exception):
    """設定ファイルに問題があるときのエラー。"""


@dataclass
class Config:
    """検査済みの設定をまとめた入れ物。

    Attributes:
        width: 迷路の幅。
        height: 迷路の高さ。
        entry: 入口の座標 (x, y)。
        exit: 出口の座標 (x, y)。
        output_file: 出力ファイル名。
        perfect: 完全迷路にするか。
        seed: 乱数のシード。指定がなければ None。
    """

    width: int
    height: int
    entry: tuple[int, int]
    exit: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int | None = None


def read_pairs(path: str) -> dict[str, str]:
    """設定ファイルを読み、KEY=VALUE を辞書にして返す.

    Args:
        path: 設定ファイルのパス。

    Returns:
        キーと値の辞書。

    Raises:
        ConfigError: ファイルを読めない、または書き方が正しくない場合。
    """
    pairs: dict[str, str] = {}
    try:
        with open(path, encoding="utf-8") as file:
            for number, line in enumerate(file, start=1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                key, separator, value = line.partition("=")
                key = key.strip().upper()
                value = value.strip()
                if not separator or not key or not value:
                    raise ConfigError(
                        f"{number}行目が KEY=VALUE の形ではありません: "
                        f"'{line}'"
                    )
                if key in pairs:
                    raise ConfigError(f"{number}行目: {key} が重複しています")
                pairs[key] = value
    except FileNotFoundError:
        raise ConfigError(f"設定ファイルが見つかりません: {path}") from None
    except (OSError, UnicodeDecodeError) as err:
        raise ConfigError(f"設定ファイルを読めません: {err}") from None
    return pairs


def check_keys(pairs: dict[str, str]) -> None:
    """必須キーがそろっているか確認する.

    Args:
        pairs: read_pairs の結果。

    Raises:
        ConfigError: 足りないキーがある場合。
    """
    missing = [key for key in MANDATORY_KEYS if key not in pairs]
    if missing:
        raise ConfigError(f"必須キーがありません: {', '.join(missing)}")


def parse_int(key: str, value: str) -> int:
    """文字を整数に直す.

    Args:
        key: キーの名前(エラーメッセージ用)。
        value: 直したい文字。

    Returns:
        整数。

    Raises:
        ConfigError: 整数にできない場合。
    """
    try:
        return int(value)
    except ValueError:
        raise ConfigError(
            f"{key} は整数で指定してください: '{value}'"
        ) from None


def parse_coord(key: str, value: str) -> tuple[int, int]:
    """'x,y' の形の文字を、座標 (x, y) に直す.

    Args:
        key: キーの名前(エラーメッセージ用)。
        value: 'x,y' の形の文字。

    Returns:
        座標 (x, y)。

    Raises:
        ConfigError: 'x,y' の形でない場合。
    """
    parts = value.split(",")
    if len(parts) != 2:
        raise ConfigError(f"{key} は 'x,y' の形で指定してください: '{value}'")
    return parse_int(key, parts[0].strip()), parse_int(key, parts[1].strip())


def parse_bool(key: str, value: str) -> bool:
    """'True' か 'False' の文字を、真偽値に直す.

    Args:
        key: キーの名前(エラーメッセージ用)。
        value: 'True' か 'False'(大文字小文字は区別しない)。

    Returns:
        True または False。

    Raises:
        ConfigError: どちらでもない場合。
    """
    lowered = value.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    raise ConfigError(f"{key} は True か False で指定してください: '{value}'")


def load_config(path: str) -> Config:
    """設定ファイルを読み込み、検査して、設定を返す.

    Args:
        path: 設定ファイルのパス。

    Returns:
        検査済みの設定。

    Raises:
        ConfigError: ファイルや値に問題がある場合。
    """
    pairs = read_pairs(path)
    check_keys(pairs)
    config = Config(
        width=parse_int("WIDTH", pairs["WIDTH"]),
        height=parse_int("HEIGHT", pairs["HEIGHT"]),
        entry=parse_coord("ENTRY", pairs["ENTRY"]),
        exit=parse_coord("EXIT", pairs["EXIT"]),
        output_file=pairs["OUTPUT_FILE"],
        perfect=parse_bool("PERFECT", pairs["PERFECT"]),
        seed=parse_int("SEED", pairs["SEED"]) if "SEED" in pairs else None,
    )
    if config.width < 1 or config.height < 1:
        raise ConfigError("WIDTH と HEIGHT は 1 以上にしてください")
    for name, (x, y) in (("ENTRY", config.entry), ("EXIT", config.exit)):
        if not (0 <= x < config.width and 0 <= y < config.height):
            raise ConfigError(f"{name} が迷路の範囲外です: {x},{y}")
    if config.entry == config.exit:
        raise ConfigError("ENTRY と EXIT は別の座標にしてください")
    return config
