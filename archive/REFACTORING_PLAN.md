# NBSC Scraper Refactoring & Professionalization Plan

## Current Files Analysis

### 📌 KEEP & REFACTOR (Core Files)
- `timeseries_scraper.py` → Rename to `cli.py` (CLI interface)
- `build_catalog_v2.py` → Rename to `catalog_builder.py` (Index builder)
- `requirements.txt` → Keep and expand
- `README.md` → Keep and expand significantly
- `.python-version` → Keep

### 🗑️ ARCHIVE/REMOVE (Development/Testing Files)
- `get_indicies.py` → Archive to `archive/` (old version)
- `nbsc_catalog.py` → Archive to `archive/` (unused?)
- `test_api_structure.py` → Move to `tests/`
- `test_query_data.py` → Move to `tests/`
- `nbsc-scraper.ipynb` → Move to `notebooks/`
- `visualize.py` → Move to `notebooks/` or `examples/`
- `tree_data.txt` → Move to `docs/api_reference/`
- `*.csv` files → Move to `.gitignore` (data outputs)
- `*.pkl` files → Move to `.gitignore` (cache files)

---

## Proposed Professional Structure

```
nbsc-scraper/
│
├── nbsc_scraper/              # Main package directory
│   ├── __init__.py           # Package initialization, version
│   ├── __version__.py        # Version info
│   │
│   ├── core/                 # Core functionality
│   │   ├── __init__.py
│   │   ├── api.py           # API client (all HTTP calls)
│   │   ├── catalog.py       # Catalog management (build, load, search)
│   │   ├── parser.py        # Data parsing (dates, responses)
│   │   └── storage.py       # File I/O (pickle, CSV, cache)
│   │
│   ├── cli/                  # CLI interface
│   │   ├── __init__.py
│   │   ├── main.py          # Main CLI entry point
│   │   ├── commands.py      # CLI commands (search, download, update)
│   │   └── ui.py            # Display tables, prompts, formatting
│   │
│   └── utils/               # Utilities
│       ├── __init__.py
│       ├── config.py        # Configuration management
│       ├── logger.py        # Logging setup
│       └── constants.py     # Constants (DB codes, frequencies)
│
├── tests/                    # Test suite
│   ├── __init__.py
│   ├── conftest.py          # Pytest fixtures
│   ├── test_api.py
│   ├── test_catalog.py
│   ├── test_parser.py
│   └── test_cli.py
│
├── docs/                     # Documentation
│   ├── index.md             # Main documentation
│   ├── installation.md
│   ├── user_guide.md
│   ├── api_reference/
│   │   └── nbsc_api.md
│   └── developer_guide.md
│
├── examples/                 # Example scripts
│   ├── basic_usage.py
│   ├── batch_download.py
│   └── visualize_data.py
│
├── notebooks/                # Jupyter notebooks
│   └── exploration.ipynb
│
├── data/                     # Data directory (gitignored)
│   ├── cache/
│   └── downloads/
│
├── archive/                  # Old/deprecated code
│
├── .github/                  # GitHub specific
│   └── workflows/
│       └── ci.yml           # CI/CD pipeline
│
├── setup.py                  # Package setup (legacy)
├── pyproject.toml           # Modern Python packaging
├── requirements.txt         # Runtime dependencies
├── requirements-dev.txt     # Development dependencies
├── .gitignore
├── LICENSE                  # Open source license
├── README.md                # Main readme
├── CHANGELOG.md            # Version history
├── CONTRIBUTING.md         # Contribution guidelines
└── Makefile                # Common commands
```

---

## 🎯 Implementation Roadmap

### Phase 1: Code Organization (1-2 days)
**Goal**: Clean separation of concerns

#### Step 1.1: Create Package Structure
```bash
mkdir -p nbsc_scraper/{core,cli,utils}
mkdir -p tests examples notebooks archive data/{cache,downloads} docs/api_reference
touch nbsc_scraper/__init__.py nbsc_scraper/{core,cli,utils}/__init__.py
```

#### Step 1.2: Refactor Core Modules

**`nbsc_scraper/core/api.py`**
- Extract all API calls into one class: `NBSCAPIClient`
- Methods: `get_tree()`, `query_data()`, `get_indicator_info()`
- Handle rate limiting, retries, error handling
- Use requests.Session() for connection pooling

**`nbsc_scraper/core/catalog.py`**
- Class: `CatalogManager`
- Methods: `build()`, `update()`, `load()`, `search()`, `flatten()`
- Smart caching and incremental updates
- Index optimization for fast searches

**`nbsc_scraper/core/parser.py`**
- Functions: `parse_date_code()`, `parse_response()`, `parse_tree_node()`
- Handle all date formats (annual, monthly, quarterly)
- Validate and sanitize data

**`nbsc_scraper/core/storage.py`**
- Functions: `save_catalog()`, `load_catalog()`, `save_csv()`, `save_json()`
- Handle all file I/O operations
- Configurable storage backends

