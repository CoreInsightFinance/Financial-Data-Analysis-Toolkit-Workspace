# Changelog

All notable changes to the FDA Toolkit project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.5.1] - 2027-01-01

### Fixed
- Ten text functions now accept pandas 3 text columns: `parse_percentage()`,
  `clean_text_column()`, `standardize_text_values()`, `clean_categorical_column()`,
  `standardize_entity_names()`, `normalize_reference_codes()`, `strip_legal_suffixes()`,
  `limit_cardinality()`, `rare_category_handler()` and `validate_category_set()`
- `standardize_entity_names()` and `standardize_text_values()` now keep the original case
  of values that are not in the mapping, instead of putting them in lower case

### Changed
- With pandas 2, the text cleaning functions now leave missing values missing instead of
  turning them into the text "nan", which matches the pandas 3 result

## [0.5.0] - 2027-01-01

### Added
- `promote_header_row()` for turning a row inside the data into the column headers
  and dropping the title and note rows above it
- `combine_header_rows()` for joining stacked header rows into one header
- `fill_down_labels()` for repeating labels down merged or grouped rows
- `cut_rows_after()` for dropping footnotes from a marker such as "Notes" downwards
- Currency symbol, thousands and decimal options on `clean_accounting_negative()`
- Tests for amount parsing and the finance pipeline

### Fixed
- `fill_missing()` no longer fails with pandas 3 for the `ffill` and `bfill` strategies
- `coerce_empty_to_nan()` now converts placeholders in pandas 3 text columns
- `clean_column_headers(lowercase=False)` no longer removes capital letters
- `parse_currency()` and `quick_clean_finance(currency_cols=...)` now work with pandas 3
- `parse_currency()` now reads bracketed amounts as negative instead of missing
- `clean_accounting_negative()` now reads thousands separators and currency symbols,
  such as `(1,250.50)`, instead of returning a missing value

### Known issues
- Ten other text functions still reject pandas 3 text columns; they are listed in the README

## [0.4.2] - 2026-12-24

### Fixed
- Reconciled the documented function inventory with 87 registered and exported functions
- Clarified package-level counts and utility-module distinctions
- Corrected Python support and audit-logging descriptions in project documentation

## [0.4.1] - 2026-09-04

### Fixed
- Left-aligned the `info()` table headers with their column values
- Added regression coverage for rendered header and value alignment

## [0.4.0] - 2026-09-04

### Added
- Ten column-management functions for renaming, selecting, reordering, combining,
  splitting, type classification, and empty, constant, or sparse column removal
- A new `core.rows` module with nine functions for missing rows, spreadsheet headers,
  summary rows, conditional filtering, and date or numeric range filtering
- `convert_date_columns()` for converting multiple date columns in one operation
- Level-based imports through `from fda_toolkit import core`
- End-to-end tests for the new cleaning workflow

### Changed
- Expanded the toolkit from 67 to 87 registered functions
- Expanded the core level to 40 functions

## [0.3.1] - 2026-09-04

### Added
- A four-column `info()` reference view: level, module, function, and detail
- Short positional level filters such as `info("core")` and `info("finance")`
- Explicit sorting through `info("level")`, `info("module")`, `info("function")`, and `info("detail")`
- Regression tests for level ordering, filtering, and default behavior

### Changed
- `info()` now defaults to the same package-level grouping as `info("level")`
- Input/output functions are grouped under the `input_output` level
- Function documentation summaries are displayed directly in the `detail` column

### Fixed
- Declared Jinja2 as a runtime dependency for pandas styled table output

## [0.3.0] - 2026-08-06

### 🎉 Milestone Release - Production Deployment

This release marks a significant milestone: **FDA Toolkit is now live on PyPI** with full functionality tested and verified.

#### Added
- Complete production build and deployment pipeline
- Comprehensive package testing framework
- Version synchronization across all package files
- Distribution files ready for PyPI publishing

#### Changed
- Updated version to 0.3.0 across all package files
- Fixed version number in `__init__.py` to match `pyproject.toml`
- Improved build process with `pyproject-build`

#### Fixed
- Version mismatch between source code and package metadata
- Build configuration for isolated and non-isolated builds
- Package installation and import paths

#### Verified
- ✅ 67 production-ready functions available
- ✅ Core data cleaning functions working
- ✅ Financial parsing (currency, percentage) working
- ✅ Duplicate detection operational
- ✅ Package successfully published to PyPI
- ✅ Installation and import working in clean environments

#### Technical Details
- Built with: `pyproject-build`
- Uploaded to: PyPI using `twine`
- Tested on: Python 3.14
- Package size: 
  - Wheel: 71.8 KB
  - Source: 59.4 KB

#### Links
- PyPI Package: https://pypi.org/project/fda-toolkit/0.3.0/
- GitHub Repository: https://github.com/CoreInsightFinance/Financial-Data-Analysis-Toolkit-Workspace
- Documentation: Available on PyPI

#### Installation
```bash
pip install fda-toolkit
```

#### Quick Start
```python
import fda_toolkit
from fda_toolkit import parse_currency, find_duplicates
import pandas as pd

# Parse financial data
currencies = pd.Series(['$1,234.56', '$500.00'], dtype='object')
parsed = parse_currency(currencies)

# Detect duplicates
df = pd.DataFrame({'amount': [100, 100, 200]})
duplicates = find_duplicates(df)
```

---

## [0.2.9] - 2026-08-06

### Changed
- Updated version to 0.2.9 in pyproject.toml
- Initial PyPI upload attempt (metadata only)

### Note
- Version contained metadata mismatch, resolved in 0.3.0

---

## [0.2.8] - 2026-08-05

### Added
- Complete implementation of 67 functions across 8 categories
- Comprehensive test suite
- Full documentation in README and function references

### Categories
- Core Data Cleaning
- Feature Engineering
- Financial Domain Functions
- I/O Operations
- Data Validation
- Reporting & Profiling
- Pipeline Automation
- Utilities & Security

---

## Previous Versions

Earlier versions (0.1.0 - 0.2.7) focused on:
- Initial framework development
- Function implementation and testing
- Module organization and structure
- Documentation and examples
