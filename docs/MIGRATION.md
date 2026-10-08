# Repository consolidation

Keep `NexusATOM/nexus-atom-translate` and `NexusATOM/nexus-atom-geos`; APL's repository remains external. Core, Agents, HPC, Science and Controller move under `packages/` here with unchanged Python distribution/import names. The original repositories are eligible for removal only after preservation, transferred issues, validated installation/tests and a verified remote checkpoint.

## Preservation

`migration/imports.json` records original main commits, original tree hashes and import commits. Every imported package tree was compared to its original tree before adaptation. Unsquashed subtree merges retain the original canonical commit histories. `migration/history/*.bundle` additionally preserve all local branches, remote-tracking branches and tags, including the merged integration work. Verify and restore a complete original repository with:

```bash
git bundle verify migration/history/nexus-atom-core.bundle
git clone --mirror migration/history/nexus-atom-core.bundle /tmp/restored-core.git
```

`migration/github/` records repository metadata, all issue/PR inventories, comments, issue events, PR reviews/commits/files/patches, releases, branches, tags and CI secret/variable inventories. Secret values are neither available nor exported. Issues are transferred to the new repository with their discussions; the transfer map records new URLs. GitHub PRs cannot be transferred as PRs, so their merged commits and exported discussions/patches preserve their work. Actions execution histories are not migrated. There were no releases/assets to move in the five retired repositories.

Local original checkouts and ignored working state are retained as recovery copies; deleting a GitHub repository does not authorize destroying local experiment data. Use the new platform checkout for subsequent changes.

## Installation and integrations

Replace clones of the five shared repositories with one clone of this repository, then use `scripts/bootstrap.py`. For editable development the path is now `packages/nexus-atom-<name>`. Existing serialized Python contracts and experiment directories are unchanged. The old bootstrap filename forwards to the consolidated installer; its obsolete multi-clone flags are superseded by the root documented CLI.

GEOS keeps its canonical repository and uses the platform packages. Its CI can check out this repository once with a scoped read credential (`ATOM_PLATFORM_READ_TOKEN`); the ordinary per-repository GitHub token cannot read another private repository. Platform CI needs no sibling credentials. Do not copy a broad personal credential into CI automatically.

Old repository issue/PR URLs may stop resolving after deletion. Use the transferred issue URLs and the committed metadata export for historical discussions. The new root README is authoritative; imported design/audit documents preserve historical context.

## Executed checkpoint

All five original main trees were verified at import, and a fresh clone of the published platform independently verified the original commit objects, tree hashes, all five Git bundles and seven issue-transfer records. Platform tests passed locally (71 passed, three optional integration skips); all five distributions built. Hosted platform CI passed on Python 3.12 and 3.13. Controller PRs #5/#6 and GEOS PRs #7/#8 were merged in dependency order.

Deletion was attempted after those checks, but GitHub returned HTTP 403 because the current credential lacks `delete_repo`. No repository was deleted by that attempt. All five old repositories are archived; the machine-readable archive results record successful completion. The owner explicitly chose to leave them archived for now. They are recovery/history sources, not active development repositories. Any future deletion requires a new instruction and an administrator credential authorized for that operation. No token or secret value is stored in this migration.
