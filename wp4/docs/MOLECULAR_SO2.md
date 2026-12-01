# 派生列 molecular_SO2 的符号错误（提交前务必修正）

**结论：** v1.0 数据字典里写的 `molecular_SO2 = free / (1 + 10^(1.81 − pH))` 指数符号反了，
正确形式是 `free / (1 + 10^(pH − 1.81))`。这条不影响清洗流程，但会让"分子态 SO₂"这一列
在化学上说不通，答辩时很容易被追问。

## 为什么错

SO₂ 在水/酒中按一级解离平衡分配：

```
H₂SO₃ ⇌ HSO₃⁻ + H⁺,        Ka = 10^(−1.81)  (pKa = 1.81, 20 °C)
```

分子态（未解离，真正有抗菌活性）占总游离 SO₂ 的比例是

```
f = [H₂SO₃] / ([H₂SO₃] + [HSO₃⁻]) = 1 / (1 + Ka/[H⁺]) = 1 / (1 + 10^(pH − pKa))
```

pH 越高，f 越小。按字典里 `1.81 − pH` 的写法，pH 越高 f 越大，方向反了。

## 影响有多大

| 项目 | 正确处理 `pH − 1.81` | 字典写法 `1.81 − pH` |
|---|---|---|
| 数值量级 | 中位数 0.39 mg/L，范围 0.03–3.4 | 中位数约 13 mg/L（≈ 游离 SO₂ 本身） |
| 与 pH 的相关 | ρ = **−0.32**（化学上应当如此） | ρ = **+0.15**（方向相反） |
| 三档均值 | 0.54 / 0.48 / 0.46 mg/L | 16.0 / 15.2 / 13.5 mg/L |
| 与评分的相关 | ρ = −0.05 | ρ = −0.06 |

也就是说，错误的公式几乎等同于把 free SO₂ 换个名字，既丢掉了 pH 的作用，也让
"分子态 SO₂ 与总 SO₂ 不是一回事"这个结论站不住。

## 需要 1 号改的地方

`src/clean.py` 的派生列表里（WP1.4）：

```python
# 旧
df["molecular_SO2"] = df["free_sulfur_dioxide"] / (1 + 10 ** (1.81 - df["pH"]))

# 新：pKa 参数化，不要硬编码
PKA_SO2 = 1.81
df["molecular_SO2"] = df["free_sulfur_dioxide"] / (1 + 10 ** (df["pH"] - PKA_SO2))
```

同时改 `docs/data_dictionary.md` 里的公式和取值范围（0–2 mg/L 一档更符合实际，原表写的
0–2 是按正确公式估的，说明当初意图是对的，只是公式抄错了）。

`tests/test_chem.py::test_molecular_so2_decreases_with_ph` 已经把这条规则写成测试，
篡改公式会直接挂掉。

## 一句可直接放进报告/答辩的话

> Molecular SO₂ was computed as free SO₂ / (1 + 10^(pH − 1.81)); with pKa = 1.81, only 6% of
> free SO₂ is in the active molecular form at pH 3.0 and 1.3% at pH 3.7, which is why the same
> free concentration is several times more effective in a low-pH wine.
