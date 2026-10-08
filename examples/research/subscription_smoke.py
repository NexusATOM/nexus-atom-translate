"""One subscription-backed transport proposal; never executes generated code.

This is a small synthetic interface check, not a publication translation trial.
The persistent two-call pilot ledger counts failures and forbids silent replay.
"""

import argparse
import asyncio
import json
from pathlib import Path

from nexus_atom_agents import AgentContext, BudgetedRuntime, CallLedger, CodexRuntime
from nexus_atom_core import Task


async def main(args):
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=True)
    ledger = CallLedger(
        root / "pilot.sqlite",
        max_calls=2,
        configuration={
            "model": args.model,
            "reasoning": "medium",
            "pilot": "subscription-v1",
        },
    )
    runtime = BudgetedRuntime(
        CodexRuntime(
            args.model,
            timeout=180,
            max_calls=2,
            protected_paths=tuple(args.protected_path) + (root,),
        ),
        ledger,
    )
    result = await runtime.execute(
        Task(id="transport-smoke-1", capability="translation.generate"),
        AgentContext(
            objective="Return a source proposal only. Do not use tools or execute code.",
            evidence={
                "source": "subroutine scale(n,x,y)\ninteger n,i\nreal*8 x(n),y(n)\ndo i=1,n\ny(i)=2*x(i)\nenddo\nend subroutine\n",
                "interface": "Python compute(x): return a JAX array with twice each input element, preserving input precision.",
                "required_output": {"source": "Complete Python source as a string"},
            },
            directory=root,
        ),
        [],
    )
    if not isinstance(result.proposal.get("source"), str):
        raise ValueError("Transport result lacks the requested source proposal")
    print(
        json.dumps(
            {
                "kind": "subscription-transport-smoke",
                "runtime": result.runtime,
                "reported_tokens": result.usage.tokens,
                "generated_code_executed": False,
                "remaining_pilot_calls": ledger.snapshot()["remaining_calls"],
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--protected-path", required=True, action="append", type=Path)
    asyncio.run(main(parser.parse_args()))
