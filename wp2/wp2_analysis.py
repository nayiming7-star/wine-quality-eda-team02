"""WP2 revision: red-wine EDA, BCa intervals, complete distributions and report.

Run: python wp2_analysis.py. All paths are relative to this script.
The supplied cleaned data are validated, never recleaned or overwritten.
"""
from pathlib import Path
import hashlib
import json
import platform
import warnings
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd
import scipy
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak

ROOT = Path(__file__).resolve().parent
FIG = ROOT / 'figures'
TABLES = ROOT / 'tables'
SEED = 20261204
REPS = 10000
DPI = 300
TIERS = ['Low (<=5)', 'Medium (6)', 'High (>=7)']
COLORS = ['#39657B', '#C09542', '#913F56']
FEATURES = ['fixed_acidity', 'volatile_acidity', 'citric_acid', 'residual_sugar',
            'chlorides', 'free_sulfur_dioxide', 'total_sulfur_dioxide', 'density',
            'ph', 'sulphates', 'alcohol']
LABELS = ['Fixed acidity', 'Volatile acidity', 'Citric acid', 'Residual sugar',
          'Chlorides', 'Free SO2', 'Total SO2', 'Density', 'pH', 'Sulphates', 'Alcohol']
NAMES = dict(zip(FEATURES, LABELS))
UNITS = dict(zip(FEATURES, ['g/L', 'g/L', 'g/L', 'g/L', 'g/L', 'mg/L', 'mg/L', 'g/cm3', '', 'g/L', '% vol']))
LOG_FEATURES = {'residual_sugar', 'chlorides', 'free_sulfur_dioxide', 'total_sulfur_dioxide'}
PAIRS = [(0, 1), (0, 2), (1, 2)]


def load_data():
    data = pd.read_csv(ROOT / 'cleaned_wine.csv')
    required = ['wine_type', 'quality'] + FEATURES
    if not set(required).issubset(data):
        raise ValueError('Input is missing required wine data columns.')
    if data[required].isna().any().any():
        raise ValueError('Missing analysis values require upstream cleaning decisions.')
    if not np.isfinite(data[FEATURES + ['quality']].to_numpy()).all():
        raise ValueError('Non-finite numerical data.')
    if not data.wine_type.isin(['red', 'white']).all():
        raise ValueError('Unexpected wine type.')
    if not ((data.quality == data.quality.astype(int)) & data.quality.between(0, 10)).all():
        raise ValueError('Quality must be an integer from 0 to 10.')
    for f in LOG_FEATURES:
        if (data[f] <= 0).any():
            raise ValueError(f'Log-scale display requires strictly positive {f}.')
    data['quality_tier'] = np.select([data.quality <= 5, data.quality == 6], TIERS[:2], default=TIERS[2])
    return data, data[data.wine_type == 'red'].copy(), data[data.wine_type == 'white'].copy()


def holm(p):
    p = np.asarray(p)
    order = np.argsort(p)
    out = np.empty(len(p))
    out[order] = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    return out


def mean_and_d(x, y, axis=-1):
    """Vectorized original-scale mean difference and pooled-SD Cohen's d."""
    difference = x.mean(axis=axis) - y.mean(axis=axis)
    nx, ny = x.shape[axis], y.shape[axis]
    pooled = np.sqrt(((nx-1)*x.var(axis=axis, ddof=1) + (ny-1)*y.var(axis=axis, ddof=1))/(nx+ny-2))
    return np.stack([difference, difference/pooled], axis=0)


def effects(red):
    records = []
    for fi, feature in enumerate(FEATURES):
        for pi, (a, b) in enumerate(PAIRS):
            x = red.loc[red.quality_tier == TIERS[a], feature].to_numpy()
            y = red.loc[red.quality_tier == TIERS[b], feature].to_numpy()
            # Independent resampling within tiers, SciPy multi-sample BCa jackknife.
            # One resampled pair estimates both statistics, preserving their covariance.
            with warnings.catch_warnings():
                warnings.simplefilter('error')
                boot = stats.bootstrap((x, y), mean_and_d, vectorized=True, paired=False,
                    n_resamples=REPS, batch=128, method='BCa', confidence_level=.95,
                    rng=np.random.default_rng(SEED + fi*3 + pi))
            obs = mean_and_d(x, y)
            mw = stats.mannwhitneyu(x, y, alternative='two-sided', method='asymptotic', use_continuity=True)
            records.append(dict(feature=feature, unit=UNITS[feature], tier_a=TIERS[a], tier_b=TIERS[b],
                n_a=len(x), n_b=len(y), mean_a=x.mean(), mean_b=y.mean(), mean_diff=obs[0],
                mean_bca_low=boot.confidence_interval.low[0], mean_bca_high=boot.confidence_interval.high[0],
                cohens_d=obs[1], d_bca_low=boot.confidence_interval.low[1], d_bca_high=boot.confidence_interval.high[1],
                cliffs_delta=2*mw.statistic/(len(x)*len(y))-1, p_raw=mw.pvalue,
                bootstrap_reps=REPS, seed=SEED+fi*3+pi))
    result = pd.DataFrame(records)
    result['p_holm_33'] = holm(result.p_raw)
    result['significant_holm_05'] = result.p_holm_33 < .05
    if not np.isfinite(result.select_dtypes('number')).all().all():
        raise ValueError('Non-finite statistics or BCa interval endpoints.')
    return result


