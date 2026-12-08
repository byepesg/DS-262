class_name Enemy
extends CharacterBody2D

# Enemigo de sala.
#
# Comportamiento:
#   IDLE  -> quieto; si ve al jugador, alerta a TODOS los enemigos de su sala.
#   CHASE -> persigue al jugador hasta tocarlo (señal caught).
#   BOSS_STANDOFF -> observa al jugador y espera a que se acerque.
# Solo actúa mientras el jugador está en su sala (active = true).

signal caught(enemy: Enemy)

enum State { IDLE, CHASE, BOSS_STANDOFF }

@export var sight_radius: float = GameConfig.ENEMY_SIGHT_RADIUS
@export_range(10.0, 360.0, 1.0) var vision_angle_degrees: float = \
		GameConfig.ENEMY_VISION_ANGLE_DEGREES
@export var chase_speed: float = GameConfig.ENEMY_CHASE_SPEED

const BOSS_ENGAGE_RADIUS := GameConfig.BOSS_ENGAGE_RADIUS
# Capas de colisión
const LAYER_ENEMY := 16        # capa 5: el jugador no choca con enemigos
const MASK_WALLS := 1          # capa 1: paredes del TileMap
const MASK_DOORS := 4          # capa 3: pilares de las puertas
const MASK_PLAYER := 2         # capa 2: jugador
const BODY_RADIUS := 6.0
const WORLD_SPRITE_PX := 32.0


var room_id: int = 0
var home: Vector2 = Vector2.ZERO
var state: State = State.IDLE
var active: bool = false
var target: Node2D
var facing_direction: Vector2 = Vector2.RIGHT
var _spawn_direction: Vector2 = Vector2.RIGHT

@onready var sprite: AnimatedSprite2D = $AnimatedSprite
@onready var alert_mark: Node2D = $AlertMark
@onready var vision_cone: VisionCone = $VisionCone

var type: String = "buho"
var _alert_tween: Tween

func _ready() -> void:
	collision_layer = LAYER_ENEMY
	collision_mask = MASK_WALLS | MASK_DOORS
	z_index = 0
	$ContactArea.body_entered.connect(_on_body_entered)
	vision_cone.configure(sight_radius, vision_angle_degrees, facing_direction)
	_play_animation("idle")

# Llamar DESPUÉS de add_child
func setup(room: int, player: Node2D, pos: Vector2, enemy_type: String = "buho",
		direction: Vector2 = Vector2.RIGHT) -> void:
	room_id = room
	target = player
	home = pos
	type = enemy_type
	global_position = pos
	_spawn_direction = direction.normalized() if not direction.is_zero_approx() else Vector2.RIGHT
	facing_direction = _spawn_direction
	var stats: Dictionary = EnemyTypes.get_stats(type)
	if stats.has("sprite_frames"):
		sprite.sprite_frames = stats["sprite_frames"]
		_fit_sprite()
	_play_animation("idle")
	sprite.modulate = Color.WHITE
	vision_cone.configure(sight_radius, vision_angle_degrees, facing_direction)
	add_to_group("enemies_room_%d" % room_id)

func _fit_sprite() -> void:
	if sprite.sprite_frames == null:
		return
	var tex := sprite.sprite_frames.get_frame_texture("idle", 0)
	if tex != null:
		var s := WORLD_SPRITE_PX / float(tex.get_width())
		sprite.scale = Vector2(s, s)
		
func set_active(value: bool) -> void:
	active = value
	if not value:
		reset()

func begin_boss_standoff() -> void:
	if type != "jefe":
		return
	active = true
	state = State.BOSS_STANDOFF
	velocity = Vector2.ZERO
	_reset_alert_burst()
	vision_cone.visible = false
	var audio := get_node_or_null("/root/AudioManager")
	if audio != null:
		audio.play_sfx("boss_entrance", -6.0)
	_turn_boss_toward_target(0.0)
	_play_animation("idle")

func reset() -> void:
	state = State.IDLE
	velocity = Vector2.ZERO
	global_position = home
	facing_direction = _spawn_direction
	sprite.modulate = Color.WHITE
	sprite.rotation = 0.0
	_reset_alert_burst()
	vision_cone.visible = true
	vision_cone.configure(sight_radius, vision_angle_degrees, facing_direction)
	_play_animation("idle")

