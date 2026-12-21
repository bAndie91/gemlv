#!/usr/bin/env python2

import gtk
import glib
from gemlv.constants import *
import gobject
import pango
import re
from pythonutils import coalesce, weak_method

MOUSE_BUTTON_LEFT = 1
MOUSE_BUTTON_MIDDLE = 2
MOUSE_BUTTON_RIGHT = 3

class Window(gtk.Window):
	def set_icon_name(self, name):
		self.set_icon(gtk.icon_theme_get_default().load_icon(name, gtk.ICON_SIZE_SMALL_TOOLBAR, 0))

class ScrolledLabelView(gtk.ScrolledWindow):
	def __init__(self, text=None):
		super(self.__class__, self).__init__()
		self.label = gtk.Label()
		self.label.set_alignment(0, 0)
		self.label.set_selectable(True)
		self.set_policy(gtk.POLICY_AUTOMATIC, gtk.POLICY_AUTOMATIC)
		self.add_with_viewport(self.label)
		if text is not None:
			self.set_text(text)
	def set_text(self, text):
		self.label.set_markup('<tt>' + glib.markup_escape_text(text) + '</tt>')

class WrapModeLabel(gtk.Label):
	"""
	A Label which is wrapped like a TextView: its wrap mode is gtk.WRAP_NONE, gtk.WRAP_WORD, gtk.WRAP_WORD_CHAR or gtk.WRAP_CHAR.
	While it is wrapped, the second and the following lines of each paragraph are indented (hanging indent, like in a
	word processor). The layout does this, no whitespace is added to the text.
	Signal "wrap-mode-changed" (new wrap mode): the wrap mode has changed.
	"""
	__gsignals__ = {
		'wrap-mode-changed': (gobject.SIGNAL_RUN_LAST, gobject.TYPE_NONE, (gobject.TYPE_PYOBJECT,)),
	}
	PANGO_WRAP_MODES = {
		gtk.WRAP_WORD: pango.WRAP_WORD,
		gtk.WRAP_WORD_CHAR: pango.WRAP_WORD_CHAR,
		gtk.WRAP_CHAR: pango.WRAP_CHAR,
	}
	INDENT_CHARS = 4  # the width of the hanging indent, in average characters of the font

	def get_wrap_mode(self):
		if not self.get_line_wrap():
			return gtk.WRAP_NONE
		pango_mode = self.get_line_wrap_mode()
		return [mode for mode, pmode in self.PANGO_WRAP_MODES.iteritems() if pmode == pango_mode][0]

	def set_wrap_mode(self, mode):
		if mode != gtk.WRAP_NONE and mode not in self.PANGO_WRAP_MODES:
			raise ValueError(mode)
		if mode == self.get_wrap_mode():
			return
		if mode == gtk.WRAP_NONE:
			self.set_line_wrap(False)
		else:
			self.set_line_wrap_mode(self.PANGO_WRAP_MODES[mode])
			self.set_line_wrap(True)
		self.emit('wrap-mode-changed', mode)

	# The label drops its layout whenever it changes, and makes a new one when it needs it, so the indent is set in
	# front of the label's use of the layout, for its size and for painting it. (The signal handlers of the
	# widget's "size-request" signal run after the class handler, so overriding the virtual methods is the way.)
	def do_size_request(self, requisition):
		self._indent_layout()
		gtk.Label.do_size_request(self, requisition)

	def do_expose_event(self, event):
		self._indent_layout()
		return gtk.Label.do_expose_event(self, event)

	def _indent_layout(self):
		layout = self.get_layout()
		if self.get_wrap_mode() == gtk.WRAP_NONE:
			layout.set_indent(0)
		else:
			context = layout.get_context()
			char_width = context.get_metrics(context.get_font_description(), context.get_language()).get_approximate_char_width()
			layout.set_indent(-self.INDENT_CHARS * char_width)  # negative: the first line is the one which is not indented

class LabelsToolItem(gtk.ToolItem):
	__gsignals__ = {
		'labels-updated': (gobject.SIGNAL_RUN_LAST, gobject.TYPE_BOOLEAN, ()),
	}
	def __init__(self, labels=[]):
		super(self.__class__, self).__init__()
		self.box = gtk.HBox()
		self.labels = []
		self.set_labels(labels)
	def set_labels(self, labels):
		"""
		sets multiple labels separated by a separator widget.
		parameter: labels
		  list of labels, each label is either a string, or a dict.
		  if string, then set it literally (no pango markup);
		  if dict, 2 keys considered:
		    key 'markup': set it as pango markup text,
		    key 'text': set it as literal text.
		"""
		for label in self.box.get_children():
			label.destroy()
		if len(labels) == 1:
			lbl = self.make_label(labels[0])
			self.replace_child(lbl)
			self.labels = [lbl]
		else:
			self.replace_child(self.box)
			first = True
			for piece in labels:
				label = self.make_label(piece)
				if not first:
					self.box.pack_start(gtk.SeparatorToolItem(), True, False)
				self.box.pack_start(label, True, False)
				first = False
			self.labels = self.box.get_children()
		self.show_all()
		self.emit('labels-updated')
	def make_label(self, labeldef):
		label = gtk.Label()
		if isinstance(labeldef, basestring):
			label.set_text(labeldef)
		elif isinstance(labeldef, dict):
			if labeldef.has_key('markup'):
				label.set_markup(labeldef['markup'])
			elif labeldef.has_key('text'):
				label.set_text(labeldef['text'])
		else:
			label.set_text(repr(labeldef))
		label.set_alignment(0, 0.5)
		return label
	def replace_child(self, child):
		children = self.get_children()
		if len(children) > 0:
			if children[0] != child:
				self.remove(children[0])
			else:
				return
		self.add(child)

