extends Node

const TRACK_PATHS := {
	"menu": "res://assets/audio/music/menu.wav",
	"exploration": "res://assets/audio/music/exploration.wav",
	"combat": "res://assets/audio/music/combat.wav",
	"victory": "res://assets/audio/music/victory.wav",
	"defeat": "res://assets/audio/music/defeat.wav",
}
const LOOPING_TRACKS := ["menu", "exploration", "combat", "defeat"]
const MUSIC_VOLUME_DB := -3.0

var music_player: AudioStreamPlayer
var current_track: String = ""
var _streams: Dictionary = {}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	music_player = AudioStreamPlayer.new()
	music_player.name = "MusicPlayer"
	music_player.bus = "Music"
	music_player.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(music_player)

func play_music(track: String) -> void:
	if not TRACK_PATHS.has(track):
		push_warning("Música desconocida: " + track)
		return

	var stream := _load_track(track)
	if stream == null:
		return

	current_track = track
	if music_player.stream == stream and music_player.playing:
		music_player.volume_db = MUSIC_VOLUME_DB
		return

	music_player.stop()
	music_player.stream = stream
	music_player.volume_db = MUSIC_VOLUME_DB
	music_player.play()

func _load_track(track: String) -> AudioStreamWAV:
	if _streams.has(track):
		return _streams[track]

	var path: String = TRACK_PATHS[track]
	if not ResourceLoader.exists(path):
		push_error("No se encontró la pista de música: " + path)
		return null

	var stream := load(path) as AudioStreamWAV
	if stream == null or stream.get_length() <= 0.0:
		push_error("No se pudo cargar la pista de música: " + path)
		return null

	if track in LOOPING_TRACKS:
		stream.loop_begin = 0
		stream.loop_end = roundi(stream.get_length() * stream.mix_rate)
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	else:
		stream.loop_mode = AudioStreamWAV.LOOP_DISABLED
	_streams[track] = stream
	return stream
