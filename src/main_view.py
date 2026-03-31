from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, FadeTransition
from kivy.uix.image import Image
from kivy.clock import Clock

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import logging

from rounded_button import RoundedButton
from custom_box import CustomBox


class MainView(Screen):
    """Class for the main-view, showing current prices, some marketinfo, the
    account balance and open/pending trades. Open trades by clicking on them,
    open the trade history or place a new order using the buttons."""

    def __init__(self, app, **kwargs):
        super(MainView, self).__init__(**kwargs)
        self.app = app
        self.logger = logging.getLogger(__name__)

        self.create_view()
    
    # Create the main view
    def create_view(self):
        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices
        self.percentage_change = self.app.percentage_change
        self.minimum_amount = self.app.minimum_amount

        # Price info box, shows current prices for coins in self.price_info.
        self.prices_label = Label(text='current prices', font_size=18,
                                  size_hint=(1, 0.3), center_x = True,
                                  padding=(0,5,0,10))

        self.price_info_box = CustomBox(orientation='vertical',
                                        padding=(5,5,5,5), spacing=5,
                                        size_hint=(1, 1))
        
        self.price_info_box.add_widget(self.prices_label)

        for i in self.app.allowed_pairs:
            if not self.app.prices[i] == 0:
                symbol = i.replace('/USDT', '')

                entry = self.build_price_entry(symbol)
                self.price_info_box.add_widget(entry)


        # Marketinfo box: shows total marketcap and volume
        self.marketinfo_box = CustomBox(orientation='vertical',
                                        padding=(5,5,5,5), spacing=5,
                                        size_hint=(1, 1))
        
        self.marketinfo_label = Label(text='market info', font_size=18,
                                  size_hint=(1, 0.1), padding=(0,20,0,20),
                                  center_x = True)
        
        self.marketinfo_box.add_widget(self.marketinfo_label)


        # Box to display the total marketcap
        self.cap_box = CustomBox(orientation='vertical', padding=(20,10,20,10),
                                                spacing=10, size_hint=(1, 1),
                                                bg_color=(0.32, 0.32, 0.12))
        
        self.cap_label = Label(text=f"total marketcap (3 days)",
                                   size_hint=(1, 0.1), center_x = True)
        
        self.cap_graph = self.get_cap_graph()

        self.cap_box.add_widget(self.cap_label)
        self.cap_box.add_widget(self.cap_graph)

        self.marketinfo_box.add_widget(self.cap_box)
        

        # Box to display the tradevolume
        self.volume_box = CustomBox(orientation='vertical', padding=(20,10,20,10),
                                                spacing=10, size_hint=(1, 1),
                                                bg_color=(0.32, 0.32, 0.12))
        
        self.volume_label = Label(text=f"trading volume (3 days)",
                                      size_hint=(1, 0.1), center_x = True)
            
        self.volume_graph = self.get_volume_graph()
        
        self.volume_box.add_widget(self.volume_label)
        self.volume_box.add_widget(self.volume_graph)

        self.marketinfo_box.add_widget(self.volume_box)


        # Balancebox: trading mode and account balance for available currencies
        self.balance_label = Label(text='balance', font_size=18,
                                  size_hint=(1, 1), center_x = True)
        
        self.balance_info_box = CustomBox(orientation='vertical',
                                        padding=(10,5,10,10), spacing=5,
                                        size_hint=(1, 1))
        
        self.title_box = CustomBox(orientation='horizontal', padding=(0, 0, 0, 0),
                                                spacing=10, size_hint=(1, 0.4))
        
        self.trade_mode_label = RoundedButton(text=f"Bot in {self.app.trading_mode} mode",
                                        size_hint=(1, 1), background_color=(0.2, 0.45, 0.4), rad=20)
        
        if self.app.trading_mode == 'live':
            self.trade_mode_label = RoundedButton(text=f"Bot in {self.app.trading_mode} mode",
                                        size_hint=(1, 1), background_color=(0.95, 0.35, 0.1), rad=20)
        
        self.title_box.add_widget(self.balance_label)
        self.title_box.add_widget(self.trade_mode_label)
        
        self.total_label = RoundedButton(text=f"Total: ~{self.app.total_balance:.2f} $    100.00 %",
                                        size_hint=(1, 1), background_color=(0.2, 0.45, 0.4), rad=20)
        
        self.total_box = CustomBox(orientation='horizontal',
                            bg_color=(0.32, 0.32, 0.12), padding=(0, 0, 0, 0),
                            spacing=10, size_hint=(1, 1))
        
        self.total_box.add_widget(self.total_label)

        self.balance_info_box.add_widget(self.title_box)
        self.balance_info_box.add_widget(self.total_box)
        
        for key, value in self.balances.items():
            entry = self.build_balance_entry(key, value)
            if entry:
                self.balance_info_box.add_widget(entry)


        # Create top row to display current prices and acconut balance.
        self.top_row = CustomBox(orientation='horizontal', spacing=10,
                                 padding=(5,0,5,0), size_hint=(1, 0.15), 
                                 bg_color=(0, 0, 0))
          
        self.top_row.add_widget(self.price_info_box) 
        self.top_row.add_widget(self.marketinfo_box)
        self.top_row.add_widget(self.balance_info_box)   


        # Pending trades box, shows pending limit orders
        if self.trades['pending_orders']:
            self.pending_label = Label(text='pending limit orders', font_size=18,
                                    size_hint=(1, 0.05), center_x = True)

            self.pending_box = CustomBox(orientation='vertical',
                                            padding=(10,5,10,5), spacing=5,
                                            size_hint=(1, 0.05))
            
            self.pending_box.add_widget(self.pending_label)

            for i in self.trades['pending_orders']:
                pending_btn = self.build_pending_entry(i)
                self.pending_box.add_widget(pending_btn)


        # Trade info box, shows active trades.
        self.trades_label = Label(text='active trades', font_size=18,
                                  size_hint=(1, 0.02), center_x = True)
        
        if not self.trades['active_trades']:
            self.trades_label.text = 'no active trades'

        self.trade_info_box = CustomBox(orientation='vertical',
                                        padding=(10,5,10,5), spacing=5,
                                        size_hint=(1, 0.2))
        
        self.trade_info_box.add_widget(self.trades_label)
        
        for i in self.trades['active_trades']:
            trade_btn = self.build_trade_entry(i)
            if trade_btn:
                self.trade_info_box.add_widget(trade_btn)

        if len(self.trades['active_trades']) == 1:
            self.trade_info_box.add_widget(Label(size_hint=(1, 0.14)))
            self.trade_info_box.add_widget(Label(size_hint=(1, 0.14)))
        elif len(self.trades['active_trades']) == 2:
            self.trade_info_box.add_widget(Label(size_hint=(1, 0.15)))


        # Button box for buy button
        self.button_box = CustomBox(orientation='horizontal',
                                        padding=(10,5,10,5), spacing=10,
                                        size_hint=(1, 0.028))
        
        self.history_btn = RoundedButton(text='open history', size_hint=(0.2, 1))
        self.history_btn.bind(on_release=self.open_history_view)
        
        self.buy_btn = RoundedButton(text='> place order <', size_hint=(1, 1))    
        self.buy_btn.bind(on_release=self.app.open_place_order_view)

        self.export_button = RoundedButton(text='export trade data',
                                           size_hint=(0.2, 1))
        
        self.export_button.bind(
            on_release=lambda instance: self.app.export_trade_data(self, 'active_trades'))

        self.button_box.add_widget(self.history_btn)
        self.button_box.add_widget(self.buy_btn)
        self.button_box.add_widget(self.export_button)


        # Create the main layout by stacking the top row, middle row and grid.
        self.main_layout = BoxLayout(orientation='vertical',
                                     padding=(5,5,5,5), spacing=5)
        
        self.main_layout.add_widget(self.top_row)
        if self.trades['pending_orders']:
            self.main_layout.add_widget(self.pending_box)
        self.main_layout.add_widget(self.trade_info_box)  
        self.main_layout.add_widget(self.button_box)

        self.add_widget(self.main_layout)

    def update_view(self, *args):
        Clock.schedule_once(self._update_view)

    # Update the main view
    def _update_view(self, *args):
        """Update the values and the view for the main-window."""
        self.main_layout.clear_widgets()
        self.price_info_box.clear_widgets()
        self.marketinfo_box.clear_widgets()
        self.balance_info_box.clear_widgets()
        self.top_row.clear_widgets()
        if hasattr(self, 'pending_box'):
            self.pending_box.clear_widgets()
        self.trade_info_box.clear_widgets()
      
        self.trades = self.app.trades
        self.balances = self.app.balances
        self.prices = self.app.prices

        self.create_view()

    # Create the price-info entries
    def build_price_entry(self, coin):
        info_box = CustomBox(orientation='horizontal',
                            bg_color=(0.32, 0.32, 0.12), padding=(10, 10, 10, 10),
                            spacing=10, size_hint=(1, 1))
        
        price = self.prices[f"{coin}/USDT"]
        change = self.percentage_change[f"{coin}/USDT"]
        prefix = '' if change == 'N/A' or change <= 0 else '+' 

        price_label = Label(text=f"{coin}: {price:.2f} $        24h: {prefix}{change:.2f} %")

        info_box.add_widget(price_label)
        return info_box

    def get_average_buyprice(self, trade):
        if trade:
            total_cost = 0
            total_amount = 0

            for buy_order in trade['buys']:
                amount = buy_order['amount']
                price = buy_order['buy_price']
                total_cost += amount * price  
                total_amount += amount  

            if total_amount != 0:
                average_price = total_cost / total_amount  
                return average_price
            else:
                return 0
        else:
            return None

    # Create balance-info entries for available currencies
    def build_balance_entry(self, key, value):
        info_box = CustomBox(orientation='horizontal',
                            bg_color=(0.32, 0.32, 0.12), padding=(10,10,10,10),
                            spacing=10, size_hint=(1, 1))

        if not key == 'USDT':
            price_usd = self.prices[f"{key + '/USDT'}"]

        if key == 'USDT':
            total_percent = self.get_percentage(value)
            balance_label = Label(text=f"{key}: ~{value:.2f} $    {total_percent:.2f} %")
            info_box.add_widget(balance_label)
        else:
            total_in_usd = price_usd * value
            if (total_in_usd >= self.minimum_amount):
                total_percent = self.get_percentage(total_in_usd)
                balance_label = Label(text=f"{key}: ~{total_in_usd:.2f} $    {total_percent:.2f} %")
                info_box.add_widget(balance_label)
            else:
                return None
        
        return info_box
    
    # Calculate the percentage of each currency in account
    def get_percentage(self, value):
        if self.app.total_balance == 0:
            return 0
        result = (value / self.app.total_balance) * 100
        return result

    # Create the trade-entries for open trades
    def build_trade_entry(self, coin):
        symbol = coin['symbol'].replace('/USDT', '')
        total = coin['total_amount']
        total_usd = coin['total_amount_usd']
        
        open_since = coin['open_since']
        opening_price = self.get_average_buyprice(coin)

        current_price = self.prices[f"{coin['symbol']}"]
        total_in_usd = current_price * total
        if total_in_usd >= self.minimum_amount:

            # Calculate profit/loss
            profit_loss = (current_price - opening_price) * total  
            profit_percentage = (profit_loss / (opening_price * total)) * 100 if opening_price > 0 else 0

            # Format profit/loss string
            profit_str = f"profit: {profit_loss:.2f}$ / {profit_percentage:.2f}%"

            tradeinfo_box = RoundedButton(
                    text=f"{total:.4f} {symbol}    trade value: {(total_usd + profit_loss):.2f}$    {profit_str}    invested: {total_usd:.2f}$    date: {open_since}",
                        background_color=(0.32, 0.32, 0.12), currency=symbol,
                        rad=20, size_hint=(1, 0.1))

            tradeinfo_box.bind(on_release=self.app.open_existing_trade)

            if profit_percentage > 0:
                tradeinfo_box.color = ((0, 1, 0))
            if profit_percentage < 0:
                tradeinfo_box.color = ((1, 0, 0))

            trade_box = CustomBox(orientation='horizontal', padding=(5,5,5,5),
                                                    bg_color=(0.32, 0.32, 0.12),
                                                    size_hint=(1, 0.1))
            
            label_box = CustomBox(orientation='vertical', padding=(10,0,10,0),
                                                    bg_color=(0.32, 0.32, 0.12),
                                                    size_hint=(0.2, 1), spacing=5)
            
            dca_label = RoundedButton(text='DCA buy active', currency=symbol,
                                                background_color=(1, 0.8, 0.2),
                                                size_hint=(1, 0.3), rad=15)
            
            take_profit_label = RoundedButton(text='take profit active',
                                                currency=symbol,
                                                background_color=(0.9, 0.5, 0.2),
                                                size_hint=(1, 0.3), rad=15)
            
            stoploss_label = RoundedButton(text='stoploss active',
                                                currency=symbol,
                                                background_color=(0.9, 0.4, 0.15),
                                                size_hint=(1, 0.3), rad=15)
            
            dca_label.bind(on_release=self.app.open_existing_trade)
            take_profit_label.bind(on_release=self.app.open_existing_trade)
            stoploss_label.bind(on_release=self.app.open_existing_trade)

            # Show infosigns if dca/stoploss/take profit is active.
            if coin['dca'] or coin['stoploss'] or coin['take_profit']:         
                if coin['dca']:
                    label_box.add_widget(dca_label)

                if coin['take_profit']:
                    label_box.add_widget(take_profit_label)
                
                if coin['stoploss']:
                    label_box.add_widget(stoploss_label)
                    if coin['trailing_stop']:
                        stoploss_label.text = 'trailing stop active'

                tradeinfo_box.size_hint = (1, 0.85)

                trade_box.add_widget(label_box)
                trade_box.add_widget(tradeinfo_box)

                return trade_box
            else:
                return tradeinfo_box
                
        else:
            return None

    # Create the trade-entries for pending limit-orders
    def build_pending_entry(self, trade):
        order = self.get_recent_order(trade)
        symbol = trade['symbol']
        side = order['order_side']
        amount_usd = order['amount_usd']
        limit_price = order['buy_price']
        pending_since = order['date']
        
        pending_box = CustomBox(orientation='horizontal', size_hint=(1, 0.2),
                                                    spacing=10, symbol=symbol)
        
        cancel_button = RoundedButton(text='cancel order', currency=symbol,
                                        rad=20, size_hint=(0.1, 0.7))
        
        cancel_button.bind(on_release=lambda instance: self.cancel_open_order(symbol))
        
        pending = RoundedButton(
                    text=f"Limit {side} order for {symbol}:    {side} {amount_usd:.2f}$    at limit price {limit_price:.2f}$    order pending since: {pending_since}",
                        currency=symbol,
                        background_color=(0.32, 0.32, 0.12),
                        rad=20, size_hint=(0.9, 0.7))
        
        pending_box.add_widget(cancel_button)
        pending_box.add_widget(pending)
        return pending_box

    # Cancel the placed limit-order if possible
    def cancel_open_order(self, symbol):
        try:
            open_orders = self.app.exchange.fetch_open_orders(symbol)
            for order in open_orders:
                if order['symbol'] == symbol:
                    self.app.exchange.cancel_all_orders(symbol=order['symbol'])
                    self.logger.info(f"Order {order['id']} cancelled.")

                    for i in self.trades['pending_orders']:
                        if i['symbol'] == symbol:
                            self.trades['pending_orders'].remove(i)
                            break
                    
                    self.app.save_trades_db()
                    Clock.schedule_once(self.update_view)

        except Exception as e:
            self.logger.error(f"Error cancelling orders: {str(e)}")

    def get_recent_order(self, trade):
        limit_buys = []
        for i in list(trade['buys']):
            if i["order_type"] == "limit":
                limit_buys.append(i)
            
        most_recent_buy = None

        if not limit_buys:
            return None

        if limit_buys:
            most_recent_buy = max(limit_buys, key=lambda x: x["date"])
        
        return most_recent_buy
    
    def open_history_view(self, instance):
        self.app.sm.current = 'history_view'
        Clock.schedule_once(self.app.update_views)

    # Create graph for the marketcap
    def get_cap_graph(self):
        if self.trades:
            timestamps_cap = list(self.app.settings["market_data"]["total_cap"].keys())
            values_cap = list(self.app.settings["market_data"]["total_cap"].values())

            # Check for missing data and create dummy-entry.
            latest_value = values_cap[0] if not values_cap[0] in [0, None] else 1
            for i in values_cap:
                if i in [0, None]:
                    i = latest_value
                    continue
                latest_value = i

            line_color = 'green' if values_cap[-1] > values_cap[0] else 'red'

            fig, ax = plt.subplots(figsize=(10, 4), dpi=100, facecolor='lightgrey')
            ax.plot(timestamps_cap, values_cap, marker='', color=line_color, linewidth=5, label='Total Market Cap')
           
            ax.set_yticks([])
            ax.set_xticks([])

            # Remove the borders and margins
            plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

            plt.tight_layout()

            folder_name = 'performance_charts'

            if not os.path.exists(folder_name):
                os.makedirs(folder_name)

            plt.savefig(os.path.join(folder_name, "total_marketcap.png"))
            plt.close(fig)  
                
            img = Image(source=os.path.join(folder_name, "total_marketcap.png"))
            img.reload()
            return img

        else:
            return None

    # Create graph for the total trading-volume
    def get_volume_graph(self):
        if self.trades:
            timestamps_volume = list(self.app.settings["market_data"]["total_volume"].keys())
            values_volume = list(self.app.settings["market_data"]["total_volume"].values())

            # Check for missing data and create dummy-entry.
            latest_value = values_volume[0] if not values_volume[0] in [0, None] else 1
            for i in values_volume:
                if i in [0, None]:
                    i = latest_value
                    continue
                latest_value = i

            line_color = 'green' if values_volume[-1] > values_volume[0] else 'red'

            fig, ax = plt.subplots(figsize=(10,4), dpi=100, facecolor='lightgrey')
            ax.plot(timestamps_volume, values_volume, marker='', color=line_color, linewidth=5, label='Total Market Cap')
           
            ax.set_yticks([])
            ax.set_xticks([])

            # Remove the borders and margins
            plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

            plt.tight_layout()

            folder_name = 'performance_charts'

            if not os.path.exists(folder_name):
                os.makedirs(folder_name)

            plt.savefig(os.path.join(folder_name, "total_tradevolume.png"))
            plt.close(fig)  
                
            img = Image(source=os.path.join(folder_name, "total_tradevolume.png"))
            img.reload()
            return img

        else:
            return None

    def on_enter(self):
        self.app.sm.transition=FadeTransition()

   