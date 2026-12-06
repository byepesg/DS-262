extends SceneTree

const OUTPUT_PATH := "user://structure_benchmark.csv"
const WARMUP_RUNS := 1
const MEASURED_RUNS := 7
const BFS_QUERIES := 20
const DIRECTIONS := ["up", "down", "left", "right"]

var _generation_seeds: Dictionary = {}
var _results: Array[Dictionary] = []
var _generation_failed: bool = false

func _initialize() -> void:
	print("DungeonQuest structure benchmarks - Godot %s" % Engine.get_version_info()["string"])
	if not _prepare_generation_seeds():
		quit(1)
		return

	for case in [
		["graph_bfs", [8, 32, 128, 512]],
		["graph_generation", [8, 16, 32]],
		["union_find", [64, 512, 4096]],
		["min_heap", [100, 1000, 5000]],
		["circular_queue", [100, 1000, 5000]],
		["trie_insert", [16, 64, 256]],
		["trie_step", [16, 64, 256]],
		["trie_powers_under", [16, 64, 256]],
		["skill_levels", [16, 64, 256]],
		["skill_find", [16, 64, 256]],
		["skill_unlock", [16, 64, 256]],
		["skill_reset_branch", [16, 64, 256]],
	]:
		for size in case[1]:
			if not _measure_case(str(case[0]), int(size)):
				quit(1)
				return

	if not _write_csv():
		quit(1)
		return
	_print_results()
	print("CSV guardado en: %s" % ProjectSettings.globalize_path(OUTPUT_PATH))
	quit(0)

func _prepare_generation_seeds() -> bool:
	for size in [8, 16, 32]:
		var seeds: Array[int] = []
		var candidate := 0
		while seeds.size() < MEASURED_RUNS + WARMUP_RUNS and candidate < 10000:
			var graph := DungeonGraph.new()
			if graph.generate_grid(size, _extra_edges(size), candidate, 0, 1):
				seeds.append(candidate)
			candidate += 1
		if seeds.size() < MEASURED_RUNS + WARMUP_RUNS:
			push_error("No se encontraron suficientes semillas válidas para %d salas." % size)
			return false
		_generation_seeds[size] = seeds
	return true

func _measure_case(case_name: String, size: int) -> bool:
	for warmup in WARMUP_RUNS:
		var warmup_state := _setup_workload(case_name, size, warmup)
		_run_workload(case_name, warmup_state, size)

	var durations: Array[int] = []
	for repeat_index in MEASURED_RUNS:
		var state := _setup_workload(case_name, size, repeat_index + WARMUP_RUNS)
		_generation_failed = false
		var started := Time.get_ticks_usec()
		_run_workload(case_name, state, size)
		var elapsed := Time.get_ticks_usec() - started
		if _generation_failed:
			push_error("Falló una semilla de generación validada previamente.")
			return false
		durations.append(elapsed)

	var total := 0.0
	var shortest := durations[0]
	var longest := durations[0]
	for duration in durations:
		total += duration
		shortest = mini(shortest, duration)
		longest = maxi(longest, duration)
	var mean_total := total / float(MEASURED_RUNS)
	var operations := _operation_count(case_name, size)
	_results.append({
		"operation": case_name,
		"size": size,
		"repetitions": MEASURED_RUNS,
		"operations_per_run": operations,
		"mean_total_usec": mean_total,
		"mean_usec_per_operation": mean_total / float(operations),
		"min_total_usec": shortest,
		"max_total_usec": longest,
	})
	return true

func _setup_workload(case_name: String, size: int, repeat_index: int) -> Dictionary:
	match case_name:
		"graph_bfs":
			var bfs_graph := DungeonGraph.new()
			for room_id in range(1, size):
				bfs_graph.add_edge(room_id, room_id + 1)
			for room_id in range(1, size - 2, 3):
				bfs_graph.add_edge(room_id, room_id + 3)
			return {"graph": bfs_graph}
		"graph_generation":
			var seeds: Array = _generation_seeds[size]
			var seed_index := posmod(repeat_index, seeds.size())
			return {"graph": DungeonGraph.new(), "seed": seeds[seed_index]}
		"union_find":
			var parent: Dictionary = {}
			for index in range(size):
				parent[index] = index + 1
			parent[size] = size
			return {"graph": DungeonGraph.new(), "parent": parent}
		"min_heap":
			var values: Array[int] = []
			var priorities: Array[float] = []
			for value in size:
				values.append(value)
				priorities.append(float((value * 37) % size))
			return {"heap": MinHeap.new(), "values": values, "priorities": priorities}
		"circular_queue":
			var queue_values: Array[int] = []
			for value in size:
				queue_values.append(value)
			return {"queue": CircularQueue.new(), "values": queue_values}
		"trie_insert":
			return {
				"trie": ComboTrie.new(),
				"sequences": _make_sequences(size),
				"power_ids": _make_power_ids(size),
			}
		"trie_step", "trie_powers_under":
			var trie := _trie_with_sequences(size)
			return {"trie": trie, "sequences": _make_sequences(size)}
		"skill_levels", "skill_find":
			return _make_skill_tree(size, false)
		"skill_unlock":
			return _make_skill_tree(size, false)
		"skill_reset_branch":
			return _make_skill_tree(size, true)
		_:
			push_error("Benchmark desconocido: %s" % case_name)
			return {}

