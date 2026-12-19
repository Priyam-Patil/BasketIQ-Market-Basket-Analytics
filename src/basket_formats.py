"""Detect basket layouts and expand them into the existing transaction/product schema."""

import csv
import io
import re
from collections import Counter

import pandas as pd

from src.data_loader import DatasetError, column_mapping_warnings, decode_csv

AUTO = "Automatic"
PAIRS = "Transaction and product"
ROWS = "Basket per row (no header)"
WIDE = "Multiple product columns"
LIST = "Delimited product list"
FLAGS = "One-hot matrix"
FORMATS = (AUTO, PAIRS, ROWS, WIDE, LIST, FLAGS)
DELIMITERS = {",": "Comma (,)", "|": "Pipe (|)", ";": "Semicolon (;)", "\t": "Tab"}
SEPARATORS = tuple(DELIMITERS)
MAX_PAIRS = 1_000_000
MAX_CELLS = 4_000_000
_ID = re.compile(r"(?:transaction|invoice|order|receipt|basket|ticket|cart|txn|purchase|check)(?:id|number|no|ref|reference)?|id")
_SLOT = re.compile(r"(?:item|product|sku|article)\d+")
LIST_NAMES = {"products", "items", "productlist", "itemlist", "basketitems", "skus", "productnames"}
_BINARY = {"1": True, "0": False, "true": True, "false": False, "yes": True, "no": False}


def key(label):
    return re.sub("[^a-z0-9]", "", label.casefold())


def id_column(columns):
    ids = [c for c in columns if _ID.fullmatch(key(c))]
    return ids[0] if len(ids) == 1 else None


def slots(columns):
    return [c for c in columns if _SLOT.fullmatch(key(c))]


def separator(values):
    counts = Counter()
    for value in values.head(200):
        counts.update(d for d in SEPARATORS if d in value)
    return next(iter(counts)) if len(counts) == 1 else None


def detect_table(frame):
    columns = list(frame.columns)
    identifier = id_column(columns)
    fields = [c for c in columns if c != identifier]
    if any(key(c) in LIST_NAMES for c in fields):
        return LIST
    if len(fields) == 1 and separator(frame[fields[0]]) in ("|", ";", "\t"):
        return LIST
    if len(fields) >= 2:
        sample = frame.head(100)[fields]
        flags = {v.strip().casefold() for row in sample.itertuples(index=False, name=None) for v in row}
        if flags <= _BINARY.keys() and not any(key(c) in {"price", "date", "qty", "quantity", "amount"} for c in fields):
            return FLAGS
    if any(key(c) in {"item", "product", "productname", "sku", "description", "itemname"} for c in fields):
        return PAIRS
    if len(slots(fields)) >= 2:
        return WIDE
    if len(fields) == 1 and separator(frame[fields[0]]):
        return LIST
    return PAIRS


def _pairs(rows):
    ids, products = [], []
    for identifier, values in rows:
        found = False
        for value in values:
            if value.strip():
                if len(ids) >= MAX_PAIRS:
                    raise DatasetError("Too many product entries. Upload a smaller dataset.")
                ids.append(identifier)
                products.append(value)
                found = True
        if not found:
            raise DatasetError("A basket contains no products. Check empty rows or product columns.")
    if not ids:
        raise DatasetError("No baskets found.")
    return pd.DataFrame({"transaction_id": ids, "product": products}, dtype="string")


