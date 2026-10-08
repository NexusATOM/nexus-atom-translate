import pytest

from nexus_atom_science.budgets import BudgetInterval, BudgetPolicy, BudgetTerm


def test_forced_open_system_closure_and_negative_controls():
    policy = BudgetPolicy(policy_id="water-fixture-v1", units="kg", atol=1e-10)
    terms = (
        BudgetTerm(name="precipitation", amount=7, units="kg"),
        BudgetTerm(name="evaporation", amount=-2, units="kg"),
        BudgetTerm(name="outflow", amount=-1, units="kg"),
    )
    case = BudgetInterval(interval_id="step1", units="kg", initial=100, final=104, terms=terms)
    assert policy.evaluate((case,)).passed
    assert not policy.evaluate((case.model_copy(update={"final": 105}),)).passed
    assert not policy.evaluate((case.model_copy(update={"terms": terms[:-1]}),)).passed
    # Equal initial/final is physically wrong when net forcing is nonzero.
    assert not policy.evaluate((case.model_copy(update={"final": 100}),)).passed


def test_closed_budget_and_signed_inventory():
    policy = BudgetPolicy(policy_id="fixture", units="J", atol=0)
    assert policy.evaluate(
        (BudgetInterval(interval_id="closed", units="J", initial=-5, final=-5),)
    ).passed


def test_units_identity_and_nonfinite_values_fail_closed():
    with pytest.raises(ValueError, match="units"):
        BudgetInterval(
            interval_id="x",
            units="kg",
            initial=0,
            final=1,
            terms=(BudgetTerm(name="rate", amount=1, units="kg/s"),),
        )
    policy = BudgetPolicy(policy_id="fixture", units="kg", atol=0)
    interval = BudgetInterval(interval_id="x", units="kg", initial=0, final=0)
    for cases in ((), (interval, interval)):
        with pytest.raises(ValueError):
            policy.evaluate(cases)
    with pytest.raises(ValueError):
        BudgetTerm(name="missing", amount=float("nan"), units="kg")
    with pytest.raises(ValueError):
        BudgetInterval(
            interval_id="x",
            units="kg",
            initial=0,
            final=0,
            terms=(BudgetTerm(name="same", amount=0, units="kg"),) * 2,
        )
    with pytest.raises(ValueError):
        policy.evaluate((BudgetInterval(interval_id="x", units="J", initial=0, final=0),))


def test_relative_tolerance_scale_is_explicit_and_finite():
    policy = BudgetPolicy(policy_id="fixture", units="kg", atol=0, rtol=0.01)
    result = policy.evaluate(
        (BudgetInterval(interval_id="x", units="kg", initial=100, final=100.5),)
    )
    assert result.passed
    assert result.metrics["x.threshold"] == pytest.approx(1.005)
    with pytest.raises((ValueError, OverflowError)):
        policy.evaluate((BudgetInterval(interval_id="x", units="kg", initial=-1e308, final=1e308),))
