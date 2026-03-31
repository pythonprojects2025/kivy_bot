from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle


class RoundedButton(Button):
    """This class creates buttons with rounded edges/custom bg_color."""
    def __init__(self, text="", background_color=(1, 0.5, 0.3), currency=None,
                 rad=40, btn_nr=0, **kwargs):

        super(RoundedButton, self).__init__(**kwargs)

        with self.canvas.before:
            Color(*background_color)
            self._rounded_rect = RoundedRectangle(pos=self.pos, size=self.size,
                                                  radius=[rad])

        self.currency = currency
        self.btn_nr = btn_nr
        self.text = text
        self.background_color = [0, 0, 0, 0] # Background color: transparent

    def on_pos(self, instance, pos):
        self._rounded_rect.pos = pos

    def on_size(self, instance, size):
        self._rounded_rect.size = size

