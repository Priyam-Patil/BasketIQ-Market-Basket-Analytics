"""Clean canonical records and prepare bounded Boolean basket matrices."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.data_loader import DatasetError, dataset_summary, normalize_columns


# A Boolean cell uses one byte. Bound both dense storage and axis overhead.
# The 20 MB cell budget leaves room for the input, groups, labels, and UI copies.
MAX_MATRIX_CELLS = 20_000_000
MAX_TRANSACTIONS = 100_000
MAX_PRODUCTS = 10_000


@dataclass(frozen=True)
class CleaningReport:
    """Removal categories are sequential and mutually exclusive."""

    original_rows: int
    cleaned_rows: int
    invalid_rows_removed: int
    duplicate_rows_removed: int
    total_rows_removed: int
    original_transactions: int
    cleaned_transactions: int
    original_products: int
    cleaned_products: int
    trimmed_rows: int
    status: str
    warnings: tuple[str, ...]


def clean_dataset(frame: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport]:
    """Return a cleaned copy and report, including when no valid rows remain.

    Actual nulls and empty/whitespace-only values are invalid. Literal text such
    as 'NA' or 'null' remains valid. Only outer whitespace is normalized: case,
    punctuation, internal spaces, leading zeros, and string ID spelling stay.
    Optional columns are ignored. An empty result is reported, never encoded.
    """
    original = normalize_columns(frame, allow_empty=True)
    before = dataset_summary(original)
    cleaned = original.copy()
    trimmed = pd.Series(False, index=original.index)
    valid = pd.Series(True, index=original.index)
    for column in ("transaction_id", "product"):
        cleaned[column] = original[column].str.strip()
        trimmed |= original[column].ne(cleaned[column]).fillna(False)
        valid &= cleaned[column].notna() & cleaned[column].ne("").fillna(False)
    invalid_removed = int((~valid).sum())
    cleaned = cleaned.loc[valid].copy()
    duplicates_removed = int(cleaned.duplicated(["transaction_id", "product"]).sum())
    cleaned = cleaned.drop_duplicates(["transaction_id", "product"]).reset_index(drop=True)
    after = dataset_summary(cleaned)
    warnings = []
    if trimmed.any():
        warnings.append(
            f"Outer whitespace was trimmed in {int(trimmed.sum()):,} rows. "
            "Values differing only by outer whitespace are treated as the same value."
        )
    if invalid_removed:
        warnings.append(f"Removed {invalid_removed:,} rows with missing or blank required values.")
    if duplicates_removed:
        warnings.append(f"Removed {duplicates_removed:,} repeated transaction/product pairs after trimming.")
    if cleaned.empty:
        warnings.append("No valid transaction/product records remain. Select a dataset with nonblank required values.")
    report = CleaningReport(
        original_rows=len(original), cleaned_rows=len(cleaned),
        invalid_rows_removed=invalid_removed, duplicate_rows_removed=duplicates_removed,
        total_rows_removed=len(original) - len(cleaned),
        original_transactions=before["transactions"], cleaned_transactions=after["transactions"],
        original_products=before["products"], cleaned_products=after["products"],
        trimmed_rows=int(trimmed.sum()),
        status="empty" if cleaned.empty else ("cleaned" if warnings else "unchanged"),
        warnings=tuple(warnings),
    )
    return cleaned, report


def group_transactions(cleaned: pd.DataFrame) -> pd.Series:
    """Group cleaned records into sorted unique product tuples by string ID.

    IDs are ordered lexicographically, not converted to numbers: '001', '1',
    '10', and 'A-1' remain distinct. Duplicate pairs cannot inflate presence.
    """
    records = normalize_columns(cleaned, allow_empty=True)
    if records.empty:
        raise DatasetError("No valid records are available to group. Clean a nonempty dataset first.")
    for column in records:
        values = records[column]
        if (values.isna() | values.str.strip().eq("") | values.ne(values.str.strip())).any():
            raise DatasetError("Grouping requires cleaned, nonblank values. Run clean_dataset first.")
    identifiers = []
    contents = []
    for identifier, products in records.groupby("transaction_id", sort=True)["product"]:
        identifiers.append(identifier)
        contents.append(tuple(sorted(set(products))))
    # Explicit object storage prevents Pandas/Arrow from coercing tuples to lists.
    return pd.Series(
        contents, index=pd.Index(identifiers, dtype="string", name="transaction_id"),
        dtype=object, name="products",
    )


def encode_transactions(
    baskets: pd.Series,
    *,
    max_cells: int = MAX_MATRIX_CELLS,
    max_transactions: int = MAX_TRANSACTIONS,
    max_products: int = MAX_PRODUCTS,
) -> pd.DataFrame:
    """Create a Boolean matrix only after checking cardinality and size limits.

    Rows and columns are lexicographically ordered by their original string
    labels. Limit overrides are useful for smaller hosting memory budgets.
    """
    if any(type(limit) is not int or limit <= 0 for limit in (max_cells, max_transactions, max_products)):
        raise DatasetError("Matrix limits must be positive integers.")
    if not isinstance(baskets, pd.Series) or baskets.empty:
        raise DatasetError("No transactions are available to encode.")
    if not baskets.index.is_unique or any(not isinstance(value, str) or not value.strip() or value != value.strip() for value in baskets.index):
        raise DatasetError("Encoded transactions require unique, nonblank string identifiers from cleaned records.")
    if len(baskets) > max_transactions:
        raise DatasetError(f"Matrix exceeds the {max_transactions:,} transaction limit. Select a smaller dataset.")
    products = set()
    for basket in baskets:
        if not isinstance(basket, (tuple, list, set)) or not basket:
            raise DatasetError("Each transaction must contain at least one product.")
        for product in basket:
            if not isinstance(product, str) or not product.strip() or product != product.strip():
                raise DatasetError("Encoding requires nonblank, cleaned product names.")
            products.add(product)
            if len(products) > max_products:
                raise DatasetError(f"Matrix exceeds the {max_products:,} unique product limit. Select fewer product categories.")
    cells = len(baskets) * len(products)
    if cells > max_cells:
        raise DatasetError(
            f"The {len(baskets):,} × {len(products):,} matrix needs {cells:,} Boolean cells, "
            f"exceeding the {max_cells:,}-cell memory safeguard. Select a smaller dataset or fewer product categories."
        )
    columns = sorted(products)
    ordered = baskets.sort_index()
    lookup = {product: column for column, product in enumerate(columns)}
    try:
        values = np.zeros((len(ordered), len(columns)), dtype=bool)
        for row, basket in enumerate(ordered):
            values[row, [lookup[product] for product in basket]] = True
        return pd.DataFrame(values, index=pd.Index(ordered.index, name="transaction_id"), columns=columns, copy=False)
    except MemoryError as exc:
        raise DatasetError("There is not enough memory to encode this dataset. Select a smaller dataset.") from exc
