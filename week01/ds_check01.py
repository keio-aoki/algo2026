"""
ds_check01.py --- アルゴリズムとデータ構造 演習支援モジュール（第1週）

第1週「C から Python へ / Google Colab の使い方」用。
学生はこのファイルを編集しない。

使い方:
    from ds_check01 import check, report
    check("sum_array", sum_array)
    report(globals())

教員向けメモ:
    禁止APIの検査は ast モジュールでソースを構文解析して行っている。
    「C の for ループをそのまま Python で書く」ことがこの回の目的なので、
    sum() や max() のような組込み関数で一発で済ませる解答を弾く。
"""

from __future__ import annotations

import ast
import inspect
import textwrap
from typing import Callable

__all__ = ["check", "report", "compare_c_and_python", "setup_ok",
           "predict", "hint"]


# ---------------------------------------------------------------------------
# 禁止 API の検査
# ---------------------------------------------------------------------------

_SLICE = "スライス a[i:j]"
_IN_OP = "in 演算子"

# 課題ごとの禁止項目
_BANNED: dict[str, set[str]] = {
    "sum_array":         {"sum"},
    "argmax":            {"max", "index", "sorted"},
    "reverse_in_place":  {"reverse", "reversed", "sorted", _SLICE},
    "selection_sort":    {"sort", "sorted", "min", "max", "index", _SLICE},
    "fib":               set(),
    "count_value":       {"count", _IN_OP},
}

_HINT: dict[str, str] = {
    "sum": "合計は for ループで自分で足し上げてください。",
    "max": "最大値の探索は for ループで書いてください。",
    "min": "最小値の探索は for ループで書いてください。",
    "index": "添字の探索は for ループで書いてください。",
    "sort": "並べ替えのアルゴリズムを自分で書くことが課題です。",
    "sorted": "並べ替えのアルゴリズムを自分で書くことが課題です。",
    "reverse": "反転を自分で書くことが課題です。",
    "reversed": "反転を自分で書くことが課題です。",
    "count": "個数を数える処理を for ループで書いてください。",
    _IN_OP: "`x in a` は内部で線形探索をしています。for ループで書いてください。",
    _SLICE: (
        "スライスは新しいリストを作ります（C でいえば malloc + memcpy）。"
        "この課題では元の配列そのものを書き換えてください。"
    ),
}


def _used_names(func: Callable) -> set[str] | None:
    """関数のソースを構文解析し、使われている名前・演算子を集める。

    ソースを取得できなかったときは None を返す（検査できなかったことを
    呼び出し側に伝えるため。空集合を返すと「禁止APIなし」と誤判定される）。
    """
    try:
        src = textwrap.dedent(inspect.getsource(func))
    except (OSError, TypeError):
        return None
    tree = ast.parse(src)
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, ast.Compare):
            for op in node.ops:
                if isinstance(op, (ast.In, ast.NotIn)):
                    used.add(_IN_OP)
        elif isinstance(node, ast.Subscript):
            if isinstance(node.slice, ast.Slice):
                used.add(_SLICE)
    return used


def _check_banned(name: str, func: Callable) -> None:
    used = _used_names(func)
    if used is None:
        print(f"  [警告] {name} のソースを取得できず、禁止APIの検査を行えませんでした。"
              "関数はノートブックのセル内で定義してください。")
        return
    hit = sorted(used & _BANNED.get(name, set()))
    if hit:
        lines = "\n    ".join(f"{h} : {_HINT.get(h, '')}" for h in hit)
        raise AssertionError(f"使用が禁止されている機能が含まれています。\n    {lines}")


# ---------------------------------------------------------------------------
# 予想の記録（オンデマンド版）
#
#   対面授業では「実行する前に予想して」と口頭で指示できたが、
#   オンデマンドでは強制力がないので、入力を求める形にする。
#   入力内容はノートブックの出力として残るため、そのまま採点対象にできる。
# ---------------------------------------------------------------------------

_PREDICTIONS: dict[str, str] = {}

