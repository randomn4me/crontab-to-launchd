# Python File Dependencies

This document shows how all the Python files are intertwined in the crontab-to-launchd project.

## Core Module Architecture

```
crontab_to_launchd/
├── __init__.py (empty)
├── parser.py       ← Defines CrontabEntry, CrontabParser
├── generator.py    ← Imports CrontabEntry from parser.py
└── main.py         ← Imports both CrontabParser and LaunchdGenerator
```

### 1. `parser.py` (Foundation)
- **Exports**: `CrontabEntry` (dataclass), `CrontabParser` (class)
- **Imports**: Standard library only (`re`, `dataclasses`, `typing`)
- **Dependencies**: None (foundation module)

### 2. `generator.py` (Depends on parser)
- **Exports**: `LaunchdGenerator` (class)  
- **Imports**: `CrontabEntry` from `parser.py`, standard XML libraries
- **Dependencies**: `parser.py`

### 3. `main.py` (CLI - Uses both)
- **Exports**: `main()` function (CLI entry point)
- **Imports**: Both `CrontabParser` and `LaunchdGenerator`
- **Dependencies**: `parser.py`, `generator.py`

## Test Files (All depend on core modules)

### Test Architecture
```
tests/
├── test_crontab_parser.py     ← Tests parser.py
├── test_launchd_generator.py  ← Tests generator.py (imports CrontabEntry)
├── test_comprehensive_patterns.py ← Tests both parser + generator
├── test_field_validation.py   ← Tests both parser + generator  
└── test_plutil_validation.py  ← Tests both parser + generator
```

Each test file imports what it needs:
- **Parser tests**: Import `CrontabParser`, `CrontabEntry`
- **Generator tests**: Import `LaunchdGenerator`, `CrontabEntry` 
- **Integration tests**: Import both `CrontabParser` and `LaunchdGenerator`

## Utility Scripts (All depend on core modules)

### 1. `examples.py`
- **Purpose**: Demo script showing crontab.guru examples
- **Imports**: `CrontabParser`, `LaunchdGenerator`
- **Dependencies**: Core modules

### 2. `validate_plist.py`
- **Purpose**: Standalone validation tool using plutil
- **Imports**: `CrontabParser`, `LaunchdGenerator`
- **Dependencies**: Core modules

### 3. `test_real_world_examples.py`
- **Purpose**: Real-world validation testing
- **Imports**: `CrontabParser`, `LaunchdGenerator`  
- **Dependencies**: Core modules

## Dependency Flow

```
Foundation:
parser.py (CrontabEntry, CrontabParser)
    ↓
generator.py (LaunchdGenerator) 
    ↓
main.py (CLI)

All other files depend on the foundation:
examples.py → parser.py + generator.py
validate_plist.py → parser.py + generator.py
test_*.py → parser.py + generator.py
test_real_world_examples.py → parser.py + generator.py
```

## Key Relationships

1. **`CrontabEntry`** is the data structure that connects parser and generator
   - Defined in `parser.py`
   - Used by `generator.py` to receive parsed data
   - Used by tests to create test data

2. **Clean separation**: Parser handles crontab syntax, generator handles XML
   - Parser: String → CrontabEntry
   - Generator: CrontabEntry → XML string
   - Main: Coordinates both for CLI

3. **All utilities are consumers**: No circular dependencies
   - Core modules don't import from utilities
   - All scripts import from core modules
   - Tests import from what they're testing

## Entry Points

### From `setup.py`:
```python
"console_scripts": [
    "crontab-to-launchd=crontab_to_launchd.main:main",
]
```

### From Nix `flake.nix`:
- Development shell provides all dependencies
- Package builds from `setup.py`
- Tests run via pytest

## Import Summary

- **No circular dependencies** ✅
- **Clean layered architecture** ✅  
- **Parser is foundation** (imported by all)
- **Generator builds on parser** (imports CrontabEntry)
- **All utilities are leaf nodes** (import but aren't imported)
- **Tests are isolated** (don't import each other)