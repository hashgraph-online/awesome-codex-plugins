extends Node2D
## A standalone sparring stage. Character.tscn owns no combat rules or input.
const Actor = preload("Character.gd")
const TARGET = preload("assets/target.png")
const SOUND := {
	"swing": preload("sfx/swing.wav"), "impact": preload("sfx/impact.wav"),
	"hurt": preload("sfx/hurt.wav"), "reset": preload("sfx/reset.wav")
}
const FLOOR_Y := 484.0
const COLOR := {
	"paper": Color("ffca7b"), "slime": Color("b5f778"),
	"wuxia": Color("ffca62"), "knight": Color("a0ddff"), "mage": Color("e5adff")
}
const GOLD := Color("ffc15d")
const INK := Color("0e1625")
const PALE := Color("dce6f6")

@onready var actor: Actor = $Stage/Actor
@onready var target: Sprite2D = $Stage/Target
@onready var stage: Node2D = $Stage
@onready var ground: Node2D = $Stage/Ground
@onready var fx: Node2D = $Stage/FX

var muted := false
var distance := 0.0
var reach := 0.0
var hit_count := 0
var misses := 0
var impact_age := 10.0
var hurt_age := 10.0
var _h := 0.0
var _target_height := 0.90
var _side := 1
var _epoch := 0.0
var _accent := Color.WHITE
var _focus := Vector2.ZERO
var _target_home := Vector2.ZERO
var _player_home := Vector2.ZERO
var _swing_sent := false
var _mage := false
var _charge_key := -1
var _buttons: Dictionary
var _players := {}
var _font := ThemeDB.fallback_font


func _ready() -> void:
	if not actor.rig:
		push_error("Unable to start preview. Check character.json and asset imports.")
		set_process(false)
		return
	# Drive both actors from one clock, including deterministic capture and replay.
	actor.set_process(false)
	_side = int(actor.config.facing)
	_mage = actor.config.preset == "mage"
	_accent = COLOR.get(actor.config.preset, GOLD)
	var strike: Dictionary = actor.config.poses.get("attack", actor.config.poses.idle)
	reach = clampf((strike.width - strike.anchor[0]) * strike.get("scale", 1.0) / strike.height, 0.2, 1.25)
	_h = clampf(actor.config.height * 1.18, 200.0, 329.0)
	for frame in actor.config.poses.values():
		_h = minf(_h, 515.0 * frame.height / (frame.width * frame.get("scale", 1.0)))
		# Leave room behind the feet for the full silhouette even at maximum retreat.
		var rear: float = frame.anchor[0] * frame.get("scale", 1.0) / frame.height
		_h = minf(_h, 488.0 / (0.5 * reach + 0.685 + rear))
	_h = minf(_h, 704.0 / (reach + 1.27))
	actor.scale = Vector2.ONE * (_h / actor.config.height)
	target.texture = TARGET
	target.centered = false
	target.offset = Vector2(-TARGET.get_width() * 0.5, -TARGET.get_height())
	_target_height = _fit_target(strike)
	target.scale = Vector2(_side, 1.0) * (_target_height * _h / TARGET.get_height())
	target.material = ShaderMaterial.new()
	target.material.shader = Shader.new()
	target.material.shader.code = Actor.FLASH
	actor.contact.connect(_on_contact)
	ground.draw.connect(_draw_ground)
	fx.draw.connect(_draw_fx)
	for key in SOUND:
		var voice := AudioStreamPlayer.new()
		voice.stream = SOUND[key]
		voice.volume_db = -6.0
		add_child(voice)
		_players[key] = voice
	_buttons = {
		"left": _button("◀   A",  28, 78, _move.bind(-1.0, 13.0)),
		"right": _button("D   ▶", 114, 78, _move.bind(1.0, 13.0)),
		"attack": _button("J    Hold to cast" if _mage else "J    Attack", 211, 207,
				Callable() if _mage else perform.bind("attack"), true),
		"hurt": _button("K    Hurt", 428, 151, perform.bind("hurt")),
		"death": _button("L    Death", 589, 151, perform.bind("death")),
		"reset": _button("R    Reset", 759, 140, perform.bind("reset")),
		"sound": _button("Sound", 909, 87, toggle_sound),
	}
	if _mage:
		_buttons.attack.button_down.connect(_begin_charge.bind(0))
		_buttons.attack.button_up.connect(_end_charge.bind(0))
	_buttons.sound.tooltip_text = "Toggle stage sound (M)"
	_reset()


