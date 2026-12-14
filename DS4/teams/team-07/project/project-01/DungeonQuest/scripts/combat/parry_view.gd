class_name ParryView
extends Control

const RING_RADIUS := 28.0
const RING_INNER_RADIUS := 3.0
const PERFECT_ZONE_OUTER_RADIUS := 10.0
const PERFECT_ZONE_INNER_RADIUS := 5.0
const RING_SEGMENTS := 32
const TARGET_CENTER_Y_OFFSET := -25.0
const PARRY_FONT := preload("res://assets/fonts/alagard.ttf")
const SHIELD_TEXTURE := preload("res://assets/sprites/characters/parry.png")
const SHIELD_SPARK_OFFSETS := [
	Vector2(-24.0, -22.0),
	Vector2(22.0, -23.0),
	Vector2(26.0, 9.0),
	Vector2(-20.0, 23.0),
]
const SHIELD_SPARK_DIRECTIONS := [
	Vector2(-1.0, -1.0),
	Vector2(1.0, -1.0),
	Vector2(1.0, 0.5),
	Vector2(-0.7, 1.0),
]
const READY_COLOR := Color("d69445")
const PERFECT_COLOR := Color("f0db94")
const MISS_COLOR := Color("a64c4c")
const KEY_FILL := Color("b9783e")
const KEY_TEXT := Color("190f1c")
const SHIELD_SIZE := Vector2(64.0, 64.0)

var active: bool = false
var head_time: float = -1.0
var now: float = 0.0
var lead: float = 0.8
var perfect: float = 0.12
var good: float = 0.25
var _result_text: String = ""
var _result_color: Color = Color.WHITE
var _result_alpha: float = 0.0
var _shield_visible: bool = false
var _shield_alpha: float = 0.0
var _shield_scale: float = 1.0
var _shield_offset := Vector2.ZERO
var _spark_alpha: float = 0.0
var _spark_travel: float = 0.0
var shield_position := Vector2(30.0, 90.0)
var _result_tween: Tween
var _shield_tween: Tween

func _draw() -> void:
	var center := Vector2(size.x / 2.0, size.y / 2.0 + TARGET_CENTER_Y_OFFSET)
	_draw_target(center)
	if active and head_time >= 0.0:
		_draw_incoming_marker(center)
	if _shield_visible and _shield_alpha > 0.01:
		var shield_center := shield_position + _shield_offset
		if _spark_alpha > 0.01:
			_draw_shield_sparks(shield_center)
		_draw_shield(shield_center)
	if _result_alpha > 0.01:
		_draw_result_label(center)

func _process(_delta: float) -> void:
	if (_result_tween != null and _result_tween.is_running()) \
			or (_shield_tween != null and _shield_tween.is_running()):
		queue_redraw()

func has_feedback() -> bool:
	return _result_alpha > 0.01 or _shield_alpha > 0.01

func _draw_target(center: Vector2) -> void:
	var ready := active and head_time >= 0.0 \
			and absf(head_time - now) <= perfect
	draw_arc(center, RING_RADIUS, 0.0, TAU, RING_SEGMENTS,
			Color("100b16"), 4.0, false)
	draw_arc(center, RING_RADIUS, 0.0, TAU, RING_SEGMENTS,
			Color("896344"), 2.0, false)
	draw_arc(center, PERFECT_ZONE_OUTER_RADIUS, 0.0, TAU, RING_SEGMENTS,
			Color(PERFECT_COLOR, 0.9 if ready else 0.55), 2.0, false)
	draw_arc(center, PERFECT_ZONE_INNER_RADIUS, 0.0, TAU, RING_SEGMENTS,
			Color(PERFECT_COLOR, 0.9 if ready else 0.55), 2.0, false)
	draw_rect(Rect2(center - Vector2.ONE * 1.5, Vector2(3.0, 3.0)),
			PERFECT_COLOR if ready else Color("896344"), true)

	var key_rect := Rect2(center + Vector2(-21.0, 35.0), Vector2(42.0, 14.0))
	draw_rect(key_rect.grow(2.0), Color("100b16"), true)
	draw_rect(key_rect, KEY_FILL, true)
	draw_rect(key_rect, Color("f0c979"), false, 1.0)
	draw_string(PARRY_FONT, Vector2(key_rect.position.x, key_rect.position.y + 10.0),
			"SPACE", HORIZONTAL_ALIGNMENT_CENTER, key_rect.size.x, 8, KEY_TEXT)

func _draw_incoming_marker(center: Vector2) -> void:
	var remaining := head_time - now
	var marker_color := READY_COLOR
	if absf(remaining) <= perfect:
		marker_color = PERFECT_COLOR
	var radius := _ring_radius(remaining)
	draw_arc(center, radius, 0.0, TAU, RING_SEGMENTS,
			Color("100b16"), 4.0, false)
	draw_arc(center, radius, 0.0, TAU, RING_SEGMENTS, marker_color, 2.0, false)

