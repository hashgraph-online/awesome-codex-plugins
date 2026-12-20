extends SceneTree
## Run after importing the project. This runner emits its marker only on success.
const Actor = preload("../Character.gd")
const Scene = preload("../Character.tscn")
const Stage = preload("../Preview.tscn")
var _checks := 0
var _errors := 0
var _contacts := 0
var _completed: Array[String] = []


func _initialize() -> void:
	create_timer(10.0).timeout.connect(func() -> void:
		printerr("Character verification timed out.")
		quit(1)
	)
	_run.call_deferred()


func _check(value: bool, label: String) -> void:
	_checks += 1
	if not value:
		_errors += 1
		printerr("FAIL ", label)


func _measure_anchor(actor: Actor) -> float:
	# Measure the transformed texture pivot, not the position of the actor node.
	var mesh := actor.rig.get("mesh") as Polygon2D
	if not mesh or not mesh.texture or mesh.polygon.size() < 18:
		return INF
	var pose: Dictionary = actor.config.poses[actor.rig.get("current_pose")]
	var anchor: Array = pose.anchor
	var uv := mesh.uv
	var points := mesh.polygon
	# The anchor is on a horizontal UV grid line, between two adjacent vertices.
	for i in range(points.size() - 1):
		if not is_equal_approx(uv[i].y, float(anchor[1])) or not is_equal_approx(uv[i + 1].y, uv[i].y):
			continue
		if uv[i].x <= anchor[0] and uv[i + 1].x >= anchor[0]:
			var x := inverse_lerp(uv[i].x, uv[i + 1].x, float(anchor[0]))
			var pivot := points[i].lerp(points[i + 1], x)
			return (actor.rig.transform * (mesh.transform * pivot)).length()
	return INF


