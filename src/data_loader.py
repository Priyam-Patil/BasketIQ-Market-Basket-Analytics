"""Read and map transaction CSVs without performing Phase 3 data cleaning."""

import csv
import io
import re
import zipfile
from openpyxl import load_workbook
from pathlib import Path
from typing import BinaryIO

import pandas as pd


SAMPLE_PATH = Path(__file__).resolve().parents[1] / "data" / "groceries.csv"
MAX_UPLOAD_BYTES = 40 * 1024 * 1024
AUTO_ENCODING = "Automatic"
ENCODINGS = (AUTO_ENCODING, "utf-8-sig", "utf-16", "cp1252", "latin-1")
MAX_EXCEL_ROWS = 600_000
MAX_EXCEL_CELLS = 5_000_000
MAX_EXCEL_EXPANDED_BYTES = 256 * 1024 * 1024


class DatasetError(ValueError):
    """A readable explanation of a dataset or column mapping problem."""


def read_uploaded_csv(
    source: bytes | BinaryIO,
    filename: str | None = None,
    encoding: str = AUTO_ENCODING,
) -> pd.DataFrame:
    """Read a comma-separated CSV, retaining text IDs, blanks, and literal NA.

    Streams are rewound so repeat reads work after a Streamlit rerun. Automatic
    detection prefers Unicode encodings and uses Windows code pages only when
    strict decoding and text-safety checks succeed; it never replaces bytes.
    """
    text = decode_csv(source, filename, encoding)
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        header = next(reader, [])
        if len(header) < 2:
            raise DatasetError("The CSV needs at least two comma-separated columns: a transaction identifier and a product.")
        normalized_headers = [column.strip().casefold() for column in header]
        if any(not column for column in normalized_headers) or len(set(normalized_headers)) != len(header):
            raise DatasetError("CSV headers must be nonempty and unique, ignoring case and surrounding spaces.")
        row_count = 0
        for row in reader:
            if not row:  # Ignore physical blank lines, as Pandas does.
                continue
            if len(row) != len(header):
                raise DatasetError(f"CSV row ending at line {reader.line_num} has {len(row)} fields; expected {len(header)}. Check delimiters and quoting.")
            row_count += 1
        if not row_count:
            raise DatasetError("The CSV has headers but no data rows. Add transaction records and try again.")
        frame = pd.read_csv(io.StringIO(text), dtype="string", keep_default_na=False)
    except (csv.Error, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise DatasetError("The CSV is malformed or corrupted. Check quotation marks, commas, and row lengths.") from exc
    if frame.empty:
        raise DatasetError("The dataset contains no data rows.")
    return frame


def decode_csv(source, filename=None, encoding=AUTO_ENCODING) -> str:
    """Validate upload size, file type and encoding before parsing any CSV layout."""
    name = filename or getattr(source, "name", None)
    if name and Path(name).suffix.lower() != ".csv":
        raise DatasetError("Please upload a .csv file. Excel, JSON, and other formats are not supported.")
    if encoding not in ENCODINGS:
        raise DatasetError("Unsupported encoding. Choose Automatic, UTF-8, UTF-16, Windows-1252, or Latin-1.")
    try:
        if isinstance(source, bytes):
            content = source
        else:
            source.seek(0)
            content = source.read(MAX_UPLOAD_BYTES + 1)
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        raise DatasetError("The file could not be read. Please select the CSV again.") from exc
    if not isinstance(content, bytes):
        raise DatasetError("Please provide a CSV file as bytes or a binary file stream.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise DatasetError("The CSV exceeds the 40 MB limit. Please upload a smaller dataset.")
    if not content:
        raise DatasetError("The CSV file is empty. Include a header and transaction rows.")
    # Reject common binary formats even if a file was renamed to .csv.
    if content.startswith((b"PK\x03\x04", b"\xd0\xcf\x11\xe0", b"%PDF", b"\x89PNG", b"\x1f\x8b")):
        raise DatasetError("This file is not a plain-text CSV. Export it as CSV and try again.")
    candidates = ("utf-8-sig", "utf-16", "cp1252", "latin-1") if encoding == AUTO_ENCODING else (encoding,)
    text = None
    for candidate in candidates:
        if candidate == "utf-16" and encoding == AUTO_ENCODING and not content.startswith((b"\xff\xfe", b"\xfe\xff")):
            continue
        try:
            decoded = content.decode(candidate)
        except UnicodeError:
            continue
        if any(ord(char) < 32 and char not in "\t\r\n" for char in decoded):
            continue
        # Latin-1 accepts every byte. Avoid calling arbitrary binary data text
        # by requiring a plausible first record with multiple fields.
        if candidate == "latin-1":
            try:
                first = next(csv.reader(io.StringIO(decoded, newline=""), strict=True), [])
            except csv.Error:
                continue
            if len(first) < 2:
                continue
        text = decoded
        break
    if text is None:
        if any(byte == 0 for byte in content):
            raise DatasetError("The CSV contains binary or corrupted text. Export a plain-text CSV and try again.")
        raise DatasetError("The file cannot be decoded safely. Choose its encoding or save it as UTF-8 CSV.")
    if not text.strip():
        raise DatasetError("The CSV file is empty. Include a header and transaction rows.")
    if any(ord(char) < 32 and char not in "\t\r\n" for char in text):
        raise DatasetError("The CSV contains binary or corrupted text. Export a plain-text CSV and try again.")
    return text


def excel_sheet_names(source: bytes | BinaryIO, filename: str | None = None) -> list[str]:
    """List safe, readable worksheet names from a bounded .xlsx upload."""
    content = _excel_bytes(source, filename)
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            _validate_excel_archive(archive)
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        try:
            names = list(workbook.sheetnames)
        finally:
            workbook.close()
    except DatasetError:
        raise
    except Exception as exc:
        raise DatasetError("The Excel workbook is damaged or cannot be opened. Save it as a valid .xlsx file and retry.") from exc
    if not names:
        raise DatasetError("The workbook does not contain any worksheets.")
    return names


def _excel_bytes(source: bytes | BinaryIO, filename: str | None = None) -> bytes:
    name = filename or getattr(source, "name", None)
    if name and Path(name).suffix.casefold() != ".xlsx":
        raise DatasetError("Upload an Excel workbook saved as .xlsx. Legacy .xls and other formats are not supported.")
    try:
        if isinstance(source, bytes):
            content = source
        else:
            source.seek(0)
            content = source.read(MAX_UPLOAD_BYTES + 1)
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        raise DatasetError("The workbook could not be read. Select the Excel file again.") from exc
    if not isinstance(content, bytes) or not content:
        raise DatasetError("The Excel workbook is empty or unreadable.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise DatasetError("The workbook exceeds the 40 MB upload limit. Upload a smaller file.")
    if not content.startswith(b"PK\x03\x04"):
        raise DatasetError("This is not a valid .xlsx workbook. Check the file format and try again.")
    return content


def _validate_excel_archive(archive):
    """Bound XLSX expansion, entry count and suspicious compression ratios."""
    entries = archive.infolist()
    expanded = sum(item.file_size for item in entries)
    if len(entries) > 10_000 or expanded > MAX_EXCEL_EXPANDED_BYTES:
        raise DatasetError("The workbook exceeds the expanded-size safety limit. Save a smaller workbook and retry.")
    for item in entries:
        if item.file_size > 0 and (item.compress_size == 0 or item.file_size / item.compress_size > 1_000):
            raise DatasetError("The workbook contains an unusually compressed component and was rejected for safety.")


def read_uploaded_excel(source: bytes | BinaryIO, filename: str | None = None,
                        sheet_name: str | int = 0, *, allow_single=False) -> pd.DataFrame:
    """Read one .xlsx worksheet as text while enforcing workbook resource limits."""
    content = _excel_bytes(source, filename)
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            _validate_excel_archive(archive)
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        try:
            names = workbook.sheetnames
            if isinstance(sheet_name, int) and 0 <= sheet_name < len(names):
                sheet_name = names[sheet_name]
            if sheet_name not in names:
                raise DatasetError("The selected worksheet is not in this workbook. Choose an available sheet.")
            sheet = workbook[sheet_name]
            # Pandas disambiguates duplicate headers and fills missing ones. Check the originals first.
            first_row = next(sheet.iter_rows(max_row=1, values_only=True), ())
            headers = list(first_row)
            while headers and headers[-1] is None:
                headers.pop()
            normalized = [str(value).strip().casefold() if value is not None else "" for value in headers]
            if any(not value for value in normalized) or len(set(normalized)) != len(normalized):
                raise DatasetError("Worksheet headers must be nonempty and unique, ignoring case and surrounding spaces.")
            if len(headers) < (1 if allow_single else 2):
                raise DatasetError("The worksheet needs at least two columns: a transaction identifier and a product.")
            if sheet.max_row > MAX_EXCEL_ROWS or sheet.max_row * max(1, sheet.max_column) > MAX_EXCEL_CELLS:
                raise DatasetError("The worksheet exceeds row or cell safety limits. Upload a smaller sheet.")
            rows = sheet.iter_rows(values_only=True)
            next(rows, None)
            columns = [[] for _ in headers]
            for row_number, row in enumerate(rows, start=2):
                if row_number > MAX_EXCEL_ROWS + 1:
                    raise DatasetError("The worksheet exceeds the row safety limit. Upload a smaller sheet.")
                if any(value is not None and str(value).strip() for value in row[len(headers):]):
                    raise DatasetError("The worksheet has values beyond its headers. Add headers for those columns or remove the extra cells.")
                for index, values in enumerate(columns):
                    value = row[index] if index < len(row) else None
                    values.append("" if value is None else str(value))
            frame = pd.DataFrame(dict(zip(map(str, headers), columns)), dtype="string")
        finally:
            workbook.close()
    except DatasetError:
        raise
    except Exception as exc:
        raise DatasetError("The selected worksheet is malformed or unreadable. Check its headers and cell formatting.") from exc
    if len(frame) > MAX_EXCEL_ROWS or len(frame) * max(1, len(frame.columns)) > MAX_EXCEL_CELLS:
        raise DatasetError("The worksheet exceeds row or cell safety limits. Upload a smaller sheet.")
    headers = [str(column).strip().casefold() for column in frame.columns]
    if len(headers) != len(normalized):
        raise DatasetError("Worksheet headers must be nonempty and unique, ignoring case and surrounding spaces.")
    if frame.empty:
        raise DatasetError("The selected worksheet has headers but no data rows. Add transactions and retry.")
    return frame


def suggest_columns(frame: pd.DataFrame) -> tuple[str | None, str | None]:
    """Suggest likely transaction and product fields without guessing ambiguously.

    Known header aliases take precedence. For unfamiliar schemas, semantic header
    hints and repeated categorical values are used only when one candidate is
    clearly stronger. The user can always change either selection.
    """
    aliases = (
        {"transaction", "transaction_id", "transactionid", "transaction_no", "transactionno", "invoice", "invoice_no", "invoiceno", "order_id", "orderid", "orderid", "order_number", "orderno", "basket_id", "basketid", "receipt_id", "check_id", "ticket_id"},
        {"product", "product_id", "productid", "item", "item_id", "itemid", "itemname", "item_name", "productname", "product_name", "product_title", "description", "sku", "stock_code"},
    )
    if not isinstance(frame, pd.DataFrame) or not frame.columns.is_unique:
        return None, None

    exact = []
    alias_matches = []
    for index, names in enumerate(aliases):
        canonical = "transaction_id" if index == 0 else "product"
        exact.append([column for column in frame.columns if str(column).strip().casefold() == canonical])
        alias_matches.append([column for column in frame.columns if str(column).strip().casefold() in names])

    suggestions: list[str | None] = []
    for i in range(2):
        matches = exact[i] or alias_matches[i]
        suggestions.append(matches[0] if len(matches) == 1 else None)

    # When headers are unfamiliar, prefer explicit domain words and exclude
    # date, quantity, and monetary columns from product suggestions.
    transaction_terms = {"transaction", "trans", "txn", "invoice", "order", "basket", "receipt", "ticket", "purchase", "cart", "check"}
    product_terms = {"product", "item", "sku", "goods", "article", "description", "stockcode", "material", "part", "merchandise"}
    excluded_product_terms = {
        "date", "time", "timestamp", "datetime", "price", "quantity", "qty", "amount",
        "revenue", "total", "discount", "customer", "user", "client", "member",
        "account", "gender", "age", "marital", "state", "zone", "region",
        "occupation", "status", "cust", "name", "email", "phone", "postal",
    }
    excluded_transaction_terms = excluded_product_terms | product_terms | {
        "user", "client", "member", "account", "userid", "customerid", "gender",
        "age", "marital", "state", "zone", "region", "occupation", "status",
        "cust", "name", "unnamed",
    }

    def tokens(column):
        return set(filter(None, re.sub(r"[^a-z0-9]+", "_", str(column).strip().casefold()).split("_")))

    def named_candidate(terms, *, exclude=()):
        if not len(frame.columns):
            return None
        scores = []
        for column in frame.columns:
            words = tokens(column)
            if words & set(exclude):
                score = 0
            else:
                score = len(words & terms)
                if words & {"transaction", "trans", "txn", "invoice", "order", "basket", "receipt", "ticket", "purchase", "cart", "check"} and words & {"id", "number", "no", "ref"}:
                    score += 1
            scores.append((score, column))
        best = max((score for score, _ in scores), default=0)
        candidates = [column for score, column in scores if score == best and score > 0]
        return candidates[0] if best >= 1 and len(candidates) == 1 else None

    if suggestions[0] is None and not alias_matches[0]:
        suggestions[0] = named_candidate(transaction_terms, exclude=excluded_product_terms)
    if suggestions[1] is None and not alias_matches[1]:
        suggestions[1] = named_candidate(product_terms, exclude=excluded_product_terms)

    # Content-based fallback is intentionally conservative. It helps generic
    # headers when transaction IDs repeat more than product labels, while
    # leaving one-row-per-transaction or equally ambiguous schemas unselected.
    if len(frame.columns) >= 2 and not frame.empty:
        non_date = [column for column in frame.columns if not is_date_like_column(frame, column)]
        ratios = {}
        for column in non_date:
            values = frame[column].dropna().astype("string").str.strip()
            values = values[values.ne("")]
            if len(values) >= 2:
                sample = values.head(1000)
                ratios[column] = sample.nunique(dropna=True) / len(sample)
        product_candidates = [column for column in ratios
                              if not _numeric_like_column(frame, column)
                              and not tokens(column) & excluded_product_terms]
        if len(ratios) >= 2 and product_candidates:
            transaction_candidates = [column for column in ratios if not tokens(column) & excluded_transaction_terms]
            high = max(transaction_candidates, key=lambda col: (ratios[col], str(col))) if transaction_candidates else None
            low = min(product_candidates, key=lambda col: (ratios[col], str(col)))
            if high is not None and high != low and ratios[high] - ratios[low] >= .15:
                if suggestions[0] is None and not alias_matches[0]:
                    # The higher-cardinality field is a plausible basket key
                    # only when it still repeats, avoiding unique row IDs.
                    if ratios[high] < 1:
                        suggestions[0] = high
                if suggestions[1] is None and not alias_matches[1] and low != suggestions[0]:
                    if ratios[low] <= .8:
                        suggestions[1] = low

    if suggestions[0] == suggestions[1]:
        # Preserve the stronger semantic match; otherwise ask for correction.
        if exact[0] or alias_matches[0]:
            suggestions[1] = None
        elif exact[1] or alias_matches[1]:
            suggestions[0] = None
        else:
            suggestions = [None, None]
    return tuple(suggestions)


def mapping_confidence(frame: pd.DataFrame, transaction_column: str | None,
                       product_column: str | None) -> float:
    """Return a conservative 0–1 confidence for the selected column roles.

    Header semantics lead; data shape only provides supporting evidence. A
    generic pair of columns is deliberately not treated as a confirmed schema.
    """
    if (not isinstance(frame, pd.DataFrame) or not transaction_column or not product_column
            or transaction_column == product_column
            or transaction_column not in frame or product_column not in frame):
        return 0.0

    transaction_aliases = {
        "transaction", "transaction_id", "transactionid", "transaction_no", "transactionno",
        "invoice", "invoice_no", "invoiceno", "order_id", "orderid", "order_number", "orderno",
        "basket_id", "basketid", "receipt_id", "check_id", "ticket_id",
    }
    product_aliases = {
        "product", "product_id", "productid", "item", "item_id", "itemid", "item_name", "itemname", "product_name", "productname",
        "product_title", "description", "sku", "stock_code", "stockcode",
    }
    transaction_terms = {"transaction", "trans", "txn", "invoice", "order", "basket", "receipt", "ticket", "purchase", "cart", "check"}
    product_terms = {"product", "item", "sku", "goods", "article", "description", "stockcode", "material", "part", "merchandise"}
    excluded_product_terms = {"date", "time", "timestamp", "datetime", "price", "quantity", "qty", "amount", "revenue", "total", "discount", "customer"}

    def norm(name):
        return re.sub(r"[^a-z0-9]+", "_", str(name).strip().casefold()).strip("_")

    def role_score(name, aliases, terms, product=False):
        key = norm(name)
        words = set(filter(None, key.split("_")))
        if is_date_like_column(frame, name) or (product and words & excluded_product_terms):
            return 0.0
        if key in aliases:
            return 0.98
        hits = words & terms
        if not hits:
            return 0.0
        return 0.88 if words & {"id", "no", "number", "ref", "code"} else 0.82

    tx_score = role_score(transaction_column, transaction_aliases, transaction_terms)
    product_score = role_score(product_column, product_aliases, product_terms, product=True)
    if not tx_score or not product_score:
        # Pattern-only mapping is allowed only with a meaningful sample and a
        # clear cardinality gap: repeated basket keys and a smaller, repeated
        # categorical product set. Generic short files still require review.
        if suggest_columns(frame) != (transaction_column, product_column):
            return 0.0
        tx_values = frame[transaction_column].dropna().astype("string").str.strip()
        tx_values = tx_values[tx_values.ne("")].head(2000)
        product_values = frame[product_column].dropna().astype("string").str.strip()
        product_values = product_values[product_values.ne("")].head(2000)
        if (len(tx_values) < 10 or len(product_values) < 10
                or _numeric_like_column(frame, product_column)
                or is_date_like_column(frame, product_column)):
            return 0.0
        tx_ratio = tx_values.nunique() / len(tx_values)
        product_ratio = product_values.nunique() / len(product_values)
        if (3 <= tx_values.nunique() and product_values.nunique() >= 2
                and tx_ratio < .98 and product_ratio < .85
                and tx_ratio - product_ratio >= .30):
            return .82
        return 0.0

    # Repeated transaction keys and repeated product labels are supportive, but
    # never override an unsafe header such as Date, Time, Price, or Quantity.
    def repeated_ratio(column):
        values = frame[column].dropna().astype("string").str.strip()
        values = values[values.ne("")].head(2000)
        return values.nunique() / len(values) if len(values) else 1.0

    tx_ratio, product_ratio = repeated_ratio(transaction_column), repeated_ratio(product_column)
    pattern_support = 0.0
    if tx_ratio < 1 and product_ratio < 1:
        pattern_support = 0.02
    return min(1.0, min(tx_score, product_score) + pattern_support)


def mapping_is_confident(frame: pd.DataFrame, transaction_column: str | None,
                         product_column: str | None) -> bool:
    """Whether inferred header roles are strong enough for unattended use."""
    return mapping_confidence(frame, transaction_column, product_column) >= 0.8


_DATE_HEADER = re.compile(r"(?:^|_)(?:date|time|timestamp|datetime|purchase_day|order_day|sale_day)(?:_|$)", re.I)
_DATE_VALUE = re.compile(r"(?:\d{1,4}[-/:]\d{1,2}|\d{1,2}[-/]\d{1,2}|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\bt\d{2}:\d{2})", re.I)


def _numeric_like_column(frame: pd.DataFrame, column: str) -> bool:
    """Identify mostly numeric measurements for conservative product mapping."""
    if not isinstance(frame, pd.DataFrame) or column not in frame.columns:
        return False
    values = frame[column].dropna().astype("string").str.strip()
    values = values[values.ne("")].head(500)
    if len(values) < 3:
        return False
    normalized = values.str.replace(r"^[\$€£¥]\s*", "", regex=True).str.replace(",", "", regex=False)
    return pd.to_numeric(normalized, errors="coerce").notna().mean() >= .9


def is_date_like_column(frame: pd.DataFrame, column: str) -> bool:
    """Detect date/time fields from clear header terms or mostly date-like values."""
    normalized = re.sub(r"[^a-z0-9]+", "_", str(column).strip().casefold()).strip("_")
    if _DATE_HEADER.search("_" + normalized + "_"):
        return True
    if not isinstance(frame, pd.DataFrame) or column not in frame.columns:
        return False
    values = frame[column].dropna().astype("string").str.strip()
    values = values[values.ne("")].head(200)
    if len(values) < 2:
        return False
    # Exclude numeric identifiers and years; only parse values with date syntax.
    candidates = values[values.str.contains(_DATE_VALUE, na=False)]
    if len(candidates) < max(2, int(len(values) * .6)):
        return False
    parsed = pd.to_datetime(candidates, errors="coerce", format="mixed", utc=True)
    return parsed.notna().mean() >= .8


def column_mapping_warnings(frame: pd.DataFrame, transaction_column: str | None,
                            product_column: str | None) -> list[str]:
    """Return actionable warnings for date-like selected role columns."""
    warnings = []
    if product_column and is_date_like_column(frame, product_column):
        warnings.append(f"'{product_column}' contains dates or times. Choose the product or item column.")
    if transaction_column and is_date_like_column(frame, transaction_column):
        warnings.append(f"'{transaction_column}' contains dates or times. Choose the transaction identifier instead.")
    return warnings


def normalize_columns(
    frame: pd.DataFrame,
    transaction_column: str = "transaction_id",
    product_column: str = "product",
    *,
    allow_empty: bool = False,
) -> pd.DataFrame:
    """Select two distinct columns and return a copy with canonical string columns.

    This only maps the schema. Missing values, whitespace, case, duplicate rows,
    and transaction relationships remain unchanged for Phase 3.
    Preprocessing may set allow_empty=True to report an empty canonical dataset.
    """
    if not isinstance(frame, pd.DataFrame) or (frame.empty and not allow_empty):
        raise DatasetError("The dataset contains no data rows.")
    if not frame.columns.is_unique:
        raise DatasetError("Column names must be unique before mapping.")
    if not transaction_column or not product_column:
        raise DatasetError("Select both a transaction identifier column and a product column.")
    if transaction_column == product_column:
        raise DatasetError("Transaction and product columns must be different.")
    missing = [column for column in (transaction_column, product_column) if column not in frame.columns]
    if missing:
        raise DatasetError("Missing required columns: " + ", ".join(map(str, missing)) + ". Map the transaction and product columns to existing CSV headers.")
    result = frame.loc[:, [transaction_column, product_column]].copy()
    result.columns = ["transaction_id", "product"]
    return result.astype("string")


def load_sample_dataset() -> pd.DataFrame:
    """Load the bundled groceries CSV offline, independent of working directory."""
    try:
        with SAMPLE_PATH.open("rb") as source:
            return normalize_columns(read_uploaded_csv(source, filename="groceries.csv"))
    except OSError as exc:
        raise DatasetError("The bundled groceries dataset could not be opened. Restore data/groceries.csv and try again.") from exc


def dataset_summary(frame: pd.DataFrame) -> dict[str, int]:
    """Compute raw counts, excluding missing/blank cells from unique counts."""
    counts = {"rows": len(frame), "columns": len(frame.columns)}
    for column, label in (("transaction_id", "transactions"), ("product", "products")):
        values = frame[column]
        present = values.notna() & values.str.strip().ne("").fillna(False)
        counts[label] = int(values[present].nunique())
        counts[f"blank_{column}"] = int((~present).sum())
    return counts