func _fit_target(strike: Dictionary) -> float:
	if _mage:
		var palm_height: float = (strike.anchor[1] / strike.height - actor.cast_contact.y) * strike.get("scale", 1.0)
		return clampf(palm_height / 0.54, 0.84, 1.12)
	# Only an authored strike identifies a hand. A neutral pose might end in a foot.
	if not actor.config.poses.has("attack"):
		return 0.94
	var path: String = get_script().resource_path.get_base_dir().path_join(strike.file)
	var image := (load(path) as Texture2D).get_image()
	var edge := image.get_width() - maxi(1, roundi(0.036 * image.get_width()))
	var ys: Array[int] = []
	for y in range(image.get_height()):
		for x in range(edge, image.get_width()):
			if image.get_pixel(x, y).a > 0.42:
				ys.append(y)
				break
	if ys.is_empty():
		return 0.94
	var contact_y: float = (strike.anchor[1] - ys[ys.size() / 2]) * strike.get("scale", 1.0) / strike.height
	# Adjust for the forward posture at contact. The painted target is 54% above its pivot.
	return clampf((contact_y - 0.047) / 0.54, 0.68, 1.01)


func _button(label: String, x: int, w: int, handler: Callable, primary := false) -> Button:
	var button := Button.new()
	button.text = label
	button.position = Vector2(x, 562)
	button.size = Vector2(w, 51)
	button.focus_mode = Control.FOCUS_NONE
	button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	button.add_theme_font_size_override("font_size", 16)
	button.add_theme_color_override("font_color", INK if primary else PALE)
	button.add_theme_color_override("font_hover_color", INK if primary else _accent)
	button.add_theme_color_override("font_pressed_color", INK if primary else _accent)
	for key in ["normal", "pressed", "hover", "disabled"]:
		var box := StyleBoxFlat.new()
		box.bg_color = Color("1b2739") if key != "hover" else Color("293854")
		box.set_corner_radius_all(8)
		box.set_border_width_all(1)
		box.border_color = _accent if key == "hover" or key == "pressed" else Color("35445e")
		if primary and key != "disabled":
			box.bg_color = _accent.lightened(0.2) if key == "hover" else _accent
			box.border_color = _accent
		button.add_theme_stylebox_override(key, box)
	if handler.is_valid():
		button.pressed.connect(handler)
	add_child(button)
	return button


func _begin_charge(source: int) -> void:
	if actor.start_charge():
		_charge_key = source
		_swing_sent = false


func _end_charge(source: int) -> void:
	if source == _charge_key:
		_charge_key = -1
		actor.release()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_WM_WINDOW_FOCUS_OUT]:
		if is_instance_valid(actor) and actor.charging:
			_charge_key = -1
			actor.play("idle")


func _unhandled_key_input(event: InputEvent) -> void:
	if not actor.rig or not event is InputEventKey or event.echo:
		return
	if not event.pressed:
		if event.keycode in [KEY_J, KEY_SPACE]:
			_end_charge(event.keycode)
		return
	match event.keycode:
		KEY_J, KEY_SPACE:
			if _mage:
				_begin_charge(event.keycode)
			else:
				perform("attack")
		KEY_K: perform("hurt")
		KEY_L: perform("death")
		KEY_R: perform("reset")
		KEY_M: toggle_sound()


func toggle_sound() -> void:
	muted = not muted
	if muted:
		for voice in _players.values():
			voice.stop()
	_buttons.sound.text = "Muted" if muted else "Sound"


func _sound(name: String) -> void:
	if not muted:
		_players[name].play()


func perform(next: String) -> void:
	if next == "reset":
		_reset()
		_sound("reset")
		return
	if not actor.play(next):
		return
	_charge_key = -1
	if next == "attack":
		_swing_sent = false
	else:
		hurt_age = 0.0
		_sound("hurt")


func _move(axis: float, travel: float) -> void:
	if actor.action == "idle" and axis != 0.0:
		distance = clampf(distance - axis * _side * travel / _h, reach + 0.27, reach + 0.95)


