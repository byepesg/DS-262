class_name GameConfig

# Balance and difficulty settings. Edit these values to tune the game.
# ROOM_COUNT includes the entrance and the victory room; use at least 3.
const EXIT_LINK_SLOT := 6   # única puerta de enlace de la sala de salida
const EXIT_WIN_SLOT := 1    # puerta de victoria

const ROOM_COUNT := 8
const EXTRA_EDGES := 2
const ROOM_SIZE := Vector2(480, 270)
const ROOM_STEP := Vector2(700, 450)
const WORLD_ORIGIN := Vector2(4000, 0)

# Exploration and enemy density
const ENEMY_CHANCE := 0.6
const ENEMY_MIN_DISTANCE := 2
const ENEMY_MIN_PER_ROOM := 1
const ENEMY_MAX_PER_ROOM := 2
const ENEMY_SPAWN_CLEARANCE := 8.0
const ENEMY_MIN_SEPARATION := 24.0
const ENEMY_SIGHT_RADIUS := 110.0
const ENEMY_VISION_ANGLE_DEGREES := 90.0
const ENEMY_CHASE_SPEED := 40.0
const BOSS_ENGAGE_RADIUS := 56.0

# Player exploration movement and turn-based combat stats
const PLAYER_MOVE_SPEED := 75.0
const PLAYER_STATS := {
	"name": "Jugador",
	"max_hp": 60,
	"attack": 10,
	"speed": 10.0,
}
const ENEMY_STATS := {
	"Serpiente": {"name": "Serpiente", "hp": 45, "attack": 7, "speed": 9.0, "hits": 2},
	"rata": {"name": "Rata", "hp": 20, "attack": 5, "speed": 14.0, "hits": 3},
	"buho": {"name": "Buho", "hp": 70, "attack": 10, "speed": 5.0, "hits": 1},
	"jefe": {"name": "Jefe", "hp": 180, "attack": 18, "speed": 6.0, "hits": 2},
}

# Turn-based combat: action points, combo timing and parry windows (seconds)
const START_AP := 2
const MAX_AP := 6
const COMBO_KEY_TIME_LIMIT := 2.0
const STRIKE_START := 0.9
const STRIKE_GAP := 0.8
const PARRY_PERFECT_WINDOW := 0.12
const PARRY_GOOD_WINDOW := 0.25
const PARRY_COUNTER_DAMAGE := 4
const COMBAT_POWERS := {
	"corte": {"name": "Corte", "seq": ["down", "right"], "cost": 2, "kind": "single", "value": 16, "effect": "physical"},
	"llamarada": {"name": "Llamarada", "seq": ["up", "up", "right"], "cost": 3, "kind": "all", "value": 14, "effect": "fire"},
	"sanacion": {"name": "Sanación", "seq": ["down", "down", "up"], "cost": 3, "kind": "heal", "value": 20, "effect": "healing"},
	"tormenta": {"name": "Tormenta", "seq": ["left", "right", "left", "right"], "cost": 4, "kind": "single", "value": 30, "effect": "lightning"},
}

const WIN_POINTS := 3

static func validate() -> bool:
	if ROOM_COUNT < 3:
		push_error("GameConfig.ROOM_COUNT debe ser al menos 3.")
		return false
	if EXTRA_EDGES < 0:
		push_error("GameConfig.EXTRA_EDGES no puede ser negativo.")
		return false
	if ENEMY_CHANCE < 0.0 or ENEMY_CHANCE > 1.0:
		push_error("GameConfig.ENEMY_CHANCE debe estar entre 0.0 y 1.0.")
		return false
	if ENEMY_MIN_DISTANCE < 1:
		push_error("GameConfig.ENEMY_MIN_DISTANCE debe ser al menos 1.")
		return false
	if ENEMY_MIN_PER_ROOM < 1 or ENEMY_MAX_PER_ROOM < ENEMY_MIN_PER_ROOM:
		push_error("GameConfig debe tener un rango de enemigos válido por sala.")
		return false
	if ENEMY_SPAWN_CLEARANCE <= 0.0 or ENEMY_MIN_SEPARATION < 0.0:
		push_error("GameConfig debe usar distancias de aparición no negativas.")
		return false
	if ENEMY_SIGHT_RADIUS <= 0.0 or ENEMY_VISION_ANGLE_DEGREES <= 0.0 \
			or ENEMY_VISION_ANGLE_DEGREES > 360.0 or ENEMY_CHASE_SPEED <= 0.0:
		push_error("GameConfig tiene parámetros inválidos para la percepción enemiga.")
		return false
	if PLAYER_MOVE_SPEED <= 0.0 or not _has_valid_combat_stats(PLAYER_STATS):
		push_error("GameConfig tiene estadísticas inválidas para el jugador.")
		return false
	for enemy_type in ENEMY_STATS:
		if not _has_valid_combat_stats(ENEMY_STATS[enemy_type]):
			push_error("GameConfig tiene estadísticas inválidas para %s." % enemy_type)
			return false
	if START_AP < 0 or MAX_AP < START_AP or COMBO_KEY_TIME_LIMIT <= 0.0:
		push_error("GameConfig tiene parámetros inválidos para acciones o combos.")
		return false
	if STRIKE_START < 0.0 or STRIKE_GAP <= 0.0 \
			or PARRY_PERFECT_WINDOW < 0.0 \
			or PARRY_GOOD_WINDOW < PARRY_PERFECT_WINDOW:
		push_error("GameConfig debe tener ventanas de parry válidas.")
		return false
	return true

static func _has_valid_combat_stats(stats: Dictionary) -> bool:
	return int(stats.get("hp", stats.get("max_hp", 0))) > 0 \
			and int(stats.get("attack", 0)) > 0 \
			and float(stats.get("speed", 0.0)) > 0.0 \
			and int(stats.get("hits", 1)) > 0