def profiles(data):
    rows = []
    for wine_type in ['red', 'white']:
        for tier in TIERS:
            group = data[(data.wine_type == wine_type) & (data.quality_tier == tier)]
            for feature in FEATURES:
                x = group[feature]
                rows.append(dict(wine_type=wine_type, quality_tier=tier, feature=feature, unit=UNITS[feature],
                    n=len(x), mean=x.mean(), sd=x.std(), median=x.median(), q1=x.quantile(.25),
                    q3=x.quantile(.75), min=x.min(), max=x.max()))
    return pd.DataFrame(rows)


def score_summary(red):
    counts = red.quality.value_counts().sort_index()
    p = counts/len(red)
    entropy = float(stats.entropy(p, base=2))
    tiers = red.quality_tier.value_counts().reindex(TIERS)
    result = dict(n_red=len(red), scores={str(k): int(v) for k,v in counts.items()},
        tier_counts=tiers.tolist(), score_entropy_bits=entropy,
        score_entropy_normalized_observed=entropy/np.log2(len(counts)),
        tier_entropy_bits=float(stats.entropy(tiers/len(red), base=2)),
        score_8_n=int(counts.get(8, 0)), score_8_percent=100*counts.get(8, 0)/len(red),
        score_5_6_percent=100*counts.reindex([5,6]).sum()/len(red))
    return result


def savefig(fig, name):
    fig.savefig(FIG / f'{name}.png', dpi=DPI, facecolor='white')
    plt.close(fig)


def draw_distribution(ax, x, feature, scale):
    transformed = np.log10(x) if scale == 'log10' else x
    edges = np.histogram_bin_edges(transformed, bins='fd')
    edges = np.linspace(transformed.min(), transformed.max(), min(60, max(12, len(edges)-1))+1)
    grid = np.linspace(transformed.min(), transformed.max(), 256)
    ax.hist(transformed, bins=edges, density=True, color='#A9BDCA', edgecolor='white', linewidth=.3)
    ax.plot(grid, stats.gaussian_kde(transformed, bw_method='scott')(grid), color='#913F56', lw=1.5)
    ax.set_title(NAMES[feature], loc='left', fontsize=10, fontweight='bold')
    unit = UNITS[feature]
    if scale == 'log10':
        ticks = np.linspace(transformed.min(), transformed.max(), 4)
        ax.set_xticks(ticks, [f'{10**v:.3g}' for v in ticks])
        ax.set_xlabel(f'{unit} (log10 spacing)')
        ax.set_ylabel('Density per log10 unit')
    else:
        ax.set_xlabel(unit or 'pH units')
        ax.set_ylabel('Density')
        ax.ticklabel_format(axis='x', style='plain', useOffset=False)
    ax.tick_params(labelsize=8)
    return dict(feature=feature, label=NAMES[feature], unit=unit, scale=scale,
                hist_centers=((edges[:-1]+edges[1:])/2).tolist(),
                hist_density=np.histogram(transformed, bins=edges, density=True)[0].tolist(),
                kde_x=grid.tolist(), kde_density=stats.gaussian_kde(transformed)(grid).tolist(),
                hist_edges=edges.tolist())