func _range_limit() -> float:
	return reach + 0.48 + actor.charge * actor.extra_reach


func _bullseye() -> Vector2:
	# Local to Stage. Follow the painted ring as the post recoils.
	return target.transform * Vector2(-0.18 * TARGET.get_width(), -0.54 * TARGET.get_height())


func _spell_target(palm: Vector2) -> Vector2:
	var aim := _bullseye()
	if distance <= _range_limit():
		return aim
	# Shorten along the same ray. Never fire backwards on a near miss.
	var target_width := TARGET.get_width() * absf(target.scale.x) / _h
	var stop := minf(distance - target_width * 0.5 - 0.07, _range_limit() - 0.23)
	var remaining := stop * _h - _side * (palm.x - _player_home.x)
	return palm.lerp(aim, clampf(remaining / maxf(0.01, _side * (aim.x - palm.x)), 0.0, 1.0))


func _on_contact() -> void:
	# A contact marker is not a guaranteed hit. Check facing and reach at impact.
	if actor.facing != _side or distance > _range_limit():
		misses += 1
		return
	hit_count += 1
	impact_age = 0.0
	_focus = _bullseye() if _mage else _target_home + Vector2(-0.125 * _side, -0.54) * _h * _target_height
	_sound("impact")


func _reset() -> void:
	for voice in _players.values():
		voice.stop()
	actor.reset()
	_charge_key = -1
	hit_count = 0
	misses = 0
	impact_age = 10.0
	hurt_age = 10.0
	distance = reach + 0.38
	_target_home = Vector2(512 + _side * (0.5 * distance + 0.075) * _h, FLOOR_Y)
	_place()
	_refresh()


func _process(delta: float) -> void:
	var left: bool = Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT) or _buttons.left.button_pressed
	var right: bool = Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT) or _buttons.right.button_pressed
	actor.set_moving(left != right)
	_move(float(right) - float(left), 0.88 * _h * delta)
	advance(delta)


func advance(delta: float) -> void:
	var n := clampi(ceili(delta * 120.0), 1, 240)
	var dt := delta / n
	for i in range(n):
		_epoch += dt
		impact_age += dt
		hurt_age += dt
		if actor.action == "attack" and not actor.charging and not _swing_sent and actor.elapsed_ms + 1000 * dt >= actor.config.timing.impactMs * 0.64:
			_swing_sent = true
			_sound("swing")
		actor.advance(dt)
		_place()
	_refresh()


func _place() -> void:
	var timing: Dictionary = actor.config.timing
	_player_home = _target_home - Vector2(_side * distance * _h, 0.0)
	var step := 0.0
	if actor.action == "attack" and not _mage:
		var lead: float = actor.elapsed_ms / timing.impactMs
		var tail: float = (actor.elapsed_ms - timing.impactMs) / (timing.attackMs - timing.impactMs)
		var surge := smoothstep(0.64, 0.99, lead) - smoothstep(0.15, 0.82, tail)
		var max_step := distance - reach - 0.108 * _target_height if distance <= _range_limit() else 0.09
		# With one drawing the lead hand sits behind the boot. Close that small gap.
		if not actor.config.poses.has("attack"):
			max_step += 0.044
		step = surge * (max_step - maxf(actor.drive, 0.0) * 0.83)
		step -= 0.027 * (smoothstep(0.0, 0.60, lead) - smoothstep(0.60, 0.94, lead))
	elif actor.action == "hurt":
		var t := actor.elapsed_ms / actor.duration_ms
		step = -0.105 * (smoothstep(0.0, 0.16, t) - smoothstep(0.20, 1.0, t))
	actor.position = _player_home + Vector2(_side * step * _h, 0.0)

	# A fast catch, brief hold, and damped return to the post's rest point.
	var t := impact_age
	var heavy: bool = actor.config.preset == "knight"
	var catch := 0.055 if heavy else 0.035
	var rebound := maxf(0.0, t - catch - 0.052)
	var impulse := (0.12 * smoothstep(0.0, catch, t) + 0.88 * smoothstep(catch, catch + 0.052, t))
	impulse *= exp(-8.8 * rebound) * cos(21 * rebound)
	if t > 0.75:
		impulse = 0.0
	target.rotation = _side * (0.26 if heavy else 0.19) * impulse
	var base_lift := absf(sin(target.rotation)) * 0.17 * _h * _target_height
	target.position = _target_home + Vector2(_side * 0.038 * _h * impulse, -base_lift)
	target.material.set_shader_parameter("amount", 0.94 * (1.0 - smoothstep(0.020, 0.095, t)))

	# Camera effects are confined to this demo's canvas, never Engine.time_scale.
	var age := minf(impact_age, hurt_age)
	var strength := 1.0 - smoothstep(0.025, 0.24, age)
	var kick := Vector2(sin(92 * age + 1.0), sin(145 * age)) * Vector2(7.5, 4.0)
	var center := _focus if t <= hurt_age else actor.position - Vector2(0.0, _h * 0.55)
	stage.scale = Vector2.ONE * (1.0 + 0.035 * strength)
	stage.position = center * (Vector2.ONE - stage.scale) + kick * strength


