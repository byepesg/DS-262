class_name PlayerActor
extends CharacterBody2D

@onready var animated_sprite: AnimatedSprite2D = $AnimatedSprite

const WALK_CONTACT_FRAMES := [0, 2]

var speed: float = GameConfig.PLAYER_MOVE_SPEED
var last_direction = "down"
var can_move: bool = true

func _ready() -> void:
	print("Player layer = ", collision_layer, " mask = ", collision_mask)
	animated_sprite.frame_changed.connect(_on_walk_frame_changed)

func _physics_process(_delta: float) -> void:
	if not can_move:
		return
	get_input()
	move_and_slide()

func get_input():
	var input_direction = Input.get_vector("left", "right", "up", "down")
	velocity = input_direction * speed

	if input_direction == Vector2.ZERO:
		update_animation('idle')
		return

	if abs(input_direction.x) > abs(input_direction.y):
		last_direction = 'right' if input_direction.x > 0 else 'left'
	else:
		last_direction = 'down' if input_direction.y > 0 else 'up'

	update_animation('move')

func update_animation(state):
	animated_sprite.play(state + '_' + last_direction)

func play_walk(dir: Vector2) -> void:
	if abs(dir.x) > abs(dir.y):
		last_direction = 'right' if dir.x > 0 else 'left'
	else:
		last_direction = 'down' if dir.y > 0 else 'up'
	update_animation('move')

func _on_walk_frame_changed() -> void:
	if not should_play_step(animated_sprite.animation, animated_sprite.frame,
			can_move and not get_real_velocity().is_zero_approx()):
		return
	var audio := get_node_or_null("/root/AudioManager")
	if audio != null:
		audio.play_sfx("player_step", -10.0, randf_range(0.98, 1.02))

static func should_play_step(animation_name: StringName, frame: int,
		is_moving: bool) -> bool:
	return is_moving and String(animation_name).begins_with("move_") \
			and frame in WALK_CONTACT_FRAMES
