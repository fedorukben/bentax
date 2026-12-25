# BenTax

Ontario T1 calculator. Static pages with no build step; returns stay in the browser or in files you save.

- `index.html`: tax year 2026 (tax.fedoruk.ca)
- `2025/index.html`: tax year 2025 (tax.fedoruk.ca/2025)
- `CHANGES-2026.md`: what changed for 2026, and what to recheck before filing
- `tests/check_2026.py`: compares 6,000 random returns with a separate implementation, and checks published marginal rates (needs Python and Node)
- `tests/check_forms_2026.py`: checks every form on 1,500 mixed returns

Each year has its own code and its own saved returns. For a new year, move the current `index.html` into a folder for its year and update a copy at the root. Give the copy a new storage `KEY`, and update the year links.
