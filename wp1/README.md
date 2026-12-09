# WP1 data cleaning

## Reproducible workflow

Run from the repository root:

```powershell
python -m pip install pandas numpy
python wp1/clean_wine.py --raw-dir wp1 --output-dir wp1/processed
python -m unittest discover -s wp1 -p "test_clean_wine.py" -v
```

The script reads the official red and white UCI CSV files in this directory. It checks the expected source columns and values, removes exact duplicate records based on the 11 physicochemical measurements while keeping the first source record, retains outliers, and adds documented derived fields. It writes a combined CSV and `cleaning_audit.json` to the selected output directory.

The run used to prepare this package produced 1,359 red wines and 3,961 white wines. Its red source checksum and duplicate counts are recorded in the audit. Automated tests compare the generated 13 source columns to the team's frozen `cleaned_wine.csv` and check derived identities.

## Original handoff files

- [清洗部分_PPT3_EN.pptx](清洗部分_PPT3_EN.pptx) is 景琛哲's original three-slide presentation. The integrated classroom deck follows its rule, process and result structure and uses the verified audit counts from the reproducible pipeline.
- `jing-简单清洗(2).py` is 景琛哲's original four-row duplicate-handling demonstration.
- `AI使用说明_中英.md` preserves the author's original declaration. Update it together with the team declaration to reflect the later Codex-assisted production pipeline accurately.
- `cleaned_wine.csv` is the frozen 5,320-row team file. Its `outlier_count` column has no supplied calculation rule. The reproducible workflow does not use or regenerate that field.

The raw UCI files are retained in the private project repository to support reproduction. The course project materials instruct the team to exclude original raw data files from the code archive submitted for assessment.
