# Bundled Groceries dataset

## Source and permission

This is the real **Groceries** dataset distributed with [arules](https://github.com/mhahsler/arules), provided by **Michael Hahsler, Kurt Hornik, and Thomas Reutterer**. It represents 30 days of grocery point-of-sale baskets, with items grouped into product categories. See the [maintainer's dataset documentation](https://mhahsler.r-universe.dev/arules/doc/page/Groceries).

Upstream declares **GPL-3** in its [package DESCRIPTION](source/DESCRIPTION); the dataset documentation specifies attribution/citation and states no separate dataset license. The bundled data and converted CSV are redistributed under those GPL version 3 terms, not as public-domain or unrestricted data. Retain the license, attribution, original source, and conversion description when redistributing this dataset. A full copy is in [LICENSE-GPL-3.0.txt](LICENSE-GPL-3.0.txt). This notice does not assign a new license to the project's independently written application code.

Requested scholarly citation: Michael Hahsler, Kurt Hornik, and Thomas Reutterer (2006), *Implications of probabilistic data modeling for mining association rules*, in *From Data and Information Analysis to Knowledge Engineering*, pp. 598–605, Springer. The original citation text is preserved in [Groceries.Rd](source/Groceries.Rd).

## Provenance and conversion

The original matrix, exact English/German label file, upstream R conversion script, dataset documentation, and package metadata are retained in `source/`. They were downloaded from upstream commit `e55a278b5ee94e6c5d94c71721f7206566348388` on 2026-12-17. [provenance.json](provenance.json) records the immutable download URLs, retrieval time, SHA-256 hashes, conversion method, and computed statistics.

Changes in this project's CSV conversion:

- Each original matrix row becomes a basket identifier, numbered from 1 in original row order. These are generated row identifiers, not original receipt numbers.
- Each positive matrix quantity becomes one transaction/product row, matching the presence/absence representation used by arules transactions. Quantity is not repeated or exported as a separate measure.
- English product labels are retained exactly, including existing trailing spaces and capitalization. No baskets are merged, split, fabricated, or dropped.
- Product hierarchy and German descriptions are retained in the upstream source material rather than added to the two-column CSV.

The observed converted dataset contains **43,367 rows**, **9,835 distinct transactions**, **169 distinct product labels**, and **2 columns**. These figures were computed during conversion and checked against the bundled file; the app computes its own statistics on every selected dataset.

| Column | Meaning |
|---|---|
| `transaction_id` | One-based original basket row identifier, loaded as text |
| `product` | Exact English product category label for an item present in that basket |

## Offline use and reproducibility

`groceries.csv` is loaded directly from disk; the application never downloads data at runtime. The automated tests compare every converted transaction/product pair against the original quantity matrix and check the recorded hashes.

To reproduce the CSV from the pinned upstream revision (requires an internet connection only for this development utility):

```powershell
.\.venv\Scripts\python.exe scripts\acquire_dataset.py
```

Run this from the project root. The utility reuses the revision in `provenance.json`; it does not silently switch to a newer dataset revision.
