#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""人形关节力矩密度口径审计器 v1.0（C-H1 零硬件阶段）

问题：「关节力矩密度 > 100 Nm/kg」类主张各家口径不同（电机裸重 / 执行器 / 关节模组），
同一产品在不同口径下密度可差 2-3 倍，排名可翻转 -> 无统一口径 = 不可比。

口径定义（预注册，docs/审计方法.md，不许事后挪）：
  SCOPE_MOTOR    仅电机（转子+定子）
  SCOPE_ACTUATOR 电机 + 减速器 + 编码器
  SCOPE_MODULE   执行器 + 驱动器 + 壳体 + 力矩传感器（关节模组全重）

判据：
  J1  声明完整（峰值力矩+质量+口径）的条目必须可复算（|计算-声明|/声明 <= 1%）
  J2  力矩密度主张缺口径声明 -> 判 E0 + 违规「跨口径不可比」（不得进入排行）
  J3  排名翻转检测：合成 A/B 对照在 motor-only 与 module 口径下排名必须可翻转
      -> 量化证明「无统一口径不可比」（若审计器检测不到翻转 = REFUTED）

零依赖（Python 3.8+ 标准库）。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

SCOPES = ("SCOPE_MOTOR", "SCOPE_ACTUATOR", "SCOPE_MODULE")
SCOPE_CN = {"SCOPE_MOTOR": "电机裸重", "SCOPE_ACTUATOR": "执行器", "SCOPE_MODULE": "关节模组"}
J1_RECOMPUTE_TOL = 0.01        # 1%
DENSITY_CLAIM_THRESHOLD = 100.0  # Nm/kg，被审计的行业宣称水位（不是判据阈值，是靶标）


def density(torque_nm, mass_kg):
    if not mass_kg or mass_kg <= 0:
        return None
    return torque_nm / mass_kg


def audit_row(row):
    """审计单条。row 字段见 ledger/actuators.csv。
    claim_type: density（力矩密度主张，走 J1/J2）| synth（合成对照，走 J1 复算）| other（非密度主张，只记证据级）。"""
    violations, notes = [], []
    row = {k: (v.strip() if isinstance(v, str) else v) for k, v in row.items()}
    claim_type = row.get("claim_type", "density")
    result = {"id": row.get("id", "?"), "vendor": row.get("vendor", "?"),
              "product": row.get("product", ""), "density": None,
              "scope": row.get("scope_declared", "") or "未声明",
              "grade": row.get("evidence", "E0"),
              "violations": violations, "notes": notes}

    if claim_type == "other":
        notes.append("非密度主张：不进力矩密度排行，只登记证据级")
        return result

    try:
        torque = float(row.get("peak_torque_nm") or "")
    except ValueError:
        torque = None
    try:
        mass = float(row.get("mass_kg") or "")
    except ValueError:
        mass = None
    scope = row.get("scope_declared", "")
    claim = float(row["claim_density"]) if row.get("claim_density") else None

    # ---- J1/J2 ----
    if torque is None or mass is None:
        result["grade"] = "E0"
        violations.append("密度主张关键参数缺失（峰值力矩/质量）-> E0，不进入任何口径排行")
        return result

    calc = density(torque, mass)
    result["density"] = calc

    if not scope:
        result["grade"] = "E0"
        violations.append(f"力矩密度 {calc:.1f} Nm/kg 缺口径声明（{ '/'.join(SCOPES) }）"
                          "-> E0 + 跨口径不可比，不得进入排行")
        return result

    if scope not in SCOPES:
        result["grade"] = "E0"
        violations.append(f"口径「{scope}」非法 -> E0")
        return result

    if claim is not None:
        err = abs(calc - claim) / claim
        if err > J1_RECOMPUTE_TOL:
            violations.append(f"J1 复算不符：声明 {claim} vs 计算 {calc:.2f}（{err:.1%} > 1%）")
        else:
            notes.append(f"J1 复算通过（{calc:.2f} Nm/kg @ {SCOPE_CN[scope]}）")

    if claim is not None and claim >= DENSITY_CLAIM_THRESHOLD and not scope:
        violations.append("宣称 >= 100 Nm/kg 且无口径 -> 宣传性表述，E0")
    return result


def audit_file(path):
    with open(path, encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if any(r.values())]
    results = [audit_row(r) for r in rows]
    return {"n": len(results), "results": results,
            "n_violations": sum(len(r["violations"]) for r in results)}


def flip_demo():
    """J3：合成 A/B 排名翻转演示（构造即真值，审计器必须检测到翻转）。"""
    devices = {
        "A": {"motor_mass": 0.30, "actuator_mass": 0.85, "module_mass": 1.20, "torque": 12.0},
        "B": {"motor_mass": 0.50, "actuator_mass": 0.90, "module_mass": 1.00, "torque": 15.0},
    }
    table = {}
    for scope, key in (("SCOPE_MOTOR", "motor_mass"),
                       ("SCOPE_ACTUATOR", "actuator_mass"),
                       ("SCOPE_MODULE", "module_mass")):
        table[scope] = {d: density(dev["torque"], dev[key]) for d, dev in devices.items()}
    winner = {s: max(t, key=t.get) for s, t in table.items()}
    flipped = winner["SCOPE_MOTOR"] != winner["SCOPE_MODULE"]
    return {"table": table, "winner": winner, "flip_detected": flipped,
            "verdict": "PASS" if flipped else "REFUTED",
            "meaning": "同一对设备在不同口径下排名翻转 -> 无统一口径的密度主张不可比（J3 量化证明）"}


def main(argv=None):
    ap = argparse.ArgumentParser(description="人形关节力矩密度口径审计")
    ap.add_argument("--claims-file", default=os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ledger", "actuators.csv"))
    ap.add_argument("--mode", choices=["audit", "flip", "all"], default="all")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    out = {}
    if args.mode in ("audit", "all"):
        out["audit"] = audit_file(args.claims_file)
    if args.mode in ("flip", "all"):
        out["flip"] = flip_demo()

    if args.json:
        json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        if "audit" in out:
            a = out["audit"]
            print(f"台账 {a['n']} 条，违规 {a['n_violations']} 条")
            for r in a["results"]:
                flag = " [违规]" if r["violations"] else ""
                d = f"{r['density']:.1f}" if r["density"] is not None else "—"
                print(f"  {r['id']} {r['vendor']} {r['product']}: {d} Nm/kg @ {r['scope']} -> {r['grade']}{flag}")
                for v in r["violations"]:
                    print(f"      - {v}")
        if "flip" in out:
            f = out["flip"]
            print(f"J3 排名翻转：{f['table']} winner={f['winner']} -> {f['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