#### Step 1.3: Refactor CLI
**`nbsc_scraper/cli/main.py`**
- Use `click` or `argparse` for proper CLI framework
- Subcommands: `search`, `download`, `update-catalog`, `info`
- Configuration file support

**`nbsc_scraper/cli/ui.py`**
- Use `rich` library for beautiful tables and progress bars
- Separate presentation from logic

#### Step 1.4: Utilities
**`nbsc_scraper/utils/constants.py`**
```python
DB_FREQUENCY = {...}
DB_DESCRIPTIONS = {...}
API_BASE_URL = "..."
```

**`nbsc_scraper/utils/config.py`**
- Support config file (YAML/TOML)
- Environment variables
- Defaults

**`nbsc_scraper/utils/logger.py`**
- Structured logging
- Configurable log levels
- File and console outputs

---

### Phase 2: Testing Infrastructure (2-3 days)
**Goal**: Comprehensive test coverage

#### Step 2.1: Unit Tests
- Test each module independently
- Mock API calls
- Test edge cases (bad data, network errors, etc.)
- Target: >80% code coverage

#### Step 2.2: Integration Tests
- Test complete workflows
- Test with real API (in CI, with rate limiting)

#### Step 2.3: Test Tools
```txt
# requirements-dev.txt
pytest>=7.0
pytest-cov>=4.0
pytest-mock>=3.10
responses>=0.22  # Mock HTTP requests
```

#### Step 2.4: CI/CD Setup
- GitHub Actions for automated testing
- Run tests on multiple Python versions (3.8, 3.9, 3.10, 3.11, 3.12)
- Coverage reports

---

### Phase 3: Documentation (2-3 days)
**Goal**: Clear, comprehensive documentation

#### Step 3.1: Code Documentation
- **Docstrings**: Every module, class, function
- Use Google or NumPy style docstrings
- Type hints everywhere

Example:
```python
def search_indicators(
    query: str, 
    field: Optional[str] = None,
    limit: int = 20
) -> List[Dict[str, Any]]:
    """
    Search for indicators in the catalog.
    
    Args:
        query: Search query string
        field: Specific field to search (name, id, dbcode) or None for all
        limit: Maximum number of results to return
        
    Returns:
        List of matching indicator dictionaries
        
    Raises:
        ValueError: If field is invalid
        
    Examples:
        >>> search_indicators("manufacturing", field="name")
        [{'id': 'A0B01', 'name': 'Manufacturing PMI', ...}]
    """
```

#### Step 3.2: User Documentation
- **README.md**: Quick start, installation, basic usage
- **docs/user_guide.md**: Detailed usage examples
- **docs/installation.md**: Installation instructions
- Use tools like `mkdocs` or `sphinx` for website

#### Step 3.3: API Reference
- Auto-generate from docstrings using `sphinx-autodoc`
- Document NBSC API endpoints and responses

#### Step 3.4: Developer Guide
- Architecture overview
- Contributing guidelines
- Code style guide (use `black`, `ruff`)

---

### Phase 4: Packaging & Distribution (1-2 days)
**Goal**: Easy installation via pip

#### Step 4.1: Modern Packaging
**`pyproject.toml`** (PEP 518/621)
```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "nbsc-scraper"
version = "1.0.0"
description = "CLI tool for downloading Chinese National Bureau of Statistics data"
authors = [{name = "Your Name", email = "your.email@example.com"}]
license = {text = "MIT"}
readme = "README.md"
requires-python = ">=3.8"
keywords = ["china", "statistics", "economic-data", "cli"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Science/Research",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.8",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
]

dependencies = [
    "requests>=2.28.0",
    "click>=8.0.0",
    "rich>=12.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "black>=22.0",
    "ruff>=0.1.0",
    "mypy>=1.0",
]

[project.scripts]
nbsc = "nbsc_scraper.cli.main:cli"
nbsc-update = "nbsc_scraper.cli.main:update_catalog"

[project.urls]
Homepage = "https://github.com/yourusername/nbsc-scraper"
Documentation = "https://nbsc-scraper.readthedocs.io"
Repository = "https://github.com/yourusername/nbsc-scraper"
Changelog = "https://github.com/yourusername/nbsc-scraper/blob/main/CHANGELOG.md"
```

#### Step 4.2: Version Management
- Use semantic versioning (MAJOR.MINOR.PATCH)
- Keep CHANGELOG.md updated
- Git tags for releases

#### Step 4.3: Publishing
1. **Test PyPI**: Upload to test.pypi.org first
2. **PyPI**: Official release
3. **GitHub Releases**: Create release notes

Commands:
```bash
python -m build
twine upload dist/*
```

---

### Phase 5: Quality Assurance (Ongoing)
**Goal**: Maintain high code quality

#### Step 5.1: Code Formatting
```bash
# Auto-format
black nbsc_scraper/
ruff check nbsc_scraper/ --fix
```

#### Step 5.2: Type Checking
```bash
mypy nbsc_scraper/
```

#### Step 5.3: Linting
```bash
ruff check nbsc_scraper/
```