func _run() -> void:
	await process_frame
	var host := CharacterBody2D.new()
	root.add_child(host)
	host.position = Vector2(80, 120)
	host.velocity = Vector2(20, -8)
	var collider := CollisionShape2D.new()
	collider.shape = RectangleShape2D.new()
	host.add_child(collider)
	var body := host.transform
	var bounds := collider.transform
	var actor := Scene.instantiate() as Actor
	host.add_child(actor)
	if not actor.rig:
		printerr("Could not initialize character.")
		quit(1)
		return
	actor.set_process(false)
	actor.contact.connect(func() -> void: _contacts += 1)
	actor.finished.connect(func(name: String) -> void: _completed.append(name))
	var is_pro: bool = actor.config.tier == "pro"
	var idle := actor.config.poses.idle as Dictionary
	var view := actor.rig.get("mesh") as Polygon2D
	var base_image := view.get("texture") as Texture2D
	_check(base_image != null and base_image.get_width() == int(idle.width), "Idle texture loaded")
	var rest := view.polygon.duplicate()
	actor.advance(float(actor.config.timing.breathMs) * 0.00025)
	if actor.config.motion.breath > 0:
		_check(view.polygon[0].distance_to(rest[0]) > 0.000001, "Breathing animates the visual")

	for hz in [30, 60, 120]:
		var dt: float = 1.0 / hz
		var timing: Dictionary = actor.config.timing
		actor.reset()
		actor.set_facing(-1)
		_check(actor.rig.transform.determinant() < 0.0, "Mirror left")
		actor.set_facing(1)
		_check(actor.rig.transform.determinant() > 0.0, "Mirror right")
		var before := _contacts
		var drift := _measure_anchor(actor)
		_check(actor.play("attack"), "Start attack")
		_check(not actor.play("attack"), "Reject duplicate attack")
		var swapped := false
		var ghost := false
		var phases := {}
		var at_contact := PackedVector2Array()
		var held := true
		var bent := false
		for frame in range(ceili(float(timing.attackMs) * hz / 1000.0) + 2):
			actor.advance(dt)
			drift = maxf(drift, _measure_anchor(actor))
			if (frame + 1) * dt * 1000.0 < timing.impactMs - 0.0001 and _contacts > before:
				_check(false, "Early contact")
				break
			if (frame + 1) * dt * 1000.0 >= timing.impactMs + 0.0001 and _contacts != before + 1:
				_check(false, "Expected one contact at impact")
				break
			phases[actor.rig.current_pose] = true
			# The impact drawing stays still through the hit pause, with no second silhouette.
			if actor.action == "attack" and actor.elapsed_ms >= timing.impactMs and actor.elapsed_ms <= lerpf(timing.impactMs, timing.attackMs, 0.12):
				if at_contact.is_empty():
					at_contact = view.polygon.duplicate()
				else:
					held = held and at_contact == view.polygon
			if is_pro:
				swapped = swapped or view.texture != base_image
				var previous := actor.rig.get("prev_mesh") as Polygon2D
				ghost = ghost or previous.visible or view.modulate.a != 1.0
				var original: PackedVector2Array = actor.rig.get("mesh_rest")
				bent = bent or view.polygon[0].distance_to(original[0]) > 0.001
		_check(_contacts == before + 1, "Exactly one contact")
		_check(actor.action == "idle" and view.get("texture") == base_image, "Recover with original pose")
		_check(_completed.back() == "attack", "Report attack completion")
		_check(held, "Impact silhouette is pinned during the hold")
		if is_pro:
			_check(not ghost and view.polygon.size() == 105, "Single opaque spring mesh")
			for key in ["windup", "attack", "recover"]:
				if actor.config.poses.has(key):
					_check(phases.has(key), "Visible pose: " + key)
			if actor.config.motion.elasticity > 0:
				_check(bent, "Spring deforms the textured grid")
			if actor.config.poses.has("attack"):
				_check(swapped, "Uses the supplied attack pose")

		_check(actor.play("attack"), "Restart after recover")
		actor.advance(0.5 * timing.impactMs * 0.001)
		_check(actor.play("hurt"), "Interrupt before contact")
		_check(not actor.play("attack"), "Block attack during hurt")
		if actor.config.poses.has("hurt"):
			_check(actor.rig.current_pose == "hurt", "Authored hurt posture")
		for frame in range(ceili(float(timing.hurtMs) * hz / 1000.0) + 2):
			actor.advance(dt)
			drift = maxf(drift, _measure_anchor(actor))
		_check(actor.action == "idle" and _contacts == before + 1, "Recover from hurt without phantom hit")
		_check(drift <= 0.05, "Foot anchor drift <= 0.05 px at %d Hz (actual %.5f)" % [hz, drift])
		print("  %d Hz · max anchor error %.5f px" % [hz, drift])
		_check(actor.play("death"), "Start death")
		actor.advance(timing.deathMs * 0.001 + dt)
		if actor.config.poses.has("death"):
			_check(actor.rig.current_pose == "death" and _measure_anchor(actor) <= 0.05, "Authored, grounded death")
		var count := _completed.size()
		actor.advance(3.0)
		_check(_completed.back() == "death" and count == _completed.size(), "Single death completion")
		_check(not actor.play("idle") and not actor.play("hurt") and not actor.play("attack"), "Death is latched")
		actor.reset()
		_check(actor.action == "idle" and actor.rig.modulate.a == 1.0, "Explicit reset revives")
		_check(actor.transform == Transform2D.IDENTITY and host.transform == body and collider.transform == bounds and host.velocity == Vector2(20, -8), "Gameplay root and collider unchanged")
	await _check_preview()
	print("Character checks: ", _checks - _errors, "/", _checks, " · ", actor.config.tier, " / ", actor.config.preset)
	host.free()
	if _errors == 0:
		print("GAME_CHARACTER_OK")
	quit(1 if _errors else 0)


func _check_preview() -> void:
	var arena := Stage.instantiate()
	root.add_child(arena)
	arena.set_process(false)
	var before := Engine.time_scale
	var t: Dictionary = arena.actor.config.timing
	var neutral: Transform2D = arena.target.transform
	_check(arena.target.texture != null and arena.target.texture.get_width() > 1, "Training post loaded")
	for name in ["swing", "impact", "hurt", "reset"]:
		var clip := arena._players[name].stream as AudioStreamWAV
		_check(clip and clip.get_length() > 0.0, "Decoded audio: " + name)
	arena.toggle_sound()
	arena.perform("attack")
	arena.advance(0.00055 * t.impactMs)
	_check(arena.target.transform == neutral and arena.hit_count == 0, "Windup has no hit")
	arena.advance(0.00045 * t.impactMs + 0.105)
	_check(arena.hit_count == 1 and arena.misses == 0, "In range: one target impact")
	_check(absf(arena.target.rotation) > 0.1 and arena.stage.scale.x > 1.0, "Target recoil and camera impulse")
	_check(not arena._players.impact.playing, "Mute prevents audio")
	arena.advance(1.2)
	_check(arena.target.transform == neutral and arena.stage.transform == Transform2D.IDENTITY, "Post and camera settle")
	arena.perform("reset")
	arena.toggle_sound()
	arena._move(-arena.actor.facing, 2.0 * arena._h)
	arena.perform("attack")
	arena.advance(t.impactMs * 0.001 + 0.04)
	_check(arena.hit_count == 0 and arena.misses == 1, "Out of reach: a miss")
	_check(arena.target.transform == neutral and arena.impact_age > 1.0 and arena.stage.transform == Transform2D.IDENTITY, "No phantom burst, recoil or camera shake")
	_check(not arena._players.impact.playing, "No impact sound on miss")
	arena.perform("reset")
	arena.perform("attack")
	arena.advance(0.0004 * t.impactMs)
	arena.perform("hurt")
	arena.advance(1.0)
	_check(arena.hit_count == 0 and arena.misses == 0, "Interrupted demo attack cancels strike")
	_check(Engine.time_scale == before, "No global clock mutation")
	arena.toggle_sound()
	if arena.actor.config.preset == "mage":
		_check_cast(arena)
	else:
		_check(not arena.actor.start_charge() and not arena.actor.charging, "Other presets stay immediate")
	# Allow the dummy audio driver to release queued WAV playbacks before quit.
	await create_timer(0.72).timeout
	arena.free()


