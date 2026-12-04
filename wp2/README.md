# WP2 revision 2 — red wine primary analysis

本版替代此前合并红白酒的 WP2 分析。请向组员发送 **WP2_红酒主分析_含PPT_v2.zip**，不要混用旧表和旧结论。

## 小组使用顺序

1. `WP2_red_wine.pptx`：7 页英文可编辑 PPT。第 1–6 页为约两分钟 WP2 讲解，第 7 页为方法附录。图表和表格是可编辑对象。按小组已有主题统一字体、配色后并入总 PPT。
2. `PPT_speaker_notes_EN.md`：英文讲解要点和建议时间；相同要点已写入 PPT 备注。用于排练，正式展示应遵守课程不照稿念的要求。
3. `WP2_section_3_1_red.pdf`：重写后的英文报告。`WP2_section_3_1_red.md` 是便于复制修改的文本源。
4. `tables/red_pairwise_effects.csv`：全部 33 项红酒比较，含均值差、Cohen's d、各自 95% BCa CI、Cliff's delta、原始及 Holm p 值。
5. `tables/red_tier_profiles.csv`：红酒三档完整画像；`tables/white_reference_profiles.csv`：白酒独立描述性对照。
6. `figures/`：全部 300 dpi PNG。包含评分/分档图、画像热力图、11 个独立直方图+KDE、两张分布拼图、Cohen's d 区间图。

## 本次六项修改

| 意见 | 本版对应内容 |
| --- | --- |
| 红酒作为主分析 | 仅 1,359 条红酒进入主统计；白酒 3,961 条独立描述，不参加红酒检验或 bootstrap |
| 补 11 项单变量分布 | 11 个独立图及报告中的两张拼图，每图均有直方图和 KDE |
| 评分与熵及分档论证 | 评分 3–8 的频数、熵 1.740 bits、观察支持归一化熵 0.673；8 分仅 17 条 |
| Cohen's d 的区间 | 每项均值差和 d 均有 10,000 次 BCa 95% CI，共 33 项比较 |
| 300 dpi | figures 下所有 PNG 均以 300 dpi 保存 |
| 依赖与重跑 | 明确依赖版本，附 Windows 运行脚本和统计核查测试 |

## 统计口径

- 低档 <=5（640 条）；中档 =6（535 条）；高档 >=7（184 条）。这套边界沿用 WP2 分析口径；未用理化特征优化边界。
- 质量熵使用 base-2 对数。归一化分母是 log2(6)，因为红酒观察到 6 种评分，不是理论 0–10 分的 11 种。
- 两两比较采用双侧 Mann–Whitney U 检验，使用 ties 和连续性校正。33 项检验整体做一次 Holm 校正，显著性水平 .05。
- d 使用组内 pooled sample SD；Cliff's delta = P(A>B)-P(A<B)，ties 贡献 0。差值与效应量方向均为 A 减 B。
- 均值差与 d 的 BCa 区间由 SciPy 的多样本实现计算，每个分档内独立重采样 10,000 次；每项 seed 均写入结果表。Cliff's delta 为补充点估计，本版不声称为它提供区间。
- CI 是逐项 95% CI，不是 Holm 校正后的同时区间。均值差 CI 和秩检验 p 值针对不同 estimand，不一致并不自动表示计算错误。
- 残糖、氯化物、free/total SO2 图在 log10 坐标中计算直方图与 KDE，刻度显示原单位，纵轴是每 log10 单位的密度。其他变量保持线性轴；统计和效应量始终基于原始尺度。未删除极端值。
- 无预测模型；无额外清洗。上游清洗日志、iSpace 模板和成员贡献比例未提供，须由小组整合。

## 复现分析

已使用 Python 3.12.14 验证。建议 Python 3.12。首次安装依赖需要网络。不要只双击 `.py` 文件而跳过依赖安装。

Windows（已安装 Python 3.12 和 `py` 启动器）：双击 `run_analysis_windows.bat`。

手动运行：

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python wp2_analysis.py
.venv\Scripts\python -m unittest test_analysis.py -v
```

macOS/Linux 将 `.venv\Scripts\python` 改为 `.venv/bin/python`。
如当前 Python 没有 pip，先运行 `python -m ensurepip --upgrade`；也可使用 `uv pip install --python <解释器路径> -r requirements.txt`。

脚本以自身文件所在目录作为根路径，可从其他工作目录运行。会重新生成报告 PDF/Markdown、统计 CSV、所有分析图片和 `analysis_summary.json`。PPT 是已完成的可编辑交付文件，不由 Python 分析脚本覆盖；更换数据后须同步更新 PPT。`presentation_data.json` 保留其图表和表格的数据来源。

输入 `cleaned_wine.csv` 保持用户提供版本，SHA-256 记录于 `analysis_summary.json`。`tables/red_analysis_data.csv` 是实际用于主分析的红酒记录。`outlier_count` 为清洗标记，不是第 12 个理化指标。

验证记录：在新的 Python 3.12.14 虚拟环境安装依赖并从头生成所有分析产物；6 份 CSV 与交付版逐字节一致；6 项统计/范围/分辨率测试通过。PPTX 已通过文件结构、图表数据、可编辑表格及布局检查，并重新导入逐页渲染检查。未在用户电脑的 Microsoft PowerPoint 中实机演示。

## 来源和依赖

- UCI Wine Quality: https://archive.ics.uci.edu/dataset/186/wine+quality （Cortez et al., 2009）。本分析读取用户提供的 cleaned_wine.csv；并未用下载数据替换。
- NumPy: https://numpy.org/ ；Pandas: https://pandas.pydata.org/
- SciPy bootstrap: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html
- SciPy Mann–Whitney: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html
- Matplotlib: https://matplotlib.org/ ；ReportLab: https://www.reportlab.com/ ；Pillow: https://python-pillow.org/

## AI assistance disclosure

AI generated the analysis code, verification tests, charts, report draft, and slide content. The input cleaned data and revision requirements were supplied by the user. No student-written code is claimed in this package. The team should review the calculations and interpretation, revise the prose as appropriate, and accurately disclose its own work and contribution percentages. The package covers WP2 only, not the full course submission or WP1 cleaning code.
