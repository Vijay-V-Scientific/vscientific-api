from plans import _PLANS, _COST, _KEYLESS, _period


def test_plans_are_ordered_and_positive():
    assert _PLANS["free"] < _PLANS["starter"] < _PLANS["growth"] < _PLANS["scale"]
    assert all(v > 0 for v in _PLANS.values())


def test_every_keyless_endpoint_is_free_demo():
    # keyless demo endpoints still carry a cost for when a key IS sent
    assert _KEYLESS <= set(_COST)


def test_costs_are_small_positive_ints():
    assert all(isinstance(c, int) and 1 <= c <= 10 for c in _COST.values())


def test_period_format_is_year_month():
    p = _period()
    assert len(p) == 7 and p[4] == "-" and p.isdigit() == False
    assert int(p[:4]) >= 2024 and 1 <= int(p[5:]) <= 12
