## Level, experience and coins of the player, always visible in the upper right corner of every menu.
class_name UiWallet
extends HBoxContainer

var _badge: UiLevelBadge
var _xp: Label


func _init() -> void:
	add_theme_constant_override(&"separation", 18)
	alignment = BoxContainer.ALIGNMENT_END
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	var texts := Ui.vbox(0)
	texts.alignment = BoxContainer.ALIGNMENT_CENTER
	var caption := Ui.label("Hunter level", &"Caption")
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_xp = Ui.label("", &"NumberSmall")
	_xp.add_theme_color_override(&"font_color", Ui.PARCHMENT_DIM)
	_xp.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_xp.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	texts.add_child(caption)
	texts.add_child(_xp)
	add_child(texts)
	_badge = UiLevelBadge.make(84.0)
	add_child(_badge)
	var line := ColorRect.new()
	line.color = Color(Ui.PARCHMENT, 0.18)
	line.custom_minimum_size = Vector2(1.5, 52)
	line.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(line)
	var coins := UiCoins.make(50)
	coins.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	add_child(coins)
	Events.xp_changed.connect(func(_l: int, _x: int, _n: int) -> void: refresh(true))
	Events.profile_loaded.connect(refresh.bind(false))
	refresh(false)


func refresh(animated: bool = false) -> void:
	_badge.level = Profile.level
	_badge.set_progress(float(Profile.xp) / maxf(Profile.xp_needed(), 1.0), animated)
	_xp.text = "%s / %s XP" % [Ui.number(Profile.xp), Ui.number(Profile.xp_needed())]