func _refresh() -> void:
	_buttons.attack.disabled = actor.action != "idle" and not actor.charging
	_buttons.hurt.disabled = actor.action == "death"
	_buttons.death.disabled = actor.action == "death"
	_buttons.left.disabled = actor.action != "idle"
	_buttons.right.disabled = actor.action != "idle"
	ground.queue_redraw()
	fx.queue_redraw()
	queue_redraw()


func _shadow(at: Vector2, radius: float) -> void:
	ground.draw_set_transform(at, 0, Vector2(1.0, 0.117))
	for i in range(5):
		ground.draw_circle(Vector2.ZERO, radius * (1.0 + i * 0.13), Color(0.065, 0.017, 0.04, 0.20))
	ground.draw_set_transform(Vector2.ZERO)


func _draw_ground() -> void:
	var idle: Dictionary = actor.config.poses.idle
	var radius := clampf(0.37 * idle.width / idle.height, 0.18, 0.42)
	_shadow(actor.position, radius * _h)
	_shadow(_target_home, 0.205 * _h)
	for i in range(18):
		var x := fmod(i * 287.0 + 18.0 * _epoch, 1090.0) - 32.0
		var y := 470.0 - fmod(i * 113.0 + 27.0 * _epoch, 381.0)
		var tint := Color(GOLD, 0.50 + 0.39 * sin(i + _epoch * 2.1))
		ground.draw_line(Vector2(x, y), Vector2(x + 2, y - 4), tint, 1.9, true)
	# The dust follows the planting foot instead of the camera.
	if actor.action == "attack" and not _mage:
		var a: float = actor.elapsed_ms / actor.config.timing.impactMs
		var u := clampf((a - 0.65) / 1.75, 0.0, 1.0)
		if u > 0.0 and u < 1.0:
			for i in range(10):
				var p := _player_home + Vector2(-_side * (0.22 + u * (0.16 + i * 0.042)), -sin(PI * u) * (0.02 + 0.017 * (i % 4))) * _h
				ground.draw_circle(p, 2 + (i % 4) * 3.7 * u, Color(1, 0.75, 0.48, 0.36 * (1.0 - u)))


func _spark(at: Vector2, ray: Vector2, half_width: float, tint: Color) -> void:
	# Near expiry, avoid triangulating subpixel shards with coincident vertices.
	if half_width < 0.22 or ray.length_squared() < 0.5 or tint.a < 0.01:
		return
	var normal := ray.orthogonal().normalized() * half_width
	fx.draw_colored_polygon(PackedVector2Array([at - normal, at + ray, at + normal, at - ray * 0.24]), tint)


