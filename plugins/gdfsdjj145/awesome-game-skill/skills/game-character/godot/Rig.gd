extends Node2D
## A single illustration with a planted base and an articulated vertical profile.
## There is one opaque texture throughout, including interrupted attacks.

const TIER := "free"
const SEGMENTS := 8
var mesh := Polygon2D.new()
var mesh_rest := PackedVector2Array()
var current_pose := "idle"
var _height: float


func configure(config: Dictionary, textures: Dictionary, flash: ShaderMaterial) -> void:
	var pose: Dictionary = config.poses.idle
	_height = config.height
	var pivot := Vector2(pose.anchor[0], pose.anchor[1])
	var uv := PackedVector2Array()
	var faces := []
	# The optional last strip is the part of the image below a custom anchor.
	var rows := SEGMENTS + (1 if pivot.y < pose.height else 0)
	for row in range(rows + 1):
		var y := pivot.y * row / float(SEGMENTS) if row <= SEGMENTS else float(pose.height)
		for x in [0, pose.width]:
			var point := Vector2(x, y)
			uv.append(point)
			mesh_rest.append((point - pivot) * (_height / pose.height))
		if row < rows:
			var i := row * 2
			faces.append(PackedInt32Array([i, i + 1, i + 3, i + 2]))
	mesh.texture = textures.idle
	mesh.material = flash
	mesh.uv = uv
	mesh.polygons = faces
	mesh.polygon = mesh_rest
	add_child(mesh)


func change_pose(_action: String, _immediate: bool) -> void:
	pass


func pulse(_kind: String) -> void:
	pass


func advance(_delta: float, _horizontal: float, _idle: bool,
		drive: float, press: float, twist: float) -> void:
	var points := mesh_rest.duplicate()
	for i in range(points.size()):
		var p := points[i]
		var u := clampf(-p.y / _height, 0.0, 1.0)
		var hips := smoothstep(0.06, 0.52, u)
		var chest := smoothstep(0.38, 0.78, u)
		# Shift weight through the hips. The head follows as a rigid mass.
		p.x += _height * drive * (0.47 * hips + 0.53 * chest)
		p.y += _height * press * (0.66 * hips + 0.34 * chest)
		p.y += twist * chest * points[i].x
		points[i] = p
	mesh.polygon = points
