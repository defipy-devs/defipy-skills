#!/usr/bin/env python3
"""Show the arguments and result fields of DeFiPy names, from the installed version.

    python describe.py                    list the 21 primitives
    python describe.py CalculateSlippage  arguments and result fields
"""
import dataclasses
import importlib
import inspect
import re
import sys
import typing
from importlib.metadata import version


def result_class(cls):
    """The dataclass that .apply() returns, from its annotation or its source."""
    try:
        hint = typing.get_type_hints(cls.apply).get("return")
        if dataclasses.is_dataclass(hint):
            return hint
    except Exception:
        pass
    module = inspect.getmodule(cls)
    for name in re.findall(r"return\s+(\w+)\(", inspect.getsource(cls)):
        found = getattr(module, name, None)
        if dataclasses.is_dataclass(found):
            return found
    return None


def describe(name):
    for module in ("defipy", "defipy.primitives", "defipy.twin", "defipy.tools"):
        obj = getattr(importlib.import_module(module), name, None)
        if obj is not None:
            break
    else:
        print(f"{name}: not in this version of DeFiPy")
        return False
    print(f"{name}  (from {module})")
    if not inspect.isclass(obj):
        print(f"  {inspect.signature(obj) if callable(obj) else type(obj).__name__}")
        return True
    print(f"  {name}{str(inspect.signature(obj))}")
    if hasattr(obj, "apply"):
        args = str(inspect.signature(obj.apply)).replace("(self, ", "(", 1)
        print(f"  .apply{args}")
        result = result_class(obj)
        if result:
            print(f"  returns {result.__name__}: "
                  + ", ".join(f.name for f in dataclasses.fields(result)))
    return True


if __name__ == "__main__":
    print(f"DeFiPy {version('defipy')}")
    if len(sys.argv) > 1:
        sys.exit(not all([describe(name) for name in sys.argv[1:]]))
    primitives = importlib.import_module("defipy.primitives")
    for name in sorted(dir(primitives)):
        if inspect.isclass(getattr(primitives, name)) and hasattr(getattr(primitives, name), "apply"):
            print(f"  {name}")