func _draw_impact(center: Vector2, age: float, color: Color, power: float) -> void:
	var u := clampf(age / 0.36, 0.0, 1.0)
	var intensity := 1.0 - smoothstep(0.05, 0.39, u)
	var r := power * _h
	var core := Color("fffae1")
	if intensity > 0.0:
		# Narrow directional strike and a short bright core, then independent shards.
		for i in range(6):
			fx.draw_circle(center, (0.07 + 0.028 * i) * r, Color(color, 0.085 * intensity))
		for i in range(12):
			var ray := Vector2.from_angle(-0.31 + i * TAU / 12 + sin(i * 17.0) * 0.09)
			var length := (0.32 if i % 3 == 0 else 0.105 + 0.083 * sin(i * 5.2)) * r * intensity
			_spark(center, ray * length, 0.031 * intensity * r, Color(color, intensity))
			_spark(center, ray * length * 0.85, 0.018 * intensity * r, Color(core, intensity))
		fx.draw_circle(center, 0.052 * intensity * r, core)
	for i in range(25):
		var dir := Vector2.from_angle(i * 2.4 + 0.5)
		var radius := 0.15 + (i % 7) * 0.067
		var travel := dir * radius * (1.0 - (1.0 - u) * (1.0 - u))
		var velocity := dir * 0.12 * radius + Vector2(0.0, u * u * 0.093)
		var loc := center + (travel + Vector2(0.0, u * u * 0.28)) * r
		var tint := core if i % 3 == 0 else color
		_spark(loc, velocity * r * (1.0 - u), (1.0 - u) * (1.7 + i % 3), Color(tint, 1.0 - u))
	var wave := (0.11 + 0.31 * sqrt(u)) * r
	for i in range(4):
		var angle := i * 1.57 + 0.36
		fx.draw_arc(center, wave, angle, angle + 0.97, 16, Color(core, (1.0 - u) * 0.90), (1.0 - u) * 4.0, true)


func _draw_cast() -> void:
	var lead: float = actor.elapsed_ms / actor.config.timing.impactMs
	var tail: float = (actor.elapsed_ms - actor.config.timing.impactMs) / (actor.duration_ms - actor.config.timing.impactMs)
	if tail >= 0.33:
		return
	var palm := actor.transform * actor.cast_point()
	var intensity := smoothstep(0.0, 0.45, lead) * (1.0 - smoothstep(0.07, 0.33, tail))
	var radius := _h * (0.031 + actor.charge * 0.032 + sin(_epoch * 10.0) * 0.003)
	var white := Color("fffaf6", intensity)
	var purple := Color("bd66ff", intensity)
	var gold := Color(GOLD, intensity)
	if lead < 0.72:
		var ring := _h * 0.094
		for j in range(3):
			var a := _epoch * (2.1 if j != 1 else -2.1) + j * TAU / 3.0
			fx.draw_arc(palm, ring + 0.02 * j * _h, a, a + 2.7, 36, Color(_accent, intensity * 0.8), 1.5, true)
			var spark := Vector2.from_angle(a)
			_spark(palm + spark * ring, spark * 6.0, 2.0, gold)
		if actor.charging:
			fx.draw_arc(palm, ring, -PI / 2, -PI / 2 + TAU * actor.charge, 64, gold if actor.charge >= 1.0 else white, 2.2, true)
		for j in range(14):
			var angle := j * 2.4 - _epoch * 1.7
			var r := 0.15 - 0.085 * fmod(_epoch * 1.4 + j * 0.17, 1.0)
			fx.draw_circle(palm + _h * r * Vector2.from_angle(angle), 1.25, gold if j % 3 == 0 else white)
	else:
		# Only the spell travels. A miss dissipates in front of the target.
		var head := palm.lerp(_spell_target(palm), smoothstep(0.72, 1.0, lead))
		var normal := (head - palm).orthogonal()
		var beam := _h * intensity * (0.023 + actor.charge * 0.018)
		for j in range(4):
			fx.draw_line(palm, head, Color(purple, 0.24 * intensity), beam * (1.0 + j * 0.70), true)
		for j in [-1, 1]:
			var strand := PackedVector2Array()
			for i in range(17):
				var t := i / 16.0
				var wave := sin(t * TAU + _epoch * 12.0) * sin(PI * t)
				strand.append(palm.lerp(head, t) + normal * (0.16 * wave * j))
			fx.draw_polyline(strand, gold if j == 1 else white, maxf(1.0, beam * 0.17), true)
		fx.draw_line(palm, head, white, maxf(1.0, beam * 0.42), true)
		fx.draw_circle(head, radius * 0.42, white)
	for j in range(7):
		fx.draw_circle(palm, radius * (0.56 + j * 0.32), Color(purple, 0.17 * intensity))
	fx.draw_circle(palm, radius * 0.75, Color("ffbeff", 0.64 * intensity))
	fx.draw_circle(palm, radius * 0.47, white)
	for i in range(4):
		_spark(palm, Vector2.from_angle(i * PI / 2 + 0.22) * radius * 1.34, radius * 0.21, white)


