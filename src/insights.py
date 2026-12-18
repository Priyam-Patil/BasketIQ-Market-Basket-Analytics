"""Explain observed baskets and propose experiments using only applied results."""

from dataclasses import dataclass, replace
from math import isfinite

from src.analysis import EDAResult, MiningResult

CROSS, BUNDLE, PLACE, PROMO = CATEGORIES = ("Cross-selling", "Bundles", "Placement", "Promotions")
ACTIONS = {
    BUNDLE: "Offer these products as an optional set alongside the individual choices. Compare uptake with separate listings.",
    PLACE: "Test adjacent shelf space or linked product pages for this pair. Compare joint purchases with the usual layout.",
    PROMO: "Test a joint feature for this combination. Compare how often baskets include the full set with a control group.",
}


@dataclass(frozen=True, slots=True)
class Insight:
    category: str
    products: tuple[str, ...] = ()
    occurrence_count: int | None = None
    support: float | None = None
    antecedents: tuple[str, ...] = ()
    consequents: tuple[str, ...] = ()
    confidence: float | None = None
    lift: float | None = None
    baseline: float | None = None
    observation: str = ""

    @property
    def action(self):
        if self.category == CROSS and self.confidence >= 1 - 1e-12:
            return "Check this pattern on new baskets before testing a checkout prompt. Every observed qualifying basket already included the suggested products."
        if self.category == CROSS:
            return (f"For baskets containing {' + '.join(self.antecedents)}, test suggesting "
                    f"{' + '.join(self.consequents)} at checkout. Skip items already present.")
        return ACTIONS.get(self.category, "")

    @property
    def explanation(self):
        if self.observation:
            return self.observation
        return (f"With {' + '.join(self.antecedents)}, the share containing "
                f"{' + '.join(self.consequents)} was {self.confidence:.2%}, "
                f"compared with {self.baseline:.2%} across all baskets.")


@dataclass(frozen=True)
class Report:
    state: str
    observations: list[Insight]
    recommendations: list[Insight]


def rank_recommendations(rows, *, category=None, product=None, sort_by="support", top_n=None):
    """All rows have the same denominator, so support also orders by joint count."""
    if sort_by not in ("support", "confidence", "lift"):
        raise ValueError("Choose support, confidence or lift.")
    if top_n is not None and (type(top_n) is not int or top_n < 1):
        raise ValueError("Top N must be a positive integer.")
    matches = (r for r in rows if (category is None or r.category == category)
               and (product is None or product in r.products))
    return sorted(matches, key=lambda r: (
        -getattr(r, sort_by), -r.occurrence_count, -r.confidence, -r.lift,
        r.antecedents, r.consequents, CATEGORIES.index(r.category),
    ))[:top_n]


def _behavior(eda):
    m = eda.metrics
    if not m.total_transactions:
        return []
    rows = [
        Insight("Basket size", observation=(
            f"Baskets averaged {m.average_basket_size:.2f} distinct products. "
            f"The median was {m.median_basket_size:g}."
        )),
        Insight("Basket mix", occurrence_count=m.multi_product_transactions,
                support=m.multi_product_percentage / 100, observation=(
                    f"{m.multi_product_transactions:,} baskets ({m.multi_product_percentage:.1f}%) "
                    f"contained multiple products and {m.single_product_transactions:,} contained one."
                )),
    ]
    for row in eda.product_statistics.head(3).itertuples():
        rows.append(Insight("Product penetration", (row.product,), row.transaction_count,
                            row.transaction_count / m.total_transactions,
                            observation=f"Rank {row.rank} by basket count, present in {row.penetration_pct:.2f}% of baskets."))
    return rows


def generate_insights(eda: EDAResult, result: MiningResult | None = None) -> Report:
    """Use exact unions as keys, including when a rule has two multi-product sides."""
    observations = _behavior(eda)
    if result is None:
        return Report("not_run", observations, [])
    if result.transactions != eda.metrics.total_transactions:
        raise ValueError("Mining and EDA transaction counts differ.")
    if result.itemsets.empty:
        return Report("no_itemsets", observations, [])

    counts = {r.itemsets: r.occurrence_count for r in result.itemsets.itertuples() if r.length >= 2}
    if counts:
        common = min(counts, key=lambda items: (-counts[items], len(items), sorted(items)))
        count = counts[common]
        observations.append(Insight("Most frequent combination", tuple(sorted(common)), count,
                                    count / result.transactions, observation=(
                                        f"These products appeared together in {count:,} baskets "
                                        f"({count / result.transactions:.2%})."
                                    )))
    if result.rules.empty:
        return Report("no_rules", observations, [])

    support, confidence, lift, length = result.applied_parameters
    candidates = []
    for left, right, joint, conf, ratio, base in result.rules[
        ["antecedents", "consequents", "support", "confidence", "lift", "consequent support"]
    ].itertuples(index=False, name=None):
        items = left | right
        count = counts.get(items, 0)
        if (count < 2 or len(items) > length or not all(map(isfinite, (joint, conf, ratio, base)))
                or joint < support or conf < max(confidence, .30) or ratio < lift
                or ratio <= 1 + 1e-12):
            continue
        candidates.append(Insight(CROSS, tuple(sorted(items)), count, joint,
                                  tuple(sorted(left)), tuple(sorted(right)), conf, ratio, base))
    if not candidates:
        return Report("no_positive", observations, [])

    # Keep every rule direction. For set-based tests cite just the best observed
    # direction per set, using confidence first, then lift and exact labels.
    ranked = rank_recommendations(candidates)
    actions = list(ranked)
    seen = set()
    for rule in ranked:
        if rule.products in seen:
            continue
        seen.add(rule.products)
        actions.append(replace(rule, category=BUNDLE))
        if len(rule.products) == 2:
            actions.append(replace(rule, category=PLACE))
        if rule.confidence < 1 - 1e-12:
            actions.append(replace(rule, category=PROMO))
    return Report("ready", observations, actions)