_ANSWERS: dict[str, tuple[str, str]] = {
    "cell_order": (
        "15, 20, 25 と、実行するたびに 5 ずつ増える",
        "セルは実行した回数だけ効果が積み上がります。C なら何回コンパイルしても\n"
        "結果は同じでしたが、Colab では「どのセルを何回実行したか」で結果が変わります。\n"
        "だから提出前に『ランタイム → 再起動してすべてのセルを実行』が必要になります。",
    ),
    "alias": (
        "a も b も [99, 2, 3] になる",
        "b = a は配列をコピーしません。C の int *b = a; と同じで、\n"
        "a と b は同じ配列を指しています。実体は1つしかありません。\n"
        "コピーしたいときは b = a[:] と書きます（C の memcpy に相当）。",
    ),
    "func_arg": (
        "modify は [777, 2, 3] になり、replace は [1, 2, 3] のまま",
        "x[0] = 777 は「指している先の中身」を書き換えるので呼び出し元に伝わります。\n"
        "x = [0,0,0] は「ローカルなポインタの向き」を変えただけなので伝わりません。\n"
        "C で void replace(int *x) { x = other; } と書いても呼び出し元が変わらないのと同じです。",
    ),
    "speed": (
        "だいたい 50〜100 倍（環境による）",
        "この差は「定数倍」の差です。増え方のオーダーは C も Python も O(n) で同じ。\n"
        "次週見るように、線形探索を二分探索に変えると n = 100万で約 18,000 倍の差が出ます。\n"
        "アルゴリズムを変える効果は、言語を変える効果をはるかに上回ります。",
    ),
}


def predict(key: str, question: str) -> None:
    """予想を入力させてから正解と解説を表示する。

    入力せずに Enter を押した場合は先に進めない（もう一度促す）。
    """
    if key not in _ANSWERS:
        raise KeyError(f"未知の設問キーです: {key}")

    print(question)
    print()
    answer = ""
    while not answer.strip():
        try:
            answer = input("あなたの予想を入力してください > ")
        except EOFError:
            print("（入力できない環境のため、予想の記録をスキップしました）")
            return
        if not answer.strip():
            print("  空欄です。間違っていて構わないので、必ず予想を書いてください。")
    _PREDICTIONS[key] = answer.strip()

    correct, explanation = _ANSWERS[key]
    print()
    print("-" * 58)
    print("あなたの予想 :", answer.strip())
    print("正解         :", correct)
    print("-" * 58)
    print(explanation)
    print()
    print("予想が外れていたら、それはむしろ良い兆候です。")
    print("外れた理由を自分の言葉で説明できるようにしておいてください。")


# ---------------------------------------------------------------------------
# 段階的ヒント（オンデマンド版）
#
#   対面での机間指導の代わり。答えそのものは出さず、3段階で絞り込む。
#   何段目まで見たかは記録され、report() に表示される（減点はしない）。
# ---------------------------------------------------------------------------

_HINTS_USED: dict[str, int] = {}

_HINTS: dict[str, list[str]] = {
    "sum_array": [
        "合計を入れる変数を、ループに入る前に 0 で初期化します。",
        "for i in range(len(a)): の形で添字を回し、total += a[i] と足していきます。",
        "空の配列を渡されたときは、ループが1回も回らないので 0 が返ります。"
        "特別扱いは要りません。",
    ],
    "argmax": [
        "返すのは最大値そのものではなく、最大値が入っている「添字」です。",
        "best = 0 から始めて、a[i] > a[best] のときだけ best = i と更新します。",
        "空の配列のときに -1 を返す処理を、ループの前に書きましたか。"
        "また a[i] > a[best] を >= にすると、同値のとき最後の添字になってしまいます。",
    ],
    "reverse_in_place": [
        "両端から中央に向かって、対になる要素を交換していきます。",
        "i = 0, j = len(a) - 1 から始め、while i < j: の中で交換して i += 1, j -= 1 とします。",
        "交換は a[i], a[j] = a[j], a[i] と一行で書けます。"
        "新しいリストを作るのではなく、渡された a そのものを書き換えてください。",
    ],
    "selection_sort": [
        "外側のループで位置 i を決め、内側のループで「i 番目以降の最小値」を探します。",
        "内側では m = i から始めて、a[j] < a[m] のとき m = j と更新します。",
        "内側のループが終わったら、a[i] と a[m] を交換します。"
        "交換は外側のループの中、内側のループの外です（インデントに注意）。",
    ],
    "fib": [
        "n < 2 のときは n をそのまま返します（fib(0)=0, fib(1)=1）。",
        "それ以外は fib(n-1) + fib(n-2) を返します。C とまったく同じ形です。",
        "return を書き忘れると None が返ります。両方の分岐に return が必要です。",
    ],
    "linear_search": [
        "先頭から順に見て、見つかった時点でその添字を返します。",
        "for i in range(len(a)): の中で if a[i] == key: return i と書きます。",
        "ループを最後まで回っても見つからなかったら -1 を返します。"
        "この return はループの外（同じインデントの深さ）に書きます。",
    ],
}


