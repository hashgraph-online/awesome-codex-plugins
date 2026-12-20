extends SceneTree
## Render deterministic samples in Godot. Pass an empty directory after --.
const Stage = preload("../Preview.tscn")


func _initialize() -> void:
	if DisplayServer.get_name() == "headless" or OS.get_cmdline_user_args().size() != 1:
		printerr("Use a graphics display and --script res://tests/capture.gd -- /absolute/output/directory")
		quit(1)
		return
	create_timer(20.0).timeout.connect(func() -> void: quit(1))
	_capture.call_deferred()


func _capture() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	if not folder.is_absolute_path() or DirAccess.make_dir_recursive_absolute(folder) != OK:
		printerr("Expected a writable, absolute target directory.")
		quit(1)
		return
	await process_frame
	var arena := Stage.instantiate()
	root.add_child(arena)
	if not arena.actor.rig:
		quit(1)
		return
	arena.set_process(false)
	arena.toggle_sound()
	var t: Dictionary = arena.actor.config.timing
	var follow: float = t.attackMs - t.impactMs
	var samples := {
		"idle": ["idle", t.breathMs * 0.25],
		"windup": ["attack", t.impactMs * 0.60],
		"attack": ["attack", t.impactMs + minf(45.0, follow * 0.13)],
		"recovery": ["attack", t.impactMs + follow * 0.49],
		"miss": ["attack", t.impactMs + minf(45.0, follow * 0.13)],
		"hurt": ["hurt", t.hurtMs * 0.18],
		"death": ["death", t.deathMs + 1.0]
	}
	if arena.actor.config.preset == "mage":
		samples.charge = ["charge", arena.actor.charge_ms + t.impactMs]
		samples.release = ["charge", t.impactMs * 0.40 + minf(45.0, follow * 0.13)]
	for key in samples:
		var path := folder.path_join(key + ".png")
		if FileAccess.file_exists(path):
			printerr("Will not overwrite ", path)
			quit(1)
			return
		arena.perform("reset")
		if key == "miss":
			arena.distance = arena.reach + 0.90
		if samples[key][0] == "charge":
			arena.distance = arena.reach + 0.48 + 0.75 * arena.actor.extra_reach
			arena._begin_charge(KEY_J)
			if key == "release":
				arena.advance((arena.actor.charge_ms + t.impactMs) * 0.001)
				arena._end_charge(KEY_J)
		else:
			arena.perform(samples[key][0])
		arena.advance(samples[key][1] * 0.001)
		await process_frame
		# Occluded desktop windows can skip frame_post_draw indefinitely.
		RenderingServer.force_draw(false)
		var image := root.get_texture().get_image()
		if not image or image.is_empty() or image.save_png(path) != OK:
			printerr("Could not save ", path)
			quit(1)
			return
		print("Saved ", path)
	quit()
