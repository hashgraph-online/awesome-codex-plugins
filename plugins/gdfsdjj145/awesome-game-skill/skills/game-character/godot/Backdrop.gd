extends Node2D
const ARENA = preload("arena.jpg")


func _draw() -> void:
	# Frame the stone floor at y=474 and allow enough overscan for the hit impulse.
	var width := 1130.0
	var height := width * ARENA.get_height() / ARENA.get_width()
	draw_texture_rect(ARENA, Rect2((1024 - width) * 0.5, 474 - height * 0.85, width, height), false)
	for step in range(16):
		var alpha := 0.68 * pow(1.0 - step / 16.0, 2)
		draw_rect(Rect2(-30, 512 - step * 3, 1100, 4), Color(0.07, 0.05, 0.09, alpha))