def hint(name: str, level: int = 1) -> None:
    """段階的ヒントを表示する。level は 1, 2, 3。

    どこまで見たかは記録されるが、減点はしない。
    詰まったまま時間を失うより、ヒントを見て前に進むほうがよい。
    """
    if name not in _HINTS:
        raise KeyError(f"未知の課題名です: {name}（{list(_HINTS)} のいずれか）")
    hints = _HINTS[name]
    level = max(1, min(level, len(hints)))
    _HINTS_USED[name] = max(_HINTS_USED.get(name, 0), level)

    print(f"【{name} のヒント {level} / {len(hints)}】")
    print()
    print("  " + hints[level - 1])
    print()
    if level < len(hints):
        print(f"まだ分からなければ  hint(\"{name}\", {level + 1})  を実行してください。")
    else:
        print("これが最後のヒントです。それでも動かない場合は、"
              "エラーメッセージを添えて質問チャネルに投稿してください。")


# ---------------------------------------------------------------------------
# 各課題の正当性チェック
# ---------------------------------------------------------------------------

def _check_sum_array(f: Callable) -> str:
    cases = [[], [7], [1, 2, 3, 4, 5], [-3, 3], [10] * 100, list(range(1, 101))]
    for a in cases:
        expected = 0
        for v in a:
            expected += v
        got = f(list(a))
        assert got == expected, f"a={a[:8]}... で 期待値={expected} / 返り値={got}"
    return "空配列・要素1個・負数を含むケースすべて通過"


def _check_argmax(f: Callable) -> str:
    cases = [
        ([5], 0),
        ([1, 9, 3], 1),
        ([9, 1, 3], 0),
        ([1, 3, 9], 2),
        ([4, 4, 4], 0),          # 同値なら最小の添字
        ([-5, -1, -9], 1),       # 全部負
        ([2, 7, 7, 1], 1),       # 最大値が複数
    ]
    for a, expected in cases:
        got = f(list(a))
        assert got == expected, f"a={a} で 期待値={expected} / 返り値={got}"
    got = f([])
    assert got == -1, f"空配列では -1 を返してください（返り値={got}）"
    return "同値・全負数・空配列すべて通過"


def _check_reverse_in_place(f: Callable) -> str:
    for a in ([], [1], [1, 2], [1, 2, 3], [1, 2, 3, 4], list(range(9))):
        original = list(a)
        work = list(a)
        ret = f(work)
        assert ret is None, (
            f"この関数は返り値なし（None）です。配列そのものを書き換えてください（返り値={ret!r}）"
        )
        assert work == original[::-1], f"a={original} を反転すると {original[::-1]} ですが {work} になりました"
    # 「新しいリストを作って代入した」だけでは元が変わらないことを検出
    a = [1, 2, 3]
    ref = a                      # 同じリストを指す別名
    f(a)
    assert ref == [3, 2, 1], (
        "元の配列が書き換わっていません。"
        "関数の中で a = ... と代入しても、呼び出し元の配列は変わりません。"
    )
    return "偶数長・奇数長・空配列すべて通過（元の配列を破壊的に更新）"