class StockToggleToolButton(gtk.ToggleToolButton):
	def __init__(self, stock=None):
		super(gtk.ToggleToolButton, self).__init__(stock)
		if stock not in gtk.stock_list_ids():
			self.set_icon_name(stock)

class Toolbar(gtk.Toolbar):
	def append_items(self, items):
		for it in items:
			self.insert(it, -1)

class StockToolIcon(gtk.ToolItem):
	def __init__(self, iconname, tooltiptext=None, toolbar=None):
		super(self.__class__, self).__init__()
		self.set_border_width(3)
		self.add(gtk.image_new_from_icon_name(iconname, toolbar.get_icon_size() if toolbar is not None else gtk.ICON_SIZE_SMALL_TOOLBAR))
		self.set_tooltip_text(tooltiptext)

class SeparatorToolItem(gtk.SeparatorToolItem):
	def __init__(self):
		super(self.__class__, self).__init__()
		self.set_draw(True)
		self.set_expand(False)

class SpacerToolItem(gtk.SeparatorToolItem):
	def __init__(self):
		super(self.__class__, self).__init__()
		self.set_draw(False)
		self.set_expand(True)

class StockToolButton(gtk.ToolButton):
	def __init__(self, stock=None):
		super(gtk.ToolButton, self).__init__()
		if stock is not None:
			if stock in gtk.stock_list_ids():
				if stock is not None: self.set_stock_id(stock)
			else:
				self.set_icon_name(stock)
	def set_pixbuf(self, pxb):
		btn = self.get_children()[0]
		x = btn.get_children()[0]
		img, x = x.get_children()
		img.set_from_pixbuf(pxb)
		img.props.visible = True
	def __get_children(self):
		align = self.get_children()[0]
		hbox = align.get_children()[0]
		return hbox.get_children()
	def set_markup(self, markup):
		lbl = self.__get_children()[1]
		lbl.set_markup(markup)

class ButtonEventHandler(object):
	"""
	Event handlers of the toolbar buttons, see BaseActionToolItem. One instance serves them all.
	
	The action runs on click, or on Enter or Space on the focused button.
	The alternative action runs on right click and on Shift+left click.
	An alternative click goes through the very same steps as a left click, so it looks the same: the button is sunken
	while the mouse button is held down (and not while the pointer is off the button), and on release over
	the button it is "clicked", which is then taken for an alternative click.
	"""
	def __init__(self):
		self._alt_releasing = None
	
	def on_clicked(self, tool_button, action, alt_action):
		"""Handler of the "clicked" signal. Press events alone can not cover this: Enter or Space do not send any,
		and a left press acts too early to be cancelled by moving the pointer off the button."""
		alt_click = self._alt_releasing is tool_button
		self._alt_releasing = None
		self._act_button(alt_action if alt_click else action)
		return False
	
	def on_button_press(self, button, event, tool_button):
		"""Handler of the "button-press-event" signal of the GtkButton of the tool button."""
		if event.type == gtk.gdk.BUTTON_PRESS and self._is_alt_click(event):
			if not tool_button.get_alt_action_sensitive():
				# Nothing to do, and the left press of a Shift+left click must not act as a plain click either.
				button.set_data('alt-click', None)
				return True
			button.set_data('alt-click', event.button)
			button.pressed()
			# Swallow the press, so what a left press would do on top of that does not happen
			# (the button grabs the focus, and the same "pressed" state is entered twice).
			return True
		button.set_data('alt-click', None)
		return False
	
	def on_button_release(self, button, event, tool_button):
		"""Handler of the "button-release-event" signal of the GtkButton of the tool button."""
		if button.get_data('alt-click') != event.button:
			return False
		button.set_data('alt-click', None)
		self._alt_releasing = tool_button
		try:
			button.released()  # emits "clicked" if the pointer is still over the button, and restores the look of the button
		finally:
			self._alt_releasing = None
		return True
	
	@staticmethod
	def _is_alt_click(event):
		return event.button == MOUSE_BUTTON_RIGHT or (event.button == MOUSE_BUTTON_LEFT and event.state & gtk.gdk.SHIFT_MASK)
	
	@staticmethod
	def _act_button(action):
		"""Run the action of a button: a callable, or a tuple of a callable and its arguments."""
		if type(action) != type(()):
			action = (action,)
		if action[0] is not None:
			action[0](*action[1:])

button_event_handler = ButtonEventHandler()

