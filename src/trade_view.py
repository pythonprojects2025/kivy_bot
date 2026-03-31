from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, FadeTransition
from kivy.clock import Clock
from kivy.uix.image import Image

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import logging

from rounded_button import RoundedButton
from custom_box import CustomBox
from popups import StoplossPopup, TakeprofitPopup, DCAPopup


class TradeView(Screen):
    """Class for the trade-view: Lists all buy/sell orders, shows a graph with
    the current price, the average buyprice and stoploss/take profit levels if 
    active, the current profit and total invested in usd. Set up stoploss,
    trailing-stop, take profit and trailing-stop if profit is reached. Set up
    a DCA automation to buy tranches in a given interval."""

    def __init__(self, app, **kwargs):
        super(TradeView, self).__init__(**kwargs)
        self.app = app
        self.logger = logging.getLogger(__name__)
 
        self.symbol = self.app.current_symbol
        self.stoploss = self.app.stoploss
        self.take_profit = self.app.take_profit
        
        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices
        self.minimum_amount = self.app.minimum_amount
        
        self.trailing_stop = False
        self.trailing_if_profit_reached = False
        self.dca_buyprice = 0
        self.dca = {}
                        
        self.create_view()
    
    # Create the trade-view
    def create_view(self):
        # Trade info box, shows current active trades.
        self.trade_label = Label(text='trade info', font_size=16,
                                  size_hint=(1, 0.03), center_x = True)
        
        self.trade_label.text=f"trade view for {self.symbol}"

        self.trade_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 1))
        
        self.trade_box.add_widget(self.trade_label)


        # Buy info box, shows all executed buy orders for an open trade.
        self.buys_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.25), bg_color=(0.22, 0.53, 0.25))
        
        self.buys_label = Label(text='executed buy orders', size_hint=(1, 0.03))

        self.buys_box.add_widget(self.buys_label)
        

        # Sell info box, shows all executed sell orders for an open trade.
        self.sales_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,10), spacing=10,
                                        bg_color=(0.22, 0.53, 0.25),
                                        size_hint=(1, 0.25))
        
        self.sales_label = Label(text='executed sell orders',
                                        size_hint=(1, 0.03))

        self.sales_box.add_widget(self.sales_label)


        # Chartbox shows the performance for the trade
        self.chart_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,10), spacing=10,
                                        bg_color=(0.22, 0.53, 0.25),
                                        size_hint=(1, 0.2))
        
        self.chart_label = Label(text='trade info', size_hint=(1, 0.1))

        self.chart_box.add_widget(self.chart_label)


        # Profit box, shows the current profit/loss of the trade.
        self.profit_box = CustomBox(orientation='horizontal',
                                        padding=(10,5,10,5), spacing=10,
                                        bg_color=(0.22, 0.53, 0.25),
                                        size_hint=(1, 0.04))

        self.current_profit_box =  RoundedButton(
            text=f"current profit/loss: {None} %        ~{None} $",
            background_color=(0.32, 0.32, 0.12), currency=self.symbol, rad=20)
        
        total_invested = self.get_total_invested()
        self.total_invested_box = RoundedButton(
                                    text=f"total invested: {total_invested} $",
                                            background_color=(0.32, 0.32, 0.12),
                                            currency=self.symbol, rad=20)
        
        self.profit_box.add_widget(self.current_profit_box)
        self.profit_box.add_widget(self.total_invested_box)


        # Stoploss related
        self.stoploss_box = CustomBox(orientation='horizontal', spacing=5,
                                    padding=(10,5,10,5), size_hint=(1, 0.05))
        
        self.stoploss_button = RoundedButton(text='set stoploss',
                                             size_hint=(0.5, 0.8))
        
        self.stoploss_button.bind(on_release=self.change_stoploss)

        self.stoploss_label = Label()
        if self.stoploss == 0: 
            self.stoploss_label.text = 'no stoploss set'

        self.stoploss_box.add_widget(self.stoploss_button)
        self.stoploss_box.add_widget(self.stoploss_label)


        # take profit related
        self.takeprofit_box = CustomBox(orientation='horizontal',
                                            padding=(5,5,5,5), spacing=5,
                                            size_hint=(1, 0.05))
        
        self.takeprofit_button = RoundedButton(text='set take profit',
                                               size_hint=(0.5, 0.8))
        
        self.takeprofit_button.bind(on_release=self.change_take_profit)

        self.takeprofit_label = Label()
        if self.take_profit == 0: 
            self.takeprofit_label.text = 'no take profit set'

        self.takeprofit_box.add_widget(self.takeprofit_button)
        self.takeprofit_box.add_widget(self.takeprofit_label)   


        # Box for stoploss and takeprofit box
        self.sl_tp_box = CustomBox(orientation='vertical', size_hint=(1, 1))
        self.sl_tp_box.add_widget(self.takeprofit_box)
        self.sl_tp_box.add_widget(self.stoploss_box)

        self.settings_box = CustomBox(orientation='horizontal', spacing=10,
                                                        size_hint=(1, 0.07))
        
        self.settings_box.add_widget(self.sl_tp_box)


        # DCA related
        # Box for dca button
        self.dca_box = CustomBox(orientation='horizontal', size_hint=(1, 1),
                                            padding=(10, 0, 0, 0), spacing=5)

        self.dca_btn_box = CustomBox(orientation='vertical', size_hint=(0.3, 1),
                                                spacing=5)
        
        self.dca_button = RoundedButton(text='set dca automation',
                                        size_hint=(1, 1))          
        
        self.dca_button.bind(on_release=self.set_dca)

        self.dca_btn_box.add_widget(Label(size_hint=(1,0.9)))
        self.dca_btn_box.add_widget(self.dca_button)
        self.dca_btn_box.add_widget(Label(size_hint=(1,0.9)))

        self.dca_box.add_widget(self.dca_btn_box)


        # Box for dca info labels
        self.dca_label_box = CustomBox(orientation='vertical', size_hint=(0.5, 1),
                                                padding=(5, 0, 5, 0),
                                                spacing=5)

        self.dca_buyprice_label = Label()

        if self.dca:
            self.max_invest_label = Label(
                    text=f"max investment: {self.dca['max_invest']}$", size_hint=(1, 1))

            self.usd_per_buy_label = Label(
                                text=f"USD per buy: {self.dca['usd_per_buy']}$",
                                        size_hint=(1, 1))
                        
            self.buy_interval_label = Label(
                                text=f"buy interval: {self.dca['dca_interval']} days",
                                        size_hint=(1, 1))
                
            if self.dca['dca_interval'] == 1:
                self.buy_interval_label.text = f"buy interval: {self.dca['dca_interval']} day"
            
            self.dca_label_box.add_widget(self.max_invest_label)
            self.dca_label_box.add_widget(self.usd_per_buy_label)
            self.dca_label_box.add_widget(self.buy_interval_label)
            self.dca_label_box.add_widget(self.dca_buyprice_label)

        self.dca_box.add_widget(self.dca_label_box)

        self.settings_box.add_widget(self.dca_box)
                    
        self.dca_infobox = CustomBox(orientation='vertical',
                                        padding=(10,0,10,0),
                                        spacing=10,
                                        size_hint=(1, 0.6))
                    

        # Button box.
        self.button_box = CustomBox(orientation='horizontal',
                                        padding=(10,5,10,5), spacing=10,
                                        size_hint=(1, 0.07))
        
        self.return_button = RoundedButton(text='close')
        self.return_button.bind(on_release=self.return_to_mainview)

        self.place_order_button = RoundedButton(text='place order')
        self.place_order_button.bind(on_release=self.open_place_order_view)

        self.button_box.add_widget(self.return_button)
        self.button_box.add_widget(self.place_order_button)


        # Load the tradebox content
        self.trade_box.add_widget(self.buys_box)
        self.trade_box.add_widget(self.sales_box)
        self.trade_box.add_widget(self.chart_box)
        self.trade_box.add_widget(self.profit_box)
        self.trade_box.add_widget(self.settings_box)


        # Create the main layout.
        self.main_layout = BoxLayout(orientation='vertical',
                                     padding=(10,10,10,10), spacing=10)
          
        self.main_layout.add_widget(self.trade_box)   
        self.main_layout.add_widget(self.button_box)  

        self.add_widget(self.main_layout)

    def update_view(self, *args):
        Clock.schedule_once(self._update_view)

    def _update_view(self, *args):
        self.buys_box.clear_widgets()
        self.sales_box.clear_widgets()
        self.chart_box.clear_widgets()
        self.profit_box.clear_widgets()
        self.stoploss_box.clear_widgets()
        self.takeprofit_box.clear_widgets()
        self.dca_box.clear_widgets()
        self.dca_label_box.clear_widgets()
        self.dca_btn_box.clear_widgets()

        self.symbol = self.app.current_symbol
        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices
        self.current_price = self.prices[self.symbol + '/USDT']

        self.trade = self.get_existing_order()
        if self.trade:
            self.trade_label.text=f"current price: {self.prices[self.symbol + '/USDT']}$        {self.symbol} / USDT      average buyprice: {self.get_average_buyprice(self.trade):.4f}$"
        else:
            self.trade_label.text=f""

        if self.trade:
            if not self.trade['buys']:
                self.buys_box.size_hint = (1, 0.035)
            else:
                self.buys_box.size_hint = (1, (0.035 * len(self.trade['buys'])))
        
            self.buys_box.add_widget(self.buys_label)

            if not self.trade['sales']:
                self.sales_box.size_hint = (1, 0.035)
            else:
                self.sales_box.size_hint = (1, (0.035 * len(self.trade['sales'])))

            self.sales_box.add_widget(self.sales_label)

            self.stoploss = self.trade['stoploss']
            self.take_profit = self.trade['take_profit']

            for i in self.trade['buys']:
                if i != None:
                    entry = self.build_buys_entry(i)
                    self.buys_box.add_widget(entry)
            
            for i in self.trade['sales']:
                if i != None:
                    entry = self.build_sell_entry(i)
                    self.sales_box.add_widget(entry)

            self.chart_box.add_widget(self.chart_label)

            chart = self.get_chart()
            if chart:
                self.chart_box.add_widget(chart)
                self.chart_label.text = 'trade performance'
            else:
                self.chart_label.text = 'no performance data available'

            if self.trade:
                total = self.trade['total_amount']
                opening_price = self.get_average_buyprice(self.trade)
                
            if self.symbol and self.symbol != '/USDT':
                current_price = self.prices[self.symbol + '/USDT']

            # Calculate profit/loss
            profit_loss = (current_price - opening_price) * total  
            if not (opening_price * total) == 0:
                profit_percentage = (profit_loss / (opening_price * total)) * 100 if opening_price > 0 else 0
            else:
                profit_percentage = 0

            # Format profit/loss string
            total_invested = self.get_total_invested()
            self.current_profit_box.text = f"current profit:        ~{profit_loss:.2f}$ / {profit_percentage:.2f}%"
            self.total_invested_box.text = f"total invested: {total_invested:.2f}$"

            if profit_percentage > 0:
                self.current_profit_box.color = ((0, 1, 0))
            if profit_percentage < 0:
                self.current_profit_box.color = ((1, 0, 0))

            self.profit_box.add_widget(self.current_profit_box)
            self.profit_box.add_widget(self.total_invested_box)

            # Stoploss
            if self.trade['trailing_stop'] == False:
                self.stoploss_label.text=f"stoploss: {self.stoploss}    sell at: ~{self.trade['stoploss_price']:.4f}$"
            else:
                self.stoploss_label.text=f"trailing-stop: {self.stoploss}    sell at: ~{self.trade['stoploss_price']:.4f}$"
            
            if self.stoploss == 0: 
                self.stoploss_label.text = 'no stoploss set'

            self.stoploss_box.add_widget(self.stoploss_button)
            self.stoploss_box.add_widget(self.stoploss_label)

            # Take profit
            self.takeprofit_label.text=f"take profit: {self.take_profit}    sell at: ~{self.trade['take_profit_price']:.4f}$"
            if self.take_profit == 0: 
                self.takeprofit_label.text = 'no take profit set'

            self.takeprofit_box.add_widget(self.takeprofit_button)
            self.takeprofit_box.add_widget(self.takeprofit_label)

            self.trailing_if_profit_reached = self.trade['trailing_if_profit_reached']

            # DCA related   
            self.load_dca_values() 

            self.active_label = RoundedButton(text='auto buy active',
                                                 background_color=(1, 0.8, 0.2),
                                                 size_hint=(1, 0.8))
                    
            if self.dca:
                self.max_invest_label = Label(
                                text=f"invested: {self.dca['total_buyed']}$ / {self.dca['max_invest']}$")
                
                if self.dca['max_invest'] == 0 and self.dca['usd_per_buy'] > 0:
                    
                    self.max_invest_label.text = 'max investment: !UNLIMITED!'

                self.usd_per_buy_label = Label(
                                text=f"USD per buy: {self.dca['usd_per_buy']}$")
                        
                self.buy_interval_label = Label(
                                text=f"buy interval: {self.dca['dca_interval']} days")
                
                self.dca_buyprice_label = Label(text=f"buy-price limit: {self.dca_buyprice}$")

                if self.dca['dca_interval'] == 1:
                    self.buy_interval_label.text = f"buy interval: {self.dca['dca_interval']} day"

                if self.dca['usd_per_buy'] > 0 or self.dca['dca_interval'] > 0:
                    self.dca_button.text = 'change dca settings'
                
                if self.dca['dca_buyprice'] == 0:
                    self.dca_buyprice_label.text = 'no buyprice limit set'
                else:
                    self.dca_buyprice_label.text = f"buyprice limit: {self.dca['dca_buyprice']}$"

                if self.dca['dca_interval']:
                    self.dca_btn_box.add_widget(self.active_label)
                else:
                    self.dca_btn_box.add_widget(Label())

                self.dca_btn_box.add_widget(self.dca_button)

                # Timer for the next DCA-buy
                last_buy_time = datetime.strptime(self.trade['dca']['last_time_buyed'], "%Y-%m-%d_%H:%M:%S")
                dca_interval_days = self.trade['dca']['dca_interval']
                next_buy_time = last_buy_time + timedelta(days=dca_interval_days)
                remaining_time = next_buy_time - datetime.now()

                # Handle negative remaining time
                if remaining_time.total_seconds() < 0:
                    display_text = "Ready to buy"
                else:
                    # Format remaining_time into days, hours, minutes, seconds
                    total_seconds = int(remaining_time.total_seconds())
                    days, remainder = divmod(total_seconds, 86400)
                    hours, remainder = divmod(remainder, 3600)
                    minutes, seconds = divmod(remainder, 60)

                    if remaining_time.total_seconds() > 86400:
                        display_text = f"Next buy: {days}d {hours}h {minutes}m"
                    elif remaining_time.total_seconds() > 3600:
                        display_text = f"Next buy: {hours}h {minutes}m"
                    elif remaining_time.total_seconds() > 60:
                        display_text = f"Next buy: {minutes}m"
                    else:
                        display_text = f"Next buy: {seconds}s"


                self.dca_timer_label = Label(text=display_text, size_hint=(1, 0.9))
                self.dca_btn_box.add_widget(self.dca_timer_label)

                self.dca_box.add_widget(self.dca_btn_box)

                self.dca_label_box.add_widget(self.max_invest_label)
                self.dca_label_box.add_widget(self.usd_per_buy_label)
                self.dca_label_box.add_widget(self.buy_interval_label)
                self.dca_label_box.add_widget(self.dca_buyprice_label)

                self.dca_box.add_widget(self.dca_label_box)

            else:
                label = Label(text='no automation set')
                self.dca_label_box.add_widget(label)

                self.dca_btn_box.add_widget(Label(size_hint=(1,0.9)))
                self.dca_btn_box.add_widget(self.dca_button)
                self.dca_btn_box.add_widget(Label(size_hint=(1,0.9)))
                self.dca_button.text = 'set dca automation'

                self.dca_box.add_widget(self.dca_btn_box)
                self.dca_box.add_widget(self.dca_label_box)
   
    def get_existing_order(self):
        for i in self.trades['active_trades']:
            if i['symbol'] == self.symbol + '/USDT':
                return i

    # Calc total of the buys + buying/selling-fees
    def get_total_invested(self):
        total = 0
        existing_trade = self.get_existing_order()
        if existing_trade:
            for buy_order in existing_trade['buys']:
                total += buy_order['amount_usd']  
           
            total += existing_trade['buy_fees'] 

            for sell_order in existing_trade['sales']:
                if existing_trade['sales']:
                    total -= sell_order['amount'] * sell_order['sell_price']  

            total += existing_trade['sell_fees']

        return total

    # Create buy-info entries
    def build_buys_entry(self, buy_order):
        symbol = self.symbol
        
        amount = buy_order['amount']
        amount_usd = buy_order['amount_usd']
        buy_date = buy_order['date']
        price = buy_order['buy_price']
  
        buys_label = RoundedButton(
            text=f"date: {buy_date}        buyed:  {amount:.4f} {symbol}        for {amount_usd:.2f} $        at {price:.6f}$/{symbol}",
            background_color=(0.32, 0.32, 0.12), size_hint=(1, 0.05),
                                currency=symbol, rad=20)
         
        return buys_label
    
    # Create sell-info entries
    def build_sell_entry(self, sell_order):
        symbol = self.symbol
        
        amount = sell_order['amount']
        buy_date = sell_order['date']
        price = sell_order['sell_price']
        amount_usd = amount * price
  
        buys_label = RoundedButton(
            text=f"date: {buy_date}        sold:  {amount:.4f} {symbol}        for ~{amount_usd:.2f} $        at {price:.6f}$/{symbol}",
            background_color=(0.32, 0.32, 0.12), size_hint=(1, 0.05),
                                currency=symbol, rad=20)
         
        return buys_label

    # Create the trade-graph showing the price and stoploss/takeprofit levels.
    def get_chart(self):
        if self.trade:
            symbol = self.symbol + '/USDT'
            since = self.trade['open_since']
            date_format = "%Y-%m-%d_%H:%M:%S"

            open_since = datetime.strptime(since, date_format)
            now = datetime.now()

            trade_duration = now - open_since

            # Set optimal timeframe for the infograph.
            if trade_duration > timedelta(days=4):
                timeframe = '2h'  
            elif trade_duration > timedelta(days=2):
                timeframe = '1h'  
            elif trade_duration > timedelta(hours=12):
                timeframe = '15m'  
            elif trade_duration > timedelta(hours=1):
                timeframe = '5m'
            elif trade_duration < timedelta(hours=1):
                timeframe = '1m'

            # Convert datetime object to timestamp in milliseconds
            since_timestamp = int(open_since.timestamp() * 1000)
            
            try:
                candles = self.app.exchange.fetch_ohlcv(symbol, timeframe, since_timestamp)
            except Exception as e:
                self.logger.error(f"Error fetching ohlcv data for chart: {e}")
                return None

            close_prices = [candle[4] for candle in candles]  
            if close_prices:
                average_buyprice = self.get_average_buyprice(self.trade) 

                times = [datetime.fromtimestamp(candle[0] / 1000) for candle in candles]  
                fig, ax = plt.subplots(figsize=(16, 5))
                ax.plot(times, close_prices, label='Close Prices', color='blue')

                # Plot average buyprice
                ax.axhline(y=average_buyprice, color='purple', linestyle='--', label='Average Buy Price')

                # Plot stoploss if available
                if not self.trade['stoploss'] == 0:
                    stoploss_price = self.trade['stoploss_price']
                    ax.axhline(y=stoploss_price, color='red', linestyle='--', label='Stoploss Price')

                # Plot takeprofit if available
                if not self.trade['take_profit'] == 0:
                    take_profit_price = self.trade['take_profit_price']
                    ax.axhline(y=take_profit_price, color='green', linestyle='--', label='Take Profit Price')

                # Plot DCA-Limitprice if available
                if self.trade['dca'] and self.trade['dca']['dca_buyprice']:
                    if not self.trade['dca']['dca_buyprice'] in [0, None]:
                        limit_buyprice = self.trade['dca']['dca_buyprice']
                        ax.axhline(y=limit_buyprice, color='orange', linestyle='--', label='DCA Limit Buyprice')

                # Plot buy orders
                for buy_order in self.trade['buys']:
                    buy_date_str = buy_order['date']
                    buy_date = datetime.strptime(buy_date_str, date_format)
                    # Find the closest candle timestamp
                    closest_idx = min(range(len(times)), key=lambda i: abs(times[i] - buy_date))
                    ax.scatter(times[closest_idx], close_prices[closest_idx],
                               color='green', marker='^', s=100,
                               label=f"Buy: {buy_order['amount_usd']:.2f}$")
                    
                # Plot sell orders
                for sell_order in self.trade['sales']:
                    sell_date_str = sell_order['date']
                    sell_date = datetime.strptime(sell_date_str, date_format)
                    closest_idx = min(range(len(times)), key=lambda i: abs(times[i] - sell_date))
                    ax.scatter(times[closest_idx], close_prices[closest_idx],
                               color='red', marker='v', s=100,
                               label=f"Sell: {(sell_order['amount'] * sell_order['sell_price']):.2f}$")
                
                ax.set_ylabel('Price USDT')
                ax.legend()
                ax.grid()

                folder_name = 'performance_charts'

                if not os.path.exists(folder_name):
                    os.makedirs(folder_name)

                plt.suptitle(f"{self.symbol} / USDT")
                plt.savefig(os.path.join(folder_name, f"performance_{self.symbol}.png"))
                plt.close(fig)  
                
                img = Image(source=os.path.join(folder_name, f"performance_{self.symbol}.png"))
                img.reload()
                return img
            
        else:
            return None

    def get_average_buyprice(self, trade):
        if trade:
            total_cost = 0
            total_amount = 0
            transaction_fee = 0.001

            for buy_order in trade['buys']:
                amount = buy_order['amount']
                price = buy_order['buy_price']
                total_cost += amount * price  
                total_amount += amount  
            
            # total_fees = total_cost * transaction_fee
            # total_cost += total_fees

            if total_amount != 0:
                average_price = total_cost / total_amount  
                return average_price
            else:
                return 0
        else:
            return None

    def return_to_mainview(self, instance):
        self.app.sm.current = 'main_view'
        Clock.schedule_once(self.app.update_views)

    def open_place_order_view(self, instance):
        self.app.sm.current = 'place_order_view'
        self.app.place_order_view.symbol = self.symbol + '/USDT'
        self.app.place_order_view.hide_symbol_btn = True
        Clock.schedule_once(self.app.update_views)

    def on_enter(self):
        self.app.sm.transition=FadeTransition()
        self.update_view()

    # Stoploss and take profit related
    def change_stoploss(self, instance):
        popup = StoplossPopup(self, self.current_price, show_trailing=True, size_hint=(0.5, 0.45))
        popup.open()
    
    def update_stoploss(self, stoploss_value, stoploss_price):
        self.app.stoploss = stoploss_value
        self.stoploss_price = stoploss_price 

        self.trade['stoploss'] = self.app.stoploss
        self.trade['stoploss_price'] = self.stoploss_price

        if self.app.stoploss == 0:
            self.trade['stoploss'] = 0
            self.trade['stoploss_price'] = 0

        self.app.save_trades_db()
        self.update_view()

    def change_take_profit(self, instance):
        popup = TakeprofitPopup(self, self.current_price, show_trailing=True, size_hint=(0.5, 0.55))
        popup.open()

    def update_take_profit(self, takeprofit_value, takeprofit_price):
        self.app.take_profit = takeprofit_value
        self.take_profit_price = takeprofit_price

        self.trade['take_profit'] = self.app.take_profit
        self.trade['take_profit_price'] = self.take_profit_price

        if self.app.take_profit == 0:
            self.trade['take_profit'] = 0
            self.trade['take_profit_price'] = 0

        self.app.save_trades_db()
        self.update_view()

    def update_trailing_if_profit(self, trailing_if_profit):
        self.trade['trailing_if_profit_reached'] = trailing_if_profit
        self.app.save_trades_db()
        self.update_view()

    def update_trailingstop(self, trailingstop):
        self.trailing_stop = trailingstop
        trade = self.get_existing_order()
        if trade:
            trade['trailing_stop'] = self.trailing_stop
            self.app.save_trades_db()
    

    # DCA related
    # Open dca popup
    def set_dca(self, instance):
        popup = DCAPopup(self, size_hint=(0.6, 0.5))
        popup.open()

    def update_dca_dict(self, data):
        self.dca = data
        if self.dca:
            if self.dca['usd_per_buy'] > 0 and self.dca['dca_interval'] > 0 and self.dca['max_invest'] > 0:
                self.trade['dca'] = data
            else:
                self.trade['dca'] = {}

        else:
            self.trade['dca'] = {}

        self.app.save_trades_db()
        Clock.schedule_once(self.update_view, 0)
    
    def load_dca_values(self):
        if not self.trade['dca'] == None:
            self.dca = self.trade['dca']
        else:
            self.dca = {}


  