def _check_selection_sort(f: Callable) -> str:
    import random
    rng = random.Random(20260415)
    for a in ([], [1], [2, 1], [3, 1, 2], [5, 5, 5], [9, 8, 7, 6, 5]):
        work = list(a)
        ret = f(work)
        assert ret is None, f"返り値なし（None）で、配列そのものを書き換えてください（返り値={ret!r}）"
        assert work == sorted(a), f"a={a} をソートすると {sorted(a)} ですが {work} になりました"
    for _ in range(200):
        a = [rng.randint(-50, 50) for _ in range(rng.randint(0, 30))]
        work = list(a)
        f(work)
        assert work == sorted(a), f"a={a} で失敗（結果={work}）"
    return "ランダム200ケースを含めて通過"


def _check_fib(f: Callable) -> str:
    expected = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610]
    for n, e in enumerate(expected):
        got = f(n)
        assert got == e, f"fib({n}) は {e} ですが {got} が返りました"
    return "fib(0) から fib(15) まで通過"


def _check_count_value(f: Callable) -> str:
    cases = [([], 1, 0), ([1], 1, 1), ([1], 2, 0), ([1, 2, 1, 3, 1], 1, 3),
             ([5, 5, 5, 5], 5, 4), ([1, 2, 3], 9, 0)]
    for a, key, expected in cases:
        got = f(list(a), key)
        assert got == expected, f"a={a}, key={key} で 期待値={expected} / 返り値={got}"
    return "全ケース通過"


_CHECKERS: dict[str, Callable] = {
    "sum_array": _check_sum_array,
    "argmax": _check_argmax,
    "reverse_in_place": _check_reverse_in_place,
    "selection_sort": _check_selection_sort,
    "fib": _check_fib,
    "count_value": _check_count_value,
}

# report() で確認する順序。(課題名, 必須かどうか)
_ORDER = [
    ("sum_array", True),
    ("argmax", True),
    ("reverse_in_place", True),
    ("selection_sort", True),
    ("fib", True),
    ("count_value", False),
]


def check(name: str, func: Callable) -> bool:
    """1つの課題を検査する。合格なら True を返す。"""
    if name not in _CHECKERS:
        raise KeyError(f"未知の課題名です: {name}")
    try:
        _check_banned(name, func)
        detail = _CHECKERS[name](func)
    except NotImplementedError:
        print(f"[未実装] {name} : 関数の中身を書いてください")
        return False
    except AssertionError as e:
        print(f"[不合格] {name}\n    {e}")
        return False
    except Exception as e:
        print(f"[エラー] {name} : {type(e).__name__}: {e}")
        return False
    print(f"[合格]   {name} : {detail}")
    return True


def report(namespace: dict) -> None:
    """提出前チェック。 report(globals()) と呼ぶ。"""
    print("=" * 60)
    print(" 提出前チェック（第1週）")
    print("=" * 60)
    done = 0
    required = sum(1 for _, req in _ORDER if req)
    for name, req in _ORDER:
        func = namespace.get(name)
        if func is None:
            mark = "[未定義]" if req else "[未着手]"
            tail = "" if req else "（★発展・任意）"
            print(f"{mark} {name} : 関数が見つかりません{tail}")
            continue
        if check(name, func) and req:
            done += 1
    print("-" * 60)
    print(f" 必須課題 {done} / {required} 通過")

    # 予想の記録（オンデマンド版の採点対象）
    print()
    print(" 予想の記録:")
    labels = {"cell_order": "A-1 セルの実行順序", "alias": "B-1 b = a のあと",
              "func_arg": "B-3 関数に渡したとき", "speed": "D-1 C との速度差"}
    missing = [k for k in _ANSWERS if k not in _PREDICTIONS]
    for key, label in labels.items():
        if key in _PREDICTIONS:
            print(f"   [記入済] {label} : {_PREDICTIONS[key]}")
        else:
            print(f"   [未記入] {label}")
    if missing:
        print("   ※ 未記入の予想があります。該当のセルを実行して入力してください。")

    if _HINTS_USED:
        seen = ", ".join(f"{k}({v}段目まで)" for k, v in sorted(_HINTS_USED.items()))
        print()
        print(f" 参照したヒント: {seen}")
        print(" （ヒントの利用による減点はありません）")

    print()
    if done == required and not missing:
        print(" すべて通過しました。")
        print(" 『ランタイム → 再起動してすべてのセルを実行』をしてから提出してください。")
    else:
        print(" 未完了の項目があります。上のメッセージを読んで直してください。")
    print("=" * 60)