class BaseActionToolItem(object):
	"""
	action: what a click on the button does.
	alt_action: what a right click (or shift+left click) on the button does.
	Both are either a callable, or a tuple of a callable and its arguments.
	The alt_action can be disabled on its own, see set_alt_action_sensitive(): the button itself stays usable.
	"""
	def __init__(self, action, alt_action, label, iconname, tooltip):
		self._alt_action_sensitive = True
		self.set_data('stock', iconname)
		iconlabel = None
		stock = gtk.stock_lookup(iconname)
		if stock: iconlabel = re.sub('_', '', stock[1])  # remove shortcut key from button label
		label = coalesce(label, iconlabel, tooltip)
		tooltip = coalesce(tooltip, label, iconlabel)
		self.set_data('label', label)
		self.set_label(label)
		self.set_tooltip_text(tooltip)
		
		if action is not None or alt_action is not None:
			connect_loopless_signal(self, 'clicked', button_event_handler.on_clicked, action, alt_action)
		if alt_action is not None:
			button = self.child
			if not isinstance(button, gtk.Button):
				button = button.get_children()[0]  # a MenuToolButton has a box of its button and its arrow button
			connect_loopless_signal(button, 'button-press-event', button_event_handler.on_button_press, self)
			connect_loopless_signal(button, 'button-release-event', button_event_handler.on_button_release, self)

	def set_alt_action_sensitive(self, sensitive):
		"""While the alt_action is not sensitive, a right click (or Shift+left click) on the button does nothing."""
		self._alt_action_sensitive = bool(sensitive)

	def get_alt_action_sensitive(self):
		return self._alt_action_sensitive

class ActionStockToolButton(BaseActionToolItem, StockToolButton):
	def __init__(self, action=None, alt_action=None, label=None, iconname=None, tooltip=None):
		StockToolButton.__init__(self, stock=iconname)
		BaseActionToolItem.__init__(self, action, alt_action, label, iconname, tooltip)

class ActionStockToggleToolButton(BaseActionToolItem, StockToggleToolButton):
	"""
	toggle_action: handler of the "toggled" signal, called with the button (and the arguments if given):
	either a callable, or a tuple of a callable and its arguments.
	"""
	def __init__(self, action=None, alt_action=None, toggle_action=None, label=None, iconname=None, tooltip=None):
		StockToggleToolButton.__init__(self, stock=iconname)
		BaseActionToolItem.__init__(self, action, alt_action, label, iconname, tooltip)
		if toggle_action is not None:
			if type(toggle_action) != type(()):
				toggle_action = (toggle_action,)
			connect_loopless_signal(self, 'toggled', *toggle_action)

def StyledWidget(klass_init, style):
	import random
	style_id = str(random.randint(10000, 100000))
	rcstyle = 'style \"custom-style-%s\" { %s }\nwidget \"*custom-styled-widget-%s\" style \"custom-style-%s\"' % (style_id, style, style_id, style_id)
	gtk.rc_parse_string(rcstyle)
	obj = klass_init[0](*klass_init[1:])
	obj.set_name('custom-styled-widget-%s' % style_id)
	return obj

class RadioToggleButtonSet(gtk.ToolItem):
	"""
	A tool item of toggle buttons which work like radio buttons: pressing one releases the others.
	Unlike with real radio buttons, the pressed button can be released too, so none of them may be pressed.
	
	buttons: a (button_name, iconname, label) for each button. The set creates the buttons and owns them,
	they are referred to by their names.
	action: what a change of the pressed button does, no matter if the user or set_active() made it.
	A callable, or a tuple of a callable and its arguments. It runs once per change, and sees the new state
	by get_active(). It sets things up after the state, so set_active() calls from within it are ignored.
	"""
	def __init__(self, buttons, action=None):
		super(RadioToggleButtonSet, self).__init__()
		self._action = action
		self._active = None
		self._releasing = False
		self._acting = False
		self._buttons = {}
		self._innerbox = StyledWidget((gtk.Toolbar,), 'GtkToolbar::shadow-type = none')
		self._innerbox.set_show_arrow(False)
		self.add(self._innerbox)
		for button_name, iconname, label in buttons:
			button = ActionStockToggleToolButton(iconname=iconname, label=label)
			button.connect('toggled', self._on_toggled, button_name)
			self._innerbox.insert(button, -1)
			self._buttons[button_name] = button
		self.show_all()
		self.connect('toolbar-reconfigured', self.on_toolbar_reconfigured)
	
	def on_toolbar_reconfigured(self, item):
		self._innerbox.set_icon_size(self.get_icon_size())
		self._innerbox.set_style(self.get_toolbar_style())
		self._innerbox.set_orientation(self.get_orientation())
	
	def get_active(self):
		"""The name of the pressed button, or None if none is pressed."""
		return self._active

	def set_active(self, button_name):
		"""Press the button of this name and release the others, or release all of them if it is None."""
		if button_name is not None and button_name not in self._buttons:
			raise KeyError(button_name)
		if not self._acting:
			self._change(button_name)

	def _on_toggled(self, button, button_name):
		"""Handler of the "toggled" signal of the buttons: a change by the user, the changes of the set itself are in _change()."""
		if not self._releasing:
			self._change(button_name if button.get_active() else None)

	def _change(self, button_name):
		if button_name == self._active:
			return
		self._active = button_name
		self._releasing = True
		try:
			for name, button in self._buttons.iteritems():
				button.set_active(name == button_name)
		finally:
			self._releasing = False
		self._acting = True
		try:
			ButtonEventHandler._act_button(self._action)
		finally:
			self._acting = False