def figures(red, profile, eff, summary):
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10,
        'axes.spines.top':False, 'axes.spines.right':False, 'axes.labelsize':9,
        'axes.titlesize':12, 'savefig.dpi':DPI})
    fig, axes = plt.subplots(1,2, figsize=(10,3.7), layout='constrained')
    scores = summary['scores']
    for ax, labels, counts, colors_, title in [
        (axes[0], list(scores), list(scores.values()), '#913F56', 'Red wine quality scores'),
        (axes[1], ['Low <=5','Medium 6','High >=7'], summary['tier_counts'], COLORS, 'Three quality tiers')]:
        bars = ax.bar(labels, counts, color=colors_, width=.65)
        ax.bar_label(bars, padding=3, fontsize=9)
        ax.set_ylim(0, max(counts)*1.18)
        ax.set_title(title, loc='left')
        ax.set_ylabel('Red wine records')
    savefig(fig, 'fig1_red_scores_and_tiers')

    pr = profile[profile.wine_type == 'red']
    mat = pr.pivot(index='feature', columns='quality_tier', values='median').reindex(index=FEATURES, columns=TIERS)
    z = mat.sub(red[FEATURES].median(), axis=0).div(red[FEATURES].std(), axis=0)
    fig, ax = plt.subplots(figsize=(8.2,5.2), layout='constrained')
    limit = max(1, float(np.abs(z.to_numpy()).max()))
    im = ax.imshow(z.to_numpy(), cmap='RdBu_r', vmin=-limit, vmax=limit, aspect='auto')
    ax.set_xticks(range(3), [f'{t}\nn={n}' for t,n in zip(TIERS,summary['tier_counts'])])
    ax.set_yticks(range(11),LABELS)
    for row in range(11):
        for col in range(3):
            value = z.iloc[row,col]
            ax.text(col,row,f'{value:.2f}',ha='center',va='center',color='white' if abs(value)>.7*limit else '#19212B')
    ax.set_title('Red wine tier profiles', loc='left')
    fig.colorbar(im, ax=ax,label='(Tier median - overall red median) / overall red SD')
    savefig(fig, 'fig2_red_profile')

    distributions = []
    scales = []
    for feature in FEATURES:
        x = red[feature].to_numpy()
        scale = 'log10' if feature in LOG_FEATURES else 'linear'
        fig, ax = plt.subplots(figsize=(6.4,3.8), layout='constrained')
        distributions.append(draw_distribution(ax,x,feature,scale))
        savefig(fig, f'distribution_{feature}')
        scales.append(dict(feature=feature, n=len(x), skewness=stats.skew(x,bias=False),
            scale=scale, minimum=x.min(), maximum=x.max(),
            rationale='Positive, right-skewed variable; log10 spacing reveals central mass while keeping the tail.'
            if scale=='log10' else 'Original units retained for interpretable shape; no observations removed.'))
    for name, fs in [('fig3a_distributions',FEATURES[:6]),('fig3b_distributions',FEATURES[6:])]:
        fig, axes = plt.subplots(3,2, figsize=(10,9), layout='constrained')
        for ax, f in zip(axes.flat,fs):
            draw_distribution(ax,red[f].to_numpy(),f,'log10' if f in LOG_FEATURES else 'linear')
        for ax in list(axes.flat)[len(fs):]: ax.axis('off')
        savefig(fig,name)
    pd.DataFrame(scales).to_csv(TABLES/'distribution_scales.csv',index=False)
    lh = eff[(eff.tier_a == TIERS[0]) & (eff.tier_b == TIERS[2])].set_index('feature').loc[FEATURES]
    fig, ax = plt.subplots(figsize=(8.4,5.4), layout='constrained')
    ax.axvline(0,color='#777777',lw=1)
    for j,f in enumerate(FEATURES):
        r=lh.loc[f]
        ax.plot([r.d_bca_low,r.d_bca_high],[j,j],color='#913F56',lw=2)
        ax.scatter(r.cohens_d,j,color='#913F56',s=28,zorder=3)
    ax.set_yticks(range(11),LABELS)
    ax.invert_yaxis()
    ax.set_xlabel("Cohen's d (low minus high), 95% BCa interval")
    ax.set_title('Red wine low versus high quality effects',loc='left')
    ax.grid(axis='x',alpha=.15)
    savefig(fig,'fig4_red_cohens_d_ci')
    return distributions


def number(x):
    return f'{x:.5f}' if 0 < abs(x) < .01 else f'{x:.3f}'


def pformat(p): return f'{p:.2e}' if p < .001 else f'{p:.3f}'


