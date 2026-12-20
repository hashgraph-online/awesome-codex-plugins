extends Node2D
## Instance Character.tscn under your actor at its foot point.
## Visual effects only. Your controller owns movement, damage and collisions.

signal contact
signal finished(action: String)

const Rig = preload("Rig.gd")
const FLASH := """
shader_type canvas_item;
uniform float amount = 0.0;
uniform float fade = 0.0;
void fragment() {
	COLOR.rgb = mix(COLOR.rgb, vec3(1.0, 0.95, 0.83), amount);
	if (fade > 0.0) {
		vec2 cell = floor(UV * vec2(72.0, 95.0));
		float grit = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.54);
		float edge = UV.y + grit * 0.14 - fade * 1.15;
		COLOR.rgb = mix(vec3(1.0, 0.57, 0.18), COLOR.rgb, smoothstep(0.0, 0.07, edge));
		COLOR.a *= smoothstep(-0.01, 0.02, edge);
	}
}
"""

var config: Dictionary
var rig: Rig
var action := "idle"
var facing := 1
var elapsed_ms := 0.0
var duration_ms := 0.0
# The preview may step the root visually by this amount. Host positions never change here.
var drive := 0.0
var press := 0.0
var charging := false
var charge := 0.0
var charge_ms := 1200.0
var extra_reach := 0.30
var cast_origin := Vector2(0.72, 0.32)
var cast_contact := Vector2(0.94, 0.35)
var _sent := false
var _speed := 0.0
var _stride := 0.0
var _moving := false
var _flash := ShaderMaterial.new()


func _ready() -> void:
	var folder: String = get_script().resource_path.get_base_dir()
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("character.json")))
	if not data is Dictionary or data.get("schema") != "gameskill.character.v1" or data.get("tier") != Rig.TIER:
		push_error("Expected gameskill.character.v1 (" + Rig.TIER + ") beside Character.gd.")
		return
	config = data
	if config.preset == "mage":
		var spell: Dictionary = config.get("cast", {})
		charge_ms = clampf(spell.get("chargeMs", charge_ms), 300.0, 4000.0)
		extra_reach = clampf(spell.get("extraReach", extra_reach), 0.1, 0.4)
		cast_origin = _read_uv(spell.get("origin"), cast_origin)
		cast_contact = _read_uv(spell.get("contact"), cast_contact)
	var textures := {}
	for key in config.poses:
		var pose: Dictionary = config.poses[key]
		var path: String = folder.path_join(pose.file)
		if not ResourceLoader.exists(path, "Texture2D"):
			push_error("Missing texture. Import this Godot project first: " + path)
			return
		var texture := load(path) as Texture2D
		if not texture or texture.get_width() != int(pose.width) or texture.get_height() != int(pose.height):
			push_error("Image size mismatch. Rebuild the character for " + path)
			return
		textures[key] = texture
	if not textures.has("idle"):
		push_error("Missing idle pose.")
		return

	_flash.shader = Shader.new()
	_flash.shader.code = FLASH
	rig = Rig.new()
	add_child(rig)
	rig.configure(config, textures, _flash)
	reset()


func _read_uv(value: Variant, fallback: Vector2) -> Vector2:
	if value is Array and value.size() == 2 and typeof(value[0]) in [TYPE_INT, TYPE_FLOAT] and typeof(value[1]) in [TYPE_INT, TYPE_FLOAT]:
		return Vector2(value[0], value[1]).clamp(Vector2.ZERO, Vector2.ONE)
	return fallback


