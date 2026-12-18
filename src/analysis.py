"""Transaction-level EDA and bounded Mlxtend itemset/rule mining."""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations
import json
import math
from numbers import Real
from time import perf_counter

import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules

from src.data_loader import DatasetError, normalize_columns
from src.preprocessing import group_transactions


@dataclass(frozen=True)
class EDAMetrics:
    total_transactions: int
    unique_products: int
    transaction_product_records: int
    average_basket_size: float
    median_basket_size: float
    minimum_basket_size: int
    maximum_basket_size: int
    most_frequent_product: str | None
    single_product_transactions: int
    multi_product_transactions: int
    multi_product_percentage: float


@dataclass(frozen=True)
class EDAResult:
    metrics: EDAMetrics
    baskets: pd.Series
    product_statistics: pd.DataFrame
    basket_sizes: pd.DataFrame
    basket_distribution: pd.DataFrame
    basket_types: pd.DataFrame


def select_products(statistics: pd.DataFrame, top_n: int = 10, *, least: bool = False) -> pd.DataFrame:
    """Select N products by basket frequency; exact name breaks frequency ties.

    The rank column always retains its overall popularity rank, including when
    selecting the least frequent products. N may exceed the available products.
    """
    if type(top_n) is not int or top_n < 1:
        raise DatasetError("Top N must be a positive integer.")
    required = {"product", "transaction_count", "penetration_pct", "rank"}
    if not isinstance(statistics, pd.DataFrame) or not required.issubset(statistics.columns):
        raise DatasetError("Product statistics must include product, transaction_count, penetration_pct, and rank.")
    return statistics.sort_values(
        ["transaction_count", "product"], ascending=[least, True], kind="stable",
    ).head(top_n).reset_index(drop=True)


def analyze_dataset(cleaned: pd.DataFrame) -> EDAResult:
    """Analyze unique product presence in canonical, already-cleaned records.

    Duplicate pairs are harmless; grouping deduplicates them. Invalid, blank,
    or untrimmed required values raise DatasetError rather than silently changing
    the cleaning report. Empty canonical input returns zero metrics and tables.
    Optional columns, including quantity/price, never enter these calculations.
    """
    records = normalize_columns(cleaned, allow_empty=True)
    baskets = (
        group_transactions(records) if not records.empty else
        pd.Series([], index=pd.Index([], dtype="string", name="transaction_id"), dtype=object, name="products")
    )
    total = len(baskets)
    sizes = [len(basket) for basket in baskets]
    size_series = pd.Series(sizes, dtype="int64")
    product_counts = Counter(product for basket in baskets for product in basket)
    ordered_products = sorted(product_counts, key=lambda product: (-product_counts[product], product))
    statistics = pd.DataFrame({
        "rank": pd.Series(range(1, len(ordered_products) + 1), dtype="int64"),
        "product": pd.Series(ordered_products, dtype="string"),
        "transaction_count": pd.Series([product_counts[product] for product in ordered_products], dtype="int64"),
        "penetration_pct": pd.Series([product_counts[product] / total * 100 for product in ordered_products], dtype="float64"),
    })
    size_counts = Counter(sizes)
    ordered_sizes = sorted(size_counts)
    distribution = pd.DataFrame({
        "basket_size": pd.Series(ordered_sizes, dtype="int64"),
        "transaction_count": pd.Series([size_counts[size] for size in ordered_sizes], dtype="int64"),
        "percentage": pd.Series([size_counts[size] / total * 100 for size in ordered_sizes], dtype="float64"),
    })
    singles = size_counts.get(1, 0)
    multis = total - singles
    types = pd.DataFrame({
        "basket_type": ["Single-product", "Multi-product"],
        "transaction_count": [singles, multis],
        "percentage": [singles / total * 100 if total else 0.0, multis / total * 100 if total else 0.0],
    })
    metrics = EDAMetrics(
        total_transactions=total, unique_products=len(product_counts),
        transaction_product_records=sum(sizes),
        average_basket_size=float(size_series.mean()) if total else 0.0,
        median_basket_size=float(size_series.median()) if total else 0.0,
        minimum_basket_size=min(sizes, default=0), maximum_basket_size=max(sizes, default=0),
        most_frequent_product=ordered_products[0] if ordered_products else None,
        single_product_transactions=singles, multi_product_transactions=multis,
        multi_product_percentage=multis / total * 100 if total else 0.0,
    )
    return EDAResult(
        metrics=metrics, baskets=baskets, product_statistics=statistics,
        basket_sizes=pd.DataFrame({"transaction_id": baskets.index, "basket_size": size_series.to_numpy()}),
        basket_distribution=distribution, basket_types=types,
    )


