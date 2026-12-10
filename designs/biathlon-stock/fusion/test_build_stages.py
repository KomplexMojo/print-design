"""The per-part build (stock_build/): stage order, dependencies and what a partial rebuild takes along.

Fusion is not available here, so adsk is stubbed; nothing is built. compare_exports.py proves geometry in Fusion.
"""

import sys
import types

import pytest


@pytest.fixture(scope="module")
def sb():
    stub = types.ModuleType("adsk")
    for sub in ("core", "fusion"):
        m = types.ModuleType(f"adsk.{sub}")
        m.__getattr__ = lambda name: None
        setattr(stub, sub, m)
        sys.modules[f"adsk.{sub}"] = m
    sys.modules.setdefault("adsk", stub)
    import stock_build
    stock_build.stages()
    from stock_build import builder
    return builder


def names(sb):
    return [st.name for st in sb.STAGES]


def test_order_and_dependencies(sb):
    order = names(sb)
    assert order[0] == "skeleton" and order[-2:] == ["assembly", "option_b"]
    for i, st in enumerate(sb.STAGES):
        for d in st.depends:
            assert d in order[:i], f"{st.name} depends on {d}, which is built after it"
    assert set(sb.STAGES[-2].depends) == set(order[1:-2]), "assembly must follow every part"
    assert sb.STAGES[-1].depends == ("assembly",), "option B runs last, on the assembled parts"


def test_every_part_has_one_owner(sb):
    owned = [k for st in sb.STAGES for k in st.owns]
    assert len(owned) == len(set(owned))
    assert set(owned) == set(sb.OCC_KEYS)


@pytest.mark.parametrize("changed, expected", [
    (["hand_stop"], ["hand_stop", "assembly", "option_b"]),
    (["main_body"], ["main_body", "marking", "assembly", "option_b"]),
    (["skeleton"], ["skeleton", "rear_stock", "main_body", "forestock", "marking", "assembly", "option_b"]),
    (["marking"], ["marking", "assembly", "option_b"]),
])
def test_partial_rebuild_takes_dependents(sb, changed, expected):
    assert sb.closure(changed) == expected


def test_source_hash_is_per_part(sb):
    hashes = {st.name: sb.source_hash(st.module) for st in sb.STAGES}
    assert len(set(hashes.values())) == len(hashes)