def build_report(red, white, profile, eff, summary):
    """One source produces a printable PDF and an editable Markdown report."""
    st=getSampleStyleSheet()
    st.add(ParagraphStyle(name='TitleWP',fontName='Helvetica-Bold',fontSize=20,leading=24,spaceAfter=12,textColor=colors.HexColor('#682B40')))
    st.add(ParagraphStyle(name='HWP',fontName='Helvetica-Bold',fontSize=13,leading=17,spaceBefore=9,spaceAfter=8))
    st.add(ParagraphStyle(name='PWP',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=8))
    st.add(ParagraphStyle(name='CWP',fontName='Helvetica',fontSize=8,leading=11,spaceAfter=7,textColor=colors.HexColor('#50545C')))
    story=[]; md=[]
    def title(t): story.append(Paragraph(escape(t),st['TitleWP'])); md.append('# '+t+'\n')
    def h(t): story.append(Paragraph(escape(t),st['HWP'])); md.append('## '+t+'\n')
    def p(t): story.append(Paragraph(escape(t),st['PWP'])); md.append(t+'\n')
    def image(name,caption,width=485):
        file=FIG/(name+'.png')
        with PILImage.open(file) as img: w,ht=img.size
        story.append(Image(str(file),width=width,height=width*ht/w))
        story.append(Paragraph(escape(caption),st['CWP']))
        md.append(f'![{caption}](figures/{name}.png)\n')
    def table(rows,widths=None,fs=8):
        cells=[[Paragraph(escape(str(c)),ParagraphStyle(name='cell',fontName='Helvetica',fontSize=fs,leading=fs+3,textColor=colors.white if i==0 else colors.HexColor('#222222'))) for c in row] for i,row in enumerate(rows)]
        t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#682B40')),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F1F2')]),
            ('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#682B40')),
            ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        story.append(t); story.append(Spacer(1,8))
        md.extend(['| '+' | '.join(map(str,rows[0]))+' |','| '+' | '.join(['---']*len(rows[0]))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows[1:]]+[''])
    def page(): story.append(PageBreak())

    title('3.1 Red wine distributions and quality tiers')
    p('The primary analysis uses only the 1,359 red wines in the supplied cleaned file. The 3,961 white wines are a separate descriptive reference. Higher-quality red wines have higher alcohol and sulphates, and lower volatile acidity. These associations describe this sample and do not establish causation.')
    h('3.1.1 Sample and score distribution')
    p('The supplied CSV has 5,320 rows and 14 columns: wine type, 11 physicochemical measurements, quality, and outlier_count. The required analysis fields have no missing values or non-finite values, and no duplicated rows were found. The outlier_count field is cleaning metadata. All supplied red rows, including flagged rows, are retained. No new trimming, imputation or predictive model is used.')
    image('fig1_red_scores_and_tiers','Figure 1. Red wine score frequencies and the adopted tier grouping.')
    p(f"Scores 5 and 6 account for {summary['score_5_6_percent']:.2f}% of red wines. Only {summary['score_8_n']} wines ({summary['score_8_percent']:.2f}%) score 8. The score entropy H = -sum(p log2 p) is {summary['score_entropy_bits']:.3f} bits; normalized by log2(6) for the six observed scores it is {summary['score_entropy_normalized_observed']:.3f}. Entropy measures concentration, not the optimal number of tiers.")
    p('We retain the predefined low (<=5), medium (6), and high (>=7) tiers with n=640, 535, and 184. Combining scores 7 and 8 increases the high-tier sample from 17 score-8 wines to 184 wines. This supports more stable descriptive comparisons, but discards within-tier score detail and does not remove sample imbalance.')
    page()
    h('3.1.2 Tier profiles and comparison methods')
    p('Profiles report means, sample SDs, medians and quartiles for all 11 features. For every feature, all three tier pairs are compared using two-sided Mann-Whitney U tests with tie and continuity corrections. Holm adjustment is applied once across all 33 red-wine tests. The rank test concerns distributional ordering, not solely a difference in medians.')
    p("Cohen's d = (mean A - mean B) / pooled sample SD. Cliff's delta = P(A > B) - P(A < B), with ties contributing zero. All effect signs follow the displayed A-minus-B direction. Both mean differences and Cohen's d have independent-within-tier, 10,000-resample 95% BCa bootstrap intervals using SciPy's multi-sample jackknife acceleration. Seeds are recorded per comparison. Intervals are pointwise, not Holm-adjusted simultaneous intervals. Cliff's delta is reported as a complementary point estimate.")
    rows=[['Red feature (unit)','Low median [Q1, Q3]','Medium median [Q1, Q3]','High median [Q1, Q3]']]
    rp=profile[profile.wine_type=='red']
    for f in FEATURES:
        row=[NAMES[f]+(' ('+UNITS[f]+')' if UNITS[f] else '')]
        for t in TIERS:
            v=rp[(rp.feature==f)&(rp.quality_tier==t)].iloc[0]
            row.append(f"{number(v['median'])} [{number(v.q1)}, {number(v.q3)}]")
        rows.append(row)
    table(rows,[124,122,122,122],7.7)
    p('Unit conventions follow the UCI dataset: fixed acidity as tartaric acid, volatile acidity as acetic acid, chlorides as sodium chloride, and sulphates as potassium sulphate. The supplied file has no attached data dictionary; these source conventions are assumed to carry through cleaning.')
    page()
    h('3.1.3 Red wine profiles')
    image('fig2_red_profile','Figure 2. Each tier median is centered on the overall red median and divided by the overall red sample SD.')
    p('The heatmap compares directions across variables in common SD units. It displays descriptive standardized medians, not regression coefficients or pairwise Cohen\'s d. Alcohol and sulphates rise across the three medians, while volatile acidity falls. Inferential results appear in Section 3.1.5 and the complete comparison tables.')
    h('Distribution display choices')
    p('All 11 features have normalized histograms and Gaussian KDE curves (Scott bandwidth) based on every red observation. Residual sugar, chlorides, free SO2 and total SO2 use log10-spaced x-axes because they are positive and right-skewed. Both histogram and KDE are fitted in log10 coordinates; their y-axis is density per log10 unit, and ticks show original-unit values. All statistics and effects remain on the original measurement scale.')
    p('Other variables use linear axes, including citric acid, which contains zeros. No log pseudocount is introduced and no tail observations are removed. KDE is a smoothing aid rather than a fitted probability model; boundary bias and bandwidth choice can affect appearance. Raw skewness and display choices are recorded in distribution_scales.csv.')
    page()
    h('3.1.4 Univariate distributions')
    image('fig3a_distributions','Figure 3a. Red wine histograms and KDE: first six physicochemical measurements.')
    page()
    h('3.1.4 Univariate distributions continued')
    image('fig3b_distributions','Figure 3b. Red wine histograms and KDE: remaining five measurements. All 11 charts are also supplied individually.')
    page()
    h('3.1.5 Three principal findings')
    lh=eff[(eff.tier_a==TIERS[0])&(eff.tier_b==TIERS[2])].set_index('feature')
    findings=[]
    for f,heading in [('alcohol','Higher-quality red wines have higher alcohol'),('volatile_acidity','Higher-quality red wines have lower volatile acidity'),('sulphates','Higher-quality red wines have higher sulphates')]:
        r=lh.loc[f]
        med=rp[rp.feature==f].set_index('quality_tier')['median']
        text=(f"{heading}. Low and high medians are {number(med[TIERS[0]])} and {number(med[TIERS[2]])} {UNITS[f]}. "
            f"Low-minus-high mean difference = {number(r.mean_diff)} (95% BCa [{number(r.mean_bca_low)}, {number(r.mean_bca_high)}]); "
            f"Cohen's d = {r.cohens_d:.3f} (95% BCa [{r.d_bca_low:.3f}, {r.d_bca_high:.3f}]); "
            f"Cliff's delta = {r.cliffs_delta:.3f}; Holm p = {pformat(r.p_holm_33)}.")
        p(text); findings.append(text)
    p(f"Overall, {int(eff.significant_holm_05.sum())} of 33 pairwise tests have Holm p < .05. Large sample sizes can detect small effects, so significance is interpreted together with magnitude, interval width and distribution shape. Neither a nonsignificant rank test nor an interval crossing zero proves equivalence.")
    image('fig4_red_cohens_d_ci',"Figure 4. Cohen's d for low minus high red-wine tiers, with pointwise 95% BCa intervals.",450)
    for a,b in PAIRS:
        page();h(f'Comparison table: {TIERS[a]} versus {TIERS[b]}')
        p('Every row uses original-scale measurements. Difference, d and delta follow tier A minus tier B. Both intervals are 95% BCa with 10,000 resamples. Holm p values use the same 33-test family across all three tables.')
        rows=[['Feature','Mean difference [BCa CI]',"Cohen's d [BCa CI]",'Cliff delta','Holm p']]
        for _,r in eff[(eff.tier_a==TIERS[a])&(eff.tier_b==TIERS[b])].iterrows():
            rows.append([NAMES[r.feature],f'{number(r.mean_diff)} [{number(r.mean_bca_low)}, {number(r.mean_bca_high)}]',f'{r.cohens_d:.3f} [{r.d_bca_low:.3f}, {r.d_bca_high:.3f}]',f'{r.cliffs_delta:.3f}',pformat(r.p_holm_33)])
        table(rows,[92,135,133,58,72],8)
    page();h('3.1.6 White wine reference and limitations')
    p('White wines are used only as a separate descriptive reference: low n=1,348, medium n=1,788, high n=825. They are excluded from all primary tests, bootstrap samples and red-wine figures. This is an observational reference, not an experimental control. White-tier profiles for every feature are supplied separately.')
    rows=[['Feature','Red low / high median','White low / high median']]
    for f in ['alcohol','volatile_acidity','sulphates']:
        vals=[]
        for wine in ['red','white']:
            d=profile[(profile.wine_type==wine)&(profile.feature==f)].set_index('quality_tier')['median']
            vals.append(f'{number(d[TIERS[0]])} / {number(d[TIERS[2]])}')
        rows.append([NAMES[f],*vals])
    table(rows,[150,170,170],9)
    p('These comparisons cannot isolate causal effects or adjust for dependencies among chemical features. Quality is an ordinal sensory score, the high tier is relatively small, and sampling dependence or remaining duplicate-like records may invalidate an independent-record bootstrap assumption. The cleaned file and its outlier flags have no supplied cleaning log, so upstream removal decisions and selection bias cannot be audited here.')
    p('The tier boundaries were adopted for the WP2 analysis and were not optimized against these features. Entropy is descriptive and depends on the score support. The normalized entropy here uses six observed red-wine score values, not the theoretical 0-10 scale. CIs for mean differences and rank-test p values concern different estimands and need not agree.')
    h('Sources and reproducibility')
    p('Source: Cortez, P. et al. (2009), Wine Quality, UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/186/wine+quality. Analyses use the user-supplied cleaned_wine.csv rather than a fresh download. Statistical implementation: scipy.stats.bootstrap (BCa), scipy.stats.mannwhitneyu and scipy.stats.gaussian_kde. Full dependency links and AI assistance disclosure appear in README.md.')
    p('Run python -m pip install -r requirements.txt, then python wp2_analysis.py. Paths are relative to the script. The course report template and team contribution percentages must be supplied by the team when integrating this WP2 section. This package does not claim to replace WP1 cleaning or the full group submission.')
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#666666'))
        canvas.drawString(48,24,'WP2 revision 2 - red wine primary analysis')
        canvas.drawRightString(A4[0]-48,24,str(doc.page))
    SimpleDocTemplate(str(ROOT/'WP2_section_3_1_red.pdf'),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=42,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)
    (ROOT/'WP2_section_3_1_red.md').write_text('\n'.join(md),encoding='utf-8')
    return findings