class ActionMenuToolButton(BaseActionToolItem, gtk.MenuToolButton):
	def __init__(self, action=None, alt_action=None, label=None, iconname=None, tooltip=None):
		gtk.MenuToolButton.__init__(self, iconname)
		BaseActionToolItem.__init__(self, action, alt_action, label, iconname, tooltip)

class TextViewToolButtonWrapModes(ActionStockToolButton):
	"""
	Toolbar button to cycle the wrap mode of a TextView: a click selects the next, a right click the previous wrap mode.
	The wrap mode itself is the TextView's, whoever changes it.
	Its tooltip is up to the user of the button, see the tooltip property.
	Signal "mode-changed" (new wrap mode): the wrap mode of the TextView has changed.
	"""
	__gsignals__ = {
		'mode-changed': (gobject.SIGNAL_RUN_LAST, gobject.TYPE_NONE, (gobject.TYPE_PYOBJECT,)),
	}
	WRAP_MODES = (gtk.WRAP_WORD, gtk.WRAP_WORD_CHAR, gtk.WRAP_NONE)
	
	def __init__(self, textview):
		ActionStockToolButton.__init__(self, action=self.set_next_wrap_mode, alt_action=self.set_prev_wrap_mode, iconname=gtk.STOCK_JUSTIFY_LEFT)
		self.textview = textview
		textview.connect('notify::wrap-mode', self._on_textview_wrap_mode_changed)
	
	def _on_textview_wrap_mode_changed(self, textview, pspec):
		self.emit('mode-changed', textview.get_wrap_mode())
	
	def get_wrap_mode(self):
		return self.textview.get_wrap_mode()
	
	def get_wrap_modes(self):
		"""The wrap modes the button cycles through, in order."""
		return list(self.WRAP_MODES)
	
	def set_wrap_mode(self, mode):
		self.textview.set_wrap_mode(mode)
	
	def get_next_wrap_mode(self):
		"""The wrap mode a click sets."""
		return self._neighbour_wrap_mode(+1)
	
	def get_prev_wrap_mode(self):
		"""The wrap mode a right click sets."""
		return self._neighbour_wrap_mode(-1)
	
	def set_next_wrap_mode(self):
		self.set_wrap_mode(self.get_next_wrap_mode())
	
	def set_prev_wrap_mode(self):
		self.set_wrap_mode(self.get_prev_wrap_mode())
	
	def _neighbour_wrap_mode(self, direction):
		modes = self.get_wrap_modes()
		cur = self.get_wrap_mode()
		return modes[((modes.index(cur) + direction) % len(modes)) if cur in modes else 0]
	
	@property
	def tooltip(self):
		"""The tooltip, as Pango markup."""
		return self.child.get_tooltip_markup()
	
	@tooltip.setter
	def tooltip(self, markup):
		self.set_tooltip_markup(markup)

class Menu(gtk.Menu):
	def remove_all_menuitems(self):
		for mi in self.get_children():
			self.remove(mi)
	def append_menuitems(self, items):
		for mi in items:
			self.append(mi)

class StockMenuItem(gtk.ImageMenuItem):
	def __init__(self, stock_id=None, icon_name=None, icon_file=None, accel_group=None, label=None, config=[]):
		super(self.__class__, self).__init__(stock_id=stock_id, accel_group=accel_group)
		if label is not None:
			self.set_label(label)
		
		icon = None
		if icon_name is not None or icon_file is not None:
			icon = gtk.Image()
		if icon_name is not None:
			icon.set_from_icon_name(icon_name, gtk.ICON_SIZE_MENU)
		elif icon_file is not None:
			pxb = gtk.gdk.pixbuf_new_from_file_at_size(icon_file, *gtk.icon_size_lookup(gtk.ICON_SIZE_MENU))
			icon.set_from_pixbuf(pxb)
		
		if icon is not None:
			self.set_image(icon)
		
		for step in config:
			method = getattr(self, step[0])
			method(*step[1])

class StockButton(gtk.Button):
	def __init__(self, label=None, stock=None, use_underline=True, icon_size=None):
		if stock is not None and stock in gtk.stock_list_ids():
			stock_tmp = stock
		else:
			stock_tmp = gtk.STOCK_ABOUT
		super(self.__class__, self).__init__(stock=stock_tmp, use_underline=use_underline)
		if label is not None:
			self.set_markup(label)
		if stock is None:
			self.set_icon('')
		elif stock not in gtk.stock_list_ids():
			self.set_icon(stock)
		if icon_size is not None:
			self.set_icon(stock, icon_size)
	def __get_children(self):
		align = self.get_children()[0]
		hbox = align.get_children()[0]
		return hbox.get_children()
	def set_label(self, label):
		x, lbl = self.__get_children()
		lbl.set_label(label)
	def set_markup(self, label):
		x, lbl = self.__get_children()
		lbl.set_markup(label)
	def set_icon(self, icon, size=gtk.ICON_SIZE_BUTTON):
		img, x = self.__get_children()
		if type(icon) == str:
			if icon == '':
				img.props.visible = False
			else:
				img.set_from_icon_name(icon, size)
				img.props.visible = True
		else:
			img.set_from_pixbuf(icon)
			img.props.visible = True

