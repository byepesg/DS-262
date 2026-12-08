# Audio de DungeonQuest

Los efectos deben conservar sus rutas y nombres para que el juego los encuentre. Los archivos que todavía sean marcadores silenciosos usan **44.1 kHz, PCM 16-bit, mono**; reemplázalos manteniendo el mismo nombre.

## Instrucciones generales

- Formato recomendado: `.wav` PCM 16-bit mono para efectos y `.wav` o `.ogg` para música.
- Muestra: 44.1 kHz o 48 kHz.
- Mezcla: efectos con margen de aproximadamente 3 a 6 dB; música alrededor de −18 LUFS.
- No normalices cada efecto al máximo. Conserva diferencias naturales de importancia.
- Exporta sin clipping y deja al menos 100 ms de ausencia de sonido al inicio y al final de efectos cortos.
- Los efectos deben ser mono. La música puede ser estéreo.
- Las piezas musicales deben tener un inicio y un final sin clic. Para bucles, el primer y último fotograma deben enlazar suavemente.
- Los nombres de archivo no deben cambiar.

## Música

| Archivo | Duración objetivo | Loop | Volumen inicial | Estado |
|---|---:|---|---:|---|
| `music/menu.wav` | 16–32 s | Sí | −12 dB | Ambiente misterioso y acogedor |
| `music/exploration.wav` | 32–64 s | Sí | −12 dB | Exploración cautelosa con percusión tenue |
| `music/combat.wav` | 24–48 s | Sí | −10 dB | Ritmo urgente; suficiente espacio para efectos |
| `music/victory.wav` | 8–12 s | No | −12 dB | Resolución victoriosa corta |
| `music/defeat.wav` | 6–10 s | Sí o no | −12 dB | Tono grave y melancólico |

## Interfaz

| Archivo | Duración | Volumen relativo | Descripción |
|---|---:|---:|---|
| `sfx/ui/ui_hover.wav` | 0.05–0.15 s | −16 dB | Chasquido o tono muy breve |
| `sfx/ui/ui_confirm.wav` | 0.12–0.25 s | −8 dB | Confirmación clara y corta |
| `sfx/ui/ui_cancel.wav` | 0.12–0.25 s | −10 dB | Cierre o cancelación, tono descendente |

## Transiciones

| Archivo | Duración | Volumen relativo | Descripción |
|---|---:|---:|---|
| `sfx/world/scene_transition.wav` | 0.80–1.20 s | −10 dB | Barrido amplio para cambio de escenas, sin competir con música |
| `sfx/world/combat_transition.wav` | 1.20–2.00 s | −8 dB | Transición hacia el combate, más larga y envolvente |

## Jugador

| Archivo | Duración | Volumen relativo | Descripción |
|---|---:|---:|---|
| `sfx/player/player_step.wav` | 0.10–0.22 s | −10 dB | Paso seco; puede variar entre variantes |
| `sfx/player/player_hurt.wav` | 0.25–0.50 s | −4 dB | Impacto recibido sin grito excesivamente largo |
| `sfx/player/player_heal.wav` | 0.50–0.90 s | −5 dB | Brillo suave, curación mágica |
| `sfx/player/player_attack.wav` | 0.25–0.45 s | −4 dB | Corte físico corto y nítido |

## Mundo

| Archivo | Duración | Volumen relativo | Descripción |
|---|---:|---:|---|
| `sfx/world/door_open.wav` | 0.50–1.00 s | −8 dB | Giro o apertura de puerta medieval |
| `sfx/world/enemy_alert.wav` | 0.40–0.70 s | −8 dB | Señal breve de que el enemigo detectó al jugador |

## Enemigos

| Archivo | Duración | Volumen relativo | Descripción |
|---|---:|---:|---|
| `sfx/enemies/enemy_attack_rat.wav` | 0.35–0.60 s | −5 dB | Chillido rápido o mordida rasposa |
| `sfx/enemies/enemy_attack_snake.wav` | 0.50–0.80 s | −5 dB | Siseo corto y ataque reptil |
| `sfx/enemies/enemy_attack_owl.wav` | 0.55–0.90 s | −5 dB | Aleteo breve y graznido grave |
| `sfx/enemies/enemy_hurt.wav` | 0.15–0.35 s | −8 dB | Impacto breve al recibir daño |
| `sfx/enemies/boss_entrance.wav` | 0.70–1.00 s | −6 dB | Golpe grave y ceremonial al entrar el jefe en guardia |
| `sfx/enemies/boss_attack.wav` | 0.40–0.65 s | −4 dB | Ataque pesado y reconocible del jefe |
| `sfx/enemies/boss_hurt.wav` | 0.25–0.45 s | −5 dB | Impacto contundente al herir al jefe |
| `sfx/enemies/boss_defeat.wav` | 0.90–1.20 s | −5 dB | Caída o remate distintivo al derrotar al jefe |

## Combate

| Archivo | Duración | Volumen relativo | Descripción |
|---|---:|---:|---|
| `sfx/combat/parry_perfect.wav` | 0.40–0.70 s | −4 dB | Impacto brillante y cristalino |
| `sfx/combat/parry_good.wav` | 0.30–0.55 s | −5 dB | Bloqueo metálico menos brillante |
| `sfx/combat/parry_miss.wav` | 0.25–0.45 s | −5 dB | Golpe fallido o impacto doloroso |
| `sfx/combat/combo_break.wav` | 0.30–0.55 s | −6 dB | Error; tono corto descendente |
| `sfx/combat/combat_victory.wav` | 1.50–3.00 s | −4 dB | Resolución corta al ganar |
| `sfx/combat/combat_defeat.wav` | 1.50–3.00 s | −3 dB | Grave caída al perder |

## Árbol de habilidades

| Archivo | Duración | Volumen relativo | Descripción |
|---|---:|---:|---|
| `sfx/skills/skill_unlock.wav` | 0.70–1.20 s | −6 dB | Chime ascendente o chispa mágica |
| `sfx/skills/skill_locked.wav` | 0.25–0.45 s | −10 dB | Respuesta negativa breve |

## Reemplazo

1. Conserva el archivo `.wav` original como respaldo.
2. Reemplaza únicamente el marcador vacío con el mismo nombre.
3. Ejecuta Godot en modo headless y vuelve a importar.
4. Si cambias de `.wav` a `.ogg`, actualiza también `audio_manager.gd` y el catálogo de rutas.

## Comentarios de escucha

- El sonido de clic/confirmación (`sfx/ui/ui_confirm.wav`) no convence y necesita revisión.
- El sonido de ataque del jugador (`sfx/player/player_attack.wav`) tampoco convence y necesita revisión.
