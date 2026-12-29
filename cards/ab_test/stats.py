"""Small tested statistics functions for comparing two proportions."""
import math

from scipy import stats

Z_975 = stats.norm.ppf(0.975)


def two_proportion_z(x1, n1, x2, n2):
    """Pooled two-sided z test for x1/n1 against x2/n2.
    Returns the difference (group 2 minus group 1), z, the two-sided p-value and a 95% interval
    for the difference (unpooled standard error)."""
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se_pooled
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    diff = p2 - p1
    return {"diff": diff, "z": z, "p_value": float(p_value), "ci_low": float(diff - Z_975 * se), "ci_high": float(diff + Z_975 * se)}


def sample_size_per_group(p1, p2, alpha=0.05, power=0.8):
    """Users needed in each group to detect p1 against p2 (two-sided test)."""
    if p1 == p2:
        raise ValueError("p1 and p2 must differ")
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_beta = stats.norm.ppf(power)
    variance = p1 * (1 - p1) + p2 * (1 - p2)
    return math.ceil((z_alpha + z_beta) ** 2 * variance / (p2 - p1) ** 2)


def sample_ratio_check(n1, n2, expected_share=0.5):
    """Did the split come out near the planned share? A tiny p-value means the split itself is broken."""
    total = n1 + n2
    chi2 = (n1 - total * expected_share) ** 2 / (total * expected_share) + (n2 - total * (1 - expected_share)) ** 2 / (
        total * (1 - expected_share)
    )
    return {"chi2": chi2, "p_value": float(1 - stats.chi2.cdf(chi2, df=1))}


def recommend(result, alpha=0.05):
    """Turn one comparison into a sentence. `result` comes from two_proportion_z (group 2 = the change)."""
    if result["p_value"] >= alpha:
        return "No clear difference: keep the current version and collect more users if the change still matters."
    if result["diff"] < 0:
        return "The change made retention worse: keep the current version."
    return "The change improved retention: ship it."
