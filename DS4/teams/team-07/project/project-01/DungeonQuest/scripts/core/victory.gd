extends Control

func _ready() -> void:
	$ExitButton.pressed.connect(_on_quit_pressed)	
	$MenuButton.pressed.connect(_on_menu_pressed)
	$ExitButton.mouse_entered.connect(_on_button_hover)
	$MenuButton.mouse_entered.connect(_on_button_hover)
	$ExitButton.pressed.connect(_on_exit_confirmed)
	$MenuButton.pressed.connect(_on_menu_confirmed)
	var audio := get_node_or_null("/root/AudioManager")
	if audio != null:
		audio.play_music("victory", 0.8, -12.0)

func _on_button_hover() -> void:
	_play_ui_sound("ui_hover", -16.0)

func _on_exit_confirmed() -> void:
	_play_ui_sound("ui_cancel", -10.0)

func _on_menu_confirmed() -> void:
	_play_ui_sound("ui_confirm", -8.0)

func _play_ui_sound(effect: String, volume_db: float) -> void:
	var audio := get_node_or_null("/root/AudioManager")
	if audio != null:
		audio.play_sfx(effect, volume_db)

func _on_quit_pressed() -> void:
	var tween := create_tween().set_parallel(true)
	tween.tween_property($FadeLayer/Fade, "modulate:a", 1.0, 0.35)
	await tween.finished
	await get_tree().create_timer(0.1).timeout
	
	get_tree().quit()
	
func _on_menu_pressed() -> void:
	var cargador = load("res://scenes/game/scene_controller.tscn").instantiate()
	cargador.proxima_escena = "res://scenes/ui/screens/start_menu.tscn"
	cargador.animate_from_current = true
	get_tree().root.add_child(cargador)
