from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, FadeTransition
from kivy.clock import Clock
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput

from datetime import datetime
import logging

from rounded_button import RoundedButton
from custom_box import CustomBox
from popups import StoplossPopup, TakeprofitPopup, DCAPopup


class PlaceOrder(Screen):
    """Class for the place-order view: chose the tradingpair, the amount to 
    buy/sell, order-type, stoploss/take-profit and execute the order."""

    def __init__(self, app, **kwargs):
        super(PlaceOrder, self).__init__(**kwargs)
        self.app = app
        self.logger = logging.getLogger(__name__)
       
        self.current_price = 0
        self.side = 'buy'
        self.order_type = 'market'
        self.symbol = 'BTC/USDT'

        # Amount in cryptocurrency
        self.amount = 0
        # Amount invested in usd 
        self.buy_amount_usd = 0

        self.trade_existing = False
        self.hide_symbol_btn = False

        self.total_amount = 0
        self.total_amount_usd = 0
        self.stoploss = 0
        self.stoploss_price = 0
        self.trailing_stop = False
        self.take_profit = 0
        self.take_profit_price = 0
        self.open_since = 'datum'
        self.dca_settings = {}
        
        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices

        self.minimum_amount = self.app.minimum_amount
        self.limit_price = 0

        self.wholesale = False
        self.input_values = {}

        self.create_view()
    
    def create_view(self):
        """Create the place_order_view."""
        self.place_order_label = Label(text='place order', font_size=20,
                                  size_hint=(1, 0.2), center_x = True)

        self.place_order_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 1))
        
        self.place_order_box.add_widget(self.place_order_label)


        # Chose symbol via popup, only showing the allowed pairs.
        self.symbol_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.2))
        
        self.symbol_btn = RoundedButton(text='select trading pair') 
        self.symbol_btn.bind(on_release=self.open_symbol_popup)
        
        self.symbol_label = Label(text=f"{self.symbol}")

        self.symbol_box.add_widget(self.symbol_btn)
        self.symbol_box.add_widget(self.symbol_label)

        self.place_order_box.add_widget(self.symbol_box)

        # Check if trade for symbol exists and load existing settings for trade
        self.load_trade_attributes()


        # Chose if placing a sell- or a buy-order.
        self.side_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.15))
        
        self.side_btn = RoundedButton(text=f"change order side") 
        self.side_btn.bind(on_release=self.toggle_order_side)
        
        self.side_label = Label(text=f"{self.side.upper()} order")

        self.side_box.add_widget(self.side_btn)
        self.side_box.add_widget(self.side_label)

        self.place_order_box.add_widget(self.side_box)


        # Show current total amount of currency if active trade available.
        self.amount_info_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.1))
        
        self.amount_info_label = Label(text=f"{self.symbol.replace('/USDT', '')} available:")

        order = self.check_existing_trade()
        if order:
            total_amount = order['total_amount']
        else:
            total_amount = 0
            
        self.total_amount_label = Label(text=f"{total_amount:.8f}")

        self.amount_info_box.add_widget(self.amount_info_label)
        self.amount_info_box.add_widget(self.total_amount_label)

        self.place_order_box.add_widget(self.amount_info_box)


        # Show total value of an active trade.
        self.balance_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.12))
        
        self.balance_label = Label(text='total trade value:')

        if order:
            balance = order['total_amount'] * self.current_price
        else:
            balance = 0

        balance_value = Label(text=f"{balance:.2f} $")

        self.balance_box.add_widget(self.balance_label)
        self.balance_box.add_widget(balance_value)

        self.place_order_box.add_widget(self.balance_box)


        # Get the desired amount for the trade.
        self.amount_box = CustomBox(orientation='horizontal',
                                padding=(10,10,10,10), spacing=10,
                                size_hint=(1, 0.18))
        
        self.amount_label = Label(text='amount:')
        self.text_input = TextInput(multiline=False, text=f"{self.amount}")  
        self.text_input.bind(on_text_validate=self.update_buy_amount)  
        self.text_input.bind(on_focus=self.on_amount_focus)

        self.amount_box.add_widget(self.amount_label)
        self.amount_box.add_widget(self.text_input)

        self.place_order_box.add_widget(self.amount_box)


        # Get the desired amount in usd for the trade.
        self.amount_usd_box = CustomBox(orientation='horizontal',
                                    padding=(10,10,10,10), spacing=10,
                                    size_hint=(1, 0.18))
        
        self.amount_usd_label = Label(text='amount in $:')

        if self.side == 'buy':
            self.text_input_usd = TextInput(multiline=False,
                                            text=f"{self.buy_amount_usd}") 
            self.text_input_usd.bind(on_text_validate=self.update_buy_amount)
            self.text_input_usd.bind(on_focus=self.on_amount_focus)
        elif self.side == 'sell':
            self.text_input_usd = Label(text=f"{self.buy_amount_usd}")
        
        self.amount_usd_box.add_widget(self.amount_usd_label)
        self.amount_usd_box.add_widget(self.text_input_usd)

        self.place_order_box.add_widget(self.amount_usd_box)


        # Show available usdt amount.
        self.available_usdt_box = CustomBox(orientation='horizontal',
                                    padding=(10,10,10,10), spacing=10,
                                    size_hint=(1, 0.15))

        self.available_usdt_label = Label(text='USDT available:')
        self.available_usdt_value = Label(text=f"{self.balances['USDT']:.2f} $")

        self.available_usdt_box.add_widget(self.available_usdt_label)
        self.available_usdt_box.add_widget(self.available_usdt_value)

        self.place_order_box.add_widget(self.available_usdt_box)


        # Ordertype related
        self.order_type_box = CustomBox(orientation='horizontal',
                                padding=(10,10,10,10), spacing=10,
                                size_hint=(1, 0.2))
        
        # Show only if side is 'buy'
        if self.side == 'buy':
            self.order_type_btn = RoundedButton(text='market order')
            self.order_type_btn.bind(on_release=self.toggle_order_type)
            self.order_type_box.add_widget(self.order_type_btn)
            self.order_type_box.add_widget(Label())
        else:
            self.order_type_box.add_widget(Label())

        self.place_order_box.add_widget(self.order_type_box)


        # Stoploss related
        self.stoploss_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.15))
        
        self.stoploss_button = RoundedButton(text='set stoploss')
        self.stoploss_button.bind(on_release=self.set_stoploss)

        self.stoploss_box.add_widget(self.stoploss_button)
        self.stoploss_box.add_widget(Label())

        
        # Take profit related
        self.take_profit_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.15))
        
        self.take_profit_button = RoundedButton(text='set take profit')
        self.take_profit_button.bind(on_release=self.set_take_profit)

        self.take_profit_box.add_widget(self.take_profit_button)
        self.take_profit_box.add_widget(Label())

        # Place boxes
        self.place_order_box.add_widget(self.take_profit_box)
        self.place_order_box.add_widget(self.stoploss_box)


        # DCA related
        self.dca_box = CustomBox(orientation='horizontal',
                                padding=(10,10,10,10), spacing=10,
                                size_hint=(1, 0.2))
        
        self.dca_label = Label()
        if self.side == 'buy':
            self.dca_btn = RoundedButton(text='DCA automation')
            self.dca_btn.bind(on_release=self.open_dca_popup)
            self.dca_box.add_widget(self.dca_btn)
            self.dca_box.add_widget(self.dca_label)
        else:
            self.dca_box.add_widget(self.dca_label)

        self.place_order_box.add_widget(self.dca_box)


        # Button box for return and buy buttons.
        self.button_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.1))
        
        self.return_button = RoundedButton(text='close')
        self.return_button.bind(on_release=self.return_to_mainview)

        self.execute_button = RoundedButton(text='execute buy order!',
                                            background_color=(0, 0.9, 0.1))
        
        if self.side == 'sell':
            self.execute_button.text = 'execute sell order!'
            self.execute_button.background_color = (0.95, 0.35, 0.1)

        self.execute_button.bind(on_release=self.place_order)

        self.button_box.add_widget(self.return_button)
        self.button_box.add_widget(self.execute_button)


        # Create the main layout.
        self.main_layout = BoxLayout(orientation='vertical',
                                     padding=(10,10,10,10), spacing=10)
          
        self.main_layout.add_widget(self.place_order_box)  
        self.main_layout.add_widget(self.button_box)  

        self.add_widget(self.main_layout)

    def update_view(self, *args):
        self.input_values['buy_amount'] = self.text_input.text
        self.input_values['buy_amount_usd'] = self.text_input_usd.text
        if hasattr(self, 'limit_textbox'):
            self.input_values['limit_price'] = self.limit_textbox.text

        self.symbol_box.clear_widgets()
        self.balance_box.clear_widgets()
        self.amount_info_box.clear_widgets()
        self.amount_box.clear_widgets()
        self.amount_usd_box.clear_widgets()
        self.side_box.clear_widgets()
        self.order_type_box.clear_widgets()
        self.available_usdt_box.clear_widgets()
        self.dca_box.clear_widgets()
        self.button_box.clear_widgets()
        
        # Remove stoploss_box and take_profit_box if they exist
        if hasattr(self, 'stoploss_box') and self.stoploss_box in self.place_order_box.children:
            self.place_order_box.remove_widget(self.stoploss_box)
            
        if hasattr(self, 'take_profit_box') and self.take_profit_box in self.place_order_box.children:
            self.place_order_box.remove_widget(self.take_profit_box)
        
        if hasattr(self, 'dca_box') and self.dca_box in self.place_order_box.children:
            self.place_order_box.remove_widget(self.dca_box)
        
        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices
        self.current_price = self.prices[self.symbol]

        if self.side == 'sell':
            self.order_type = 'market'

        order = self.check_existing_trade()
        if order:
            if order['dca']:
                self.place_order_label.text = f"DCA automation active for {order['symbol']}!"
                self.symbol_label.text = f"{order['symbol']}"
                self.symbol_box.add_widget(self.symbol_btn)
                self.symbol_box.add_widget(self.symbol_label)
                self.button_box.add_widget(self.return_button)
                return

        self.place_order_label.text = f"place order for {self.symbol}        current price: {self.current_price:.2f} $"

        self.symbol_btn = RoundedButton(text='chose trading-pair')
        self.symbol_btn.bind(on_release=self.open_symbol_popup)
        
        self.symbol_label = Label(text=f"{self.symbol}", font_size=24)

        self.load_trade_attributes()

        self.amount_info_label = Label(text=f"{self.symbol.replace('/USDT', '')} available:")

        self.available_usdt_value = Label(text=f"{self.balances['USDT']:.2f} $")
        
        if self.side == 'buy':
            self.available_usdt_box.add_widget(self.available_usdt_label)
            self.available_usdt_box.add_widget(self.available_usdt_value)

        if order:
            total_amount = order['total_amount']
            self.stoploss = order['stoploss']
            self.take_profit = order['take_profit']
        else:
            total_amount = 0
        
        self.total_amount_label = Label(text=f"{total_amount:.8f}")

        self.text_input = TextInput(multiline=False,
                                text=self.input_values.get('buy_amount', ''))

        self.text_input.bind(on_text_validate=self.update_buy_amount)
        self.text_input.bind(on_focus=self.on_amount_focus)

        if self.side == 'buy':
            self.text_input_usd = TextInput(multiline=False,
                            text=self.input_values.get('buy_amount_usd', ''))
            
            self.text_input_usd.bind(on_text_validate=self.update_buy_amount)
            self.text_input_usd.bind(on_focus=self.on_amount_focus)

        elif self.side == 'sell':
            self.text_input_usd = Label(text=self.input_values.get('buy_amount_usd', ''))

        # Stoploss/Takeprofit related
        if self.side == 'buy':
            # Add stoploss/takeprofit buttons only if side is 'buy'
            if not order:
                self.stoploss_box = CustomBox(orientation='horizontal',
                                            padding=(10,5,10,5), spacing=5,
                                            size_hint=(1, 0.17))
                self.stoploss_button = RoundedButton(text='set stoploss')
                self.stoploss_button.bind(on_release=self.set_stoploss)

                self.stoploss_box.add_widget(self.stoploss_button)
                self.stoploss_label = Label()
                if self.stoploss == 0: 
                    self.stoploss_label.text = 'no stoploss set'
                else:
                    self.stoploss_label.text = f"stoploss: {self.stoploss:.2}    sell at: ~{(self.current_price * (1 + self.stoploss)):.4f} $/ {self.symbol.replace('/USDT', '')}"

                self.take_profit_box = CustomBox(orientation='horizontal',
                                            padding=(10,5,10,5), spacing=5,
                                            size_hint=(1, 0.17))
                
                self.take_profit_button = RoundedButton(text='set take profit')
                self.take_profit_button.bind(on_release=self.set_take_profit)

                self.take_profit_box.add_widget(self.take_profit_button)

                self.take_profit_label = Label()
                if self.take_profit == 0: 
                    self.take_profit_label.text = 'no take profit set'
                else:
                    self.take_profit_label.text = f"take profit: {self.take_profit:.2}    sell at: ~{(self.current_price * (1 + self.take_profit)):.4f} $/ {self.symbol.replace('/USDT', '')}"

                self.take_profit_box.add_widget(self.take_profit_label)
                self.place_order_box.add_widget(self.take_profit_box)

                self.stoploss_box.add_widget(self.stoploss_label)
                self.place_order_box.add_widget(self.stoploss_box)
                
        elif self.side == 'sell':
            self.text_input_usd = Label(text=f"{self.buy_amount_usd}")

        self.amount_info_box.add_widget(self.amount_info_label)
        self.amount_info_box.add_widget(self.total_amount_label)

        if order:
            balance = order['total_amount'] * self.current_price
        else:
            balance = 0

        balance_value = Label(text=f"{balance:.2f} $")

        self.balance_box.add_widget(self.balance_label)
        self.balance_box.add_widget(balance_value)

        # Check if less than minimum buy amount
        if total_amount * self.current_price < self.minimum_amount:
            self.side = 'buy' 
            self.side_label.text = 'place BUY order'
            self.side_btn.disabled = True  
        else:
            self.side_label.text = f"create {self.side.upper()} order"
            self.side_btn.disabled = False  

        self.symbol_box.add_widget(self.symbol_btn)
        self.symbol_box.add_widget(self.symbol_label)

        # Order type related
        if self.side == 'buy':
            if self.order_type == 'market':
                self.order_type_btn = RoundedButton(text='market order')
                self.order_type_btn.bind(on_release=self.toggle_order_type)
                self.order_type_box.add_widget(self.order_type_btn)
                self.order_type_box.add_widget(Label())
            else:
                self.order_type_btn = RoundedButton(text='limit order')
                self.order_type_btn.bind(on_release=self.toggle_order_type)
                self.limit_textbox = TextInput(multiline=False,
                                hint_text=f"Enter limit {self.side} price here")
                self.limit_textbox.text = self.input_values.get('limit_price', '')
                self.limit_textbox.bind(on_text_validate=self.update_limit_price)
                self.order_type_box.add_widget(self.order_type_btn)
                self.order_type_box.add_widget(self.limit_textbox)
        else:
            self.order_type_box.clear_widgets()
            self.order_type_box.add_widget(Label())
            
        if self.side == 'sell':
            wholesale_btn = RoundedButton(text='sell all')
            wholesale_btn.bind(on_release=self.set_wholesale)
            self.amount_box.add_widget(wholesale_btn)
            self.amount_usd_box.add_widget(Label())

        self.amount_box.add_widget(self.amount_label)
        self.amount_box.add_widget(self.text_input)

        self.amount_usd_box.add_widget(self.amount_usd_label)
        self.amount_usd_box.add_widget(self.text_input_usd)

        if self.trade_existing:
            self.side_box.add_widget(self.side_btn)
        else:
            self.side_box.add_widget(Label())
        self.side_box.add_widget(self.side_label)

        # DCA related
        if self.side == 'buy' and not order:
            self.dca_box.add_widget(self.dca_btn)
            self.dca_label.text='no dca automation set'
            if not self.dca_settings:
                self.dca_box.add_widget(self.dca_label)
            else:
                self.dca_box.add_widget(self.dca_label)
                self.dca_label.text=f"total invest: {self.dca_settings['max_invest']}$    $/buy: {self.dca_settings['usd_per_buy']}$    interval: {self.dca_settings['dca_interval']} days"
                if self.dca_settings['dca_buyprice'] > 0:
                    self.dca_label.text += f"    price: {self.dca_settings['dca_buyprice']}$"
        else:
            self.dca_box.add_widget(Label())
            
        self.place_order_box.add_widget(self.dca_box)

        self.execute_button = RoundedButton(text='execute buy order!',
                                            background_color=(0, 0.8, 0.1))
        
        if self.side == 'sell':
            self.execute_button = RoundedButton(text='execute sell order!',
                                            background_color=(0.95, 0.2, 0.1))
            
        self.execute_button.bind(on_release=self.place_order)

        self.button_box.add_widget(self.return_button)
        self.button_box.add_widget(self.execute_button)

        if self.trade_existing:
            if self.side == 'buy':
                self.execute_button.text = 'execute BUY order!'
            else:
                self.execute_button.text = 'execute SELL order!'
        else:
            self.execute_button.text = 'execute BUY order!'
    
    # Load attributes for existing trade.
    def load_trade_attributes(self):
        self.trade_existing = self.check_existing_trade()
        if self.trade_existing:
            self.stoploss = self.trade_existing['stoploss']
            self.stoploss_price = self.trade_existing['stoploss_price']
            self.take_profit = self.trade_existing['take_profit']
            self.take_profit_price = self.trade_existing['take_profit_price']
            self.dca  = self.trade_existing['dca']
            self.total_amount = self.trade_existing['total_amount']
            self.total_usd_invested = self.trade_existing['total_amount_usd']
        else:
            self.stoploss_price = 0
            self.take_profit_price = 0
            self.total_amount = 0
            self.total_amount_usd = 0
            self.dca = {}
    
    # Calc the price/amount to display in other textbox if a value is entered.
    def update_buy_amount(self, instance):
        try:
            # Check textbox source
            if instance == self.text_input:
                self.amount = float(self.text_input.text)
                self.buy_amount_usd = self.amount * self.current_price
                self.text_input_usd.text = f"{self.buy_amount_usd:.2f}"
            elif instance == self.text_input_usd:
                self.buy_amount_usd = float(self.text_input_usd.text)
                self.amount = self.buy_amount_usd / self.current_price
                self.text_input.text = f"{self.amount:.6f}"
                
        except ValueError:
            self.logger.error("Invalid input. Please enter a valid number.")

            self.amount = 0
            self.buy_amount_usd = 0
            self.text_input.text = ''
            self.text_input_usd.text = ''
    
    def on_amount_focus(self, instance, value):
        """Handle focus change for the amount input."""
        if not value:  
            self.update_buy_amount(instance)

    def update_limit_price(self, instance):
        try:
            self.limit_price = float(self.limit_textbox.text)
            self.limit_textbox.text = str(self.limit_price)

        except ValueError:
            self.limit_price = 0
            self.limit_textbox.text = ''

    # Switch order side: buy/sell
    def toggle_order_side(self, instance):
        sell_available = self.check_existing_trade()
        if sell_available:
            if self.side == 'buy':
                self.side = 'sell'
            else:
                self.side = 'buy'
        else:
            self.side = 'buy'
        self.update_view()
    
    # Switch ordertype: market/limit
    def toggle_order_type(self, instance):
        if self.order_type == 'market':
            self.order_type = 'limit'
        else:
            self.order_type = 'market'
        self.update_view()

    # Chose the total amount available when selling a trade manually.
    def set_wholesale(self, instance):
        self.wholesale = True
        existing_trade = self.check_existing_trade()
        self.text_input.text = str(existing_trade['total_amount'])
        self.amount = existing_trade['total_amount']
        self.buy_amount_usd = self.amount * self.current_price
        self.text_input_usd.text = f"{self.buy_amount_usd:.2f}"

    def set_stoploss(self, instance):
        popup = StoplossPopup(self, self.current_price, show_trailing=False,
                              size_hint=(0.5, 0.4))
        popup.open()
    
    def update_stoploss(self, stoploss_value, stoploss_price):
        self.stoploss = stoploss_value
        self.stoploss_price = stoploss_price  
        self.update_view()

    def set_take_profit(self, instance):
        popup = TakeprofitPopup(self, self.current_price, show_trailing=False, size_hint=(0.5, 0.4))
        popup.open()

    def update_take_profit(self, takeprofit_value, takeprofit_price):
        self.take_profit = takeprofit_value
        self.take_profit_price = takeprofit_price
        self.update_view()

    def open_dca_popup(self, instance):
        if self.trade_existing:
            self.dca_popup = DCAPopup(self.trade_existing, size_hint=(0.5, 0.55))
        else:
            self.dca_popup = DCAPopup(self, size_hint=(0.5, 0.55))
        self.dca_popup.open()

    def update_dca_dict(self, data):
        dca_settings = data
        if dca_settings:
            if dca_settings['usd_per_buy'] > 0 and dca_settings['dca_interval'] > 0:
                self.dca_settings = data
            else:
                self.dca_settings = {}

        Clock.schedule_once(self.update_view)

    # Execute the manual buy/sell order
    def place_order(self, instance=None, existing=None, bot_order=None):
        if self.app.is_startup:
            self.open_popup(text='App in startup mode\nplease try again..',
                            title='Not possible to place order!')
            
            self.app.sm.current = 'main_view'
            return
        
        existing_trade = self.check_existing_trade()
        symbol = self.symbol.replace('/USDT', '')
        amount = self.amount

        if self.side == 'sell':
            if existing_trade:
                transaction_fee = 0.001
                amount = amount * (1 - transaction_fee)

                # Ensure not selling more than available
                if amount > existing_trade['total_amount']:         
                    self.logger.info(f"selling all coins for {symbol}")
                    amount = self.app.balances.get(symbol, 0) * (1 - transaction_fee)
        
        self.current_price = self.app.get_current_price(symbol)
        
        if self.current_price <= 0:
            self.logger.error("Error: Current price is not valid.")
            return
        
        if (amount * self.current_price) < 10:
            self.open_popup(text='Minimum order size > 10$', title='Failed placing order!')
            return

        if self.side == 'buy':
            usdt = self.app.balances['USDT']
            if usdt <= amount * self.current_price:
                self.open_popup(text='Funds not sufficient :D', title='Failed placing order!')     
                if bot_order:
                    self.app.send_telegram_message(f"Funds not sufficient :D\nTotal available: {usdt:.2f} USDT")
                return      

        # Handle market orders
        if self.order_type == 'market':
            try:
                self.buy_order = self.app.exchange.create_order(
                    symbol=self.symbol,
                    type='market',
                    side=self.side,
                    amount=amount,
                    price=self.current_price)
                
                # Check if order is done.
                if self.buy_order['status'] == 'closed':
                    if self.side == 'buy':        
                        self.save_buy_order()  
                        self.open_popup(text=f"{self.order_type.capitalize()} Buy order filled:    ~{amount:.4f} {self.symbol}   for {(amount * self.current_price):.2f}$   at price: {self.current_price:.2f}$",
                                                title='Buy order successul!')
                        if bot_order:
                            self.app.send_telegram_message(f"Buy order filled: {amount} {self.symbol} ({(amount * self.current_price):.2f}$)")

                    elif self.side == 'sell':
                        self.save_sell_order(existing_trade, amount, sell_reason='manual sale')
                        self.open_popup(text=f"{self.order_type.capitalize()} SELL order filled:    {amount:.4f} {symbol}   at price: {self.current_price}$   for ~{(amount * self.current_price):.2f}$",
                                            title='Sell order successful!')
                        if bot_order:
                            self.app.send_telegram_message(f"Sell order filled: {amount} {self.symbol} ({(amount * self.current_price):.2f}$)")

                # Add the orders current price to prices-dict if not existing.
                if not self.symbol in self.app.prices:
                    self.app.prices[self.symbol] = self.current_price
                    
            except Exception as e:
                if existing:
                    self.logger.error(f"Error placing market order for {self.symbol}: {e}")

                self.open_popup(text=f"Failed placing order: \n{e}",
                                    title='Failed placing order!')
        
        # Handle limit buy-orders
        elif self.order_type == 'limit':
            try:
                self.buy_order = self.app.exchange.create_order(
                    symbol=self.symbol,
                    type='limit',
                    side=self.side,
                    amount=amount,
                    price=self.limit_price)

                self.save_limit_order()  
               
                # Add the orders current price to prices-dict if not existing.
                if not self.symbol in self.app.prices:
                    self.app.prices[self.symbol] = self.current_price
                    
            except Exception as e:
                if existing:
                    self.logger.error(f"Error placing limit order for {self.symbol}: {e}")

                self.open_popup(text=f"Failed placing order: \n{e}",
                                    title='Failed placing order!')

        Clock.schedule_once(self.app.update_views)
        self.app.sm.current = 'main_view'

    def save_limit_order(self):
        if not self.trade_existing:
            order = {
                    'open_since': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                    'symbol': self.symbol,
                    'total_amount': 0,
                    'total_amount_usd': self.buy_amount_usd,
                    'stoploss': self.stoploss,
                    'stoploss_price': 0,
                    'trailing_stop': self.trailing_stop,
                    'trailing_if_profit_reached': False,
                    'trailing_stop_value': 0,
                    'take_profit': self.take_profit,
                    'take_profit_price': 0,
                    'sell_reason': '',
                    'buy_fees': 0,
                    'sell_fees': 0,
                    'time_price_data': {datetime.now().strftime("%Y-%m-%d_%H:%M:%S"): self.limit_price},
                    'dca': self.dca_settings,
                    'buys': [{
                        'order_type': 'limit',
                        'order_side': self.side,
                        'buy_price': self.limit_price,
                        'amount': 0,
                        'amount_usd': self.buy_amount_usd,
                        'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                        'id': self.buy_order['id'],
                        'buy_reason': 'manual limit buy order'
                        }], 
                    'sales': []
                    }

            self.app.trades['pending_orders'].append(order)

        else:
            order = {
                    'symbol': self.symbol,
                    'buys': [{
                        'order_type': 'limit',
                        'order_side': self.side,
                        'buy_price': self.limit_price,
                        'amount': 0,
                        'amount_usd': self.buy_amount_usd,
                        'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                        'id': self.buy_order['id'],
                        'buy_reason': 'manual limit buy order'
                        }],
                    'sales': []
                    }

            self.app.trades['pending_orders'].append(order)

        Clock.schedule_once(self.app.update_views)
        self.app.save_trades_db()

    # Save market buy-order
    def save_buy_order(self):
        self.trade_existing = self.check_existing_trade()
        with self.app.lock:
                if not self.trade_existing:
                    order = {
                            'open_since': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                            'symbol': self.symbol,
                            'total_amount': self.amount,
                            'total_amount_usd': self.amount * self.current_price,
                            'stoploss': self.stoploss,
                            'stoploss_price': self.current_price * (1 + self.stoploss) if not self.stoploss == 0 else 0,
                            'trailing_stop': self.trailing_stop,
                            'trailing_if_profit_reached': False,
                            'trailing_stop_value': 0,
                            'take_profit': self.take_profit,
                            'take_profit_price': self.current_price * (1 + self.take_profit) if not self.take_profit == 0 else 0,
                            'sell_reason': '',
                            'buy_fees': self.amount * self.current_price * 0.001,
                            'sell_fees': 0,
                            'time_price_data': {datetime.now().strftime("%Y-%m-%d_%H:%M:%S"): self.current_price},
                            'dca': self.dca_settings,
                            'buys': [{
                                'order_type': self.order_type,
                                'order_side': self.side,
                                'buy_price': self.current_price,
                                'amount': self.amount,
                                'amount_usd': self.amount * self.current_price,
                                'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                                'id': self.buy_order['id'],
                                'buy_reason': 'manual market buy order'
                                }], 
                            'sales': []
                            }

                    self.app.trades['active_trades'].append(order)
                  
                else:
                    # Update existing order
                    existing_order = self.trade_existing
                    existing_order['total_amount'] += self.amount
                    existing_order['total_amount_usd'] += self.amount * self.current_price
                            
                    existing_order['buy_fees'] += self.amount * self.current_price * 0.001

                    if existing_order['dca']:
                        existing_order['dca']['last_time_buyed'] = datetime.now().strftime("%Y-%m-%d_%H:%M:%S")
                        existing_order['dca']['total_buyed'] += self.amount * self.current_price
                            
                    existing_order['buys'].append({
                        'order_type': self.order_type,
                        'order_side': self.side,
                        'buy_price': self.current_price,
                        'amount': self.amount,
                        'amount_usd': self.amount * self.current_price,
                        'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                        'id': self.buy_order['id'],
                        'buy_reason': 'manual market buy order'
                    })
                
                    # # Recalculate the average buy price
                    # new_avg_price = self.get_average_buyprice(existing_order)

                    # # Update stoploss and take profit based on new average buy price
                    # if new_avg_price:
                    #     if not existing_order['stoploss'] == 0:
                    #         existing_order['stoploss_price'] = new_avg_price * (1 + existing_order['stoploss'])
                    #     if not existing_order['take_profit'] == 0:
                    #         existing_order['take_profit_price'] = new_avg_price * (1 + existing_order['take_profit'])

                self.app.save_trades_db()  
        
    # Save market sell-order
    def save_sell_order(self, existing_trade, sell_amount, sell_reason):
        with self.app.lock:
            existing_trade['total_amount'] -= sell_amount
            existing_trade['total_amount_usd'] -= sell_amount * self.current_price
            existing_trade['sell_fees'] += sell_amount * self.current_price * 0.001

            sell_order = {
                    'order_type': self.order_type,
                    'order_side': self.side,
                    'amount': sell_amount,
                    'sell_price': self.current_price,
                    'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                    'id': self.buy_order['id'],
                    'sell_reason': sell_reason
                    }
            
            existing_trade['sales'].append(sell_order)
            self.app.save_trades_db()

            # Remove the trade if the total amount is below minimum
            if existing_trade['total_amount'] * self.current_price <= self.minimum_amount:
                self.app.trades['trade_history'].append(existing_trade)
                self.app.trades['active_trades'].remove(existing_trade)

            self.app.save_trades_db()

    def check_existing_trade(self):
        for i in self.app.trades['active_trades']:
            if self.symbol == i['symbol']:
                return i
        return False
    
    def get_existing_order(self):
        for i in self.app.trades['active_trades']:
            if i['active_trades']['symbol'] == self.symbol:
                return i

    def get_average_buyprice(self, trade):
        if trade:
            total_cost = 0
            total_amount = 0

            for buy_order in trade['buys']:
                amount = buy_order['amount']
                price = buy_order['buy_price']
                total_cost += amount * price  
                total_amount += amount  

            average_price = total_cost / total_amount  
            return average_price

        else:
            return None
        
    # Opens popup, listing the allowed trading-pairs to choose from.
    def open_symbol_popup(self, instance):
        popup = SymbolPopup(self.app.allowed_pairs, self, title='Choose trading-pair',
                            size_hint=(0.5, 0.7))
        popup.open()

    def return_to_mainview(self, instance):
        self.hide_symbol_btn = False
        self.app.sm.current = 'main_view'
        Clock.schedule_once(self.app.update_views)

    def open_popup(self, text, title=''):
        # Schedule the popup creation on the main thread
        Clock.schedule_once(lambda dt: self._show_popup(text, title))

    def _show_popup(self, text, title):
        # Popup to show success-/failmessages
        popup = Popup(content=Label(text=text), title=title,
                      size_hint=(0.6, 0.25), title_align='center')
        
        if popup.title == 'Failed placing order!':
            self.amount = 0
            self.buy_amount_usd = 0
            self.text_input.text = ''
            self.text_input_usd.text = ''
  
        popup.open()
        Clock.schedule_once(lambda dt: popup.dismiss(), 3)

    def on_enter(self):
        self.app.sm.transition=FadeTransition()

        if not self.hide_symbol_btn:
            self.side = 'buy'
        self.stoploss = 0
        self.take_profit = 0
        self.amount = 0
        self.buy_amount_usd = 0
        self.text_input.text = ''
        self.text_input_usd.text = ''
        self.dca_settings = {}

        self.limit_price = 0
        if hasattr(self, 'limit_textbox'):
            self.limit_textbox.text = ''

        if hasattr(self, 'dca_label'):
            self.dca_label.text = 'no dca automation set'


class SymbolPopup(Popup):
    """Small popup with buttons to chose one of the allowed trading-pairs."""
    def __init__(self, coins, order_view, **kwargs):
        super(SymbolPopup, self).__init__(**kwargs)

        self.order_view = order_view
        layout = CustomBox(orientation='vertical', padding=(10,10,10,10), spacing=10)
        currencies = coins

        for i in currencies:
            btn = RoundedButton(text=i)
            btn.bind(on_release=self.on_crypto_select)
            layout.add_widget(btn)

        self.content = layout

    def on_crypto_select(self, instance):
        self.order_view.symbol = instance.text
        trade = self.order_view.check_existing_trade()

        if trade:
            self.order_view.stoploss = trade['stoploss']
            self.order_view.take_profit = trade['take_profit']
        else:
            self.order_view.stoploss = 0
            self.order_view.take_profit = 0
        
        self.order_view.side = 'buy'
        self.order_view.buy_amount = 0
        self.order_view.buy_amount_usd = 0
        self.order_view.text_input.text = ''
        self.order_view.text_input_usd.text = ''

        self.order_view.update_view()  

        self.dismiss()

