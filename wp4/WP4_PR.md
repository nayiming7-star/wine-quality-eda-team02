# WP4 PR · 酸度、硫化学与权衡

建议分支：`wp/04-acidity-sulphur`　建议提交前缀：`feat(wp4):`

## 这个 PR 补的是什么

按组长要求补齐 WP4 的代码侧交付：**分析入口、测试、独立 PNG、CSV 结果表、README 的
AI 使用说明**，并附一条可复跑的交接命令。报告、PPT、讲稿此前已交，本 PR 不重复打包
这两个二进制文件（只保留生成它们的脚本与 `metrics.json`）。

| 组长要求 | 本 PR 对应文件 |
|---|---|
| 分析入口 | `run_analysis.py`（一条命令重建全部图/表/metrics） |
| 测试 | `tests/test_chem.py`（10 条，清洗规则 + 化学恒等式） |
| 独立 PNG | `figures/fig_acidity.png`、`fig_so2.png`、`fig_tradeoff.png`（另附 `figures/slides/*.png` 6 张供 PPT 用） |
| CSV 结果表 | `tables/chem.csv`、`chem_by_tier.csv`、`chem_robustness.csv`、`density_model.csv` |
| README 的 AI 说明 | `README.md` → “AI use declaration”（工具、AI 参与部分、作者自写部分、作者验收方式） |
| 交接命令复跑 | `verify_handover.py`（重建 + 13 项验收） |

## 验收命令与预期

```bash
python -m pip install -r requirements.txt
python verify_handover.py
```

预期结尾：

```
[PASS] rebuild from scratch (python run_analysis.py)                 10.9 s
[PASS] tables/chem.csv rho values reproduce from the raw data        20 coefficients match to 1e-6 ...
[PASS] 95% BCa intervals reproduce (volatile acidity, ...)           rho = -0.3806, 95% CI -0.4229 to -0.3359
[PASS] robustness claim: raw vs de-duplicated rho                    largest |delta rho| = 0.0094
[PASS] figures are 300 dpi, 16.6 cm wide, ...                        fig_acidity.png 16.6x11.0 cm ...
...
all 13 checks passed
```

`--fast` 可跳过重建，只验现有产物（约 3 秒）。

## 组长点名的两点，证据在这里

1. **置信区间可复现。** 用同一函数（BCa，10,000 次重采样，seed 42）对 volatile acidity
   重算，结果与 `tables/chem.csv` 中该行逐位相同：ρ = −0.3806，95% CI −0.4229 至 −0.3359。
   其余 19 个系数的点估计逐一重算，误差 < 1e-6，且都落在各自区间内。
2. **“全部相关系数变化不超过 0.01”。** `tables/chem_robustness.csv` 把 8 对关键相关在
   原始集（n=1,599）与去重集（n=1,359）上并列；脚本再从数据重算这两列，**最大 |Δρ| =
   0.0094**，全部 ≤ 0.02 的组内门槛，也 ≤ 0.01 的报告口径。最接近门槛的一对是
   alcohol~quality：0.479 → 0.488。

## 文件清单

```
verify_handover.py            新增：交接验收脚本
run_analysis.py               分析入口
config.yaml                   参数（seed、bootstrap、pKa、分档）
src/clean.py                  清洗与派生列（1 号正式管线到位后删除此占位文件）
src/analysis/chem.py          统计 + 三张图 + 四张表 + metrics.json
src/analysis/stats_utils.py   BCa、偏 Spearman、效应量、Holm
src/plots/style.py            组内统一样式（Okabe–Ito、16.6 cm、300 dpi）
tests/test_chem.py            10 条测试
data/raw/winequality-red.csv  PR 内附，便于开箱复跑（最终提交包必须剔除）
figures/*.png                 3 张报告图 + 6 张幻灯片用单面板图
tables/*.csv                  4 张结果表
reports/metrics.json          正文/PPT 取数源
reports/build_section.py      生成 3.3 节 docx（需 python-docx）
reports/build_slides.py       生成 3 页 PPT + backup（需 python-pptx）
reports/WP4_section_3.3.md    正文 markdown 版
reports/WP4_script.md         讲稿与 2 分钟排练稿
reports/WP4_QA_cards.md       答辩卡
docs/MOLECULAR_SO2.md         数据字典公式勘误
```

## 已知事项（合并前需知）

- **公式勘误待 1 号合并**：`molecular_SO2 = free/(1+10^(pH−1.81))`，v1.0 字典写成了
  `1.81−pH`。本 PR 的图与表用正确形式；改法与影响对比见 `docs/MOLECULAR_SO2.md`，
  `tests/test_chem.py::test_molecular_so2_decreases_with_ph` 已把规则锁死。
- **图号/表号是占位**（Figure 7–9、Table 3）。5 号排版定稿后，改
  `reports/build_section.py` 顶部 `FIG_START` / `TABLE_NO` 重跑，正文引用会跟着变。
- **raw 数据仅供复跑**，不进最终压缩包（课程要求）。
- 两个 `pytest-cache-files-*` 空目录已在 `.gitignore` 里，提交时忽略即可。

## 建议的 review 方式

1. 先跑 `python verify_handover.py`，看 13 行是否全 PASS；
2. 随手挑 `tables/chem.csv` 一行，与 `figures/fig_acidity.png` 上的标注对一下；
3. 只看 `src/analysis/chem.py` 的 `acidity_block` / `so2_block` / `tradeoff_block` 三个函数，
   其余是绘图与写表，不需要逐行读。
