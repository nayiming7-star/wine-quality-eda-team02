"""Statistical and deliverable checks. Run after wp2_analysis.py."""
import json
import unittest
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats
import wp2_analysis as wp


class StatisticalChecks(unittest.TestCase):
    def test_known_effect_and_direction(self):
        x=np.array([1.,2.,3.]); y=np.array([3.,4.,5.])
        np.testing.assert_allclose(wp.mean_and_d(x,y),[-2,-2])
        np.testing.assert_allclose(wp.mean_and_d(y,x),[2,2])
        np.testing.assert_allclose(wp.mean_and_d(x+100,y+100),[-2,-2])

    def test_holm_known_family(self):
        np.testing.assert_allclose(wp.holm([.01,.04,.03,.002]),[.03,.06,.06,.008])

    def test_primary_scope_and_saved_profiles(self):
        data,red,white=wp.load_data()
        self.assertEqual((len(data),len(red),len(white)),(5320,1359,3961))
        self.assertEqual(red.quality_tier.value_counts().reindex(wp.TIERS).tolist(),[640,535,184])
        saved=pd.read_csv(wp.TABLES/'red_analysis_data.csv')
        self.assertTrue(saved.wine_type.eq('red').all())
        self.assertEqual(len(saved),len(red))
        prof=pd.read_csv(wp.TABLES/'red_tier_profiles.csv')
        self.assertEqual(len(prof),33)
        for _,r in prof.iterrows():
            x=red.loc[red.quality_tier==r.quality_tier,r.feature]
            self.assertEqual(r.n,len(x));self.assertAlmostEqual(r['median'],x.median())

    def test_saved_effects_against_direct_pair_count(self):
        _,red,_=wp.load_data()
        effects=pd.read_csv(wp.TABLES/'red_pairwise_effects.csv')
        self.assertEqual(len(effects),33)
        self.assertTrue((effects.bootstrap_reps==10000).all())
        for _,r in effects.iterrows():
            x=red.loc[red.quality_tier==r.tier_a,r.feature].to_numpy()
            y=red.loc[red.quality_tier==r.tier_b,r.feature].to_numpy()
            # Independent brute-force rank effect includes ties explicitly.
            delta=np.sign(x[:,None]-y[None,:]).mean()
            self.assertAlmostEqual(delta,r.cliffs_delta,places=12)
            np.testing.assert_allclose(wp.mean_and_d(x,y),[r.mean_diff,r.cohens_d],rtol=1e-10)
            self.assertLess(r.mean_bca_low,r.mean_bca_high)
            self.assertLess(r.d_bca_low,r.d_bca_high)
        np.testing.assert_allclose(wp.holm(effects.p_raw),effects.p_holm_33,atol=1e-14)
        self.assertEqual(int((effects.p_holm_33<.05).sum()),25)

    def test_bca_against_scalar_statistic(self):
        # Separate scalar implementation and identical RNG reproduce d's BCa endpoints.
        _,red,_=wp.load_data()
        r=pd.read_csv(wp.TABLES/'red_pairwise_effects.csv').iloc[0]
        x=red.loc[red.quality_tier==r.tier_a,r.feature].to_numpy()
        y=red.loc[red.quality_tier==r.tier_b,r.feature].to_numpy()
        def scalar_d(a,b,axis=-1):
            n,m=a.shape[axis],b.shape[axis]
            v=((n-1)*np.var(a,axis=axis,ddof=1)+(m-1)*np.var(b,axis=axis,ddof=1))/(n+m-2)
            return (np.mean(a,axis=axis)-np.mean(b,axis=axis))/np.sqrt(v)
        boot=stats.bootstrap((x,y),scalar_d,vectorized=True,method='BCa',n_resamples=10000,
            batch=128,rng=np.random.default_rng(int(r.seed)))
        np.testing.assert_allclose(boot.confidence_interval,[r.d_bca_low,r.d_bca_high],atol=1e-12)

    def test_entropy_and_complete_300dpi_figures(self):
        s=json.loads((wp.ROOT/'analysis_summary.json').read_text())
        counts=np.array([10,53,577,535,167,17]);p=counts/counts.sum()
        self.assertAlmostEqual(s['score_entropy_bits'],-sum(p*np.log2(p)))
        self.assertEqual(s['score_8_n'],17)
        self.assertEqual(len(list(wp.FIG.glob('distribution_*.png'))),11)
        for file in wp.FIG.glob('*.png'):
            with Image.open(file) as image:
                self.assertTrue(all(abs(d-300)<.1 for d in image.info['dpi']))


if __name__=='__main__': unittest.main()