func _ring_radius(remaining: float) -> float:
	if perfect <= 0.0:
		if remaining > 0.0:
			var before_impact := clampf(remaining / maxf(lead, 0.001), 0.0, 1.0)
			return lerpf(PERFECT_ZONE_OUTER_RADIUS, RING_RADIUS, before_impact)
		var after_impact := clampf(-remaining / maxf(good, 0.001), 0.0, 1.0)
		return lerpf(PERFECT_ZONE_INNER_RADIUS, RING_INNER_RADIUS, after_impact)
	if remaining > perfect:
		var before_perfect := clampf(
				(remaining - perfect) / maxf(lead - perfect, 0.001), 0.0, 1.0)
		return lerpf(PERFECT_ZONE_OUTER_RADIUS, RING_RADIUS, before_perfect)
	if remaining >= -perfect:
		var perfect_progress := clampf(
				(perfect - remaining) / (perfect * 2.0), 0.0, 1.0)
		return lerpf(PERFECT_ZONE_OUTER_RADIUS, PERFECT_ZONE_INNER_RADIUS,
				perfect_progress)
	var after_perfect := clampf(
			(-remaining - perfect) / maxf(good - perfect, 0.001), 0.0, 1.0)
	return lerpf(PERFECT_ZONE_INNER_RADIUS, RING_INNER_RADIUS, after_perfect)

func _draw_shield(center: Vector2) -> void:
	var shield_rect := Rect2(-SHIELD_SIZE / 2.0, SHIELD_SIZE)
	draw_set_transform(center, 0.0, Vector2.ONE * _shield_scale)
	var shadow_rect := Rect2(shield_rect.position + Vector2(1.0, 1.0),
			shield_rect.size)
	draw_texture_rect(SHIELD_TEXTURE, shadow_rect, false,
			Color(0.04, 0.02, 0.06, _shield_alpha * 0.75))
	draw_texture_rect(SHIELD_TEXTURE, shield_rect, false,
			Color(1.0, 1.0, 1.0, _shield_alpha))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

func _draw_shield_sparks(center: Vector2) -> void:
	for index in SHIELD_SPARK_OFFSETS.size():
		var spark_position: Vector2 = center + SHIELD_SPARK_OFFSETS[index] \
				+ SHIELD_SPARK_DIRECTIONS[index] * _spark_travel
		var spark_color := Color("d7f0f3") if index % 2 == 0 else Color("75bde6")
		draw_rect(Rect2(spark_position, Vector2(3.0, 3.0)),
				Color(spark_color, _spark_alpha), true)

func _draw_result_label(center: Vector2) -> void:
	var label_rect := Rect2(center + Vector2(-39.0, -38.0), Vector2(78.0, 15.0))
	draw_rect(label_rect.grow(2.0), Color("100b16", _result_alpha), true)
	draw_rect(label_rect, Color("211622", _result_alpha), true)
	draw_rect(label_rect, Color(_result_color, _result_alpha), false, 1.0)
	draw_string(PARRY_FONT, Vector2(label_rect.position.x, label_rect.position.y + 11.0),
			_result_text, HORIZONTAL_ALIGNMENT_CENTER, label_rect.size.x, 11,
			Color("100b16", _result_alpha))
	draw_string(PARRY_FONT, Vector2(label_rect.position.x, label_rect.position.y + 10.0),
			_result_text, HORIZONTAL_ALIGNMENT_CENTER, label_rect.size.x, 11,
			Color(_result_color, _result_alpha))

func show_result(grade: String) -> void:
	visible = true
	if _shield_tween != null and _shield_tween.is_running():
		_shield_tween.kill()
	_shield_alpha = 0.0
	_shield_scale = 1.0
	_shield_offset = Vector2.ZERO
	_spark_alpha = 0.0
	_spark_travel = 0.0
	_shield_visible = grade != "miss"
	match grade:
		"perfect":
			_result_text = "¡PERFECTO!"
			_result_color = PERFECT_COLOR
		"good":
			_result_text = "¡BLOQUEO!"
			_result_color = READY_COLOR
		_:
			_result_text = "FALLO"
			_result_color = MISS_COLOR

	if _result_tween != null and _result_tween.is_running():
		_result_tween.kill()
	_result_alpha = 1.0
	_result_tween = create_tween()
	_result_tween.tween_property(self, "_result_alpha", 0.0, 0.36).set_delay(1.0)
	if _shield_visible:
		_animate_shield(grade)
	queue_redraw()

func _animate_shield(grade: String) -> void:
	var starting_scale := 0.72 if grade == "perfect" else 0.82
	var impact_scale := 1.18 if grade == "perfect" else 1.08
	var starting_offset := Vector2(-13.0, 7.0)
	_shield_alpha = 1.0
	_shield_scale = starting_scale
	_shield_offset = starting_offset
	_spark_alpha = 1.0
	_spark_travel = 0.0

	_shield_tween = create_tween()
	_shield_tween.set_parallel(true)
	_shield_tween.tween_property(self, "_shield_scale", impact_scale, 0.12) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_shield_tween.tween_property(self, "_shield_offset", Vector2(1.0, -1.0), 0.12) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_shield_tween.tween_property(self, "_spark_alpha", 0.0, 0.24)
	_shield_tween.tween_property(self, "_spark_travel", 8.0, 0.24)
	_shield_tween.set_parallel(false)
	_shield_tween.tween_property(self, "_shield_scale", 1.0, 0.10) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_shield_tween.tween_property(self, "_shield_offset", Vector2.ZERO, 0.10) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_shield_tween.tween_interval(0.65)
	_shield_tween.set_parallel(true)
	_shield_tween.tween_property(self, "_shield_alpha", 0.0, 0.36)
	_shield_tween.tween_property(self, "_shield_scale", 0.92, 0.36)
	_shield_tween.finished.connect(_on_shield_animation_finished)

func _on_shield_animation_finished() -> void:
	_shield_visible = false