func _run_workload(case_name: String, state: Dictionary, size: int) -> void:
	match case_name:
		"graph_bfs":
			var bfs_graph: DungeonGraph = state["graph"]
			for _query in BFS_QUERIES:
				bfs_graph.bfs_path(1, size)
		"graph_generation":
			var generation_graph: DungeonGraph = state["graph"]
			var generated: bool = generation_graph.generate_grid(
					size, _extra_edges(size), state["seed"], 0, 1)
			if not generated:
				_generation_failed = true
		"union_find":
			var union_find_graph: DungeonGraph = state["graph"]
			union_find_graph._find(state["parent"], 0)
		"min_heap":
			var heap: MinHeap = state["heap"]
			for index in size:
				heap.push(state["values"][index], state["priorities"][index])
			while not heap.is_empty():
				heap.pop()
		"circular_queue":
			var queue: CircularQueue = state["queue"]
			for value in state["values"]:
				queue.enqueue(value)
			while not queue.is_empty():
				queue.dequeue()
		"trie_insert":
			var insert_trie: ComboTrie = state["trie"]
			var sequences: Array = state["sequences"]
			for index in size:
				insert_trie.insert(sequences[index], state["power_ids"][index])
		"trie_step":
			var step_trie: ComboTrie = state["trie"]
			for sequence in state["sequences"]:
				var node = step_trie.root
				for key in sequence:
					node = step_trie.step(node, str(key))
				if node == null:
					return
		"trie_powers_under":
			var query_trie: ComboTrie = state["trie"]
			query_trie.powers_under(query_trie.root)
		"skill_levels":
			var levels_tree: SkillTree = state["tree"]
			levels_tree.levels()
		"skill_find":
			var find_tree: SkillTree = state["tree"]
			find_tree.find(str(state["last_id"]))
		"skill_unlock":
			var unlock_tree: SkillTree = state["tree"]
			for node_id in state["node_ids"]:
				unlock_tree.unlock(str(node_id))
		"skill_reset_branch":
			var reset_tree: SkillTree = state["tree"]
			reset_tree.reset_branch("branch")

func _operation_count(case_name: String, size: int) -> int:
	match case_name:
		"graph_bfs":
			return BFS_QUERIES
		"min_heap", "circular_queue":
			return size * 2
		"trie_insert", "skill_unlock":
			return size
		"trie_step":
			var count := 0
			for sequence in _make_sequences(size):
				count += sequence.size()
			return count
		_:
			return 1

func _extra_edges(size: int) -> int:
	return maxi(2, floori(float(size) / 4.0))

func _make_sequences(count: int) -> Array:
	var depth := 1
	var capacity := 4
	while capacity < count:
		depth += 1
		capacity *= 4
	var sequences: Array = []
	for value in count:
		var remaining := value
		var sequence: Array[String] = []
		for _position in depth:
			sequence.append(DIRECTIONS[remaining % 4])
			remaining = floori(float(remaining) / 4.0)
		sequences.append(sequence)
	return sequences

func _trie_with_sequences(count: int) -> ComboTrie:
	var trie := ComboTrie.new()
	var sequences := _make_sequences(count)
	var power_ids := _make_power_ids(count)
	for index in count:
		trie.insert(sequences[index], power_ids[index])
	return trie

func _make_power_ids(count: int) -> Array[String]:
	var power_ids: Array[String] = []
	for index in count:
		power_ids.append("power_%d" % index)
	return power_ids

func _make_skill_tree(size: int, unlock_branch: bool) -> Dictionary:
	var tree := SkillTree.new()
	tree.persistence_enabled = false
	if not tree.insert("aventurero", "branch", "Benchmark branch", "", 0):
		push_error("No se pudo crear la rama del benchmark SkillTree.")
	var node_ids: Array[String] = []
	for index in size:
		var node_id := "benchmark_%d" % index
		if not tree.insert("branch", node_id, "Benchmark node", "", 0):
			push_error("No se pudo insertar %s en el árbol de benchmark." % node_id)
		node_ids.append(node_id)
	tree.unlock("branch")
	if unlock_branch:
		for node_id in node_ids:
			tree.unlock(node_id)
	return {
		"tree": tree,
		"node_ids": node_ids,
		"last_id": node_ids[node_ids.size() - 1],
	}

func _write_csv() -> bool:
	var file := FileAccess.open(OUTPUT_PATH, FileAccess.WRITE)
	if file == null:
		push_error("No se pudo escribir el CSV en %s (error %d)." % [
			ProjectSettings.globalize_path(OUTPUT_PATH), FileAccess.get_open_error(),
		])
		return false
	file.store_line("operacion,tamano,repeticiones,operaciones_por_corrida,tiempo_total_promedio_us,tiempo_promedio_por_operacion_us,tiempo_minimo_us,tiempo_maximo_us")
	for result in _results:
		file.store_line("%s,%d,%d,%d,%.3f,%.6f,%d,%d" % [
			result["operation"],
			result["size"],
			result["repetitions"],
			result["operations_per_run"],
			result["mean_total_usec"],
			result["mean_usec_per_operation"],
			result["min_total_usec"],
			result["max_total_usec"],
		])
	file.close()
	return true

func _print_results() -> void:
	print("")
	print("Este benchmark es independiente del juego y no lee datos de partidas ni del progreso guardado.")
	print("Los datos y tamaños de prueba son deterministas; los tiempos pueden variar según la carga del equipo.")
	print("Calentamiento: %d; repeticiones medidas: %d" % [WARMUP_RUNS, MEASURED_RUNS])
	print("operación,tamaño,operaciones_por_corrida,tiempo_total_promedio_us,tiempo_promedio_por_operacion_us,tiempo_mínimo_us,tiempo_máximo_us")
	for result in _results:
		print("%s,%d,%d,%.3f,%.6f,%d,%d" % [
			result["operation"],
			result["size"],
			result["operations_per_run"],
			result["mean_total_usec"],
			result["mean_usec_per_operation"],
			result["min_total_usec"],
			result["max_total_usec"],
		])