func _physics_process(delta: float) -> void:
	if not active or target == null:
		return
	match state:
		State.IDLE:
			if _can_see_player():
				# Avisa a todos los enemigos de la sala
				get_tree().call_group("enemies_room_%d" % room_id, "alert")
		State.CHASE:
			var dir := (target.global_position - global_position).normalized()
			if not dir.is_zero_approx():
				facing_direction = dir
			_play_animation("move")
			velocity = dir * chase_speed
			move_and_slide()
		State.BOSS_STANDOFF:
			_turn_boss_toward_target(delta)
			_play_animation("idle")
			if should_engage_boss(global_position.distance_to(target.global_position)):
				state = State.CHASE
				caught.emit(self)

static func should_engage_boss(distance: float) -> bool:
	return distance <= BOSS_ENGAGE_RADIUS

func _turn_boss_toward_target(delta: float) -> void:
	if target == null:
		return
	var direction := target.global_position - global_position
	if direction.is_zero_approx():
		return
	facing_direction = direction.normalized()
	# El arte base del jefe mira hacia arriba; rota solo el sprite para encararlo.
	var desired_rotation := facing_direction.angle() - Vector2.UP.angle()
	sprite.rotation = desired_rotation if delta <= 0.0 else lerp_angle(
			sprite.rotation, desired_rotation, minf(delta * 8.0, 1.0))

# Visión: dentro del cono y sin pared o puerta en medio
func _can_see_player() -> bool:
	var to_target := target.global_position - global_position
	if to_target.length() > sight_radius or to_target.is_zero_approx():
		return false
	var direction := to_target.normalized()
	var half_angle := deg_to_rad(vision_angle_degrees * 0.5)
	if facing_direction.normalized().dot(direction) < cos(half_angle):
		return false
	var query := PhysicsRayQueryParameters2D.create(
			global_position, target.global_position, MASK_WALLS | MASK_DOORS)
	var hit := get_world_2d().direct_space_state.intersect_ray(query)
	return hit.is_empty()

func alert() -> void:
	if state == State.CHASE:
		return
	state = State.CHASE
	var audio := get_node_or_null("/root/AudioManager")
	if audio != null:
		audio.play_sfx("enemy_alert", -8.0)
	if target != null:
		var direction := target.global_position - global_position
		if not direction.is_zero_approx():
			facing_direction = direction.normalized()
	vision_cone.visible = false
	_reset_alert_burst()
	alert_mark.visible = true
	alert_mark.scale = Vector2(0.55, 0.55)
	_alert_tween = create_tween()
	_alert_tween.tween_property(alert_mark, "scale", Vector2(1.18, 1.18), 0.1) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_alert_tween.parallel().tween_property(alert_mark, "modulate:a", 0.0, 0.16) \
			.set_delay(0.04).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_alert_tween.tween_callback(_finish_alert_burst)
	_play_animation("move")

func _reset_alert_burst() -> void:
	if _alert_tween != null and _alert_tween.is_running():
		_alert_tween.kill()
	_alert_tween = null
	alert_mark.visible = false
	alert_mark.scale = Vector2.ONE
	alert_mark.modulate = Color.WHITE

func _finish_alert_burst() -> void:
	alert_mark.visible = false
	alert_mark.scale = Vector2.ONE
	alert_mark.modulate = Color.WHITE
	_alert_tween = null

func _on_body_entered(body: Node2D) -> void:
	if active and body.is_in_group("player"):
		caught.emit(self)

func _play_animation(animation_name: String) -> void:
	if sprite.sprite_frames == null:
		return
	var selected_animation := animation_name
	if animation_name == "idle" or animation_name == "move":
		var direction := "right"
		if absf(facing_direction.x) >= absf(facing_direction.y):
			direction = "right" if facing_direction.x >= 0.0 else "left"
		else:
			direction = "down" if facing_direction.y >= 0.0 else "up"
		var directional_animation := "%s_%s" % [animation_name, direction]
		if sprite.sprite_frames.has_animation(directional_animation):
			selected_animation = directional_animation
	if not sprite.sprite_frames.has_animation(selected_animation):
		selected_animation = "idle"
	if sprite.sprite_frames.has_animation(selected_animation) and (
			sprite.animation != selected_animation or not sprite.is_playing()):
		sprite.play(selected_animation)
