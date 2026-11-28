"""Resident reachable Python ownership and explicit native tensor storage."""
import sys
import types
from collections import deque
from pathlib import Path

IGNORED = (type, types.ModuleType, types.FunctionType, types.MethodType, types.BuiltinFunctionType)


def resident_bytes(*roots):
    stack = list(roots)
    seen = set()
    storage = set()
    total = 0
    while stack:
        item = stack.pop()
        if id(item) in seen or isinstance(item, IGNORED):
            continue
        seen.add(id(item))
        total += sys.getsizeof(item)
        if type(item).__module__.startswith('torch') and hasattr(item, 'untyped_storage'):
            backing = item.untyped_storage()
            key = backing.data_ptr()
            if key not in storage:
                storage.add(key)
                total += backing.nbytes()
        if isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, (tuple, list, set, frozenset, deque)):
            stack.extend(item)
        else:
            if hasattr(item, '__dict__'):
                stack.append(vars(item))
            for cls in type(item).__mro__:
                slots = cls.__dict__.get('__slots__', ())
                if isinstance(slots, str):
                    slots = (slots,)
                for slot in slots:
                    if slot not in ('__dict__', '__weakref__') and hasattr(item, slot):
                        stack.append(getattr(item, slot))
    return total
