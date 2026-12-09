# -*- coding: utf-8 -*-
"""
同一套战斗模型的 Python 参考实现，用来交叉验证 HTML 里的 JS 版本。
两边用完全相同的参数与公式，结果必须逐项吻合。
"""
import json
import math
import random

BASE_LEVEL = 90

A = dict(atk=1200, mult=2.4, aps=1.2, cr=0.55, cd=1.8, hp=62000, def_=1450)
B = dict(atk=1050, mult=1.9, aps=1.4, cr=0.35, cd=1.6, hp=58000, def_=1650)
G = dict(res=0.10, bonus=0.25, lvDiff=0)

# 注意：JS 里字段名是 def，Python 里 def 是关键字，所以用 def_ 映射
A["def"] = A.pop("def_")
B["def"] = B.pop("def_")


def def_mitigation(d, atk_level):
    k = 800 + 8 * atk_level
    return d / (d + k)


def crit_factor(cr, cd):
    return 1 + cr * (cd - 1)


def hit_damage(att, dfd, g):
    lvl = BASE_LEVEL + g["lvDiff"]
    mit = 1 - def_mitigation(dfd["def"], lvl)
    raw = att["atk"] * att["mult"]
    return raw * mit * (1 - g["res"]) * (1 + g["bonus"])


def expected_hit(att, dfd, g):
    return hit_damage(att, dfd, g) * crit_factor(att["cr"], att["cd"])


def dps(att, dfd, g):
    return expected_hit(att, dfd, g) * att["aps"]


def ttk(att, dfd, g):
    d = dps(att, dfd, g)
    return math.inf if d <= 0 else dfd["hp"] / d


def simulate_kill(att, dfd, g, n):
    base = hit_damage(att, dfd, g)
    out = []
    for _ in range(n):
        remain, hits = dfd["hp"], 0
        while remain > 0 and hits < 100000:
            dmg = base * (att["cd"] if random.random() < att["cr"] else 1.0)
            remain -= dmg
            hits += 1
        out.append(hits / att["aps"])
    return sorted(out)


def quantile(sorted_arr, q):
    if not sorted_arr:
        return math.nan
    pos = (len(sorted_arr) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return sorted_arr[lo]
    return sorted_arr[lo] + (sorted_arr[hi] - sorted_arr[lo]) * (pos - lo)


py = dict(
    mitigationB=def_mitigation(B["def"], BASE_LEVEL + G["lvDiff"]),
    mitigationA=def_mitigation(A["def"], BASE_LEVEL + G["lvDiff"]),
    critA=crit_factor(A["cr"], A["cd"]),
    critB=crit_factor(B["cr"], B["cd"]),
    expectedHitAtoB=expected_hit(A, B, G),
    expectedHitBtoA=expected_hit(B, A, G),
    dpsA=dps(A, B, G),
    dpsB=dps(B, A, G),
    ttkAtoB=ttk(A, B, G),
    ttkBtoA=ttk(B, A, G),
)

random.seed(20261209)
s = simulate_kill(A, B, G, 20000)
py["mcAtoB_p50"] = quantile(s, 0.5)
py["mcAtoB_mean"] = sum(s) / len(s)

node = json.load(open(
    "_node_out.json",
    encoding="utf-8"))

print("项                          JS            Python        相对误差")
print("-" * 74)
ok = True
for k in ("mitigationB", "mitigationA", "critA", "critB", "expectedHitAtoB",
          "expectedHitBtoA", "dpsA", "dpsB", "ttkAtoB", "ttkBtoA"):
    a, b = node[k], py[k]
    err = abs(a - b) / max(abs(b), 1e-12)
    flag = "OK" if err < 1e-9 else "DIFF"
    if err >= 1e-9:
        ok = False
    print(f"{k:24s} {a:14.6f} {b:14.6f}   {err:.2e}  {flag}")

# 蒙特卡洛只做数量级校验（随机数不同源）
print("-" * 74)
print(f"{'mcAtoB_p50':24s} {node['mcAtoB_p50']:14.3f} {py['mcAtoB_p50']:14.3f}   （随机源不同，允许偏差）")
print(f"{'mcAtoB_mean':24s} {node['mcAtoB_mean']:14.3f} {py['mcAtoB_mean']:14.3f}   （随机源不同，允许偏差）")

print()
print("确定性部分：" + ("全部一致 ✅" if ok else "存在差异 ❌"))
print(f"期望击杀 {py['ttkAtoB']:.2f}s ｜ 模拟中位数 {py['mcAtoB_p50']:.2f}s")
print(f"→ 期望与体感差 {abs(py['mcAtoB_p50'] - py['ttkAtoB']) / py['ttkAtoB'] * 100:.1f}%："
      "离散出手与暴击方差共同造成的偏移")


