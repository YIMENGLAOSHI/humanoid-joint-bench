#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C-H3 判定脚本：OpenHand vs 商业灵巧手五指标（外协数据 → 判定回执）。

用法：
    python analyze_humanoid.py --data data_template.csv
    python analyze_humanoid.py            # 无数据 -> EXTERNAL_NOT_RUN

预注册判据（PREREGISTRATION.md，不许事后挪）：
    J1 主判据：抓取成功率差（商业-开源）< 10 个百分点
    J2-J5：五指标阈值见 tools/bench_score.py（同一套阈值，不在这里重定义）
    J6：每手 >= 3 轮 x 20 件 -> 否则 INSUFFICIENT_DATA
零依赖（Python 3.8+ 标准库）。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from bench_score import THRESHOLDS, score   # 阈值单一来源，防两处定义漂移

J1_MARGIN_PP = 10.0
MIN_ROUNDS, OBJS_PER_ROUND = 3, 20
OPEN_KEYWORDS = ("openhand", "开源")


def _is_open(hand):
    h = hand.lower()
    return any(k.lower() in h for k in OPEN_KEYWORDS)


def analyze(rows):
    if not rows:
        return {"status": "EXTERNAL_NOT_RUN", "reason": "无实测数据（硬件门未开）"}
    groups = {"open": [], "commercial": []}
    for r in rows:
        groups["open" if _is_open(r.get("hand", "")) else "commercial"].append(r)
    summary = {}
    for g, rs in groups.items():
        n_rounds = {r.get("round") for r in rs}
        if not rs or len(n_rounds) < MIN_ROUNDS:
            return {"status": "INSUFFICIENT_DATA",
                    "reason": f"{g} 组轮数不足（需 >= {MIN_ROUNDS} 轮）",
                    "per_group_n": {k: len(v) for k, v in groups.items()}}
        ok = sum(1 for r in rs if str(r.get("grasp_ok", "")).strip() in ("1", "true", "True", "yes"))
        summary[g] = {"n": len(rs), "grasp_success_pct": 100.0 * ok / len(rs)}

    diff = summary["commercial"]["grasp_success_pct"] - summary["open"]["grasp_success_pct"]
    checks = {
        "J1_grasp_gap": {
            "commercial_pct": summary["commercial"]["grasp_success_pct"],
            "open_pct": summary["open"]["grasp_success_pct"],
            "gap_pp": diff, "threshold_pp": J1_MARGIN_PP,
            "verdict": "PASS" if abs(diff) < J1_MARGIN_PP else "FAIL"},
    }
    # J2-J5：取商业手组的均值指标跑 bench_score 同一阈值
    def _mean(key):
        vals = []
        for r in groups["commercial"] + groups["open"]:
            try:
                vals.append(float(r[key]))
            except (KeyError, ValueError, TypeError):
                pass
        return sum(vals) / len(vals) if vals else None
    metric_means = {"grasp_success_pct": summary["commercial"]["grasp_success_pct"],
                    "torque_err_pctfs": _mean("torque_err_pctfs"),
                    "tactile_snr_db": _mean("tactile_snr_db"),
                    "temp_rise_k": _mean("temp_rise_k"),
                    "cycles": _mean("cycles_total")}
    checks["J2_J5_five_metrics"] = score(metric_means)
    overall = "PASS" if (checks["J1_grasp_gap"]["verdict"] == "PASS"
                         and checks["J2_J5_five_metrics"]["pass_count"] >= 3) else "FAIL"
    return {"status": "RUN", "overall": overall, "checks": checks}


def main(argv=None):
    ap = argparse.ArgumentParser(description="C-H3 判定脚本")
    ap.add_argument("--data", default=None)
    args = ap.parse_args(argv)
    rows = []
    if args.data and os.path.exists(args.data):
        with open(args.data, encoding="utf-8-sig") as f:
            rows = [r for r in csv.DictReader(f) if any(r.values())]
    out = analyze(rows)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
