"""Descriptive compute inventory; discovery does not reserve resources."""

from nexus_atom_core import Contract, now
from pydantic import Field


class ResourcePool(Contract):
    name: str = Field(min_length=1)
    nodes: int = Field(ge=0)
    cpus_per_node: int | None = Field(default=None, ge=1)
    partition_state: str | None = None
    max_walltime: str | None = None
    generic_resources: str | None = None
    default: bool = False


class ResourceInventory(Contract):
    backend: str = Field(min_length=1)
    pools: tuple[ResourcePool, ...] = ()
    observed_at: str = Field(default_factory=now)


def parse_slurm_resources(output: str) -> ResourceInventory:
    """Parse sinfo %P|%a|%l|%D|%G without inventing free GPU counts."""
    pools = []
    for number, line in enumerate(output.splitlines(), 1):
        if not line.strip():
            continue
        fields = [field.strip() for field in line.split("|")]
        if len(fields) != 5:
            raise ValueError(f"Malformed sinfo resource row {number}: expected five columns")
        name, state, walltime, nodes, gres = fields
        if not name or not state or not walltime or not nodes.isascii() or not nodes.isdecimal():
            raise ValueError(f"Malformed sinfo resource row {number}")
        pools.append(
            ResourcePool(
                name=name.removesuffix("*"),
                default=name.endswith("*"),
                nodes=int(nodes),
                partition_state=state,
                max_walltime=walltime,
                generic_resources=None if gres in {"", "(null)", "N/A"} else gres,
            )
        )
    return ResourceInventory(backend="slurm", pools=tuple(pools))