## Position in the character's local space, including spring motion and facing.
## Sample the rendered mesh rather than attaching effects to a fixed body height.
func cast_point() -> Vector2:
	var pose: Dictionary = config.poses[rig.current_pose]
	var uv := cast_contact if elapsed_ms >= config.timing.impactMs * 0.72 else cast_origin
	var sample := uv * Vector2(pose.width, pose.height)
	var mesh := rig.mesh as Polygon2D
	var verts := mesh.polygon
	var tex := mesh.uv
	for tri in mesh.polygons:
		var a: int = tri[0]
		var b: int = tri[1]
		var c: int = tri[2]
		var e1 := tex[b] - tex[a]
		var e2 := tex[c] - tex[a]
		var area := e1.cross(e2)
		if is_zero_approx(area):
			continue
		var u := (sample - tex[a]).cross(e2) / area
		var v := e1.cross(sample - tex[a]) / area
		if u >= -0.00001 and v >= -0.00001 and u + v <= 1.00001:
			var local := verts[a] + u * (verts[b] - verts[a]) + v * (verts[c] - verts[a])
			return rig.transform * (mesh.transform * local)
	var pivot := Vector2(pose.anchor[0], pose.anchor[1])
	return rig.transform * ((sample - pivot) * config.height * pose.get("scale", 1.0) / pose.height)


func reset() -> void:
	if not rig:
		return
	action = "idle"
	charging = false
	charge = 0.0
	facing = int(config.facing)
	elapsed_ms = 0.0
	duration_ms = float(config.timing.breathMs)
	_sent = false
	_speed = 0.0
	_stride = 0.0
	_moving = false
	rig.change_pose("idle", true)
	_update_visual(0.0)


func set_facing(direction: int) -> void:
	if rig and direction != 0 and signi(direction) != facing:
		facing = signi(direction)
		_update_visual(0.0)


func set_moving(active: bool) -> void:
	_moving = active


func play(next: String) -> bool:
	if not rig or action == "death" or next not in ["idle", "attack", "hurt", "death"]:
		return false
	if next == "attack" and action != "idle":
		return false
	action = next
	charging = false
	charge = 0.0
	elapsed_ms = 0.0
	duration_ms = float(config.timing["breathMs" if next == "idle" else next + "Ms"])
	_sent = false
	match action:
		"attack": rig.pulse("windup")
		"hurt": rig.pulse("hit" if config.preset == "knight" else "hit_heavy")
		"death": rig.pulse("land")
	_update_visual(0.0)
	return true


## Use these for mage press/release input. play("attack") remains a one-shot.
func start_charge() -> bool:
	if not rig or config.preset != "mage" or not play("attack"):
		return false
	charging = true
	return true


func release() -> bool:
	if not charging:
		return false
	charging = false
	return true


func _process(delta: float) -> void:
	advance(delta)


func advance(delta: float) -> void:
	if not rig or delta <= 0.0 or (action == "death" and elapsed_ms >= duration_ms):
		return
	# Fixed upper step prevents skipping a pose or a marker on slow frames.
	var steps := clampi(ceili(delta * 120.0), 1, 240)
	for i in range(steps):
		if action == "death" and elapsed_ms >= duration_ms:
			break
		_tick(delta / steps)


func _tick(delta: float) -> void:
	elapsed_ms += delta * 1000.0
	if charging:
		charge = minf(1.0, charge + delta * 1000.0 / charge_ms)
		if is_equal_approx(charge, 1.0):
			charge = 1.0
		# The windup can be held indefinitely, even when the meter is full.
		elapsed_ms = minf(elapsed_ms, config.timing.impactMs * 0.60)
	var target_speed := 1.0 if _moving and action == "idle" else 0.0
	_speed = lerpf(_speed, target_speed, 1.0 - exp(-22.0 * delta))
	_stride += _speed * delta * 15.0
	if action == "idle":
		elapsed_ms = fmod(elapsed_ms, duration_ms)
	elif action == "attack" and not _sent and elapsed_ms + 0.000001 >= config.timing.impactMs:
		_sent = true
		rig.pulse("lunge")
		_update_visual(delta)
		contact.emit()
		return
	if action != "idle" and elapsed_ms + 0.000001 >= duration_ms:
		var completed := action
		if completed == "death":
			elapsed_ms = duration_ms
		else:
			charge = 0.0
			action = "idle"
			elapsed_ms = 0.0
			duration_ms = config.timing.breathMs
		_update_visual(delta)
		finished.emit(completed)
	else:
		_update_visual(delta)


