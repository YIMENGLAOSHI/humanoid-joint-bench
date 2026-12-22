# 外协包方法说明（METHOD）— OpenHand vs 商业灵巧手

> 五件套清单（与 hoptether/external 同构）：

| 文件 | 作用 |
|---|---|
| `PREREGISTRATION.md` | 预注册：判据 J1–J6、偏差控制、判定规则（开跑前冻结） |
| `data_template.csv` | 数据模板：每抓一行，含手型/口径/轮次/成功/四指标 |
| `analyze_humanoid.py` | 判定脚本：无数据 EXTERNAL_NOT_RUN / 轮数不足 INSUFFICIENT_DATA（阈值与 tools/bench_score.py 同源） |
| `BUDGET.md` | 预算档位（全部【假设】未询价），合作方执行 |
| `METHOD.md` | 本清单与执行顺序 |

## 执行顺序

1. 合作方确认样品与报价（BUDGET）→ 台账登记；
2. 冻结本目录（git tag）→ 开跑；
3. 按 data_template.csv 回填实测 → 跑 `analyze_humanoid.py`；
4. 回执（JSON）连同原始 CSV 提交归档；失败抓取不得删除。

## 与零硬件层的关系

C-H1 已证明口径翻转（电机口径 A 赢 / 模组口径 B 赢）——本实验质量**双口径登记**防同样假象；
C-H2 已验证五指标评分链区分度（5/5 vs 0/5）。本实验检验真实手落点，方向相反则记 H-H1 证伪回流。