func _draw_fx() -> void:
	if _mage and actor.action == "attack":
		_draw_cast()
	if impact_age < 0.36:
		_draw_impact(_focus, impact_age, _accent, 1.0 if actor.config.tier == "pro" else 0.78)
	if hurt_age < 0.31:
		_draw_impact(actor.position + Vector2(0.15 * _side, -0.53) * _h, hurt_age, Color("ff6455"), 0.69)
	if actor.action == "attack" and not _mage:
		var phase: float = actor.elapsed_ms / actor.config.timing.impactMs
		if phase >= 0.70 and phase < 1.52:
			var p := clampf((phase - 0.70) / 0.82, 0.0, 1.0)
			var center := _player_home + _h * Vector2(_side * (reach + 0.14), -0.54 * _target_height)
			for i in range(7):
				var y := (i - 3) * 0.038
				var pos := center + Vector2((0.11 * sin(PI * i / 6.0) - 0.12 * (1.0 - p)) * _side, y) * _h
				var ray := Vector2(-_side * _h * (0.14 + 0.04 * (i % 4)), _h * y * 0.22)
				_spark(pos, ray, 2.0 * (1.0 - p), Color(_accent, 0.64 * (1.0 - p)))


func _draw() -> void:
	if not actor or not actor.rig:
		return
	draw_rect(Rect2(0, 0, 1024, 67), INK)
	draw_rect(Rect2(32, 20, 6, 26), _accent)
	draw_rect(Rect2(42, 20, 6, 17), _accent)
	draw_rect(Rect2(52, 20, 6, 9), _accent)
	draw_string(_font, Vector2(75, 41), "GameSkill", HORIZONTAL_ALIGNMENT_LEFT, -1, 21)
	draw_line(Vector2(192, 23), Vector2(192, 45), Color("40506b"), 1)
	draw_string(_font, Vector2(216, 40), str(actor.config.name).capitalize(), HORIZONTAL_ALIGNMENT_LEFT, 192 if _mage else 415, 19, PALE)
	if _mage:
		var hint := "Hold J or Space   /   %.1fs full charge" % (actor.charge_ms * 0.001)
		draw_string(_font, Vector2(430, 40), hint, HORIZONTAL_ALIGNMENT_LEFT, 347, 15, PALE)
	var badge := "%s   /   %s" % [actor.config.tier.to_upper(), actor.config.preset.capitalize()]
	draw_string(_font, Vector2(650, 40), badge, HORIZONTAL_ALIGNMENT_RIGHT, 341, 17, _accent)
	draw_rect(Rect2(0, 517, 1024, 123), INK)
	draw_rect(Rect2(0, 517, 1024, 1), Color("40435a"))
	var status := "In reach" if distance <= _range_limit() else "Out of reach"
	if actor.charging:
		status += "  " + str(floori(actor.charge * 100)) + "%"
	elif actor.action == "death":
		status = "Press R to reset"
	elif impact_age < 0.30:
		status = "Impact"
	var tint := _accent if distance <= _range_limit() else Color("f6867a")
	draw_circle(Vector2(34, 540), 4.0, tint)
	draw_string(_font, Vector2(47, 546), status, HORIZONTAL_ALIGNMENT_LEFT, 156, 15, tint)
	draw_string(_font, Vector2(211, 546), "HOLD" if actor.charging else actor.action.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, 101, 16, PALE)
	draw_rect(Rect2(296, 537, 520, 4), Color("35415d"))
	var progress := actor.charge if actor.charging else actor.elapsed_ms / actor.duration_ms
	draw_rect(Rect2(296, 537, 520 * progress, 4), _accent)
	if actor.action == "attack" and not actor.charging:
		var px: float = 296.0 + 520 * actor.config.timing.impactMs / actor.duration_ms
		draw_rect(Rect2(px, 533, 2, 12), Color.WHITE)
	draw_string(_font, Vector2(834, 546), "Hits    %02d" % hit_count, HORIZONTAL_ALIGNMENT_RIGHT, 158, 16, PALE)
