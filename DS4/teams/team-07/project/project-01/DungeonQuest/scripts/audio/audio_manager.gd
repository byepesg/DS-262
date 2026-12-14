extends Node

const SFX_PATHS := {
	"ui_hover": "res://assets/audio/sfx/ui/ui_hover.wav",
	"ui_confirm": "res://assets/audio/sfx/ui/ui_confirm.wav",
	"target_select": "res://assets/audio/sfx/ui/target_select.wav",
	"ui_cancel": "res://assets/audio/sfx/ui/ui_cancel.wav",
	"scene_transition": "res://assets/audio/sfx/world/scene_transition.wav",
	"combat_transition": "res://assets/audio/sfx/world/combat_transition.wav",
	"player_step": "res://assets/audio/sfx/player/player_step.wav",
	"player_hurt": "res://assets/audio/sfx/player/player_hurt.wav",
	"player_heal": "res://assets/audio/sfx/player/player_heal.wav",
	"player_attack": "res://assets/audio/sfx/player/player_attack.wav",
	"door_open": "res://assets/audio/sfx/world/door_open.wav",
	"help_hint": "res://assets/audio/sfx/world/help_hint.wav",
	"enemy_alert": "res://assets/audio/sfx/world/enemy_alert.wav",
	"enemy_attack_rat": "res://assets/audio/sfx/enemies/enemy_attack_rat.wav",
	"enemy_attack_snake": "res://assets/audio/sfx/enemies/enemy_attack_snake.wav",
	"enemy_attack_owl": "res://assets/audio/sfx/enemies/enemy_attack_owl.wav",
	"enemy_hurt": "res://assets/audio/sfx/enemies/enemy_hurt.wav",
	"boss_entrance": "res://assets/audio/sfx/enemies/boss_entrance.wav",
	"boss_attack": "res://assets/audio/sfx/enemies/boss_attack.wav",
	"boss_hurt": "res://assets/audio/sfx/enemies/boss_hurt.wav",
	"boss_defeat": "res://assets/audio/sfx/enemies/boss_defeat.wav",
	"parry_perfect": "res://assets/audio/sfx/combat/parry_perfect.wav",
	"parry_good": "res://assets/audio/sfx/combat/parry_good.wav",
	"parry_miss": "res://assets/audio/sfx/combat/parry_miss.wav",
	"combo_break": "res://assets/audio/sfx/combat/combo_break.wav",
	"combat_victory": "res://assets/audio/sfx/combat/combat_victory.wav",
	"combat_defeat": "res://assets/audio/sfx/combat/combat_defeat.wav",
	"skill_unlock": "res://assets/audio/sfx/skills/skill_unlock.wav",
	"skill_locked": "res://assets/audio/sfx/skills/skill_locked.wav",
	"power_cast": "res://assets/audio/sfx/skills/power_cast.wav",
}

const MIN_BUS_VOLUME_DB := -80.0
const VOLUME_CONFIG: AudioVolumeConfig = preload(
		"res://resources/audio/audio_volume_config.tres")

var sfx_players: Array[AudioStreamPlayer] = []
var _streams: Dictionary = {}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ensure_bus("SFX")
	_ensure_bus("UI")
	_ensure_bus("Music")
	_apply_bus_volume("Music", VOLUME_CONFIG.music_volume_percent)

	for i in 12:
		var player := AudioStreamPlayer.new()
		player.name = "SFXPlayer%d" % i
		player.bus = "SFX"
		player.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(player)
		sfx_players.append(player)

func _ensure_bus(bus_name: String) -> void:
	if AudioServer.get_bus_index(bus_name) >= 0:
		return
	AudioServer.add_bus()
	var index := AudioServer.get_bus_count() - 1
	AudioServer.set_bus_name(index, bus_name)
	AudioServer.set_bus_send(index, "Master")

func _apply_bus_volume(bus_name: String, percent: float) -> void:
	var index := AudioServer.get_bus_index(bus_name)
	if index < 0:
		push_error("No existe el bus de audio: " + bus_name)
		return
	var linear_volume := clampf(percent, 0.0, 100.0) / 100.0
	var volume_db := MIN_BUS_VOLUME_DB if linear_volume <= 0.0 \
			else linear_to_db(linear_volume)
	AudioServer.set_bus_volume_db(index, volume_db)

func get_sfx_volume_db(effect: String, base_volume_db: float = 0.0) -> float:
	var percent := clampf(float(VOLUME_CONFIG.sfx_volume_percent.get(effect, 100.0)),
			0.0, 200.0)
	if percent <= 0.0:
		return MIN_BUS_VOLUME_DB
	return base_volume_db + linear_to_db(percent / 100.0)

func _get_stream(path: String) -> AudioStream:
	if _streams.has(path):
		return _streams[path]
	if not ResourceLoader.exists(path):
		push_warning("Audio no encontrado: " + path)
		return null
	var stream := load(path) as AudioStream
	if stream is AudioStreamWAV:
		stream.loop_mode = AudioStreamWAV.LOOP_DISABLED
	_streams[path] = stream
	return stream

func play_sfx(effect: String, volume_db: float = 0.0, pitch_scale: float = 1.0) -> void:
	if not SFX_PATHS.has(effect):
		push_warning("Efecto desconocido: " + effect)
		return
	var stream := _get_stream(SFX_PATHS[effect])
	if stream == null:
		return
	for player in sfx_players:
		if not player.playing:
			player.stream = stream
			player.volume_db = get_sfx_volume_db(effect, volume_db)
			player.pitch_scale = pitch_scale
			player.play()
			return

func set_master_volume_db(volume_db: float) -> void:
	var index := AudioServer.get_bus_index("Master")
	AudioServer.set_bus_volume_db(index, volume_db)