@dataclass(frozen=True)
class MiningLimits:
    """Conservative upper bounds; exceeding one rejects the complete request."""

    min_support: float = 0.005
    max_length: int = 4
    max_candidates: int = 100_000
    max_itemsets: int = 100_000
    max_rules: int = 50_000
    max_work: int = 2_000_000_000
    max_matrix_cells: int = 20_000_000


DEFAULT_MINING_LIMITS = MiningLimits()
ITEMSET_COLUMNS = ["support", "itemsets", "length", "occurrence_count", "itemset_label"]
RULE_METRICS = ["antecedent support", "consequent support", "support", "confidence", "lift", "leverage", "conviction"]
RULE_COLUMNS = ["antecedents", "consequents", *RULE_METRICS, "antecedent_length", "consequent_length", "length", "antecedent_label", "consequent_label", "rule_label"]
SAFETY_ADVICE = "Raise support, shorten itemsets, or select a smaller dataset. No partial results were returned."


@dataclass(frozen=True)
class MiningResult:
    itemsets: pd.DataFrame
    rules: pd.DataFrame
    applied_parameters: tuple[float, float, float, int]
    transactions: int
    apriori_seconds: float
    rule_seconds: float


def format_itemset(items) -> str:
    """Quoted names distinguish a product containing commas from a combination."""
    return "{" + ", ".join(json.dumps(item, ensure_ascii=False) for item in sorted(items)) + "}"


def display_itemset(items) -> str:
    """Human-readable combination for tables and charts; analytical sets stay intact."""
    return " + ".join(sorted(map(str, items)))


def _empty_itemsets() -> pd.DataFrame:
    return pd.DataFrame({column: pd.Series(dtype="float64" if column == "support" else "object") for column in ITEMSET_COLUMNS})


def _empty_rules() -> pd.DataFrame:
    return pd.DataFrame({column: pd.Series(dtype="float64" if column in RULE_METRICS else "object") for column in RULE_COLUMNS})


def _number(value, label: str, lower: float, upper: float = math.inf) -> None:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real) or not math.isfinite(value) or not lower <= value <= upper:
        raise DatasetError(f"{label} must be a finite number between {lower:g} and {upper:g}.")


def _validate_limits(limits: MiningLimits) -> None:
    _number(limits.min_support, "Safety minimum support", 0.000001, 1)
    for name in ("max_length", "max_candidates", "max_itemsets", "max_rules", "max_work", "max_matrix_cells"):
        if type(getattr(limits, name)) is not int or getattr(limits, name) < 1:
            raise DatasetError("Mining safety limits must be positive integers.")


def validate_mining_parameters(min_support=.02, min_confidence=.30, min_lift=1.0, max_len=3, *, limits=DEFAULT_MINING_LIMITS) -> None:
    _validate_limits(limits)
    _number(min_support, "Minimum support", limits.min_support, 1)
    _number(min_confidence, "Minimum confidence", 0, 1)
    _number(min_lift, "Minimum lift", 0)
    if type(max_len) is not int or not 1 <= max_len <= limits.max_length:
        raise DatasetError(f"Maximum itemset length must be an integer from 1 to {limits.max_length}. {SAFETY_ADVICE}")


