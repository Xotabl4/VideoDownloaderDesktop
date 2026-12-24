"""Лёгкий раннер тестов без pytest (для быстрой проверки ядра)."""

import importlib
import sys
import traceback

MODULES = [
    "tests.test_formats_parser",
    "tests.test_format_picker",
    "tests.test_formats_json",
    "tests.test_download_errors",
    "tests.test_tools",
]


def main() -> int:
    passed = 0
    failed = 0
    for mod_name in MODULES:
        mod = importlib.import_module(mod_name)
        for name in sorted(dir(mod)):
            if not name.startswith("test_"):
                continue
            fn = getattr(mod, name)
            try:
                fn()
                passed += 1
            except Exception:
                failed += 1
                print(f"FAIL {mod_name}.{name}")
                traceback.print_exc()
    print(f"\npassed={passed} failed={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
