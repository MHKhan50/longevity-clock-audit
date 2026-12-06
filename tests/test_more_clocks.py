import numpy as np

from longevity_audit.more_clocks import HD, KDM


def test_kdm_recovers_age_when_biomarkers_track_age():
    rng = np.random.default_rng(0)
    age = rng.uniform(20, 80, 3000)
    X = np.c_[[a * age + rng.normal(0, 5, 3000) for a in (0.5, -0.3, 1.0)]].T
    ba = KDM().fit(X, age).predict(X, age)
    assert np.corrcoef(ba, age)[0, 1] > 0.95 and abs(np.mean(ba - age)) < 1.0


def test_hd_is_larger_far_from_the_reference():
    rng = np.random.default_rng(1)
    ref = rng.normal(0, 1, (500, 4))
    h = HD().fit(ref)
    assert h.predict(np.array([[4.0, 4, 4, 4]]))[0] > h.predict(np.array([[0.1, 0, 0, 0.1]]))[0]
