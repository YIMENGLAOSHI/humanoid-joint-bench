# 人形关节与灵巧手基准（口径审计 + 评测套件）v1.0

> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

> 状态：**RUNNING（执行线，第二批）** ｜ 启动：2026-12-22
> 来源：[`garden-feasibility/scouting`](https://github.com/YIMENGLAOSHI/garden-feasibility) 赛道 09 · Score 3 · Rank 4
> 纪律：所有主张标 E0–E4 与来源日期；无口径 = E0；禁止跨口径比较；不申请专利、不持权益。

## 一句话

把「关节力矩密度 > 100 Nm/kg」类各家各口径的宣传数字，变成**可机判的口径审计 + 统一五指标评测链**
（先零硬件证明口径敏感性与评分链有效，再用真实手实测做 10pp 非劣判定）——填补 G1 统一基准缺口。

## 为什么立项（三门已过）

- **证据门**：宇树 IPO 问询函/保荐书给出可核 E2（Dex5 20DOF/94 触觉、因时采购 1720 万）；
- **缺口门**：力矩密度/重量比/成本无统一基准（E0），行业「>100 Nm/kg」连参数都不全；
- **交付门**：第一阶段纯审计 + 合成对照即可交付，无需硬件。

## 交付物

| 路径 | 内容 |
|---|---|
| [`tools/torque_density_audit.py`](tools/torque_density_audit.py) | 口径审计器：三口径密度 + J1 复算 + J2 缺口径判 E0 + J3 排名翻转检测 |
| [`tools/bench_score.py`](tools/bench_score.py) | 五指标评分链（抓取/力矩误差/触觉 SNR/温升/寿命）+ J5 区分度验证 |
| [`ledger/actuators.csv`](ledger/actuators.csv) | 8 条台账（行业宣称/宇树/Tesla/星海图/绿的 + 2 条合成对照） |
| [`docs/审计方法.md`](docs/审计方法.md) | 预注册判据（冻结） |
| [`docs/RESULTS.md`](docs/RESULTS.md) | C-H1/C-H2 结果与核心发现 |
| [`external/`](external/) | C-H3 外协五件套（OpenHand vs 商业手，EXTERNAL_NOT_RUN） |

## 复跑（零依赖）

```bash
# 口径审计 + 排名翻转（预期：H-01/H-08 判 E0；翻转 PASS：A 赢电机口径、B 赢模组口径）
python tools/torque_density_audit.py

# 评分管线区分度（预期：好 5/5 vs 差 0/5 -> PASS）
python tools/bench_score.py

# 外协判定（无数据 -> EXTERNAL_NOT_RUN）
python external/analyze_humanoid.py

# 测试（12 项）
python -m unittest discover tests -v
```

要求 Python 3.8+，无第三方依赖。

## 预期结果（预先声明，防误读）

1. **「>100 Nm/kg」判 E0 是信息不透明结论**，不是造假指控：公开域无一家给出完整参数+口径；
2. **排名翻转是构造体演示**：证明口径敏感性，不指向任何真实产品优劣；
3. **C-H3 是硬件门**：真实手数据未到前，不输出「开源 vs 商业」优劣判定。

## 边界

1. 合成对照（H-06/H-07）仅用于演示口径效应（E4），不是产品数据。
2. 不构成投资建议、法律意见或采购结论。
3. 判定阈值预注册于 `docs/审计方法.md`，变更须 append-only 勘误，不许事后挪。
4. 账号统一策略：无偿公开模板，不申请专利、不持权益。