class Scrollable(gtk.ScrolledWindow):
	def __init__(self, child):
		assert isinstance(child, gtk.Widget)
		super(self.__class__, self).__init__()
		self.set_policy(gtk.POLICY_NEVER, gtk.POLICY_NEVER)
		self.add_with_viewport(child)
		self.set_shadow_type(gtk.SHADOW_NONE)
		viewport = self.get_child()
		viewport.connect('scroll-event', self.scroll_viewport)
	
	def set_shadow_type(self, shadow_type):
		viewport = self.get_child()
		viewport.set_shadow_type(shadow_type)
	
	def scroll_viewport(self, viewport, event):
		hadj = self.get_hadjustment()
		delta = +10 if event.direction in [gtk.gdk.SCROLL_DOWN, gtk.gdk.SCROLL_LEFT] else -10
		newvalue = hadj.value + delta
		width = self.get_allocation().width
		if newvalue + width > hadj.upper:
			newvalue = hadj.upper - width
		hadj.set_value(newvalue)
	
	def scroll_to_widget(self, widget):
		"""
		Scroll vertically, so the widget gets into view. Do nothing if it is not inside of this scrolled window,
		eg. if it has been removed, or if it is not allocated yet.
		(Note: the position is set with set_value(), which keeps it within the range and notifies the
		viewport to move and redraw, unlike assigning the "value" attribute of the adjustment.)
		"""
		if widget is None or not widget.is_ancestor(self.child):
			return
		coordinates = widget.translate_coordinates(self.child, 0, 0)
		if coordinates is None:
			return
		adjust = self.get_vadjustment()
		top = adjust.value
		bottom = top + adjust.page_size
		widget_top = coordinates[1]
		widget_bottom = widget_top + widget.get_allocation().height
		if widget_top < top:
			adjust.set_value(widget_top)
		elif widget_bottom > bottom:
			adjust.set_value(widget_bottom - adjust.page_size)

class ComboBoxEntry(gtk.ComboBoxEntry):
	def get_value(self):
		"return the selected entry if any, otherwise the typed text"
		it = self.get_active_iter()
		if it is not None:
			return self.get_model().get_value(it, self.get_text_column())
		else:
			return self.child.get_text()
	def set_text(self, newtext):
		"set the user-input text (regardless of that equivalent text is in the drop-down list or not)"
		self.child.set_text(newtext)

class TreeViewColumn(gtk.TreeViewColumn):
	"""
	A column which emits 'width-changed' with the new width, whenever its positive width changes after it got its first one.
	Give the columns a fixed sizing and add a hband_tools.gui.TreeViewSpacerColumn after them, then the width is changed only
	by the user dragging the header's edge or by set_fixed_width().
	"""
	__gsignals__ = {
		'width-changed': (gobject.SIGNAL_RUN_LAST, gobject.TYPE_NONE, (int,)),
	}

	def __init__(self, *args, **kwargs):
		super(TreeViewColumn, self).__init__(*args, **kwargs)
		self._saved_width = None
		self.connect_after('notify::width', self._on_width_changed)

	def _on_width_changed(self, me, gparam):
		width = self.get_width()
		if width != self._saved_width:
			was_known = self._saved_width is not None
			self._saved_width = width
			if was_known and width > 0:
				self.emit('width-changed', width)

class Clock(gtk.HBox):
	def __init__(self):
		super(self.__class__, self).__init__()
		self.spin_hour = gtk.SpinButton()
		self.spin_minute = gtk.SpinButton()
		self.spin_second = gtk.SpinButton()
		self.spin_hour.set_range(0, 23)
		self.spin_minute.set_range(0, 59)
		self.spin_second.set_range(0, 59)
		self.spin_hour.set_increments(1, 6)
		self.spin_minute.set_increments(1, 15)
		self.spin_second.set_increments(1, 15)
		self.spin_hour.set_wrap(True)
		self.spin_minute.set_wrap(True)
		self.spin_second.set_wrap(True)
		self.spin_hour.set_numeric(True)
		self.spin_minute.set_numeric(True)
		self.spin_second.set_numeric(True)
		self.select_time()
		self.pack_start(self.spin_hour, False, False)
		self.pack_start(gtk.Label(':'), False, False)
		self.pack_start(self.spin_minute, False, False)
		self.pack_start(gtk.Label(':'), False, False)
		self.pack_start(self.spin_second, False, False)
		self.show_all()
	
	def select_time(self, ts=None):
		import time
		t = time.localtime(ts)
		self.spin_hour.set_value(t.tm_hour)
		self.spin_minute.set_value(t.tm_min)
		self.spin_second.set_value(t.tm_sec)
	
	def get_time(self):
		return (self.spin_hour.get_value_as_int(), self.spin_minute.get_value_as_int(), self.spin_second.get_value_as_int())


