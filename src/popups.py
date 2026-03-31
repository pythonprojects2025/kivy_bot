from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.clock import Clock
from datetime import datetime

from rounded_button import RoundedButton
from custom_box import CustomBox


class DCAPopup(Popup):
    """This popup allows the user to set up automated buys in intervals."""

    def __init__(self, view, **kwargs):
        super(DCAPopup, self).__init__(**kwargs)
        self.view = view
        self.title = 'Set DCA Automation'
        self.title_align = 'center'
        
        self.max_invest = 0
        self.usd_per_buy = 0
        self.dca_interval = 0
        self.dca_buyprice = 0
        
        layout = CustomBox(orientation='vertical', padding=(10, 10, 10, 10),
                           spacing=10)

        # Set total investment, if set to 0: unlimited.
        self.total_invest_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 1))
        
        self.total_invest_label = Label(text='Set max investment:')
        self.total_invest_textinput = TextInput(multiline=False,
                                            hint_text='Enter total investment') 
        
        self.total_invest_textinput.bind(text=self.on_total_invest_input)

        self.total_invest_box.add_widget(self.total_invest_label)
        self.total_invest_box.add_widget(self.total_invest_textinput)
        layout.add_widget(self.total_invest_box)


        # Set size of buy-tranche.
        self.usd_per_buy_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 1))
        
        self.usd_per_buy_label = Label(text='Set amount per buy in $:')
        self.usd_per_buy_textinput = TextInput(multiline=False,
                                        hint_text='Enter order size per buy') 
        
        self.usd_per_buy_textinput.bind(text=self.on_usd_per_buy_input) 

        self.usd_per_buy_box.add_widget(self.usd_per_buy_label)
        self.usd_per_buy_box.add_widget(self.usd_per_buy_textinput)
        layout.add_widget(self.usd_per_buy_box)


        # Set the buy-interval in days.
        self.dca_interval_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 1))
        
        self.dca_interval_label = Label(text='Set buy interval in days:')
        self.dca_interval_textinput = TextInput(multiline=False,
                                            hint_text='days until next buy') 
        
        self.dca_interval_textinput.bind(text=self.on_dca_interval_input)

        self.dca_interval_box.add_widget(self.dca_interval_label)
        self.dca_interval_box.add_widget(self.dca_interval_textinput)
        layout.add_widget(self.dca_interval_box)


         # Set the buyprice for dca buys, if desired.
        self.dca_buyprice_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 1))
        
        self.dca_buyprice_label = Label(text='Set buy-price limit:')
        self.dca_buyprice_textinput = TextInput(multiline=False,
                                            hint_text='enter price') 
        
        self.dca_buyprice_textinput.bind(text=self.on_dca_buyprice_input)

        self.dca_buyprice_box.add_widget(self.dca_buyprice_label)
        self.dca_buyprice_box.add_widget(self.dca_buyprice_textinput)
        layout.add_widget(self.dca_buyprice_box)


        # Button box.
        self.button_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 1))
        
        self.return_button = RoundedButton(text='close')
        self.return_button.bind(on_release=self.close_pop)

        self.set_dca_btn = RoundedButton(text='set dca automation')
        self.set_dca_btn.bind(on_release=self.set_dca_automation)

        self.del_dca_btn = RoundedButton(text='delete automation')
        self.del_dca_btn.bind(on_release=self.del_dca_automation)

        self.button_box.add_widget(self.return_button)
        self.button_box.add_widget(self.del_dca_btn)
        self.button_box.add_widget(self.set_dca_btn)
        
        layout.add_widget(self.button_box)

        self.content = layout

    def on_total_invest_input(self, instance, value):
        try:
            max_invest = int(value)   
            self.max_invest = max_invest
        except ValueError:
            self.total_invest_textinput.text = '' 
            self.max_invest = 0

    def on_usd_per_buy_input(self, instance, value):
        try:
            per_buy = int(value)   
            self.usd_per_buy = per_buy
        except ValueError:
            self.usd_per_buy_textinput.text = '' 
            self.usd_per_buy = 0
            
    def on_dca_interval_input(self, instance, value):
        try:
            interval = int(value)   
            self.dca_interval = interval
        except ValueError:
            self.dca_interval_textinput.text = '' 
            self.dca_interval = 0
            
    def on_dca_buyprice_input(self, instance, value):
        try:
            buy_price = float(value) 
            self.dca_buyprice = buy_price
        except ValueError:
            self.dca_buyprice_textinput.text = '' 
            self.dca_buyprice = 0

    # Save the DCA-settings
    def set_dca_automation(self, instance):
        # Check if all required values are entered and open errorpopup if not.
        if self.max_invest == 0 or self.max_invest == None or self.usd_per_buy == 0 or self.dca_interval == 0:
            text = 'at least required:\n\nmax investment\nusd per buy\nbuy interval\n\nbuy-price is optional'
            popup = Popup(title='error saving DCA settings!', size_hint=(0.8, 0.3),
                            title_align='center', content=Label(text=text))

            popup.open()
            Clock.schedule_once(lambda dt: popup.dismiss(), 4)
            return

        if self.view.name == 'trade_view':
            data = {
                'max_invest': self.max_invest if self.max_invest else 0,
                'total_buyed': 0,
                'usd_per_buy': self.usd_per_buy if self.usd_per_buy else 0,
                'dca_interval': self.dca_interval if self.dca_interval else 0,
                'last_time_buyed': self.view.trade['buys'][-1]['date'],
                'dca_buyprice': self.dca_buyprice
                }

            self.view.update_dca_dict(data)
        elif self.view.name == 'place_order_view':
            data = {
                'max_invest': self.max_invest if self.max_invest else 0,
                'total_buyed': 0,
                'usd_per_buy': self.usd_per_buy if self.usd_per_buy else 0,
                'dca_interval': self.dca_interval if self.dca_interval else 0,
                'last_time_buyed': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                'dca_buyprice': self.dca_buyprice
                }
            self.view.update_dca_dict(data)
        self.dismiss()
    
    # Delete existing dca-settings.
    def del_dca_automation(self, instance):
        if self.view.name == 'place_order_view':
            self.view.dca_settings = {}
            self.view.dca_buyprice = 0
            self.view.dca_label.text = 'no dca automation set'
        else:
            self.dca = {}
    
            # Reset DCA info labels
            if hasattr(self.view, 'max_invest_label'):
                self.view.max_invest_label.text = 'no automation set'
            if hasattr(self.view, 'usd_per_buy_label'):
                self.view.usd_per_buy_label.text = ''
            if hasattr(self.view, 'buy_interval_label'):
                self.view.buy_interval_label.text = ''
            if hasattr(self.view, 'dca_buyprice_label'):
                self.view.dca_buyprice_label.text = ''
          
        data = {}
        self.view.update_dca_dict(data)
        self.dismiss()

    def close_pop(self, instance):
        self.dismiss()
    
    def on_open(self):
        # set existing values if available
        if self.view.name == 'trade_view':
            dca_data = self.view.trade.get('dca', {}) if hasattr(self.view, 'trade') else {}
            # max_invest
            max_invest_value = dca_data.get('max_invest', 0)
            self.total_invest_textinput.text = str(max_invest_value) if max_invest_value > 0 else ''
            self.max_invest = max_invest_value

            # usd_per_buy
            usd_per_buy_value = dca_data.get('usd_per_buy', 0)
            self.usd_per_buy_textinput.text = str(usd_per_buy_value) if usd_per_buy_value > 0 else ''
            self.usd_per_buy = usd_per_buy_value

            # dca_interval
            dca_interval_value = dca_data.get('dca_interval', 0)
            self.dca_interval_textinput.text = str(dca_interval_value) if dca_interval_value > 0 else ''
            self.dca_interval = dca_interval_value

            # dca_buyprice
            dca_buyprice_value = dca_data.get('dca_buyprice', 0)
            self.dca_buyprice_textinput.text = str(dca_buyprice_value) if dca_buyprice_value > 0 else ''
            self.dca_buyprice = dca_buyprice_value

        elif self.view.name == 'place_order_view':
            if self.view.dca_settings:
                dca = self.view.dca_settings
                self.total_invest_textinput.text = str(dca['max_invest'])
                self.usd_per_buy_textinput.text = str(dca['usd_per_buy'])
                self.dca_interval_textinput.text = str(dca['dca_interval'])
                self.dca_buyprice_textinput.text = str(dca['dca_buyprice'] if dca['dca_buyprice'] > 0 else '')
            else:
                self.total_invest_textinput.text = ''
                self.usd_per_buy_textinput.text = ''
                self.dca_interval_textinput.text = ''
                self.dca_buyprice_textinput.text = ''