# ---------------------------------------------------------------------------
# C と Python の速度比較（Part D 用）
# ---------------------------------------------------------------------------

_C_SOURCE = r"""
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

int linear_search(const int *a, int n, int key) {
    for (int i = 0; i < n; i++)
        if (a[i] == key) return i;
    return -1;
}

int main(void) {
    int n = 1000000;
    int *a = malloc(sizeof(int) * n);
    for (int i = 0; i < n; i++) a[i] = 2 * i;
    int key = -1;                 /* 存在しない値 = 最悪ケース */

    clock_t t0 = clock();
    int r = 0;
    for (int t = 0; t < 100; t++) r += linear_search(a, n, key);
    double sec = (double)(clock() - t0) / CLOCKS_PER_SEC / 100;

    /* r を出力しないと -O2 が探索ループごと削除してしまうので必ず使う */
    printf("%.1f %d\n", sec * 1e6, r);
    free(a);
    return 0;
}
"""


def compare_c_and_python(py_func: Callable, n: int = 1_000_000) -> None:
    """同じ線形探索を C と Python で走らせ、実行時間を比べる。

    Colab には gcc が入っているので、その場でコンパイルできる。
    """
    import os
    import statistics
    import subprocess
    import time

    with open("_bench.c", "w") as fp:
        fp.write(_C_SOURCE)
    cp = subprocess.run(["gcc", "-O2", "-o", "_bench", "_bench.c"],
                        capture_output=True, text=True)
    if cp.returncode != 0:
        print("gcc のコンパイルに失敗しました:")
        print(cp.stderr)
        return
    out = subprocess.run(["./_bench"], capture_output=True, text=True).stdout
    c_us = float(out.split()[0])

    a = list(range(0, 2 * n, 2))
    key = -1
    samples = []
    for _ in range(5):
        t0 = time.perf_counter()
        py_func(a, key)
        samples.append(time.perf_counter() - t0)
    py_us = statistics.median(samples) * 1e6

    print(f"要素数 n = {n:,} の線形探索（最悪ケース）")
    print(f"  C      : {c_us:10,.1f} マイクロ秒")
    print(f"  Python : {py_us:10,.1f} マイクロ秒")
    print(f"  比     : Python は C の約 {py_us / c_us:,.0f} 倍の時間")
    print()
    print("  この差は「定数倍」であって、増え方のオーダーは両方とも O(n) で同じ。")
    print("  次週学ぶように、アルゴリズムを変えたときの差は、この定数倍をはるかに超える。")

    for path in ("_bench.c", "_bench"):
        if os.path.exists(path):
            os.remove(path)


def setup_ok() -> None:
    import sys
    print("ds_check01 読み込み完了")
    print("Python", sys.version.split()[0])
    print("使える関数: check(課題名, 関数), report(globals()), compare_c_and_python(関数)")


# ---------------------------------------------------------------------------
# 自己テスト（教員用）:  python3 ds_check01.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    def sum_array(a):
        total = 0
        for i in range(len(a)):
            total += a[i]
        return total

    def argmax(a):
        if len(a) == 0:
            return -1
        best = 0
        for i in range(1, len(a)):
            if a[i] > a[best]:
                best = i
        return best

    def reverse_in_place(a):
        i, j = 0, len(a) - 1
        while i < j:
            a[i], a[j] = a[j], a[i]
            i += 1
            j -= 1

    def selection_sort(a):
        n = len(a)
        for i in range(n):
            m = i
            for j in range(i + 1, n):
                if a[j] < a[m]:
                    m = j
            a[i], a[m] = a[m], a[i]

    def fib(n):
        if n < 2:
            return n
        return fib(n - 1) + fib(n - 2)

    def count_value(a, key):
        c = 0
        for i in range(len(a)):
            if a[i] == key:
                c += 1
        return c

    report(globals())
    print()
    print("※ 上の「予想の記録: 未記入」は自己テストでは正常です。")
    print("   実装5問がすべて [合格] であれば、モジュールは正しく動いています。")