def add_key_binding(widget, keyname, callback):
	accelgroup = gtk.AccelGroup()
	key, modifier = gtk.accelerator_parse(keyname)
	accelgroup.connect_group(key, modifier, gtk.ACCEL_VISIBLE, callback)
	widget.add_accel_group(accelgroup)

def get_current_window():
	for w in gtk.window_list_toplevels():
		if w.is_active():
			while True:
				par = w.get_transient_for()
				if par is None:
					return w
				else:
					w = par
	return None

def add_gtk_icon_to_stock(icon_name, label_str_localized):
	gtk.stock_add([(icon_name, label_str_localized, 0, 0, None)])
	iconsource = gtk.IconSource()
	iconsource.set_icon_name(icon_name)
	iconset = gtk.IconSet()
	iconset.add_source(iconsource)
	icon_factory = gtk.IconFactory()
	icon_factory.add(icon_name, iconset)
	icon_factory.add_default()

def get_stock_icon_by_mime(main, sub):
	assoc_main = {
		'multipart': gtk.STOCK_DIRECTORY,
		'message': 'emblem-mail',
	}
	assoc_full = {
		'application/pgp-signature': 'mail-signed',
		'application/ics': 'x-office-calendar',
		'text/calendar': 'x-office-calendar',
		'inode/directory': gtk.STOCK_DIRECTORY,
		'inode/x-empty': 'document-new',
		'multipart/digest': 'emblem-mail',
	}
	full = main + '/' + sub
	
	if assoc_full.has_key(full):
		return assoc_full[full]
	elif assoc_main.has_key(main):
		return assoc_main[main]
	
	if full in [MIMETYPE_HTML]:
		return main + '-' + sub
	elif main in ['audio', 'image', 'font', 'package', 'text', 'video']:
		return main + '-x-generic'
	
	return gtk.STOCK_FILE

def coordinates(widget, corner):
	assert isinstance(corner, gtk.CornerType)
	X, Y = widget.window.get_origin()
	x, y, w, h = widget.get_allocation()
	if corner == gtk.CORNER_TOP_LEFT:
		return (X + x, Y + y, True)
	elif corner == gtk.CORNER_TOP_RIGHT:
		return (X + x + w, Y + y, True)
	elif corner == gtk.CORNER_BOTTOM_LEFT:
		return (X + x, Y + y + h, True)
	elif corner == gtk.CORNER_BOTTOM_RIGHT:
		return (X + x + w, Y + y + h, True)

def find_widgets(root, klass):
	"""Yield the root widget and all its descendants which are instances of klass."""
	if isinstance(root, klass):
		yield root
	if isinstance(root, gtk.Container):
		for child in root.get_children():
			for found in find_widgets(child, klass):
				yield found

def get_completion_treeview(completion):
	"""
	Return the tree view in the popup of a gtk.EntryCompletion, or None if it is not found.
	GTK does not expose it, so it is searched for by its model, which is a filter of the model of the completion.
	"""
	model = completion.get_model()
	for window in gtk.window_list_toplevels():
		# the popup is a window of a frame, skip the (many) windows of menus, tooltips, etc. quickly
		if window.get_window_type() != gtk.WINDOW_POPUP or not isinstance(window.child, gtk.Frame):
			continue
		for treeview in find_widgets(window, gtk.TreeView):
			filtered = treeview.get_model()
			if isinstance(filtered, gtk.TreeModelFilter) and filtered.get_model() == model:
				return treeview
	return None