func _key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = pressed
	root.push_input(event, true)


func _check_cast(arena: Node2D) -> void:
	var actor := arena.actor as Actor
	var full := actor.charge_ms * 0.001
	var cycle: float = actor.config.timing.attackMs * 0.001 + 0.05
	arena.perform("reset")
	arena.distance = arena.reach + 0.48 + 0.75 * actor.extra_reach
	arena.advance(0.01)
	var start := actor.position
	_key(KEY_J, true)
	_key(KEY_J, false)
	arena.advance(cycle)
	_check(arena.misses == 1 and arena.hit_count == 0, "Mage tap misses outside basic range")
	_key(KEY_SPACE, true)
	arena.advance(full * 0.5)
	_check(actor.charging and is_equal_approx(actor.charge, 0.5), "Use configured charge time")
	_key(KEY_J, true)
	_key(KEY_J, false)
	arena.advance(full + cycle)
	_check(actor.charging and actor.charge == 1.0 and arena.hit_count == 0 and arena.misses == 1, "Hold indefinitely, ignore unrelated release")
	_check(not arena._swing_sent, "Holding does not fire a swing cue")
	_check(actor.position == start and _measure_anchor(actor) <= 0.05, "Feet planted during charge")
	if actor.config.poses.has("windup"):
		_check(actor.rig.current_pose == "windup", "Hold windup until release")
	var point := actor.cast_point()
	actor.set_facing(-actor.facing)
	_check(actor.cast_point().is_equal_approx(Vector2(-point.x, point.y)), "Palm mirrors with mesh")
	actor.set_facing(-actor.facing)
	_key(KEY_SPACE, false)
	_check(not actor.charging and not actor.release(), "Release only once")
	arena.advance(0.0004 * actor.config.timing.impactMs)
	_check(arena.hit_count == 1 and arena.misses == 1, "Charged cast reaches the same target")
	_check(actor.position == start and _measure_anchor(actor) <= 0.05, "Cast without sliding")
	arena.advance(cycle)
	_check(actor.action == "idle" and actor.charge == 0.0 and arena.hit_count == 1, "Recover after a single charged hit")

	for interrupt in ["hurt", "death", "reset", "blur"]:
		arena.perform("reset")
		_key(KEY_J, true)
		arena.advance(full * 0.4)
		if interrupt == "blur":
			arena.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
		else:
			arena.perform(interrupt)
		_key(KEY_J, false)
		arena.advance(cycle + actor.config.timing.hurtMs * 0.001)
		_check(not actor.charging and actor.charge == 0.0 and arena.hit_count == 0 and arena.misses == 0, "Cancel charge on " + interrupt)
		_check(actor.action == ("death" if interrupt == "death" else "idle"), "State after " + interrupt)

	arena.perform("reset")
	var pointer := InputEventMouseButton.new()
	pointer.position = arena._buttons.attack.get_global_rect().get_center()
	pointer.button_index = MOUSE_BUTTON_LEFT
	pointer.pressed = true
	root.push_input(pointer, true)
	arena.advance(full + 0.05)
	_check(actor.charging and actor.charge == 1.0 and arena.hit_count == 0, "Button holds full charge")
	pointer.pressed = false
	root.push_input(pointer, true)
	arena.advance(cycle)
	_check(arena.hit_count == 1 and actor.action == "idle", "Button releases the cast")