def read_csv_layout(source, encoding, choice=AUTO, row_separator=","):
    """Inspect records before assuming a header. Never pad ragged rows into a dense table."""
    text = decode_csv(source, encoding=encoding)
    if row_separator == "Automatic":
        sample = text[:65536].splitlines()[:100]
        scores = {}
        for delimiter in (",", ";", "\t", "|"):
            counts = [line.count(delimiter) for line in sample if line.strip()]
            scores[delimiter] = (sum(count > 0 for count in counts), sum(counts))
        best = max(scores.values(), default=(0, 0))
        winners = [delimiter for delimiter, score in scores.items() if score == best and score != (0, 0)]
        if not winners:
            raise DatasetError("Could not identify a CSV delimiter. Choose it in Dataset Settings.")
        # A consistent/common delimiter scores highest. Ties remain explicit
        # so arbitrary punctuation is never treated as a field boundary.
        row_separator = winners[0] if len(winners) == 1 else next(
            (delimiter for delimiter in winners if delimiter == ","), None)
        if row_separator is None:
            raise DatasetError("Could not identify a consistent CSV delimiter. Choose it in Dataset Settings.")
    if row_separator not in SEPARATORS:
        raise DatasetError("Choose a supported basket separator.")

    def records():
        try:
            for row in csv.reader(io.StringIO(text, newline=""), delimiter=row_separator, strict=True):
                if row:
                    if len(row) > 10001:
                        raise DatasetError("Too many fields in a CSV row. Check the file format.")
                    yield row
        except csv.Error as exc:
            raise DatasetError("The CSV is malformed. Check quotation marks and delimiters.") from exc

    reader = records()
    first = next(reader, [])
    if not first:
        raise DatasetError("The CSV file is empty.")
    if choice == ROWS:
        return _pairs((str(i), row) for i, row in enumerate(records(), 1)), ROWS
    header = [v.strip().casefold() for v in first]
    known = any(_ID.fullmatch(key(v)) or key(v) in LIST_NAMES | {"product", "item", "productname", "sku", "description"}
                or _SLOT.fullmatch(key(v)) for v in first)
    sizes = set()
    count = 0
    repeated = 0
    names = set(header) - {""}
    for row in reader:
        count += 1
        sizes.add(len(row))
        if repeated < 2 and any(v.strip().casefold() in names for v in row):
            repeated += 1
    if not count:
        raise DatasetError("The CSV has headers but no data rows. For a single basket select Basket per row (no header).")
    ragged = sizes != {len(first)}
    if choice == AUTO and not known:
        if len(first) == 1 and sizes == {1} and row_separator == ",":
            candidates = [d for d in ("|", ";", "\t") if d in first[0]]
            if len(candidates) == 1:
                parts = first[0].split(candidates[0])
                mode = AUTO if id_column(parts) or slots(parts) else ROWS
                return read_csv_layout(source, encoding, mode, candidates[0])
        if (ragged and (repeated or len(sizes) > 1)) or ("" in header and repeated) or (
            repeated >= 2 and len(names) == len(header)
        ):
            return _pairs((str(i), row) for i, row in enumerate(records(), 1)), ROWS
    if ragged:
        raise DatasetError("CSV rows have different field counts. Check quoting or select Basket per row (no header).")
    if "" in header or len(set(header)) != len(header):
        raise DatasetError("CSV headers must be nonempty and unique. For data without headers select Basket per row.")
    if count > MAX_PAIRS or count * len(header) > MAX_CELLS:
        raise DatasetError("Too many CSV cells. Upload a smaller table.")
    reader = records()
    next(reader)
    frame = pd.DataFrame(reader, columns=first, dtype="string")
    return frame, detect_table(frame) if choice == AUTO else choice


def expand(frame, layout, identifier, columns, delimiter=None):
    """Use the explicit identifier when supplied, otherwise number logical rows from one."""
    if not columns or identifier in columns or not set(columns) <= set(frame.columns):
        raise DatasetError("Select product columns separate from the transaction ID.")
    if identifier is not None and identifier not in frame:
        raise DatasetError("Choose a valid transaction column.")
    if layout == LIST and (len(columns) != 1 or delimiter not in SEPARATORS):
        raise DatasetError("Choose one list column and a product separator.")
    if layout not in (LIST, FLAGS, WIDE):
        raise DatasetError("Choose a basket format.")
    if identifier and column_mapping_warnings(frame, identifier, None):
        raise DatasetError("Choose a transaction ID instead of a date.")
    if layout != FLAGS:
        for column in columns:
            warnings = column_mapping_warnings(frame, None, column)
            if warnings:
                raise DatasetError(warnings[0])

    def baskets():
        fields = ([identifier] if identifier else []) + list(columns)
        for index, row in enumerate(frame[fields].itertuples(index=False, name=None), 1):
            identity = row[0] if identifier else str(index)
            values = row[1:] if identifier else row
            if not identity.strip():
                raise DatasetError(f"Missing transaction ID in data row {index}.")
            if layout == FLAGS:
                try:
                    values = [c for c, v in zip(columns, values) if _BINARY[v.strip().casefold()]]
                except KeyError as exc:
                    raise DatasetError(f"Invalid indicator in row {index}. Use 0/1, true/false or yes/no.") from exc
            elif layout == LIST:
                try:
                    values = next(csv.reader([values[0]], delimiter=delimiter, strict=True, skipinitialspace=True))
                except csv.Error as exc:
                    raise DatasetError(f"Check product list quoting in row {index}.") from exc
            yield identity, values

    return _pairs(baskets())
