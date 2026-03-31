from kivy.uix.boxlayout import BoxLayout
from kivy.graphics import Color, RoundedRectangle


class CustomBox(BoxLayout):
    """This class creates Layoutboxes with rounded edges/custom bg_color."""
    def __init__(self, bg_color=(0.2, 0.3, 0.3), symbol=None, **kwargs):
        super(CustomBox, self).__init__(**kwargs)

        self.symbol = symbol
        
        with self.canvas.before:
            Color(*bg_color)
            self._rounded_rect = RoundedRectangle(pos=self.pos,
                                                  size=self.size, radius=[20])

        # Bind the position and size to update the rounded rectangle
        self.bind(pos=self.update_rect, size=self.update_rect)

    def update_rect(self, *args):
        self._rounded_rect.pos = self.pos
        self._rounded_rect.size = self.size