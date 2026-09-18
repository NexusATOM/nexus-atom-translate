import inspect

import pytest

from nexus_atom_hpc import LocalScheduler, ResourceInventory, Scheduler, SlurmScheduler
from nexus_atom_hpc.resources import parse_slurm_resources


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["local", "slurm"])
async def test_shared_resource_contract(backend):
    calls = []

    async def transport(argv):
        calls.append(argv)
        return "cpu*|up|infinite|2|(null)\ngpu|down|01:00:00|3|gpu:a100:4(S:0-1)\n"

    scheduler: Scheduler = LocalScheduler() if backend == "local" else SlurmScheduler(transport)
    assert inspect.iscoroutinefunction(scheduler.resources)
    inventory = await scheduler.resources()
    assert isinstance(inventory, ResourceInventory)
    assert inventory.backend == backend
    assert ResourceInventory.model_validate_json(inventory.model_dump_json()) == inventory
    if backend == "slurm":
        assert calls == [["sinfo", "--noheader", "--format=%P|%a|%l|%D|%G"]]
        assert inventory.pools[0].name == "cpu" and inventory.pools[0].default
        assert inventory.pools[0].generic_resources is None
        assert inventory.pools[1].partition_state == "down"
        assert inventory.pools[1].generic_resources == "gpu:a100:4(S:0-1)"
        assert inventory.pools[1].cpus_per_node is None
    else:
        assert not calls and inventory.pools[0].nodes == 1


@pytest.mark.asyncio
async def test_unknown_local_cpu_count_is_not_zero(monkeypatch):
    monkeypatch.setattr("nexus_atom_hpc.scheduler.os.cpu_count", lambda: None)
    assert (await LocalScheduler().resources()).pools[0].cpus_per_node is None


@pytest.mark.asyncio
async def test_empty_inventory_and_transport_failure_are_distinct():
    async def empty(argv):
        return "\n"

    async def unavailable(argv):
        raise FileNotFoundError("sinfo unavailable")

    assert (await SlurmScheduler(empty).resources()).pools == ()
    with pytest.raises(FileNotFoundError, match="sinfo unavailable"):
        await SlurmScheduler(unavailable).resources()


@pytest.mark.parametrize(
    "output", ["bad", "cpu|up|infinite|-1|(null)", "cpu|up|infinite|unknown|(null)"]
)
def test_malformed_inventory_is_not_silently_empty(output):
    with pytest.raises(ValueError, match="Malformed sinfo"):
        parse_slurm_resources(output)