def mine_frequent_itemsets(matrix: pd.DataFrame, min_support=.02, max_len=3, *, limits=DEFAULT_MINING_LIMITS) -> pd.DataFrame:
    """Mine the full matrix, without sampling or incomplete-result truncation.

    Frequent singleton counts bound every possible higher-order candidate before
    Mlxtend runs. This intentionally conservative check may reject a request
    whose actual result would be small; users can raise support or reduce length.
    """
    validate_mining_parameters(min_support=min_support, max_len=max_len, limits=limits)
    if not isinstance(matrix, pd.DataFrame):
        raise DatasetError("Apriori requires a Boolean transaction matrix.")
    if not matrix.index.is_unique or not matrix.columns.is_unique:
        raise DatasetError("Transaction matrix rows and product columns must have unique labels.")
    if any(not isinstance(name, str) or not name.strip() or name != name.strip() for name in matrix.columns):
        raise DatasetError("Product columns must be nonblank, cleaned product names.")
    if matrix.size > limits.max_matrix_cells:
        raise DatasetError(f"Matrix exceeds the mining memory safeguard. {SAFETY_ADVICE}")
    if matrix.empty:
        return _empty_itemsets()
    if any(not pd.api.types.is_bool_dtype(dtype) for dtype in matrix.dtypes) or matrix.isna().any().any():
        raise DatasetError("Apriori requires Boolean values without missing cells. Run automatic preprocessing first.")
    length = min(max_len, len(matrix.columns))
    eligible = int((matrix.mean(axis=0) >= min_support).sum())
    candidates = 0
    work = 0
    for size in range(1, min(length, eligible) + 1):
        count = math.comb(eligible, size)
        candidates += count
        work += count * len(matrix) * size
        if candidates > min(limits.max_candidates, limits.max_itemsets) or work > limits.max_work:
            raise DatasetError(f"Candidate/itemset or transaction-work budget exceeds the mining safeguard. {SAFETY_ADVICE}")
    if not eligible:
        return _empty_itemsets()
    try:
        # Pandas nullable Boolean arrays otherwise reach Mlxtend as object arrays.
        working = matrix if all(dtype == np.dtype(bool) for dtype in matrix.dtypes) else matrix.astype(bool)
        result = apriori(working, min_support=float(min_support), use_colnames=True, max_len=length, low_memory=True)
    except (MemoryError, ValueError) as exc:
        raise DatasetError(f"Apriori could not complete safely. {SAFETY_ADVICE}") from exc
    if len(result) > limits.max_itemsets:
        raise DatasetError(f"Frequent itemset limit exceeded. {SAFETY_ADVICE}")
    result["support"] = result["support"].astype("float64")
    result["length"] = result["itemsets"].map(len)
    result["occurrence_count"] = np.rint(result["support"] * len(matrix)).astype("int64")
    result["itemset_label"] = result["itemsets"].map(format_itemset)
    return result.sort_values(["support", "length", "itemset_label"], ascending=[False, True, True], kind="stable").reset_index(drop=True)[ITEMSET_COLUMNS]