#### Step 5.4: Pre-commit Hooks
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.0.0
    hooks:
      - id: black
  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.0
    hooks:
      - id: ruff
```

---

### Phase 6: Performance & Efficiency (1-2 days)
**Goal**: Fast and efficient operations

#### Step 6.1: Optimization
- Use `lru_cache` for frequently called functions
- Implement proper indexing for catalog searches
- Batch API requests where possible
- Connection pooling

#### Step 6.2: Async Support (Advanced)
- Use `aiohttp` for async API calls
- Parallel downloads with `asyncio`

#### Step 6.3: Caching Strategy
- Cache catalog with TTL
- Cache API responses (with expiry)
- Use `diskcache` or `redis` for advanced caching

---

### Phase 7: Advanced Features (2-3 days)
**Goal**: Make it production-ready

#### Step 7.1: Configuration Management
```yaml
# ~/.nbsc/config.yaml
api:
  base_url: https://data.stats.gov.cn
  timeout: 30
  retry_attempts: 3
  
storage:
  cache_dir: ~/.nbsc/cache
  download_dir: ~/Downloads/nbsc
  
logging:
  level: INFO
  file: ~/.nbsc/logs/nbsc.log
```

#### Step 7.2: Better CLI Features
- Progress bars for downloads
- Colored output
- Export formats: CSV, JSON, Excel, Parquet
- Batch operations from file
- Interactive mode improvements

#### Step 7.3: Error Handling
- Graceful degradation
- Helpful error messages
- Retry logic with exponential backoff
- Network error recovery

---

## 📋 Checklists

### Minimum Viable Package (MVP) Checklist
- [ ] Organized package structure
- [ ] Basic unit tests (>50% coverage)
- [ ] README with installation and usage
- [ ] pyproject.toml configured
- [ ] CLI works end-to-end
- [ ] Published to Test PyPI

### Production-Ready Checklist
- [ ] Comprehensive tests (>80% coverage)
- [ ] Full documentation (user + developer)
- [ ] CI/CD pipeline
- [ ] Type hints throughout
- [ ] Logging system
- [ ] Configuration file support
- [ ] Error handling and validation
- [ ] Performance optimization
- [ ] Published to PyPI
- [ ] GitHub releases with changelog

### Professional Open Source Checklist
- [ ] LICENSE file
- [ ] CODE_OF_CONDUCT.md
- [ ] CONTRIBUTING.md
- [ ] Issue templates
- [ ] Pull request template
- [ ] Security policy
- [ ] Badges in README (build, coverage, version, license)
- [ ] Example gallery
- [ ] Video tutorial/demo

---

## 🛠️ Recommended Tools & Libraries

### Core Dependencies
- `requests` - HTTP library
- `click` or `typer` - CLI framework
- `rich` - Beautiful terminal output
- `pydantic` - Data validation

### Development Tools
- `pytest` - Testing
- `black` - Code formatting
- `ruff` - Fast linting
- `mypy` - Type checking
- `pre-commit` - Git hooks

### Documentation
- `mkdocs` or `sphinx` - Documentation generator
- `mkdocs-material` - Beautiful theme

### Packaging
- `build` - Build tool
- `twine` - PyPI upload

---

## 📚 Learning Resources

### Python Packaging
- https://packaging.python.org/
- https://pypi.org/project/flit/

### Testing
- https://docs.pytest.org/
- https://martinfowler.com/articles/practical-test-pyramid.html

### Documentation
- https://www.writethedocs.org/guide/
- https://squidfunk.github.io/mkdocs-material/

### Code Quality
- https://peps.python.org/pep-0008/ (Style Guide)
- https://google.github.io/styleguide/pyguide.html

---

## ⏱️ Estimated Timeline

- **Phase 1** (Organization): 1-2 days
- **Phase 2** (Testing): 2-3 days
- **Phase 3** (Documentation): 2-3 days
- **Phase 4** (Packaging): 1-2 days
- **Phase 5** (QA): Ongoing
- **Phase 6** (Performance): 1-2 days
- **Phase 7** (Advanced): 2-3 days

**Total**: ~2-3 weeks for full professionalization

**MVP**: Can be done in 3-5 days if focusing on essentials

---

## 🎓 Key Principles for Maintainability

1. **Separation of Concerns**: Each module does ONE thing well
2. **DRY**: Don't Repeat Yourself
3. **SOLID Principles**: Especially Single Responsibility
4. **Testing**: Write tests alongside code
5. **Documentation**: Write docs as you code
6. **Versioning**: Semantic versioning + changelog
7. **Code Review**: Even if solo, review your own code
8. **Refactor Regularly**: Don't let technical debt accumulate

---

## Next Steps

Would you like me to:
1. Start implementing Phase 1 (restructuring)?
2. Create specific files (e.g., pyproject.toml, Makefile)?
3. Set up a particular component (e.g., CLI with click)?
4. Create the full directory structure?

Let me know which phase you'd like to tackle first!