class CompletionKeySync(object):
	"""
	Makes the keys which move the selection in the popup of a gtk.EntryCompletion (Up, Down, Page Up and Page Down,
	see keyval_is_cursor_move() in gtkentry.c of GTK) start from the row which is selected, also if the pointer selected it.
	GTK starts from where its keys left off, which it keeps in a private variable (current_selected, -1 is no row).
	Only these keys change it, and opening the popup (sets -1), the pointer does not. So after the pointer has selected
	a row, the keys start from some other row. The variable also decides what Escape, Left and Right do, so instead of
	replacing the handling of the keys, the popup is fed the Up or Down key presses which lead its variable
	to the selected row, before it gets the key itself. The variable is followed here, as it can not be read.
	before_key_press() is to be called from a key-press-event handler of the entry, connected before the
	completion is set to the entry, so that it runs before the handler of the popup.
	"""
	KEYS = (gtk.keysyms.Up, gtk.keysyms.KP_Up, gtk.keysyms.Down, gtk.keysyms.KP_Down, gtk.keysyms.Page_Up, gtk.keysyms.Page_Down)

	def __init__(self, entry, treeview):
		self.entry = entry
		self.treeview = treeview
		self.known_row = -1  # what the variable of GTK is believed to be
		self.key_pending = False  # a key was given to the popup, which moved the selection and the variable
		self.feeding = False
		treeview.get_toplevel().connect('show', weak_method(self.on_popup_show))  # weak: the popup is owned by the completion of the entry

	def on_popup_show(self, popup):
		self.known_row = -1

	def get_selected_row(self):
		selected_paths = self.treeview.get_selection().get_selected_rows()[1]
		return selected_paths[0][0] if selected_paths else -1

	def on_key_handled(self):
		"""Called when the main loop is back after a key, before the pointer could change the selection."""
		self.known_row = self.get_selected_row()  # the popup selects the row of its variable
		self.key_pending = False
		return False  # not to repeat

	def before_key_press(self, keyval):
		if self.feeding or keyval not in self.KEYS or not self.treeview.get_toplevel().get_mapped():
			return
		selected_row = self.get_selected_row()
		if self.key_pending:
			self.known_row = selected_row  # the previous key was handled without going back to the main loop
		else:
			self.key_pending = True
			glib.idle_add(self.on_key_handled, priority=glib.PRIORITY_HIGH)
		self.feeding = True
		try:
			if self.known_row >= len(self.treeview.get_model()):  # the rows have got fewer, Down goes to no row
				self.feed(gtk.keysyms.Down)
				self.known_row = -1
			for keyval in self.keys_leading_to(self.known_row, selected_row):
				self.feed(keyval)
			self.known_row = selected_row
		finally:
			self.feeding = False

	@staticmethod
	def keys_leading_to(row, target):
		"""
		Return the keys which move the variable of GTK from row to target (both -1 or the index of a row), exactly,
		with as few key presses as possible: Page Up and Down move it by 14 rows. At the ends they would
		stop at the first or last row, or go to no row, so the pages are taken only as far as it is safe.
		"""
		if target == row:
			return []
		if target > row:
			keys = [gtk.keysyms.Down] if row < 0 else []  # from no row it goes to the first row
			row = max(row, 0)
			pages = (target - row) // 14
			keys += [gtk.keysyms.Page_Down] * pages
			keys += [gtk.keysyms.Down] * (target - row - 14 * pages)
		else:
			pages = (row - max(target, 0)) // 14
			keys = [gtk.keysyms.Page_Up] * pages
			keys += [gtk.keysyms.Up] * (row - 14 * pages - target)  # the first row goes to no row with one more
		return keys

	def feed(self, keyval):
		event = gtk.gdk.Event(gtk.gdk.KEY_PRESS)
		event.window = self.entry.window
		event.send_event = True
		event.time = 0
		event.state = 0
		event.keyval = int(keyval)
		event.hardware_keycode = int(gtk.gdk.keymap_get_default().get_entries_for_keyval(keyval)[0][0])
		event.group = 0
		self.entry.emit('key-press-event', event)

class SelectedRowTooltip(object):
	"""
	Shows the whole text of the selected row of a tree view in a tooltip above the row, when the text
	of the row's cell is ellipsized. The native tooltips of GtkTreeView can not do this, because they are for the
	pointer only, while this follows the selection, whether it is moved by the pointer or by the keyboard.
	The cell has to be an ellipsizing text cell showing the markup of markup_column,
	the text of the tooltip is the plain text of text_column.
	"""
	def __init__(self, treeview, cell, text_column, markup_column):
		self.treeview = treeview
		self.cell = cell
		self.text_column = text_column
		self.markup_column = markup_column
		self.timer = None
		self.window = None  # created when first needed, there is one of these objects for each address field
		self.layout = None  # the text to paint in the window
		self.layout_position = (0, 0)
		# The handlers are weak, because the tree view (the selection, the window), which keeps them, is kept by this object.
		treeview.get_selection().connect('changed', weak_method(self.on_selection_changed))
		# not the tree view's unmap, hiding the popup window does not unmap the widgets in it
		treeview.get_toplevel().connect('hide', weak_method(self.on_popup_hide))

	def create_window(self):
		# The text is laid out and painted here, not by a wrapping label, which is not sized right in GTK 2.
		self.window = gtk.Window(gtk.WINDOW_POPUP)
		self.window.set_screen(self.treeview.get_screen())
		self.window.set_type_hint(gtk.gdk.WINDOW_TYPE_HINT_TOOLTIP)
		self.window.set_name('gtk-tooltip')  # the name tooltips are styled by
		self.window.set_app_paintable(True)
		self.window.ensure_style()
		self.window.connect('expose-event', weak_method(self.on_expose, True))
		# A window is not destroyed by dropping the references to it, so it goes with the popup. This must not
		# refer to self, because this object is gone sooner than the popup: it is not kept alive by it.
		self.treeview.connect('destroy', lambda _treeview, window=self.window: window.destroy())

	def hide(self):
		if self.timer is not None:
			glib.source_remove(self.timer)
			self.timer = None
		if self.window is not None:
			self.window.hide()

	def on_popup_hide(self, _popup):
		self.hide()

	def on_selection_changed(self, selection):
		self.hide()
		if selection.count_selected_rows() > 0:
			self.timer = glib.timeout_add(self.treeview.get_settings().get_property('gtk-tooltip-timeout'), self.show)

	def on_expose(self, window, event):
		width, height = window.get_size()
		window.style.paint_flat_box(window.window, gtk.STATE_NORMAL, gtk.SHADOW_OUT, None, window, 'tooltip', 0, 0, width, height)
		window.style.paint_layout(window.window, gtk.STATE_NORMAL, True, None, window, 'tooltip', *self.layout_position + (self.layout,))
		return True

	def show(self):
		self.timer = None
		model, treeiter = self.treeview.get_selection().get_selected()
		if treeiter is None or not self.treeview.get_toplevel().get_mapped():
			return False
		path = model.get_path(treeiter)
		column = [col for col in self.treeview.get_columns() if self.cell in col.get_cell_renderers()][0]
		if not self.is_ellipsized(model[path], column):
			return False
		if self.window is None:
			self.create_window()
		# the text wrapped to the width of the tree view, and the window as big as the text with its margins
		margin_x, margin_y = 4 + self.window.style.xthickness, 4 + self.window.style.ythickness
		self.layout = self.window.create_pango_layout(model[path][self.text_column])
		self.layout.set_wrap(pango.WRAP_WORD_CHAR)
		self.layout.set_width((self.treeview.allocation.width - 2 * margin_x) * pango.SCALE)
		self.layout_position = (margin_x, margin_y)
		text_width, text_height = self.layout.get_pixel_size()
		width, height = text_width + 2 * margin_x, text_height + 2 * margin_y
		self.window.resize(width, height)
		# The bottom is half a row height above the top of the row, and the left side is half a row height right
		# of the left side of the popup. (The row height is from the current theme.) If there is no room above the
		# row, it is below the row at the same distance. It must not cover the row, because the popup takes the
		# pointer over a window appearing under it as having left the row, and then deselects the row.
		area = self.treeview.get_cell_area(path, column)
		half_row = area.height // 2
		row_top = self.treeview.get_bin_window().get_origin()[1] + area.y
		x = self.treeview.get_toplevel().window.get_origin()[0] + half_row
		y = row_top - half_row - height
		screen = self.treeview.get_screen()
		monitor = screen.get_monitor_geometry(screen.get_monitor_at_point(x, row_top))
		if y < monitor.y:
			y = row_top + area.height + half_row
		x = max(monitor.x, min(x, monitor.x + monitor.width - width))
		y = min(y, monitor.y + monitor.height - height)
		self.window.move(x, y)
		self.window.show()
		return False  # not to repeat, when called by the timer

	def is_ellipsized(self, row, column):
		cell_width = column.cell_get_position(self.cell)[1] - 2 * self.cell.get_property('xpad')
		layout = self.treeview.create_pango_layout('')
		layout.set_markup(row[self.markup_column])
		layout.set_ellipsize(self.cell.get_property('ellipsize'))
		layout.set_width(cell_width * pango.SCALE)
		return layout.is_ellipsized()

