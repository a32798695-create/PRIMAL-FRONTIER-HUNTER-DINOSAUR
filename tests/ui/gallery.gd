## Style sheet of the interface: every component in its states on one page. Used for screenshots while designing.
extends Control


func _ready() -> void:
	Ui.full_rect(self)
	var bg := TextureRect.new()
	bg.texture = _backdrop()
	bg.stretch_mode = TextureRect.STRETCH_SCALE
	add_child(Ui.full_rect(bg))
	var root := Ui.margin(56, 40, 56, 40)
	add_child(Ui.full_rect(root))
	var columns := Ui.hbox(36)
	root.add_child(columns)
	columns.add_child(_type_column())
	columns.add_child(_button_column())
	columns.add_child(_control_column())


func _backdrop() -> Texture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(0.30, 0.33, 0.24), Color(0.10, 0.14, 0.11), Color(0.03, 0.045, 0.04)])
	g.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.72, 0.18)
	t.fill_to = Vector2(0.0, 1.0)
	return t


func _type_column() -> Control:
	var box := Ui.vbox(6)
	box.custom_minimum_size.x = 560
	box.add_child(Ui.label("Field glass", &"Title"))
	box.add_child(UiRule.make())
	box.add_child(Ui.label("Heavy hunting rifle", &"Heading"))
	box.add_child(Ui.label("Тираннозавр рекс", &"Subheading", Ui.AMBER))
	box.add_child(Ui.label("Dangerous predator · tier 3", &"Caption"))
	box.add_child(Ui.paragraph("Big-bore bolt action with a thick walnut stock. Kicks like a hadrosaur and hits like one too.", &"Body"))
	box.add_child(Ui.paragraph("Крупный хищник скалистых каньонов. Земля объявляет о нём раньше, чем он выйдет из леса.", &"BodyDim"))
	box.add_child(Ui.label("12 480   -350   +1 250", &"Number"))
	var p := Ui.panel(&"GlassAccent")
	var inner := Ui.vbox(14)
	inner.add_child(Ui.label("Comparison", &"Subheading"))
	var bars: Array = [["Damage", &"stat_damage", 0.62, "110", 0.42], ["Fire rate", &"stat_rate", 0.28, "0.65 /s", 0.34], ["Accuracy", &"aim", 0.70, "70 %", 0.62], ["Range", &"stat_range", 0.45, "130 m", -1.0]]
	for b: Array in bars:
		var bar := UiStatBar.make(b[0], b[1])
		bar.set_stat(b[2], b[3], b[4])
		inner.add_child(bar)
	p.add_child(inner)
	box.add_child(p)
	return box


func _button_column() -> Control:
	var box := Ui.vbox(18)
	box.custom_minimum_size.x = 520
	box.add_child(UiWallet.new())
	box.add_child(UiButton.make("Buy rifle", UiButton.Kind.PRIMARY, &"cart"))
	var hot := UiButton.make("Hover state", UiButton.Kind.PRIMARY, &"check")
	hot.hover_t = 1.0
	box.add_child(hot)
	box.add_child(UiButton.make("Equip in slot 2", UiButton.Kind.SECONDARY, &"swap"))
	var hot2 := UiButton.make("Hover state", UiButton.Kind.SECONDARY)
	hot2.hover_t = 1.0
	box.add_child(hot2)
	var off := UiButton.make("Not enough coins", UiButton.Kind.PRIMARY, &"lock")
	off.disabled = true
	off.note = "1 340 more needed"
	off.height = 92.0
	box.add_child(off)
	box.add_child(UiButton.make("Reset progress", UiButton.Kind.DANGER, &"trash"))
	box.add_child(UiButton.make("Back to camp", UiButton.Kind.GHOST, &"exit"))
	var icons := Ui.hbox(16)
	for i: StringName in [&"pause", &"map", &"settings", &"journal", &"close"]:
		var b := UiIconButton.make(i)
		if i == &"map":
			b.hover_t = 1.0
		if i == &"journal":
			b.badge = 3
		icons.add_child(b)
	box.add_child(icons)
	return box


func _control_column() -> Control:
	var p := Ui.panel(&"Glass")
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var box := Ui.vbox(22)
	p.add_child(box)
	box.add_child(UiTabs.make([{"text": "Graphics", "icon": &"graphics"}, {"text": "Controls", "icon": &"controls"}, {"text": "Audio", "badge": 2}]))
	box.add_child(UiSegments.make(["Low", "Medium", "High", "Ultra"], 2))
	box.add_child(UiSegments.make(["Низкая", "Средняя", "Высокая", "Ультра"], 0))
	box.add_child(UiSlider.make(0.0, 1.0, 0.05, 0.65))
	var row := Ui.hbox(20)
	row.add_child(UiToggle.make(true))
	row.add_child(UiToggle.make(false))
	box.add_child(row)
	box.add_child(Ui.label("Inset and card", &"Caption"))
	var inset := Ui.panel(&"Inset")
	inset.add_child(Ui.paragraph("Recessed field for lists and values.", &"Small"))
	box.add_child(inset)
	var card := Ui.panel(&"Card")
	card.add_child(Ui.paragraph("Raised card for items in a grid.", &"Small"))
	box.add_child(card)
	var hud := Ui.panel(&"Hud")
	hud.add_child(Ui.paragraph("Light plate for the HUD.", &"Small"))
	box.add_child(hud)
	return p
