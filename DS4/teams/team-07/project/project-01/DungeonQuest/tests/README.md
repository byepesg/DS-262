# DungeonQuest tests and benchmarks

## Reusable structure benchmark

Run these commands from the repository root. Import the project first if this
is the first Godot run on the machine:

```powershell
godot --headless --path "DS4\teams\team-07\project\project-01\DungeonQuest" --import
godot --headless --path "DS4\teams\team-07\project\project-01\DungeonQuest" --script "res://tests/benchmark_structures.gd"
```

The independent benchmark script warms up each workload once, then measures
seven repetitions with `Time.get_ticks_usec()`. It prepares fixtures before
each timed section and prints results only after timing. Output includes the
mean total time and mean time per operation, plus the minimum and maximum
repetition times. Workloads cover `DungeonGraph.bfs_path`, procedural map
generation (including its Union-Find work), Union-Find path compression,
`MinHeap`, `CircularQueue`, `ComboTrie` insertion/traversal/subtree queries,
and `SkillTree` level traversal, lookup, unlock, and branch reset at several
input sizes.

The CSV is written to `user://structure_benchmark.csv` in Godot's per-user
data directory, not into the repository. The SkillTree benchmark disables
automatic persistence on its temporary trees, so it never writes or replaces
`user://dungeon_save.json`.
