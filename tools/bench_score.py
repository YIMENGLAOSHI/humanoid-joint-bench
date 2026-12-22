#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""灵巧手评测五指标评分管线验证器 v1.0（C-H2 零硬件阶段）

立项书五指标（赛道 09 第一个验证实验）：抓取成功率、力矩误差、触觉信噪比、温升、连续操作次数。
本脚本在**合成数据**上验证评分管线本身有区分度（防「评分器退化」——分数恒定/全过/全挂，
同 k-means 退化假象教训），真实手实测走外协（external/，OpenHand vs 商业手）。

预注册阈值（【假设】档位，docs/审计方法.md 冻结，实测可在校准期 append-only 修订一次）：
  J4a 抓取成功率 >= 90 %
  J4b 力矩误差 <= 5 %FS
  J4c 触觉信噪比 >= 20 dB
  J4d 温升 <= 40 K
  J4e 连续操作次数 >= 10000
  评测链区分度 J5：合成「好」设备 5/5 过，合成「差」设备 <= 2/5 过（否则评分器 REFUTED）

零依赖（Python 3.8+ 标准库）。
"""
from __future__ import annotations

import argparse
import json
import sys

THRESHOLDS = {
    "grasp_success_pct": ("J4a", ">=", 90.0),
    "torque_err_pctfs": ("J4b", "<=", 5.0),
    "tactile_snr_db": ("J4c", ">=", 20.0),
    "temp_rise_k": ("J4d", "<=", 40.0),
    "cycles": ("J4e", ">=", 10000.0),
}

# 合成设备（固定值，非随机——区分度是结构性质，不依赖 seed）
SYNTH_GOOD = {"grasp_success_pct": 96.0, "torque_err_pctfs": 2.0,
              "tactile_snr_db": 28.0, "temp_rise_k": 25.0, "cycles": 25000}
SYNTH_BAD = {"grasp_success_pct": 70.0, "torque_err_pctfs": 12.0,
             "tactile_snr_db": 12.0, "temp_rise_k": 55.0, "cycles": 3000}


def score(metrics):
    """对五指标逐项判定，返回 {'per_metric':..., 'pass_count':n, 'verdict':...}。"""
    per = {}
    n_pass = 0
    for key, (jid, op, thr) in THRESHOLDS.items():
        v = metrics.get(key)
        if v is None:
            per[key] = {"id": jid, "value": None, "verdict": "INSUFFICIENT_DATA"}
            continue
        ok = (v >= thr) if op == ">=" else (v <= thr)
        per[key] = {"id": jid, "value": v, "threshold": f"{op} {thr}",
                    "verdict": "PASS" if ok else "FAIL"}
        n_pass += 1 if ok else 0
    return {"per_metric": per, "pass_count": n_pass,
            "verdict": "PASS" if n_pass >= 4 else "FAIL"}   # 评测通过线：>=4/5（预注册）


def discrimination_check():
    """J5：评分器必须区分合成好/差设备。"""
    good = score(SYNTH_GOOD)
    bad = score(SYNTH_BAD)
    ok = good["pass_count"] == 5 and bad["pass_count"] <= 2
    return {"good_pass": good["pass_count"], "bad_pass": bad["pass_count"],
            "threshold_good": 5, "threshold_bad_max": 2,
            "verdict": "PASS" if ok else "REFUTED",
            "meaning": "评分器能拉开好坏设备（5/5 vs <=2/5）；若持平=退化评分器，无效"}


def main(argv=None):
    ap = argparse.ArgumentParser(description="灵巧手评分管线验证")
    ap.add_argument("--mode", choices=["discrimination", "score"], default="discrimination")
    ap.add_argument("--grasp", type=float, default=None)
    ap.add_argument("--torque-err", type=float, default=None)
    ap.add_argument("--snr", type=float, default=None)
    ap.add_argument("--temp", type=float, default=None)
    ap.add_argument("--cycles", type=float, default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.mode == "score":
        out = score({"grasp_success_pct": args.grasp, "torque_err_pctfs": args.torque_err,
                     "tactile_snr_db": args.snr, "temp_rise_k": args.temp,
                     "cycles": args.cycles})
    else:
        out = {"discrimination": discrimination_check(),
               "good": score(SYNTH_GOOD), "bad": score(SYNTH_BAD)}

    if args.json:
        json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