class StoplossPopup(Popup):
    """Allows the user to set the stoploss and trailing-stoploss if desired."""
    def __init__(self, view, current_price, show_trailing, **kwargs):
        super(StoplossPopup, self).__init__(**kwargs)
        self.view = view
        self.title = 'Set Stoploss'
        self.title_align = 'center'
        self.stoploss = 0
        self.current_price = current_price  

        if show_trailing:
            self.trade = self.view.get_existing_order()
        else:
            self.trade = None

        layout = CustomBox(orientation='vertical', padding=(10, 10, 10, 10),
                            spacing=10)

        self.stoploss_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.05))
        
        self.stoploss_label = Label(text='Set Stoploss value: 0.01 = -1%')

        self.stoploss_textinput = TextInput(multiline=False,
                                            hint_text='Enter stoploss') 
        
        self.stoploss_textinput.bind(text=self.on_text_input)
        self.stoploss_textinput.bind(on_text_validate=self.set_stoploss)  

        self.sellprice_label = Label(text=f"approx sell price: {(self.current_price * (1 + self.stoploss)):.4f} $ / {self.view.symbol}")

        self.stoploss_box.add_widget(self.stoploss_label)
        self.stoploss_box.add_widget(self.stoploss_textinput)
        self.stoploss_box.add_widget(self.sellprice_label)


        # Trailing stop box
        self.trailing_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.025))

        self.trailing_button = RoundedButton(text='trailing stop is OFF')

        if show_trailing:
            if self.trade:
                if self.trade['trailing_stop'] == True:
                    self.view.trailing_stop = True
                    self.trailing_button.text = 'trailing stop is ON'
                else:
                    self.view.trailing_stop = False
                    self.trailing_button.text = 'trailing stop is OFF'

        self.trailing_button.bind(on_release=self.toggle_trailingstop)
        self.trailing_box.add_widget(self.trailing_button)


        # Button box.
        self.button_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.025))
        
        self.return_button = RoundedButton(text='close')
        self.return_button.bind(on_release=self.close_pop)

        self.change_stoploss_btn = RoundedButton(text='delete stoploss')
        self.change_stoploss_btn.bind(on_release=self.set_stoploss)

        self.button_box.add_widget(self.return_button)
        self.button_box.add_widget(self.change_stoploss_btn)
        
        layout.add_widget(self.stoploss_box)
        if show_trailing:
            layout.add_widget(self.trailing_box)
        layout.add_widget(self.button_box)

        self.content = layout

    def on_text_input(self, instance, value):
        try:
            stoploss_value = float(value)   
            if 0 <= stoploss_value <= 0.99:             
                self.stoploss = stoploss_value
                self.sellprice_label.text=f"approx sell price: {(self.current_price * (1 + self.stoploss * -1)):.4f} $ / {self.view.symbol}"
                self.change_stoploss_btn.text = "set stoploss"
            else:
                self.stoploss_textinput.text = ''
                self.stoploss = 0
                self.change_stoploss_btn.text = "delete stoploss"

        except ValueError:
            self.stoploss_textinput.text = '' 

    def set_stoploss(self, instance):
        self.stoploss *= -1  
        if not self.stoploss == 0:
            stoploss_price = self.current_price * (1 + self.stoploss) 
        else:
            stoploss_price = 0
            if self.trade:
                self.trade['stoploss'] = 0
                self.trade['stoploss_price'] = 0
                self.trade['trailing_stop_value'] = 0
                self.trade['sell_reason'] = ''
                self.view.app.save_trades_db()

        self.view.update_stoploss(self.stoploss, stoploss_price)
        self.dismiss()

    def toggle_trailingstop(self, instance):
        if self.view.trailing_stop == True:
            self.view.trailing_stop = False
            self.view.update_trailingstop(False)
        else:
            self.view.trailing_stop = True
            self.view.update_trailingstop(True)
        self.update_buttontext()

    def update_buttontext(self):
        if self.trailing_button.text == 'trailing stop is ON':
            self.trailing_button.text = 'trailing stop is OFF'
        else:
            self.trailing_button.text = 'trailing stop is ON'

    def close_pop(self, instance):
        self.dismiss()

    def on_open(self):
        self.stoploss_textinput.focus = True


