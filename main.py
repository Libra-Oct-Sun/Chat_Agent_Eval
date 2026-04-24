"""Compatibility entry point - delegates to eval_api.__main__"""
from eval_api.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
