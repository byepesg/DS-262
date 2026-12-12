class_name AudioVolumeConfig
extends Resource

@export_range(0.0, 100.0, 1.0) var music_volume_percent := 100.0
@export var sfx_volume_percent: Dictionary = {
	"ui_hover": 100.0,
	"ui_confirm": 100.0,
	"ui_cancel": 100.0,
	"scene_transition": 100.0,
	"combat_transition": 100.0,
	"player_step": 100.0,
	"player_hurt": 100.0,
	"player_heal": 100.0,
	"player_attack": 100.0,
	"door_open": 100.0,
	"enemy_alert": 100.0,
	"enemy_attack_rat": 100.0,
	"enemy_attack_snake": 100.0,
	"enemy_attack_owl": 100.0,
	"enemy_hurt": 100.0,
	"boss_entrance": 100.0,
	"boss_attack": 100.0,
	"boss_hurt": 100.0,
	"boss_defeat": 100.0,
	"parry_perfect": 100.0,
	"parry_good": 100.0,
	"parry_miss": 100.0,
	"combo_break": 100.0,
	"combat_victory": 100.0,
	"combat_defeat": 100.0,
	"skill_unlock": 100.0,
	"skill_locked": 100.0,
	"power_cast": 100.0,
}