class TakeprofitPopup(Popup):
    """Allows the user to set the take-profit level and enable/disable the
    trailing-stoploss if the take-profit level is reached."""
    
    def __init__(self, view, current_price, show_trailing, **kwargs):
        super(TakeprofitPopup, self).__init__(**kwargs)
        self.view = view
        self.title = 'Set Take Profit'
        self.title_align = 'center'
        self.takeprofit = 0
        self.trailing_value = 0

        if show_trailing:
            self.trailing_if_profit = self.view.trailing_if_profit_reached
            self.trade = self.view.get_existing_order()
        else:
            self.trailing_if_profit = False
            self.trade = None

        self.current_price = current_price  
        
        layout = CustomBox(orientation='vertical', padding=(10, 10, 10, 10),
                           spacing=10)

        self.takeprofit_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.08))
        
        self.takeprofit_label = Label(text='Set take profit value: 0.01 = 1%',
                                      size_hint=(1,0.5))

        self.takeprofit_textinput = TextInput(multiline=False, size_hint=(1,0.4),
                                              hint_text='Enter takeprofit') 
        
        self.takeprofit_textinput.bind(text=self.on_text_input)
        self.takeprofit_textinput.bind(on_text_validate=self.set_takeprofit)

        self.sellprice_label = Label(text=f"approx sell price: {(self.current_price * (1 + self.takeprofit)):.4f} $/ {self.view.symbol}",
                                     size_hint=(1,0.5))

        self.takeprofit_box.add_widget(self.takeprofit_label)
        self.takeprofit_box.add_widget(self.takeprofit_textinput)
        self.takeprofit_box.add_widget(self.sellprice_label)

        
        # Trailing stop box
        self.trailing_if_profit_box = CustomBox(orientation='vertical',
                                        padding=(5,5,5,0), spacing=10)

        self.trailing_if_profit_btn = RoundedButton(text='trailing stop if profit is reached: OFF')

        self.trailing_value_box = CustomBox(orientation='horizontal',
                                                padding=(0,5,0,0), spacing=10)
        
        if show_trailing:
            if self.trade:
                self.trailing_value = self.trade['trailing_stop_value']
                if self.trade['trailing_if_profit_reached'] == True:
                    self.trailing_if_profit = True
                    self.trailing_if_profit_btn.text = 'trailing stop if profit is reached: ON'
                    self.trailing_value_box.opacity = 1
                    self.trailing_value_box.disabled = False
                else:
                    self.trade['trailing_if_profit_reached'] = False
                    self.trailing_if_profit = False
                    self.trailing_if_profit_btn.text = 'trailing stop if profit is reached: OFF'
                    self.trailing_value_box.opacity = 0
                    self.trailing_value_box.disabled = True

            self.trailing_if_profit_btn.bind(on_release=self.toggle_trailing_if_profit)
            self.trailing_if_profit_box.add_widget(self.trailing_if_profit_btn)

            self.takeprofit_box.add_widget(self.trailing_if_profit_box)
            
            self.set_trailing_btn = RoundedButton(text='set trailing stop value')
            self.set_trailing_btn.bind(on_release=self.set_trailing_threshold)
            
            self.trailing_textinput = TextInput(multiline=False,
                                              hint_text='trailing stop threshold') 
            
            if self.trade:
                self.trailing_textinput.text = str(self.trade['trailing_stop_value'])
        
            self.trailing_textinput.bind(text=self.on_trailing_input)
            self.trailing_textinput.bind(on_text_validate=self.set_trailing_threshold)

            self.trailing_value_box.add_widget(self.set_trailing_btn)
            self.trailing_value_box.add_widget(self.trailing_textinput)

            self.trailing_if_profit_box.add_widget(self.trailing_value_box)

        # Button box.
        self.button_box = CustomBox(orientation='horizontal',
                                        padding=(10,5,10,10), spacing=10,
                                        size_hint=(1, 0.03))
        
        if show_trailing:
            self.button_box.size_hint = (1, 0.015)
        
        self.return_button = RoundedButton(text='close')
        self.return_button.bind(on_release=self.close_pop)

        self.change_takeprofit_btn = RoundedButton(text='delete takeprofit')
        self.change_takeprofit_btn.bind(on_release=self.set_takeprofit)

        self.button_box.add_widget(self.return_button)
        self.button_box.add_widget(self.change_takeprofit_btn)
        
        layout.add_widget(self.takeprofit_box)
        layout.add_widget(self.button_box)

        self.content = layout

    def on_text_input(self, instance, value):
        try:
            takeprofit_value = float(value)   
            if 0 <= takeprofit_value <= 0.99:             
                self.takeprofit = takeprofit_value
                self.sellprice_label.text=f"approx sell price: {(self.current_price * (1 + self.takeprofit)):.4f} $/ {self.view.symbol}"
                self.change_takeprofit_btn.text = "set takeprofit"
            else:
                self.takeprofit_textinput.text = ''
                self.takeprofit = 0
                self.change_takeprofit_btn.text = "delete takeprofit"

        except ValueError:
            self.takeprofit_textinput.text = '' 

    def set_takeprofit(self, instance):
        if not self.takeprofit == 0:
            takeprofit_price = self.current_price * (1 + self.takeprofit)
        else:
            takeprofit_price = 0
        
        self.view.update_take_profit(self.takeprofit, takeprofit_price)
        
        if self.takeprofit == 0:
            if self.trade:
                self.trade['trailing_stop_value'] = 0
                self.trade['sell_reason'] = ''
                self.view.app.save_trades_db()

        self.dismiss()
    
    def toggle_trailing_if_profit(self, instance):
        self.trailing_textinput.text = ''
        if self.view.trailing_if_profit_reached == True:
            self.trailing_if_profit = False
            self.view.trailing_if_profit_reached = False
            self.view.update_trailing_if_profit(False)
            self.trailing_value_box.opacity = 0
            self.trailing_value_box.disabled = True
            if self.trade is not None:
                self.trade['trailing_stop_value'] = 0
                self.trailing_value = 0
                self.view.app.save_trades_db()
        elif self.view.trailing_if_profit_reached == False:
            self.trailing_if_profit = False
            self.view.trailing_if_profit_reached = True
            self.view.update_trailing_if_profit(True)
            self.trailing_value_box.opacity = 1
            self.trailing_value_box.disabled = False
        self.update_buttontext()
    
    def update_buttontext(self):
        if self.trade['trailing_if_profit_reached']:
            self.trailing_if_profit_btn.text = 'trailing if profit reached is ON'
        elif not self.trade['trailing_if_profit_reached']:
            self.trailing_if_profit_btn.text = 'trailing if profit reached is OFF'
        
    def set_trailing_threshold(self, instance):
        if self.trailing_value > 0:
            self.trailing_value *= -1
        self.trade['trailing_stop_value'] = self.trailing_value
        self.view.app.save_trades_db()

    def on_trailing_input(self, instance, value):
        try:
            trailing_value = float(value)   
            if 0 <= trailing_value <= 0.99:             
                self.trailing_value = trailing_value      
            else:
                self.trailing_textinput.text = ''
                self.trailing_value = 0

        except ValueError:
            self.trailing_textinput.text = '' 

    def close_pop(self, instance):
        self.dismiss()
    
    def on_open(self):
        self.takeprofit_textinput.focus = True