def main():
    FIG.mkdir(exist_ok=True); TABLES.mkdir(exist_ok=True)
    data, red, white = load_data()
    prof=profiles(data)
    prof[prof.wine_type=='red'].to_csv(TABLES/'red_tier_profiles.csv',index=False)
    prof[prof.wine_type=='white'].to_csv(TABLES/'white_reference_profiles.csv',index=False)
    red.to_csv(TABLES/'red_analysis_data.csv',index=False)
    summary=score_summary(red)
    pd.DataFrame({'score':list(summary['scores']), 'n':list(summary['scores'].values())}).assign(proportion=lambda d:d.n/len(red)).to_csv(TABLES/'red_score_distribution.csv',index=False)
    print('Computing 33 red-wine contrasts with 10,000 BCa resamples each...',flush=True)
    eff=effects(red)
    eff.to_csv(TABLES/'red_pairwise_effects.csv',index=False)
    dist=figures(red,prof,eff,summary)
    findings=build_report(red,white,prof,eff,summary)
    summary.update(n_white=len(white), n_input=len(data), missing_analysis_fields=int(data[FEATURES+['quality','wine_type']].isna().sum().sum()),
        duplicate_rows=int(data.drop(columns='quality_tier').duplicated().sum()), bootstrap_reps=REPS, dpi=DPI,
        red_holm_significant=int(eff.significant_holm_05.sum()),
        input_sha256=hashlib.sha256((ROOT/'cleaned_wine.csv').read_bytes()).hexdigest(),
        python=platform.python_version(), numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,matplotlib=matplotlib.__version__)
    (ROOT/'analysis_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (ROOT/'presentation_data.json').write_text(json.dumps(dict(summary=summary,
        profiles=prof.to_dict('records'),effects=eff.to_dict('records'),distributions=dist,findings=findings),indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':
    main()
