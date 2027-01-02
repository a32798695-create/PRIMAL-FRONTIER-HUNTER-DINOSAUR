## Price, reason why something cannot be bought, and the button. Shared by the weapon store and the dinosaur market.
class_name PurchaseBox
extends VBoxContainer

signal buy_pressed()

var button: UiButton

var _price_row: HBoxContainer
var _price: Label
var _price_icon: TextureRect
var _hint: Label
var _savings: ProgressBar


func _init() -> void:
	add_theme_constant_override(&"separation", 12)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_price_row = Ui.hbox(14)
	_price_icon = Ui.icon_rect(&"coin", 52, Ui.AMBER)
	_price_row.add_child(_price_icon)
	_price = Ui.label("", &"Number")
	_price.add_theme_font_size_override(&"font_size", 54)
	_price_row.add_child(_price)
	_hint = Ui.paragraph("", &"Small")
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_hint.size_flags_vertical = Control.SIZE_FILL
	_price_row.add_child(_hint)
	add_child(_price_row)
	_savings = ProgressBar.new()
	_savings.show_percentage = false
	_savings.custom_minimum_size.y = 10.0
	_savings.max_value = 1.0
	_savings.step = 0.0
	add_child(_savings)
	button = UiButton.make("", UiButton.Kind.PRIMARY, &"cart", func() -> void: buy_pressed.emit())
	button.click_sound = &"ui.click"
	button.height = 88.0
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(button)


## state as returned by Profile; locked_text explains the states "level" and "locked".
func show_offer(state: StringName, price: int, buy_text: String, locked_text: String = "") -> void:
	visible = state != &"owned"
	if not visible:
		return
	var missing := price - Profile.coins
	_price.text = Ui.number(price) if price > 0 else tr("Free")
	_savings.visible = state == &"coins"
	_savings.value = float(Profile.coins) / maxf(price, 1.0)
	button.note = ""
	var bright := state == &"ok"
	_price.add_theme_color_override(&"font_color", Ui.PARCHMENT if bright else Ui.PARCHMENT_DIM)
	_price_icon.self_modulate = Ui.AMBER if bright else Ui.PARCHMENT_FAINT
	match state:
		&"ok":
			button.disabled = false
			button.text = buy_text
			button.icon_name = &"cart"
			_hint.text = tr("After the purchase: %s") % Ui.number(Profile.coins - price)
		&"coins":
			button.disabled = true
			button.text = "Not enough coins"
			button.icon_name = &"coin"
			_hint.text = tr("Missing: %s") % Ui.number(missing)
		_:
			button.disabled = true
			button.text = "Locked"
			button.icon_name = &"lock"
			_hint.text = locked_text
	button.queue_redraw()