func _update_visual(delta: float) -> void:
	var motion: Dictionary = config.motion
	var impact: float = config.timing.impactMs
	var progress := clampf(elapsed_ms / duration_ms, 0.0, 1.0)
	var twist := 0.0
	var opacity := 1.0
	var dissolve := 0.0
	var drop := 0.0
	var pose := "idle"
	var flash := 0.0
	var hold := false
	drive = 0.0
	press = 0.0
	match action:
		"idle":
			var inhale := sin(progress * TAU)
			press = -inhale * motion.breath * 0.62 + _speed * 0.032 * absf(sin(_stride))
			drive = sin(progress * TAU + 0.52) * motion.breath * 0.18 + _speed * 0.044
			twist = 0.006 * inhale
		"attack":
			var lead := elapsed_ms / impact
			var tail := (elapsed_ms - impact) / (duration_ms - impact)
			var heavy: bool = config.preset == "knight"
			var magic: bool = config.preset == "mage"
			var load_end := 0.78 if heavy else (0.74 if magic else 0.62)
			var brake := 0.18 if heavy else (0.12 if magic else 0.16)
			var crouch := smoothstep(0.0, 0.6, lead) - smoothstep(load_end, 1.0, lead)
			var extend := smoothstep(load_end, 1.0, lead) - smoothstep(brake, brake + 0.47, tail)
			var settle := smoothstep(0.28, 0.48, tail) - smoothstep(0.48, 0.94, tail)
			var keyed: bool = config.poses.has("attack")
			hold = _sent and tail <= brake
			if lead < 0.72:
				pose = "windup"
			elif tail < 0.35 or elapsed_ms - impact <= 1000.0 / 30.0:
				pose = "attack"
			elif tail < 0.76:
				pose = "recover" if config.poses.has("recover") else "idle"
			drive = motion.lunge * ((0.22 if keyed else 0.58) * extend - 0.23 * crouch - 0.08 * settle)
			var sink := 0.074 if heavy else (-0.026 if magic else 0.052)
			press = sink * crouch + (0.035 if heavy else 0.020) * extend + 0.038 * settle
			twist = -0.049 * crouch + 0.022 * extend - 0.019 * settle
		"hurt":
			pose = "hurt"
			var recoil := smoothstep(0.0, 0.19, progress) - smoothstep(0.26, 0.86, progress)
			var settle := smoothstep(0.50, 0.78, progress) - smoothstep(0.78, 1.0, progress)
			drive = motion.recoil * (-0.84 * recoil + 0.11 * settle)
			press = 0.046 * recoil + 0.034 * settle
			twist = 0.105 * recoil
			flash = 0.9 * (1.0 - smoothstep(0.02, 0.21, progress))
		"death":
			var fall := smoothstep(0.16, 0.66, progress)
			var blow := smoothstep(0.0, 0.11, progress) - smoothstep(0.15, 0.35, progress)
			drive = -0.11 * blow
			twist = 0.085 * blow
			if config.poses.has("death") and progress >= 0.34:
				pose = "death"
				drop = 0.14 * (1.0 - smoothstep(0.34, 0.50, progress))
				drop += 0.023 * sin(PI * clampf((progress - 0.50) / 0.18, 0.0, 1.0))
				press = 0.11 * (smoothstep(0.34, 0.53, progress) - smoothstep(0.53, 0.84, progress))
			else:
				pose = "hurt" if progress < 0.34 else "idle"
				press = (0.16 if config.preset == "slime" else 0.09) * fall
				dissolve = smoothstep(0.26, 1.0, progress) * 0.94
				opacity = 1.0 - 0.66 * fall
			flash = 0.7 * blow

	# Mirror at the foot point. The rig distributes posture over the hips and
	# shoulders. Never rotate or skew the whole silhouette around an ankle.
	rig.transform = Transform2D(Vector2(facing, 0), Vector2(0, 1), Vector2(0, -drop * config.height))
	rig.modulate.a = opacity
	_flash.set_shader_parameter("amount", flash)
	_flash.set_shader_parameter("fade", dissolve)
	rig.change_pose(pose, false)
	rig.advance(0.0 if hold else delta, global_position.x, action == "idle", drive, press, twist)