def generate_association_rules(itemsets: pd.DataFrame, num_transactions: int, min_confidence=.30, min_lift=1.0, *, limits=DEFAULT_MINING_LIMITS) -> pd.DataFrame:
    """Generate directed rules only after bounding all possible nonempty splits."""
    _validate_limits(limits)
    _number(min_confidence, "Minimum confidence", 0, 1)
    _number(min_lift, "Minimum lift", 0)
    if type(num_transactions) is not int or num_transactions < 0:
        raise DatasetError("Transaction count must be a nonnegative integer.")
    if not isinstance(itemsets, pd.DataFrame) or not {"support", "itemsets"}.issubset(itemsets.columns):
        raise DatasetError("Frequent itemsets must include support and itemsets columns.")
    if len(itemsets) > limits.max_itemsets:
        raise DatasetError(f"Frequent itemset limit exceeded. {SAFETY_ADVICE}")
    if itemsets.empty:
        return _empty_rules()
    if not num_transactions:
        raise DatasetError("A nonempty itemset table requires a positive transaction count.")
    supports = {}
    possible_rules = 0
    for support, items in itemsets[["support", "itemsets"]].itertuples(index=False, name=None):
        if not isinstance(items, frozenset) or not items or any(not isinstance(item, str) or not item.strip() for item in items):
            raise DatasetError("Itemsets must contain nonempty frozensets of product names.")
        if len(items) > limits.max_length:
            raise DatasetError(f"Rule itemset length exceeds the safeguard. {SAFETY_ADVICE}")
        _number(support, "Itemset support", 0.000000000001, 1)
        if items in supports:
            raise DatasetError("Frequent itemsets must not contain duplicate combinations.")
        supports[items] = support
        possible_rules += 2 ** len(items) - 2
        if possible_rules > limits.max_rules:
            raise DatasetError(f"Potential association rule count exceeds the {limits.max_rules:,}-rule safeguard. {SAFETY_ADVICE}")
    for items, support in supports.items():
        for size in range(1, len(items)):
            for subset in combinations(sorted(items), size):
                subset_support = supports.get(frozenset(subset))
                if subset_support is None or subset_support + 1e-12 < support:
                    raise DatasetError("The itemset table is incomplete or has inconsistent subset supports. Mine a complete itemset table first.")
    if not possible_rules:
        return _empty_rules()
    try:
        rules = association_rules(
            itemsets[["support", "itemsets"]], num_itemsets=num_transactions,
            metric="confidence", min_threshold=float(min_confidence), return_metrics=RULE_METRICS,
        )
    except (KeyError, ValueError, MemoryError) as exc:
        raise DatasetError(f"Association rules could not be generated safely. {SAFETY_ADVICE}") from exc
    # Mlxtend can return object-typed columns when no rule meets confidence.
    if rules.empty:
        return _empty_rules()
    core = ["antecedent support", "consequent support", "support", "confidence", "lift", "leverage"]
    rules = rules.loc[np.isfinite(rules[core]).all(axis=1) & rules["lift"].ge(min_lift)].copy()
    rules = rules.loc[[bool(a) and bool(c) and a.isdisjoint(c) for a, c in zip(rules["antecedents"], rules["consequents"])]].copy()
    if rules.empty:
        return _empty_rules()
    rules = rules.drop_duplicates(["antecedents", "consequents"])
    rules["antecedent_length"] = rules["antecedents"].map(len)
    rules["consequent_length"] = rules["consequents"].map(len)
    rules["length"] = rules["antecedent_length"] + rules["consequent_length"]
    rules["antecedent_label"] = rules["antecedents"].map(format_itemset)
    rules["consequent_label"] = rules["consequents"].map(format_itemset)
    rules["rule_label"] = rules["antecedent_label"] + " → " + rules["consequent_label"]
    return select_rules(rules[RULE_COLUMNS], top_n=None)


def select_rules(rules: pd.DataFrame, *, sort_by="lift", top_n: int | None = 10, product: str | None = None) -> pd.DataFrame:
    """Sort/filter complete existing rules; never rerun Apriori or reverse a rule."""
    if sort_by not in {"support", "confidence", "lift", "leverage"}:
        raise DatasetError("Rule sorting must use support, confidence, lift, or leverage.")
    if top_n is not None and (type(top_n) is not int or top_n < 1):
        raise DatasetError("Top N must be a positive integer.")
    if not isinstance(rules, pd.DataFrame) or not set(RULE_COLUMNS).issubset(rules.columns):
        raise DatasetError("A generated association rule table is required.")
    selected = rules
    if product is not None:
        selected = selected.loc[[product in a or product in c for a, c in zip(selected["antecedents"], selected["consequents"])]]
    columns = list(dict.fromkeys([sort_by, "confidence", "support", "antecedent_label", "consequent_label"]))
    selected = selected.sort_values(columns, ascending=[column.endswith("_label") for column in columns], kind="stable")
    return (selected if top_n is None else selected.head(top_n)).reset_index(drop=True).copy()


def run_association_analysis(matrix, min_support=.02, min_confidence=.30, min_lift=1.0, max_len=3, *, limits=DEFAULT_MINING_LIMITS) -> MiningResult:
    """Validate all thresholds before mining; return complete results or an error."""
    validate_mining_parameters(min_support, min_confidence, min_lift, max_len, limits=limits)
    started = perf_counter()
    itemsets = mine_frequent_itemsets(matrix, min_support, max_len, limits=limits)
    mined = perf_counter()
    rules = generate_association_rules(itemsets, len(matrix), min_confidence, min_lift, limits=limits)
    return MiningResult(itemsets, rules, (float(min_support), float(min_confidence), float(min_lift), min(max_len, len(matrix.columns))), len(matrix), mined-started, perf_counter()-mined)
