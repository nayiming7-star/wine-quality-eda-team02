# 本部分 AI 使用说明

> 对应作业要求：README 中须说明 AI 工具如何使用，并指明哪些代码由 AI 生成、哪些由本人编写。

---

## 中文

本部分的清洗方法与判断规则由我本人设计并手写实现。

- **`jing-简单清洗.py`：我自己写的。** 它把第一条数据的 11 个数记下来，之后每来一条，
  就与已经记录的逐条比较；11 个数全都相同就跳过，有一个不同就保留。
  我用 4 条数据测试过，确认第 4 条（与第 2 条完全相同）被正确跳过。
- **交给 AI 的部分：读取 Excel 与写出 Excel。** 我不熟悉用 Python 读写 Excel 文件，
  所以「把 Excel 读进来」和「把清洗结果写回 Excel」这两步由 AI 工具完成。
- **属于我本人的部分：** 判断重复的标准（11 个数完全相同）、逐条比较的规则，
  以及「极端值保留、只做标记」的决定。

---

## English

The cleaning method and its rules in this part were designed and hand-written by me.

- **`jing-简单清洗.py` — written by me.** The script remembers the first record of 11 numbers,
  then compares every later record against all stored ones: if all 11 numbers match it is skipped,
  if any one differs it is kept. I tested it on 4 records and confirmed that the 4th one
  (identical to the 2nd) is correctly skipped.
- **Done by AI: reading the Excel file and writing the result back.** I am not familiar with
  reading and writing Excel files in Python, so these two steps were carried out by an AI tool.
- **Written by me:** the duplicate criterion (all 11 values identical), the record-by-record
  comparison rule, and the decision to keep extreme values and only flag them.