class TreeStore(gtk.TreeStore):
	@property
	def iter_recursive(self):
		return TreeStoreIterator(self)

class TreeStoreIterator(object):
	def __init__(self, treestore):
		self.treestore = treestore
		self.path = (0,)
	
	def __iter__(self):
		return self
	
	def next(self):
		try:
			row = self.treestore[self.path]
		except IndexError:
			if len(self.path) > 1:
				self.path = self.path[:-2] + (self.path[-2] + 1,)
				return next(self)
			else:
				raise StopIteration
		else:
			self.path = self.path + (0,)
			return row.iter
	
	def __del__(self):
		pass

def _call_loopless_handler(*args):
	args = list(args)
	data = args.pop()
	func = args.pop()
	target_widget = args[0]
	user_data = data['user_data']
	args.extend(user_data)
	handler = data['handler-id']
	target_widget.handler_block(handler)
	result = func(*args)
	target_widget.handler_unblock(handler)
	return result

def connect_loopless_signal(gobject, signal_name, func, *user_data):
	"""
	This function together with call_loopless_handler() manages to call
	a signal handler function without recursion into itself.
	"""
	data = {'user_data': user_data}
	handler = gobject.connect(signal_name, _call_loopless_handler, func, data)
	data['handler-id'] = handler

class FontDescription(pango.FontDescription):
	def __str__(self):
		return self.to_string().lower()
	@property
	def family(self):
		return self.get_family().lower()
	@property
	def size_pt(self):
		return self.get_size() / pango.SCALE
	@size_pt.setter
	def size_pt(self, new_size_pt):
		self.set_size(new_size_pt * pango.SCALE)

class TextView(gtk.TextView):
	__gsignals__ = {
		'font-changed': (gobject.SIGNAL_RUN_LAST, gobject.TYPE_BOOLEAN, (gobject.TYPE_PYOBJECT, gobject.TYPE_PYOBJECT,)),
	}
	
	@property
	def wrap_modes_button(self):
		"""Toolbar button to cycle the wrap mode of this TextView. It is created on first use, the same one each time."""
		if getattr(self, '_wrap_modes_button', None) is None:
			self._wrap_modes_button = TextViewToolButtonWrapModes(self)
		return self._wrap_modes_button
	
	@property
	def font(self):
		pctx = self.get_pango_context()
		fdsc = FontDescription()
		fdsc.merge(pctx.get_font_description(), True)
		return fdsc
	
	@font.setter
	def font(self, newfont):
		oldfont = self.font
		if isinstance(newfont, basestring):
			f = FontDescription(newfont)
		else:
			f = newfont
		self.modify_font(f)
		self.emit('font-changed', oldfont, f)
