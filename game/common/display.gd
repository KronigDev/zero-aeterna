class_name Display
extends RefCounted
## Brings the settings for window and picture into effect.

const HEIGHT := 1080.0


static func apply(node: Node) -> void:
	var window := node.get_window()
	if DisplayServer.get_name() == "headless":
		return
	var full := Settings.on("fullscreen")
	var wanted := Window.MODE_FULLSCREEN if full else Window.MODE_MAXIMIZED
	if full != (window.mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]):
		window.mode = wanted
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if Settings.on("vsync") else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = int(Settings.value("fps_limit"))
	fit(window)
	if not window.size_changed.is_connected(fit.bind(window)):
		window.size_changed.connect(fit.bind(window))
	var smoothing := int(Settings.value("antialiasing"))
	window.screen_space_aa = (Viewport.SCREEN_SPACE_AA_FXAA if Sharpness.saves() else Viewport.SCREEN_SPACE_AA_SMAA) if smoothing == 1 else Viewport.SCREEN_SPACE_AA_DISABLED
	window.msaa_3d = {2: Viewport.MSAA_2X, 3: Viewport.MSAA_4X}.get(smoothing, Viewport.MSAA_DISABLED)
	# FSR 1 is nearly free. FSR 2 takes longer on small cards than it saves.
	var share := Settings.number("resolution")
	window.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR
	window.fsr_sharpness = 0.35
	window.scaling_3d_scale = share if share > 0.0 else Sharpness.now
	var sizes := [1024, 2048, 3072, 4096]
	var shadows := int(Settings.value("shadows"))
	if shadows > 0:
		RenderingServer.directional_shadow_atlas_set_size(sizes[clampi(shadows, 0, 3)], true)
		RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_HARD, RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM][clampi(shadows, 0, 3)])
	for name: String in ["Music", "Sounds", "Voices", "Ambience", "Interface"]:
		var bus := AudioServer.get_bus_index(name)
		if bus >= 0:
			AudioServer.set_bus_volume_linear(bus, Settings.number({"Interface": "interface_sounds"}.get(name, name.to_lower())))
	AudioServer.set_bus_volume_linear(0, Settings.number("volume"))
	for environment: WorldEnvironment in node.get_tree().root.find_children("*", "WorldEnvironment", true, false):
		environment.environment.glow_enabled = glows()
		environment.environment.adjustment_enabled = true
		# Some maps are brighter or darker than others, see `World`.
		environment.environment.adjustment_brightness = Settings.number("brightness") * float(environment.environment.get_meta("brightness", 1.0))
	for sun: DirectionalLight3D in node.get_tree().root.find_children("Sun", "DirectionalLight3D", true, false):
		sun.shadow_enabled = shadows > 0
	window.mouse_passthrough = false
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED if Settings.on("keep_mouse") and full and window.has_focus() else Input.MOUSE_MODE_VISIBLE


static func glows() -> bool:
	return Settings.on("glow") and not Sharpness.saves()


## The interface keeps its size on every screen.
static func fit(window: Window) -> void:
	window.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	window.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	window.content_scale_factor = clampf(window.size.y / HEIGHT, 0.7, 3.0) * Settings.number("scale")
	Pointer.fit(window)
