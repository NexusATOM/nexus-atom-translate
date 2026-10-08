"""Synthetic water-accounting example; no GEOS experiment or physical discovery."""

import json

from nexus_atom_science.budgets import BudgetInterval, BudgetPolicy, BudgetTerm

policy = BudgetPolicy(policy_id="synthetic-water-v1", units="kg", atol=1e-10)
interval = BudgetInterval(
    interval_id="one-day",
    units="kg",
    initial=100,
    final=104,
    terms=(
        BudgetTerm(name="precipitation", amount=7, units="kg"),
        BudgetTerm(name="evaporation", amount=-2, units="kg"),
        BudgetTerm(name="outflow", amount=-1, units="kg"),
    ),
)
results = {
    "correct_open_system": policy.evaluate((interval,)),
    "unaccounted_creation": policy.evaluate(
        (interval.model_copy(update={"final": 105}),)
    ),
    "incorrect_unchanged_inventory": policy.evaluate(
        (interval.model_copy(update={"final": 100}),)
    ),
}
assert results["correct_open_system"].passed
assert not results["unaccounted_creation"].passed
assert not results["incorrect_unchanged_inventory"].passed
print(
    json.dumps(
        {
            "synthetic": True,
            "results": {k: v.model_dump(mode="json") for k, v in results.items()},
        },
        indent=2,
    )
)
