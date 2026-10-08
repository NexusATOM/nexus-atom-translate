"""Independent extensive-quantity budget closure, including integrated forcing.

This checks supplied accounting, not the completeness of the physical model.
Model adapters must compute inventories and time-integrated terms with the
correct cell measures and units; no reference implementation is required.
"""

from __future__ import annotations

import math
from typing import Annotated

from nexus_atom_core import Contract, Evaluation
from pydantic import Field, model_validator

Finite = Annotated[float, Field(allow_inf_nan=False)]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class BudgetTerm(Contract):
    name: str = Field(min_length=1)
    amount: Finite
    units: str = Field(min_length=1)


class BudgetInterval(Contract):
    """Amounts are extensive; terms are interval-integrated, positive inward.

    A source/input is positive, a sink/output negative. All terms use the same
    amount units as inventories, never rate units. Empty terms assert a closed
    system. Domain adapters are responsible for completeness and sign conventions.
    """

    interval_id: str = Field(min_length=1)
    units: str = Field(min_length=1)
    initial: Finite
    final: Finite
    terms: tuple[BudgetTerm, ...] = ()

    @model_validator(mode="after")
    def consistent(self):
        if len({term.name for term in self.terms}) != len(self.terms):
            raise ValueError("Budget term names must be unique")
        if any(term.units != self.units for term in self.terms):
            raise ValueError("Convert all integrated terms to inventory units explicitly")
        return self


class BudgetPolicy(Contract):
    policy_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,95}$")
    units: str = Field(min_length=1)
    atol: Nonnegative
    rtol: Nonnegative = 0

    def evaluate(self, intervals: tuple[BudgetInterval, ...]) -> Evaluation:
        if not intervals or len({x.interval_id for x in intervals}) != len(intervals):
            raise ValueError("Nonempty uniquely identified intervals required")
        metrics, failures = {}, []
        for interval in intervals:
            if interval.units != self.units:
                raise ValueError("Budget units differ from policy")
            amounts = [term.amount for term in interval.terms]
            residual = math.fsum([interval.final, -interval.initial, *(-x for x in amounts)])
            scale = max(
                abs(interval.initial), abs(interval.final), math.fsum(abs(x) for x in amounts)
            )
            threshold = self.atol + self.rtol * scale
            if not math.isfinite(residual) or not math.isfinite(threshold):
                raise ValueError("Budget arithmetic overflow")
            key = interval.interval_id
            metrics[f"{key}.residual"] = residual
            metrics[f"{key}.threshold"] = threshold
            if abs(residual) > threshold:
                failures.append(
                    f"{key}: budget residual {residual} {self.units} exceeds {threshold}"
                )
        return Evaluation(
            evaluator=f"budget.{self.policy_id}",
            passed=not failures,
            metrics=metrics,
            reasons=tuple(failures),
        )
