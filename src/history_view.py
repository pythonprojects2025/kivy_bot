from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, FadeTransition
from kivy.clock import Clock
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView  
from kivy.uix.popup import Popup

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime

from rounded_button import RoundedButton
from custom_box import CustomBox


class HistoryView(Screen):
    """Class for the history-view: Displays all sold trades and calculate the
    total performance. Click on trades to show a popup with detail information:
    Buys/sales, profit/loss and a small price chart for the trades duration.
    """

    def __init__(self, app, **kwargs):
        super(HistoryView, self).__init__(**kwargs)
        self.app = app

        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices
                        
        self.create_view()
    
    # Create the history-view
    def create_view(self):
        # Trade history box
        self.history_label = Label(text='trade history', font_size=18,
                                  size_hint=(1, 0.002), center_x = True)
        
        self.history_box = CustomBox(orientation='vertical',
                                        padding=(10,10,10,5), spacing=10,
                                        size_hint=(1, 1))
        
        self.history_box.add_widget(self.history_label)

        # Button box.
        self.button_box = CustomBox(orientation='horizontal',
                                        padding=(10,10,10,10), spacing=10,
                                        size_hint=(1, 0.08))
        
        self.export_button = RoundedButton(text='export history',
                                           size_hint=(0.2, 1))
        
        self.export_button.bind(
            on_release=lambda instance: self.app.export_trade_data(self, 'trade_history'))

        self.return_button = RoundedButton(text='close')
        self.return_button.bind(on_release=self.return_to_mainview)

        self.button_box.add_widget(self.export_button)
        self.button_box.add_widget(self.return_button)

        # Create the main layout.
        self.main_layout = BoxLayout(orientation='vertical',
                                     padding=(10,10,10,10), spacing=10)
          
        self.main_layout.add_widget(self.history_box)   
        self.main_layout.add_widget(self.button_box)  

        self.add_widget(self.main_layout)

    def update_view(self, *args):
        Clock.schedule_once(self._update_view)

    def _update_view(self, *args):
        self.main_layout.clear_widgets()
        self.history_box.clear_widgets()

        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices

        self.history_box.add_widget(self.history_label)

        # Trade info box, shows active trades.
        self.trade_info_box = CustomBox(orientation='vertical', spacing=10,
                                                        size_hint=(1, 0.05),
                                                        padding=(10,5,10,5))
                
        for i in self.trades['trade_history']:
            trade_btn = self.build_trade_entry(i)
            if trade_btn:
                trade_btn.bind(on_release=lambda instance, trade=i: self.open_popup(trade))
                self.trade_info_box.add_widget(trade_btn)
        
        self.history_box.add_widget(self.trade_info_box)

        self.performance_box = CustomBox(orientation='vertical', spacing=10,
                                                        size_hint=(1, 0.08),
                                                        padding=(10,5,10,5))
        
        profit_loss = self.calc_total_profit()
        total_percentage = self.get_total_percentage()

        self.performance_label = RoundedButton(
                text=f"total performance: {profit_loss:.2f}$ / {total_percentage:.2f}%",
                background_color=(0.32, 0.32, 0.12), rad=20, font_size=24)
        
        self.performance_box.add_widget(self.performance_label)

        if profit_loss > 0:
            self.performance_label.color = ((0, 1, 0))
        if profit_loss < 0:
            self.performance_label.color = ((1, 0, 0))

        self.main_layout.add_widget(self.history_box)
        self.main_layout.add_widget(self.performance_box)
        self.main_layout.add_widget(self.button_box)

    # Create entries for sold trades
    def build_trade_entry(self, trade):
        total_profit = self.calculate_trade_profit(trade) 
        fees = trade['buy_fees'] + trade['sell_fees']
        total_profit -= fees

        sales = trade['sales']
        if sales:
            last_sale = sales[-1]
            entry = RoundedButton(
                text=f"{trade['symbol']} total trade performance: {total_profit:.2f} $    date sold: {last_sale['date']}    trade id: {last_sale['id']}",
                background_color=(0.32, 0.32, 0.12), rad=20)
            
            if total_profit > 0:
                entry.color = ((0, 1, 0))
            if total_profit < 0:
                entry.color = ((1, 0, 0))
            return entry
        else:
            return None

    # Open popup to show trade details
    def open_popup(self, trade):
        Clock.schedule_once(lambda dt: self._show_popup(trade))

    def _show_popup(self, trade):
        content = self.get_popup_content(trade)
        popup = Popup(content=content, title=f"{trade['symbol']} trade details",
                    size_hint=(0.95, 0.8), title_align='center')
        
        popup.open()

    # Create the popup with trade-details: buys, sales, and total performance.
    def get_popup_content(self, trade):
        self.popup_box = CustomBox(orientation='vertical', spacing=10,
                                                        size_hint=(1, 1),
                                                        padding=(10,10,10,10))
        
        self.buys_box = CustomBox(orientation='vertical', spacing=5,
                                  size_hint=(1, 0.0035 * len(trade['buys'])),
                                  bg_color=(0.22, 0.53, 0.25), padding=5)

        self.buys_box.add_widget(Label(text=f"buys        total fees: {trade['buy_fees']:.2f}$",
                                       size_hint=(1, 0.0005)))
        
        for i in trade['buys']:
            label = RoundedButton(text=f"{i['amount_usd']:.2f}$    amount: {i['amount']}    price: {i['buy_price']}$    date: {i['date']}    id: {i['id']}",
                                        background_color=(0.32, 0.32, 0.12),
                                        size_hint=(1, 0.001))
        
            self.buys_box.add_widget(label)
        
        self.sales_box = CustomBox(orientation='vertical', spacing=5, 
                                   size_hint=(1, 0.0045 * len(trade['sales'])),
                                   bg_color=(0.22, 0.53, 0.25), padding=5)

        self.sales_box.add_widget(Label(text=f"sales        total fees: {trade['sell_fees']:.2f}$",
                                        size_hint=(1, 0.0005)))
        
        for i in trade['sales']:
            label = RoundedButton(text=f"{(i['amount'] * i['sell_price']):.2f}$    amount: {i['amount']}    price: {i['sell_price']}$    date: {i['date']}    id: {i['id']}    {i['sell_reason']}",
                                        background_color=(0.32, 0.32, 0.12),
                                        size_hint=(1, 0.001))
        
            self.sales_box.add_widget(label)

        self.total_box = CustomBox(orientation='vertical', padding=(5,5,5,5),
                                            bg_color=(0.22, 0.53, 0.25),
                                            spacing=10, size_hint=(1, 0.005))
        
        self.total_box.add_widget(Label(text='total performance', size_hint=(1, 0.002)))

        total_buys = self.get_total_buys(trade)
        total_sales = self.get_total_sales(trade)
        percentage = self.get_percentage(trade)

        label = RoundedButton(text=f"total invested: {(total_buys + trade['buy_fees'] + trade['sell_fees']):.2f}$    total sold: {total_sales:.2f}$    profit/loss: {(total_sales - trade['buy_fees'] - trade['sell_fees'] - total_buys):.2f}$ / ~{percentage:.2f}%",
                                        background_color=(0.32, 0.32, 0.12),
                                        size_hint=(1, 0.01))
        
        if percentage > 0:
            label.color = ((0, 1, 0))
        if percentage < 0:
            label.color = ((1, 0, 0))
        
        self.chart_box = CustomBox(orientation='vertical', spacing=10,
                                                bg_color=(0.22, 0.53, 0.25),
                                                size_hint=(1, 0.025),
                                                padding=(10,10,10,10))
        
        chart = self.get_trade_chart(trade)
        if chart:
            self.chart_box.add_widget(chart)

        self.total_box.add_widget(label)
        
        self.popup_box.add_widget(self.buys_box)
        self.popup_box.add_widget(self.sales_box)
        self.popup_box.add_widget(self.total_box)
        self.popup_box.add_widget(self.chart_box)
        
        return self.popup_box
    
    def get_average_buyprice(self, trade):
        if trade:
            total_cost = 0
            total_amount = 1E9
            for buy_order in trade['buys']:
                amount = buy_order['amount']
                price = buy_order['buy_price']
                total_cost += amount * price  
                total_amount += amount  

            average_price = total_cost / total_amount  
            return average_price
        else:
            return None

    def get_total_buys(self, trade):
        total = 0
        for i in trade['buys']:
            total += i['amount_usd']
        return total

    def get_total_sales(self, trade):
        total = 0
        for i in trade['sales']:
            total += i['amount'] * i['sell_price']
        return total
    
    # Calculate the perfomance in % of a trade
    def get_percentage(self, trade):
        buys = self.get_total_buys(trade) + trade['buy_fees'] + trade['sell_fees']
        sales = self.get_total_sales(trade) 
        diff = sales - buys

        if buys != 0:
            percentage = (diff / buys * 100)
        else:
            percentage = 0
        return percentage
    
    # Calculate the overall performance in % for all trades
    def get_total_percentage(self):
        total_buys = 0
        total_sales = 0
        for i in self.trades['trade_history']:
            buys = self.get_total_buys(i) + i['buy_fees'] + i['sell_fees']
            total_buys += buys

            sales = self.get_total_sales(i) 
            total_sales += sales
        
        diff = total_sales - total_buys

        if total_buys != 0:
            total_percentage = (diff / total_buys * 100)
        else:
            total_percentage = 0
        return total_percentage
    
    # Calculate the overall profit/loss in $
    def calc_total_profit(self):
        total_profit = 0.0  
        total_fees = 0

        for trade in self.trades['trade_history']:
            total_profit += self.calculate_trade_profit(trade)
            fees = trade['buy_fees'] + trade['sell_fees']
            total_fees += fees
        
        total_profit -= total_fees
        return total_profit

    # Caluculate the profit/loss for a trade in $
    def calculate_trade_profit(self, trade):
        total_profit = 0.0
        total_cost = 0.0
        total_sales = 0.0

        # Calculate total cost of buys
        for buy in trade['buys']:
            total_cost += buy['amount'] * buy['buy_price']

        # Calculate total sales profit
        for sell in trade['sales']:
            total_sales += sell['amount'] * sell['sell_price'] 

        # Calculate profit or loss for this trade
        total_profit = total_sales - total_cost
        return total_profit

    def return_to_mainview(self, instance):
        self.app.sm.current = 'main_view'
        Clock.schedule_once(self.app.update_views)

    # Create a chart for the detail-popup
    def get_trade_chart(self, trade):
        if trade:
            symbol = trade['symbol']  
            date_format = "%Y-%m-%d_%H:%M:%S"

            # Extract time_price_data and convert to lists
            time_price_data = trade['time_price_data']
            times = []
            close_prices = []

            for time_str, price in time_price_data.items():
                # Convert string time to datetime object
                time_obj = datetime.strptime(time_str, date_format)
                times.append(time_obj)
                close_prices.append(price)

            if close_prices:
                average_buyprice = self.get_average_buyprice(trade) 

                fig, ax = plt.subplots(figsize=(12, 5))

                ax.plot(times, close_prices, label='Close Prices', color='blue')

                if average_buyprice:
                    ax.axhline(y=average_buyprice, color='purple', linestyle='--',
                                                    label='Average Buy Price')

                if 'take_profit' in trade:
                    if not trade['take_profit_price'] == 0:
                        ax.axhline(y=trade['take_profit_price'], color='green',
                                        linestyle='--', label='Take Profit')
                
                if 'stoploss' in trade:
                    if not trade['stoploss_price'] == 0:
                        ax.axhline(y=trade['stoploss_price'], color='red',
                                            linestyle='--', label='Stop Loss')

                # Plot buy orders
                for buy_order in trade['buys']:
                    buy_date_str = buy_order['date']
                    buy_date = datetime.strptime(buy_date_str, date_format)
                    # Find the closest candle timestamp
                    closest_idx = min(range(len(times)), key=lambda i: abs(times[i] - buy_date))
                    ax.scatter(times[closest_idx], close_prices[closest_idx],
                               color='green', marker='^', s=100,
                               label=f"Buy: {buy_order['amount_usd']:.2f}$")
                    
                # Plot sell orders
                for sell_order in trade['sales']:
                    sell_date_str = sell_order['date']
                    sell_date = datetime.strptime(sell_date_str, date_format)
                    closest_idx = min(range(len(times)), key=lambda i: abs(times[i] - sell_date))
                    ax.scatter(times[closest_idx], close_prices[closest_idx],
                               color='red', marker='v', s=100,
                               label=f"Sell: {(sell_order['amount'] * sell_order['sell_price']):.2f}$")
                         
                ax.grid()
                ax.legend()

                folder_name = 'performance_charts'

                if not os.path.exists(folder_name):
                    os.makedirs(folder_name)
                
                plt.suptitle(f"{symbol}")
                safe_symbol = trade['symbol'].replace('/', '_')
                plt.savefig(os.path.join(folder_name, f"history_{safe_symbol}.png"))
                plt.close(fig)  
                
                img = Image(source=os.path.join(folder_name, f"history_{safe_symbol}.png"))
                img.reload()
                return img
                
        return None

    def on_enter(self):
        self.app.sm.transition=FadeTransition()
        self.update_view()


