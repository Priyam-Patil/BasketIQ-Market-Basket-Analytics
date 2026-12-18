"""Download pinned arules source data and reproduce the bundled transaction CSV.

This is a development utility, never called by the Streamlit application.
Only the Python standard library is required.
"""

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "source"


def download(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "Market-Basket-Analysis-dataset-acquisition"})
    with urlopen(request, timeout=60) as response:
        return response.read()


def main() -> None:
    manifest_path = ROOT / "data" / "provenance.json"
    if manifest_path.exists():
        commit = json.loads(manifest_path.read_text(encoding="utf-8"))["source_commit"]
    else:
        commit = json.loads(download("https://api.github.com/repos/mhahsler/arules/commits/master"))["sha"]
    base = f"https://raw.githubusercontent.com/mhahsler/arules/{commit}/"
    paths = {
        "Groceries.data": "data_src/Groceries/Groceries.data",
        "Groceries.labels": "data_src/Groceries/Groceries.labels",
        "Groceries.R": "data_src/Groceries/Groceries.R",
        "Groceries.Rd": "man/Groceries.Rd",
        "DESCRIPTION": "DESCRIPTION",
    }
    files = {name: download(base + path) for name, path in paths.items()}
    if b"License: GPL-3" not in files["DESCRIPTION"]:
        raise ValueError("Upstream licensing changed; review permission before proceeding.")
    license_url = "https://www.gnu.org/licenses/gpl-3.0.txt"
    license_text = download(license_url)
    if b"GNU GENERAL PUBLIC LICENSE" not in license_text or b"Version 3" not in license_text:
        raise ValueError("The license download did not contain GPL version 3.")

    # Keep label whitespace and original basket membership unchanged.
    labels = [row[1] for row in csv.reader(
        io.StringIO(files["Groceries.labels"].decode("utf-8")), delimiter="\t"
    )]
    baskets = [line.split() for line in files["Groceries.data"].decode("ascii").splitlines()]
    if not labels or len(labels) != len(set(labels)):
        raise ValueError("Source labels must be nonempty and unique.")
    if not baskets or any(
        len(row) != len(labels)
        or any(not value.isdigit() for value in row)
        or not any(int(value) > 0 for value in row)
        for row in baskets
    ):
        raise ValueError("Source must contain nonempty nonnegative quantity baskets matching the labels.")
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["transaction_id", "product"])
    rows = 0
    products = set()
    for transaction_id, basket in enumerate(baskets, start=1):
        for label, present in zip(labels, basket):
            if int(present) > 0:
                writer.writerow([transaction_id, label])
                rows += 1
                products.add(label)
    csv_bytes = buffer.getvalue().encode("utf-8")
    SOURCE.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (SOURCE / name).write_bytes(content)
    (ROOT / "data" / "LICENSE-GPL-3.0.txt").write_bytes(license_text)
    (ROOT / "data" / "groceries.csv").write_bytes(csv_bytes)
    manifest = {
        "source_repository": "https://github.com/mhahsler/arules",
        "source_commit": commit,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "license": "GPL-3.0-only (arules package declaration: GPL-3)",
        "license_url": license_url,
        "source_files": {name: {"url": base + paths[name], "sha256": hashlib.sha256(content).hexdigest()} for name, content in files.items()},
        "conversion": "One-based original matrix row -> transaction_id; each positive quantity -> one row with its exact English product label, matching arules presence/absence transactions. Quantities are not expanded. No baskets merged or split; no label cleaning.",
        "statistics": {"transactions": len(baskets), "products": len(products), "rows": rows, "columns": 2},
        "output_sha256": hashlib.sha256(csv_bytes).hexdigest(),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"commit": commit, **manifest["statistics"], "sha256": manifest["output_sha256"]}, indent=2))


if __name__ == "__main__":
    main()
