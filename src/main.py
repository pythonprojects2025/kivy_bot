from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, FadeTransition
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.uix.popup import Popup
from kivy.uix.label import Label

import ccxt
import time
import json
import os
import logging
import threading
from datetime import datetime, timedelta
from threading import Lock
import requests
import pandas as pd
from queue import Queue
from dotenv import load_dotenv

import smtplib
import ssl
import certifi
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from main_view import MainView
from trade_view import TradeView
from place_order_view import PlaceOrder
from history_view import HistoryView


class KivyBot(App):
    """
    ===========================================================================
    ⚠️ IMPORTANT LEGAL NOTICE - READ BEFORE USING THIS CODE
    ===========================================================================

    COPYRIGHT & USAGE RESTRICTIONS
    ------------------------------
    © All Rights Reserved.

    This source code is protected by copyright law. You are NOT permitted to:
    • Copy, modify, distribute, or sell any part of this project
    • Use this code in production environments
    • Deploy this bot with real money or real accounts

    Permission for any use requires my explicit written consent.

    ⚠️ TRADING WARNING - EXTREMELY IMPORTANT
    ----------------------------------------
    THIS IS A LEARNING PROJECT ONLY. It is NOT designed for real-world trading.

    • Do NOT use this bot with real money under any circumstances
    • Do NOT connect this bot to live trading accounts
    • This code has NOT been audited for security or reliability
    • Any financial losses from unauthorized use are YOUR sole responsibility

    I accept NO LIABILITY for any financial losses, account bans, or damages
    resulting from the use of this software or parts of it.

    BY VIEWING OR DOWNLOADING THIS CODE, YOU ACKNOWLEDGE AND AGREE TO THESE TERMS.
    =============================================================================
    
    This is the Kivy Bot 2.0

    This Class creates a simple trading-bot using Kivy and the ccxt module to
    use with the Binance-API. Place market buy-/sellorders or limit buyorders
    manually. Set a Stoploss/Trailing-Stoploss and/or Take-Profit threshold to
    sell the trade, or set up a DCA-automation to buy tranches in intervals. 
    Enable Email- and Telegram notifications for automated buying/selling
    actions if desired. The Kivybot can also be controlled by sending buy, sell
    and other commands from your portable device, using a Telegram-bot.
    Export an evaluation of the trade-history to a csv-file if needed.
    """
    
    def __init__(self, **kwargs):
        """Initialize attributes."""
        super(KivyBot, self).__init__(**kwargs)
        Window.size = (1000, 750)
        Window.clearcolor = (0, 0, 0)
        
        # Initialize the Kivy-screenmanager.
        self.sm = ScreenManager(transition=FadeTransition())

        # Lock threads when manipulating db to prevent from race conditions.
        self.lock = Lock()

        # Loading the settings.json file.
        self.settings = self.load_settings() 

        # Initialize setting attributes.
        self.init_setting_attr()

        # Loading the dotenv file: This file contains all the secret data!
        # Exclude the .env file in .gitigore and never share its contents!
        load_dotenv()

        # Loading the API keys and Mail credentials from the .env file.
        self.load_keys()

        self.is_startup = True
        self.runtime = 0

        self.current_symbol = ''
        self.balances = {}
        self.total_balance = 0
        self.prices = {}
        self.minimum_amount = 10
        self.stoploss = 0
        self.take_profit = 0
        self.percentage_change = {}
        self.marketdata = {}
        self.buy_trade_queue = Queue()
        self.sell_trade_queue = Queue()

        self.binance_pairs = [
            'BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'XRP/USDT', 'DOGE/USDT', 
            'ADA/USDT', 'TRX/USDT', 'SUI/USDT', 'LINK/USDT', 'AVAX/USDT', 
            'XLM/USDT', 'SHIB/USDT', 'TON/USDT', 'LTC/USDT', 'PEPE/USDT', 
            'AAVE/USDT', 'UNI/USDT', 'TAO/USDT', 'NEAR/USDT', 'APT/USDT', 
            'TRUMP/USDT', 'ICP/USDT', 'VET/USDT', 'RENDER/USDT', 'ENA/USDT', 
            'ATOM/USDT', 'POL/USDT', 'FET/USDT', 'ALGO/USDT', 'ARB/USDT', 
            'FIL/USDT', 'WLD/USDT', 'TIA/USDT', 'S/USDT', 'BONK/USDT', 
            'JUP/USDT', 'QNT/USDT', 'STX/USDT', 'NEXO/USDT', 'BAT/USDT', 
            'IMX/USDT', 'OP/USDT', 'MKR/USDT', 'GRT/USDT', 'WIF/USDT', 
            'FLOKI/USDT', 'RAY/USDT', 'LDO/USDT', 'IOTA/USDT', 'PYTH/USDT', 
            'PENDLE/USDT', 'API3/USDT', 'JTO/USDT', 'RUNE/USDT', 'XTZ/USDT', 
            'EIGEN/USDT', 'KAVA/USDT', 'MOVE/USDT', 'W/USDT', 'CHZ/USDT', 
            'OM/USDT', 'TURBO/USDT', 'PNUT/USDT', 'RPL/USDT', 'ZIL/USDT', 
            'BLUR/USDT', 'NEIRO/USDT', 'GMT/USDT', 'ENJ/USDT', 'BOME/USDT', 
            'ORCA/USDT', 'SUSHI/USDT', 'LRC/USDT', 'ILV/USDT', 'BIO/USDT', 
            'AUDIO/USDT', 'DOGS/USDT', 'MUBARAK/USDT', 'TNSR/USDT', 'LPT/USDT',
            'KAITO/USDT', 'HBAR/USDT', 'PENGU/USDT', '1000CAT/USDT', 
            'BEAMX/USDT', 'LOKA/USDT', 'HIFI/USDT', 'PIVX/USDT', 'SAND/USDT', 
            'BIFI/USDT', 'BAR/USDT', 'FIO/USDT', 'CHESS/USDT', 'APE/USDT', 
            'FIS/USDT', 'ADX/USDT', 'BSW/USDT', 'D/USDT', 'MDT/USDT', 
            'SLF/USDT', 'DATA/USDT', 'PERP/USDT', 'LEVER/USDT', 'SAHARA/USDT',
            'COS/USDT', 'REI/USDT', 'IDEX/USDT', 'THE/USDT', 'GHST/USDT', 
            'OG/USDT', 'NFP/USDT', 'UTK/USDT', 'BEL/USDT', 'FARM/USDT', 
            'MBOX/USDT', 'NKN/USDT', 'MLN/USDT', 'ALCX/USDT', 'GTC/USDT', 
            'WAN/USDT', 'FLM/USDT', 'ALPHA/USDT', 'TKO/USDT', 'INJ/USDT', 
            'DEGO/USDT', 'BCH/USDT', 'GALA/USDT', 'ONDO/USDT', 'BMT/USDT', 
            'SYRUP/USDT', 'ZEN/USDT', 'ARKM/USDT', 'QUICK/USDT', 
            ]

        # Loading the trades_db.json file.
        self.trades = self.load_trades_db()

        # Get the binance exchange instance.
        self.exchange = self.load_exchange()

        # Set up logging 
        logging.basicConfig(
                level=logging.WARNING,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                handlers=[logging.FileHandler('bot.log', encoding='utf-8')]
                )
        
        # Python module logging
        logging.getLogger('ccxt').setLevel(logging.WARNING) 
        logging.getLogger('urllib3').setLevel(logging.WARNING)
        logging.getLogger('matplotlib.font_manager').setLevel(logging.WARNING)
        logging.getLogger('kivy').setLevel(logging.WARNING)

        # Main logger for the kivy-bot.
        self.logger = logging.getLogger(__name__)

        self.fetch_data()
        self.check_exchange()  

        self.set_screens()
        
        self.fill_missing_marketdata()
        self.update_market_data()
        
        # Update the bot in desired interval
        Clock.schedule_interval(self.call_update_loop, self.refresh_rate)

        # Update the global market data every 60 minutes
        Clock.schedule_interval(self.update_market_data, 3600)

        # Start checking for telegram-bot commands when enabled.
        if self.send_telegram_msg:
            Clock.schedule_interval(self.check_telegram, 60)  # every x seconds

    # Build the main app, returns the kivy-screenmanager.
    def build(self):
        """Create the main view when the app is launched."""
        return self.sm

    # Loading the API keys and Mail credentials from the .env file.
    def load_keys(self):
        # API keys for the testnet
        self.test_api_key = os.getenv('test_api_key')
        self.test_api_secret = os.getenv('test_api_secret')
        if not self.test_api_key or not self.test_api_secret:
            raise ValueError("Testnet API key/secret not found in .env file!")
        
        if self.trading_mode == 'live':
            # API keys for live-trading mode!!! Don't share them with anyone!!!
            self.live_api_key = os.getenv('live_api_key')
            self.live_api_secret = os.getenv('live_api_secret')
            if not self.live_api_key or not self.live_api_secret:
                raise ValueError("LIVE API key/secret not found in .env file!")

        # Logindata for mailaccount
        self.mail_address = os.getenv('mail_address')
        self.mail_password = os.getenv('mail_password')
        if self.send_infomail:
            if not self.mail_address or not self.mail_password:
                raise ValueError("Mail credencials not found in .env file!")

        # Logindata for telegram bot
        if self.trading_mode == 'dry':
            self.telegram_token = os.getenv('telegram_test_token')
        elif self.trading_mode == 'live':
            self.telegram_token = os.getenv('telegram_live_token')

        self.telegram_id = os.getenv('telegram_id')
        
        if self.send_telegram_msg:
            if not self.telegram_token or not self.telegram_id:
                raise ValueError("Telegram credencials not found in .env file!")
        
    def init_setting_attr(self):
        # Setting the bot mode: dry/live trading
        self.trading_mode = self.settings.get('trading_mode', 'dry')
        # Enable/disable sending an infomail
        self.send_infomail = self.settings.get('send_infomail', 'false')

        # Enable/disable sending a telegram message
        self.send_telegram_msg = self.settings.get('send_telegram_msg', 'false')

        self.allowed_pairs = self.settings.get('allowed_pairs', ['BTC/USDT'])

        self.start_counter = self.settings['start_counter'] + 1
        self.total_runtime = self.settings['total_runtime']
        self.refresh_rate = self.settings['refresh_rate']
        self.last_update_id = self.settings['telegram_update_id']

        self.market_data = {
            "total_cap":    self.settings.get("market_data", {}).get("total_cap", {}),
            "total_volume": self.settings.get("market_data", {}).get("total_volume", {})
        }

        self.save_settings()

    # Load the screenmanager-screens
    def set_screens(self):
        # Load the screens for the screenmanager.
        self.sm.add_widget(MainView(app=self, name='main_view'))
        self.sm.add_widget(TradeView(app=self, name='trade_view'))
        self.sm.add_widget(PlaceOrder(app=self, name='place_order_view'))
        self.sm.add_widget(HistoryView(app=self, name='history_view'))
      
        # Get the screens instances.
        self.main_view = self.sm.get_screen('main_view')
        self.trade_view = self.sm.get_screen('trade_view')
        self.place_order_view = self.sm.get_screen('place_order_view')
        self.history_view = self.sm.get_screen('history_view')

    # Update the screens if visible
    def update_views(self, dt):
        self.main_view.update_view()
        if self.sm.current == 'trade_view':
            self.trade_view.update_view()
        if self.sm.current == 'place_order_view':
            self.place_order_view.update_view()

    # Loade test- or live-exchange
    def load_exchange(self):
        attempts = 0
        max_retries = 5
        retry_delay = 5

        while attempts < max_retries:
            attempts += 1
            
            exchange = None
            
            if self.trading_mode == 'live':
                if self.live_api_key and self.live_api_secret:
                    exchange = ccxt.binance({
                        'apiKey': self.live_api_key,
                        'secret': self.live_api_secret,
                        'enableRateLimit': True,
                        'options': {'defaultType': 'spot'}
                    })
                    return exchange
                else:
                    self.logger.error('LIVE API-keys not found!')
                    exit(1)
            
            elif self.trading_mode == 'dry':
                if self.test_api_key and self.test_api_secret:
                    exchange = ccxt.binance({
                        'apiKey': self.test_api_key,
                        'secret': self.test_api_secret,
                        'enableRateLimit': True,
                        'options': {'defaultType': 'spot'},
                        'urls': {
                            'api': {
                                'public': 'https://testnet.binance.vision/api/v3',
                                'private': 'https://testnet.binance.vision/api/v3',
                            },
                        },
                    })
                    exchange.set_sandbox_mode(True)
                    return exchange
                else:
                    self.logger.error('TEST API-keys not found!')
                    exit(1)
            else:
                self.logger.error('Trading mode not correctly set in settings! [dry/live]')
                exit(1)
            
            # Retry to load the exchange
            time.sleep(retry_delay) 
        
        raise RuntimeError(f"Error loading exchange after {max_retries} attempts!")

    # Check if the exchange is loaded correctly (account login is succesful, 
    # if the available balance is loaded).
    def check_exchange(self):
        if self.balances and self.trading_mode == 'dry':
            self.logger.info("TEST Exchange loaded successfully!")
        elif self.balances and self.trading_mode == 'live':
            self.logger.info("LIVE Exchange loaded successfully!")
        else:
            self.logger.error("Error loading balances from exchange!")
   

    # Start main update loop in thread.
    def call_update_loop(self, dt):
        threading.Thread(target=self.update_loop).start()

    # Update-Loop: fetch prices/balance/marketdata
    # Check for sl/tp, pending orders/dca-buys
    def update_loop(self, instance=None):
        self.fetch_data()
        self.update_runtime_counter()

        if not self.is_startup:
            self.check_trailingstop()
            self.check_stoploss()
            self.check_take_profit()
            self.process_sell_queue()     
            self.check_and_move_trades() 
            self.check_pending_orders()

            self.save_price_data() 
            self.check_dca_buys()

        Clock.schedule_once(self.update_views, 0)
        self.logger.info(f"Bot is running since {self.runtime} minutes.")

    
    # Refresh balance and price data, calc total account balance.
    def fetch_data(self, instance=None):
        self.balances = self.load_initial_balance()
        
        # Fetch updated prices for all active trades
        updated_prices = {}
        updated_percentage_change = {}
        for trade in self.trades.get('active_trades', []):
            symbol = trade['symbol']

            if '/' in symbol:
                try:
                    coin_info = self.exchange.fetch_ticker(symbol)
                    current_price = coin_info['last']
                    updated_prices[symbol] = current_price

                    daily_change = coin_info['percentage']
                    updated_percentage_change[symbol] = daily_change

                except Exception as e:
                    self.logger.error(f"Error fetching ticker for {symbol}: {e}")
                    continue

        # Fetch updated prices for the chosen coins in the price-infobox
        for coin in self.allowed_pairs:
            if not coin.replace('/USDT', '') in updated_prices:
                try:
                    coin_info = self.exchange.fetch_ticker(coin)
                    current_price = coin_info['last']
                    updated_prices[coin] = current_price

                    daily_change = coin_info['percentage']
                    updated_percentage_change[coin] = daily_change

                except Exception as e:
                    self.logger.error(f"Error fetching ticker for {coin}: {e}")
                    continue

        self.prices = updated_prices
        self.total_balance = self.calc_total_balance()
        self.percentage_change = updated_percentage_change

    # Get balance from exchange
    def load_initial_balance(self):
        balances = {}
        if self.exchange:
            try:
                # Fetch USDT balance
                balances['USDT'] = self.exchange.fetch_balance()['total'].get('USDT', 0)

                # Fetch balances for all allowed pairs
                for pair in self.allowed_pairs:
                    symbol = pair.replace('/USDT', '') 
                    balances[symbol] = self.exchange.fetch_balance()['total'].get(symbol, 0)

                return balances
            except Exception as e:
                self.logger.error(f"Error fetching account balance {e}")
        else:
            self.logger.error(f"Error loading balance: exchange not found!")
 
    # Get the total account balance
    def calc_total_balance(self):
        total = 0
        if self.balances['USDT']:
            total += self.balances['USDT']

        for i in self.balances:
            if not i == 'USDT':   
                price_usd = self.prices[i + '/USDT']
                amount = self.balances[i] * price_usd
                if amount > 1:
                    total += amount
                                    
        return total
    
    # Update total app runtime
    def update_runtime_counter(self):
        # Update total runtime in minutes
        self.total_runtime += self.refresh_rate / 60
        self.save_settings()

        self.runtime += self.refresh_rate / 60
        if self.runtime >= 0.1:
            self.is_startup = False

    
    # Prepare the marketdata for the vol/cap graph.
    def fill_missing_marketdata(self):
        market_data = self.settings['market_data']
        total_cap = market_data['total_cap']
        total_volume = market_data['total_volume']
        
        timestamps = list(total_cap.keys())
        if timestamps:
            last_time_str = timestamps[-1]
            last_time = datetime.strptime(last_time_str, '%Y-%m-%d_%H:%M:%S')
            last_cap_value = total_cap[last_time_str]
            last_volume_value = total_volume[last_time_str]
        else:
            last_time = None
            last_cap_value = None
            last_volume_value = None

        now = datetime.now()

        # Check if last entry is older than 3 days
        if last_time and (now - last_time > timedelta(days=3)):
            # Fill missing entries every 30 min if last date out of range.
            fill_start = last_time + timedelta(minutes=30)
            fill_end = now
            fill_time = fill_start
            last_cap_value = last_cap_value or 1e9  # fallback default if no previous data
            last_volume_value = last_volume_value or 1e9

            while fill_time <= fill_end:
                date_str = fill_time.strftime('%Y-%m-%d_%H:%M:%S')
                total_cap[date_str] = last_cap_value
                total_volume[date_str] = last_volume_value
                fill_time += timedelta(minutes=30)

        elif last_time:
            # Fill missing entries since the last entry within 3 days. 
            fill_time = last_time + timedelta(minutes=30)

            while fill_time <= now:
                date_str = fill_time.strftime('%Y-%m-%d_%H:%M:%S')
                total_cap[date_str] = last_cap_value
                total_volume[date_str] = last_volume_value
                fill_time += timedelta(minutes=30)

        else:
            # No existing data, fill with a default average or fixed value
            default_value = 1e9
            fill_time = now - timedelta(days=1)
            while fill_time <= now:
                date_str = fill_time.strftime('%Y-%m-%d_%H:%M:%S')
                total_cap[date_str] = default_value
                total_volume[date_str] = default_value
                fill_time += timedelta(minutes=30)

        while len(total_cap) > 144:
            oldest_date = list(total_cap.keys())[0]
            total_cap.pop(oldest_date)
            total_volume.pop(oldest_date)

        # Save back to settings
        self.settings['market_data']['total_cap'] = total_cap
        self.settings['market_data']['total_volume'] = total_volume

    # Get total marketcap and tradingvolume from coingecko
    def update_market_data(self, instance=None):
        url = "https://api.coingecko.com/api/v3/global"
        try:
            response = requests.get(url)
            response.raise_for_status()  # Raises HTTPError for bad responses
            data = response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network or HTTP error occurred: {e}")
            data = None
        except ValueError as e:
            self.logger.error(f"Invalid JSON response: {e}")
            data = None

        date_format = '%Y-%m-%d_%H:%M:%S'
        date = datetime.now().strftime(date_format)

        if data:
            try:
                total_cap = data['data']['total_market_cap']['usd']
                total_volume = data['data']['total_volume']['usd']
            except KeyError:
                print("Data keys missing, adding placeholder.")
                total_cap = 0
                total_volume = 0
        else:
            print("No data received, adding placeholder.")
            total_cap = 0
            total_volume = 0

        last_dates = list(self.settings['market_data']['total_cap'].keys())
        last_cap = self.settings['market_data']['total_cap'].get(last_dates[-1]) if last_dates else None
        last_volume = self.settings['market_data']['total_volume'].get(last_dates[-1]) if last_dates else None

        # Check if last data point is the same as current; if so, skip
        if last_cap == total_cap and last_volume == total_volume:
            return

        self.settings['market_data']['total_cap'][date] = total_cap
        self.settings['market_data']['total_volume'][date] = total_volume

        self.check_marketdata_dict()
        self.save_trades_db()

    # Update marketcap and volume data
    def check_marketdata_dict(self):
        # Remove old entries, if the dict length is > 24h * 60 / 30
        # (for 30min timestamps) 3 days = 144 entries
        while len(self.settings['market_data']['total_cap']) > 144:
            oldest_date = list(self.settings['market_data']['total_cap'].keys())[0]
            self.settings['market_data']['total_cap'].pop(oldest_date)
            self.settings['market_data']['total_volume'].pop(oldest_date)
    
    
    # Methods to load existing trades, prices and change views
    def check_existing_trade(self, symbol):
        for i in self.trades['active_trades']:
            if symbol == i['symbol']:
                return i
        return False
    
    def open_existing_trade(self, instance):
        self.current_symbol = instance.currency
        self.trade_view.update_view()
        self.sm.current = 'trade_view'
    
    def open_place_order_view(self, instance):
        self.sm.current = 'place_order_view'
        self.place_order_view.hide_symbol_btn = False
        self.place_order_view.side = 'buy'
        self.place_order_view.update_view()

    def return_to_mainview(self, dt):
        self.sm.current = 'main_view'

    # Update the sell price for exit orders before placing them.
    def get_current_price(self, coin):
        if not coin == 'USDT':
            symbol = coin + '/USDT'
            try:
                ticker = self.exchange.fetch_ticker(symbol)
                current_price = ticker['last']
                return current_price
            except Exception as e:
                self.logger.error(f"Error fetching price data for {coin}: {e}")
    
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

            if total_amount > 0:
                average_price = total_cost / total_amount  
                return average_price
            else:
                return 0
        else:
            return None

    # Check trades if total-value < minimum and move them to history if so.    
    def check_and_move_trades(self):
        """Check active trades and move to history, if < minimum in $."""
        trades_to_move = []
    
        for trade in self.trades['active_trades']:
            symbol = trade['symbol']
            sym = symbol.replace('/USDT', '')

            if trade['total_amount'] != self.balances[sym]:
                trade['total_amount'] = self.balances[sym]
                self.save_trades_db()
            
            # Delay the check for new trades to prevent from deleting if values
            # are not updated yet.
            if datetime.now() - datetime.strptime(trade['open_since'], "%Y-%m-%d_%H:%M:%S") < timedelta(seconds=30):
                continue

            current_price = self.prices[symbol]
            if trade['total_amount'] * current_price <= self.minimum_amount:
                trades_to_move.append(trade)

        with self.lock:
            for trade in trades_to_move:
                self.trades['trade_history'].append(trade)
                self.trades['active_trades'].remove(trade)

            self.save_trades_db()

    # Save price data in open trades to create chart in history.
    def save_price_data(self):
        # Saves the price in intervals to keep track of the trade-history.
        date_format = '%Y-%m-%d_%H:%M:%S'  
        current_time = datetime.now().strftime(date_format)

        for trade in self.trades['active_trades']:
            last_time_key = list(trade['time_price_data'].keys())[-1] if trade['time_price_data'] else None
            
            if last_time_key and (datetime.now() - datetime.strptime(last_time_key, date_format) > timedelta(hours=1)):
                price = self.prices[trade['symbol']]
                trade['time_price_data'][current_time] = price

    
    # Limit order related.
    # Check the pending limit-orders
    def check_pending_orders(self):
        for i in list(self.trades['pending_orders']):
            most_recent = self.get_recent_order(i)

            date_format = '%Y-%m-%d_%H:%M:%S'
            most_recent_time = datetime.strptime(most_recent['date'], date_format)
            time_diff = datetime.now() - most_recent_time

            if time_diff >= timedelta(seconds=5):
                try:
                    order_status = self.exchange.fetch_order(most_recent['id'], i['symbol'])
                    status = order_status['status']
                    if status in ['closed', 'filled']:
                        with self.lock:
                            if 'open_since' in i:
                                self.update_filled_limitorder(i)
                                self.trades['active_trades'].append(i)
                            else:
                                self.update_trade(i)
                                
                            self.trades['pending_orders'].remove(i)
                            self.save_trades_db()

                except Exception as e:
                    self.logger.error(f"error fetching pending orders: {e}")

    def get_recent_order(self, trade):
        # Get the most recent limit buyorder, to delay check if the trade is 
        # new placed to prevent from moving it to active trades immediately.
        limit_buys = []
        for i in list(trade['buys']):
            if i["order_type"] == "limit":
                limit_buys.append(i)
            
        # Find the most recent buy
        if not limit_buys:
            return None

        most_recent_buy = None   
        if limit_buys:
            most_recent_buy = max(limit_buys, key=lambda x: x["date"])   

        return most_recent_buy

    # Update new trade when limit-order is filled.
    def update_filled_limitorder(self, i):
        # Set buytime, if the limit-order is filled.
        buytime = datetime.now()
        buyamount = i['buys'][-1]['amount_usd'] / self.prices[i['symbol']]
        i['open_since'] = buytime.strftime("%Y-%m-%d_%H:%M:%S")
        i['total_amount'] += buyamount
        i['buy_fees'] += buyamount * self.prices[i['symbol']] * 0.001
        i['stoploss_price'] = self.prices[i['symbol']] * (1 + i['stoploss']) if not i['stoploss'] == 0 else 0
        i['take_profit_price'] = self.prices[i['symbol']] * (1 + i['take_profit']) if not i['take_profit'] == 0 else 0

        # Save the buyamount for trade and dca-settings
        # Set the actual buyprice and update trade                                  
        if i['dca']:
            buytime = datetime.now() + timedelta(minutes=1)
            i['dca']['last_time_buyed'] = buytime.strftime("%Y-%m-%d_%H:%M:%S")
            i['dca']['total_buyed'] += i['buys'][-1]['amount_usd']
            i['dca']['buy_price'] = self.prices[i['symbol']]

        i['buys'][-1]['amount'] += buyamount
        i['buys'][-1]['buy_price'] = self.prices[i['symbol']]
        i['buys'][-1]['date'] = buytime.strftime("%Y-%m-%d_%H:%M:%S")

    # Update existing trade when limit-order is filled.
    def update_trade(self, filled_order):
        symbol = filled_order['symbol']
        existing_order = self.check_existing_trade(symbol)

        if filled_order['buys']:
            order = filled_order['buys'][-1]
            order_id = order['id']
        
        # Prevent from adding the order in the trades buys-list more than once.
        if any(buy['id'] == order_id for buy in existing_order['buys']):
            return

        buyamount = filled_order['buys'][-1]['amount_usd'] / self.prices[symbol]

        existing_order['total_amount'] += buyamount
        existing_order['total_amount_usd'] += order['amount_usd']
                    
        existing_order['buy_fees'] += buyamount * self.prices[symbol] * 0.001

        if existing_order['dca']:
            existing_order['dca']['last_time_buyed'] = datetime.now().strftime("%Y-%m-%d_%H:%M:%S")
            existing_order['dca']['total_buyed'] += buyamount * self.prices[symbol]
            existing_order['dca']['buy_price'] = self.prices[symbol]
                            
        existing_order['buys'].append({
                'order_type': 'limit',
                'order_side': 'buy',
                'buy_price': self.prices[symbol],
                'amount': buyamount,
                'amount_usd': order['amount_usd'],
                'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                'id': order['id'],
                'buy_reason': 'manual limit buy order'
            })

        self.save_trades_db()
        self.update_views()

    
    # Stoploss and Take profit related.
    # Check if any trades have reached stoploss price and add to queue if so.
    def check_stoploss(self):
        with self.lock:
            for trade in self.trades['active_trades']:
                current_price = self.prices.get(trade['symbol'], None)
                if current_price is None:
                    continue

                if trade['stoploss'] == 0:
                    trade['stoploss_price'] = 0

                stoploss_price = trade.get('stoploss_price', None)
                if stoploss_price is None:
                    continue
                
                if current_price <= stoploss_price:
                    # Set the sell-reason string 
                    if not trade['sell_reason']:
                        # If not already set to trailing after tp reached:
                        if trade['trailing_stop']:
                            trade['sell_reason'] = "trailing-stoploss"
                        elif not trade['trailing_stop']:
                            trade['sell_reason'] = 'stoploss'
                        self.save_trades_db()

                    self.logger.info(f"Stoploss reached for {trade['symbol']} at {current_price}")
                    
                    # Add the trade to the sell-trade-queue.
                    self.sell_trade_queue.put(trade)

    # Update stoploss price if trailingstop is active.
    def check_trailingstop(self):
        with self.lock:
            for trade in self.trades['active_trades']:
                if trade['trailing_stop'] == True:
                    stoploss_price = trade['stoploss_price']
                    current_price = self.prices[trade['symbol']]

                    new_stoploss_price = current_price * (1 + trade['stoploss'])
                    if new_stoploss_price > stoploss_price:
                        stoploss_price = new_stoploss_price

                    # Save the updated stoploss price
                    trade['stoploss_price'] = stoploss_price

                    self.save_trades_db()

    # Check if any trades have reached take profit price
    def check_take_profit(self):
        with self.lock:
            for i in self.trades['active_trades']:
                if self.prices[i['symbol']] >= i['take_profit_price']:
                    if not i['take_profit'] == 0:

                        if i['trailing_if_profit_reached']:
                            self.logger.info(f"Take profit for {i['symbol']} reached! Setting trailing-stop to {i['trailing_stop_value']}")
                            
                            # Sell 50% of the trade, if take profit is reached
                            # sell_amount = i['total_amount'] * 0.5
                            sell_amount = i['total_amount']
                            Clock.schedule_once(lambda dt, trade=i: self.place_exit_order(trade=trade, amount=sell_amount, reason=f"{i['symbol']} reached take profit, sell 50%\n"))

                            i['trailing_stop'] = True
                            i['stoploss'] = i['trailing_stop_value'] if i['trailing_stop_value'] < 0 else -0.005
                            i['take_profit'] = 0
                            i['take_profit_price'] = 0
                            i['sell_reason'] = "take profit reached, trailing-stoploss"
                            self.save_trades_db()
                            
                        else:
                            self.logger.info(f"take profit reached! selling {i['symbol']} trade!")
                            Clock.schedule_once(lambda dt, trade=i: self.place_exit_order(trade=trade, reason='take profit'))

    # Sell the waiting trades in the queue
    def process_sell_queue(self):
        while not self.sell_trade_queue.empty():
            trade = self.sell_trade_queue.get()
            sell_reason = trade['sell_reason']
            self.place_exit_order(trade=trade, reason=sell_reason)

    # Place stoploss or take profit orders.
    def place_exit_order(self, instance=None, trade=None, reason=None, amount=None):
        existing_trade = trade
        side = 'sell'
        symbol = existing_trade['symbol']
        
        if amount != None:
            sell_amount = amount
        else:
            sell_amount = existing_trade['total_amount']
                    
        transaction_fee = 0.001
        sell_amount = sell_amount * (1 - transaction_fee)

        # Ensure not selling more than available
        if sell_amount > existing_trade['total_amount']:         
            sell_amount = self.balances.get(symbol.replace('/USDT', ''), 0) * (1 - transaction_fee)

        current_price = self.get_current_price(symbol.replace('/USDT', ''))
            
        if current_price <= 0:
            self.logger.error("place_exit_order: Current price is not valid.")
            return
            
        if (sell_amount * current_price) < 10:
            return
            
        try:
            self.exit_order = self.exchange.create_order(
                symbol=symbol,
                type='market',
                side=side,
                amount=sell_amount,
                price=current_price)
                
            # Check if order is done.
            if self.exit_order['status'] == 'closed':
                self.save_exit_order(existing_trade, sell_amount, reason)
                self.logger.info(f"{reason} order filled: {sell_amount:.4f} {symbol}   at price: {current_price}$   for ~{(sell_amount * current_price):.2f}$")
                # Send infomail for filled stoploss and take-profit orders.
                self.prep_infomail(symbol, sell_amount, current_price, reason)    
                    
        except Exception as e:
            self.logger.error(f"Error: {e}")

            if not e == 'Binance account has insufficient balance for requested action.':
                subject = f"error placing {symbol} order"
                body = f"error placing {symbol} {reason} order: {e}"
                        
                self.send_email(subject, body)
                self.send_telegram_message(body)

        Clock.schedule_once(self.return_to_mainview)
        Clock.schedule_once(self.update_views)

    # Save order after stoploss/take-profit sale and remove the trade, if the 
    # trades value is below the minimum-amount.
    def save_exit_order(self, existing_trade, sell_amount, sell_reason):
        with self.lock:
            symbol = existing_trade['symbol']
            current_price = self.prices[symbol]

            # Update existing trade
            existing_trade['total_amount'] -= sell_amount
            existing_trade['total_amount_usd'] -= sell_amount * current_price

            existing_trade['sell_fees'] += sell_amount * current_price * 0.001

            date_format = '%Y-%m-%d_%H:%M:%S'  
            current_time = datetime.now().strftime(date_format)
            existing_trade['time_price_data'][current_time] = current_price

            sell_order = {
                    'order_type': 'market',
                    'amount': sell_amount,
                    'sell_price': current_price,
                    'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                    'id': self.exit_order['id'],
                    'sell_reason': sell_reason
                }
            
            existing_trade['sales'].append(sell_order)
            self.save_trades_db()

            # Remove the trade if the total amount is below minimum
            if existing_trade['total_amount'] * current_price <= self.minimum_amount:
                self.trades['trade_history'].append(existing_trade)
                self.trades['active_trades'].remove(existing_trade)

            self.save_trades_db()


    # DCA related
    # Check if DCA-tranche should be buyed and market conditions are ok.
    def check_dca_buys(self):
        for trade in self.trades['active_trades']:
            if trade.get('dca'):
                usd_per_buy = trade['dca']['usd_per_buy']
                interval = trade['dca']['dca_interval']

                date_format = '%Y-%m-%d_%H:%M:%S'  
                last_buy = datetime.strptime(trade['dca']['last_time_buyed'], date_format)

                max_invest_reached = self.check_max_invest(trade)
      
                if isinstance(max_invest_reached, (int, float)):
                    remainder = trade['dca']['max_invest'] - trade['dca']['total_buyed']

                    if remainder < usd_per_buy:
                        if remainder >= self.minimum_amount:
                            usd_per_buy = remainder
                        else:
                            max_invest_reached = True

                    if datetime.now() - last_buy > timedelta(days=interval):   
                        self.logger.info(f"DCA: time to buy {trade['symbol']} for {usd_per_buy}$")

                        # Check the current price, if a pricelimit is set.
                        if trade['dca']['dca_buyprice'] > 0:
                            if self.prices[trade['symbol']] > trade['dca']['dca_buyprice']:
                                self.logger.info(f"DCA: current price for {trade['symbol']} exceeds limit")
                                continue

                        # Check market conditions before buying dca-tranche.
                        # DCA-buy is delayed, while the price is actively 
                        # falling (15min timeframe).
                        buy = self.check_market_conditions(trade['symbol'])

                        if buy:
                            self.place_dca_order(trade, remaining=usd_per_buy)     
                        else:
                            self.logger.info(f"DCA-Delay: price for {trade['symbol']} is currently falling.")               

                if max_invest_reached == True:
                    trade['dca'] = {}
                    with self.lock:
                        self.save_trades_db()

    # Check if price is not actively falling.
    def check_market_conditions(self, symbol):
        df = self.fetch_ohlcv(symbol, timeframe='1h', limit=60)
        if df.empty:
            self.logger.error(f"error fetching ohlcv for market conditions check)")
            return False

        # Compare last close with previous close
        price_data = self.fetch_ohlcv(symbol, timeframe='15m', limit=3)
        new_close = price_data['close'].iloc[-1]
        old_close = price_data['close'].iloc[-2]
        # guard = price_data['close'].iloc[-3]

        actively_falling = old_close > new_close
        
        if not actively_falling:
            return True
        else:
            return False

    # Buy DCA-tranche      
    def place_dca_order(self, trade, remaining=None):
        if self.is_startup:
            return
      
        dca_symbol = trade['symbol']
        buy_price = self.prices[dca_symbol]

        if remaining:
            buy_amount = remaining / self.prices[trade['symbol']]
        else:
            buy_amount = trade['dca']['usd_per_buy'] / self.prices[trade['symbol']]

        transaction_fee = 0.001
        buy_amount *= (1 - transaction_fee)
        
        try:
            self.dca_order = self.exchange.create_order(
                symbol=dca_symbol,
                type='market',
                side='buy',
                amount=buy_amount,
                price=buy_price)
            
            # Check if order is done.
            if self.dca_order['status'] == 'closed':
                self.save_dca_order(trade)
                self.logger.info(f"Market BUY order filled: ~{buy_amount:.4f} {dca_symbol} for {(buy_amount * buy_price):.2f}$ at price: {buy_price:.2f}$")
                usd = buy_amount * buy_price
                subject = f"bot activity: DCA buy filled!"
                body = f"DCA buy-order filled for {usd:.2f}$: {buy_amount} {dca_symbol} at {buy_price}$"

                self.send_email(subject, body)
                self.send_telegram_message(body)

        except Exception as e:
            self.logger.error(f"Error placing DCA order for {dca_symbol}: {e}")

        Clock.schedule_once(self.update_views)
    
    def save_dca_order(self, trade):
        with self.lock:
            self.logger.info(f"Saving DCA order for trade: {trade['symbol']}, ID: {id(trade)}")
            existing_order = trade
            amount = trade['dca']['usd_per_buy'] / self.prices[trade['symbol']]

            existing_order['total_amount'] += amount
            existing_order['total_amount_usd'] += trade['dca']['usd_per_buy']    
            existing_order['buy_fees'] += (trade['dca']['usd_per_buy'] / self.prices[trade['symbol']] * 0.001)

            existing_order['dca']['last_time_buyed'] = datetime.now().strftime("%Y-%m-%d_%H:%M:%S")
            existing_order['dca']['total_buyed'] += trade['dca']['usd_per_buy']
            
            existing_order['buys'].append({
                                'order_type': 'market',
                                'buy_price': self.prices[trade['symbol']],
                                'amount': amount,
                                'amount_usd': trade['dca']['usd_per_buy'],
                                'date': datetime.now().strftime("%Y-%m-%d_%H:%M:%S"),
                                'id': self.dca_order['id'],
                                'buy_reason': 'dca buy'
                            })

            self.save_trades_db()

    # Check if max investment for dca-automation is reached.
    def check_max_invest(self, trade):
        if trade['dca']['max_invest'] == 0 or trade['dca']['max_invest'] == None:
            return True
        
        if int(trade['dca']['total_buyed']) + trade['dca']['usd_per_buy'] <= trade['dca']['max_invest']:
            return trade['dca']['max_invest'] - int(trade['dca']['total_buyed'])
        else:
            return True


    # Loading and saving json files.
    def load_settings(self):
        if os.path.exists('settings.json'):
            try:
                with open('settings.json', 'r') as json_file:
                    data = json.load(json_file)
                    return data
            except (FileNotFoundError, json.JSONDecodeError) as e:
                self.logger.error(f"error loading settings.json: {e}")
        else:
            template = {
                        "trading_mode": "dry",
                        "refresh_rate": 15,
                        "send_infomail": False,
                        "send_telegram_msg": False,
                        "allowed_pairs":
                        [
                            "BTC/USDT"
                        ],
                        "start_counter": 0,
                        "total_runtime": 0,
                        "telegram_update_id": 0,
                        "market_data": {
                                        "total_cap": {datetime.now().strftime(): 1},
                                        "total_volume": {datetime.now().strftime(): 1}
                                        }
                    }
                
            with open('settings.json', 'w') as json_file:
                json.dump(template, json_file)  

            return template
        
    def save_settings(self):
        self.settings['start_counter'] = self.start_counter
        self.settings['total_runtime'] = self.total_runtime
        self.settings['telegram_update_id'] = self.last_update_id

        json_data = self.settings
        with open('settings.json', 'w') as json_file:
            json.dump(json_data, json_file, indent=4)
    
    def load_trades_db(self):
        if os.path.exists('trades_db.json'):
            try:
                with open('trades_db.json', 'r') as json_file:
                    data = json.load(json_file)
                    return data
            except (FileNotFoundError, json.JSONDecodeError) as e:
                self.logger.error(f"error loading trades_db.json: {e}")
        else:
            self.logger.error('error: trades_db.json not found! Creating empty template.')
            template = {
                        "active_trades": [],
                        "pending_orders": [],
                        "trade_history": []
                        }
                        
            with open('trades_db.json', 'w') as json_file:
                json.dump(template, json_file)  

            return template
        
    def save_trades_db(self):
        try:
            json_data = self.trades
            with open('trades_db.json', 'w') as json_file:
                json.dump(json_data, json_file, indent=4)
        except Exception as e:
            self.logger.error(f"Error saving trades db: {e}")
            

    # Infomail related.
    # Prepare infomail with order details.
    def prep_infomail(self, symbol, sell_amount, price, reason):
        usd = sell_amount * price
        subject = f"bot activity: {reason} sale filled!"
        body = f"{reason} order filled: {sell_amount} {symbol} at {price}$    total: ~{usd:.2f}$"

        self.send_email(subject, body)
        self.send_telegram_message(body)

    # Send infomail if sl/tp-sell order or dca-buy order was executed.
    def send_email(self, subject, body):
        if self.send_infomail:
            to_email = self.mail_address
            from_email = self.mail_address
            password = self.mail_password

            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = to_email
            msg['Subject'] = subject

            # Attach the email body to the message
            msg.attach(MIMEText(body, 'plain'))

            # Create a secure SSL context using certifi
            context = ssl.create_default_context(cafile=certifi.where())

            try:
                # Connect to the GMX SMTP server using SSL
                with smtplib.SMTP_SSL('mail.gmx.net', 465, context=context) as server:
                    server.login(from_email, password) 
                    server.sendmail(from_email, to_email, msg.as_string()) 
                    self.logger.info("Email sent successfully!")
            except Exception as e:
                self.logger.error(f"An error occurred sending email: {e}")


    # Telegram-bot related.
    # Send infomessage using a telegram-bot
    def send_telegram_message(self, message):
        if self.send_telegram_msg:
            token = self.telegram_token
            chat_id = self.telegram_id
            url = f"https://api.telegram.org/bot{token}/sendMessage"

            payload = {'chat_id': chat_id,
                        'text': message}
            
            response = requests.post(url, data=payload)

    def check_telegram(self, dt):
        self.process_telegram_commands()

    def get_telegram_updates(self):
        url = f"https://api.telegram.org/bot{self.telegram_token}/getUpdates"

        params = {}
        if self.last_update_id:
            params['offset'] = self.last_update_id + 1

        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            self.logger.error(f"error fetching telegram update: {e}")
            
        return None
    
    def process_telegram_commands(self):
        updates = self.get_telegram_updates()

        if not updates or 'result' not in updates:
            self.logger.error('no telegram updates available!')
            return

        max_update_id = self.last_update_id

        for update in updates['result']:
            update_id = update['update_id']
            message = update.get('message')
            if not message:
                continue

            chat_id = message['chat']['id']
            chat_id = str(chat_id)

            if chat_id != self.telegram_id:
                self.logger.warning(f"Unauthorized command attempt from Telegram chat_id: {chat_id}")
                continue
            
            text = message.get('text', '')

            # Parse bot commands
            # Place buy order
            if text.startswith('/buy'):
                # Example command: /buy BTC/USDT 100
                parts = text.split()
                if len(parts) == 3:
                    symbol = parts[1]
                    symbol = symbol.upper()
                    if not symbol in self.allowed_pairs:
                        self.send_telegram_message(f"Symbol {symbol} not allowed!")

                    amount_str = parts[2]
                    try:
                        amount = float(amount_str)
                        current_price = self.prices.get(symbol)
                        if current_price:
                            crypto_amount = amount / current_price
                            self.place_bot_buyorder(symbol, crypto_amount)
                    except ValueError:
                        self.send_telegram_message("Invalid amount format.")

            # Place sell order
            elif text.startswith('/sell'):
                # Example command: /sell BTC/USDT 100
                parts = text.split()
                if len(parts) == 3:
                    symbol = parts[1]
                    symbol = symbol.upper()
                    amount_str = parts[2]
                    try:
                        amount = float(amount_str)
                        current_price = self.prices.get(symbol)
                        if current_price:
                            crypto_amount = amount / current_price
                        self.place_bot_sellorder(symbol, crypto_amount)
                    except ValueError:
                        self.send_telegram_message("Invalid amount format.")
            
            # Send the current balances
            elif text.startswith('/balance'):
                balances = ""
                for key, value in self.balances.items():
                    if key == 'USDT' and value >= 10:
                        balances += f"{key}: {value:.2f}$\n"
                        continue
                    key = key + '/USDT'
                    price = self.prices.get(key)
                    if price:
                        total_value = value * price
                        if total_value >= 10:
                            balances += f"{key.replace('/USDT', '')}: {value} (Total: {total_value:.2f}$)\n"
                if balances == "":
                    balances = "No balances available!"
                # Send the balances message back to the user

                try:
                    self.send_telegram_message(f"{balances}")
                except Exception as e:
                    self.send_telegram_message("Error getting balance: {e}")
            
            # Send the open orders for a quick oversight
            elif text.startswith('/order'):
                orders = ""
                for i in self.trades['active_trades']:
                    amount = i['total_amount']
                    price = self.prices.get(i['symbol'])
                    value = amount * price
                    performance = self.get_performance(i)

                    orders += f"{amount} {i['symbol'].replace('/USDT', '')}      (~ {value:.2f}$)\nPerformance: {performance:.2f}$ (fees excluded)\nopen since: {i['open_since']}\n\n"
                  
                if orders == "":
                    orders = "No open orders!"
                # Send the balances message back to the user

                try:
                    self.send_telegram_message(f"{orders}")
                except Exception as e:
                    self.send_telegram_message("Error getting orders: {e}")

            # Send the available commands
            elif text.startswith('/info'):
                info = "bot commands:\n/info (show commands)\n/buy btc/usdt 100\n/sell btc/usdt 100\n/balance (get available balances)\n/order (get open orders)\n/pairs (get allowed trading-pairs)\n/add_pair (add trading-pair)"
                self.send_telegram_message(f"{info}")
            
            # Show the allowed pairs
            elif text.startswith('/pairs'):
                pair_string = "Allowed Pairs:\n"
                for i in self.allowed_pairs:
                    pair_string += f"{i}\n"
                self.send_telegram_message(pair_string)

            # Add a trading-pair
            elif text.startswith('/add_pair'):
                parts = text.split()
                if len(parts) == 2:
                    symbol = parts[1]
                    symbol = symbol.upper()
                    
                    if symbol in self.binance_pairs:
                        if not symbol in self.allowed_pairs:
                            with self.lock:
                                self.allowed_pairs.append(symbol)
                                self.fetch_data()
                                self.main_view.percentage_change = self.percentage_change
                                self.save_config()
                            self.send_telegram_message(f"{symbol} added succesfully!")
                        
                        else:
                            self.send_telegram_message(f"{symbol} in allowed pairs already!")
                    
                    else:
                        self.send_telegram_message(f"{symbol} not available!")
            

            # Track the highest update_id
            if max_update_id is None or update_id > max_update_id:
                max_update_id = update_id

        if max_update_id is not None:
            self.last_update_id = max_update_id
            self.save_settings()

    def place_bot_buyorder(self, symbol, crypto_amount):
        self.place_order_view.side = 'buy'
        self.place_order_view.symbol = symbol
        self.place_order_view.amount = crypto_amount

        self.place_order_view.place_order(bot_order=True)

    def place_bot_sellorder(self, symbol, crypto_amount):
        order = self.check_existing_trade(symbol)
        if order:
            self.place_order_view.side = 'sell'
            self.place_order_view.symbol = symbol
            self.place_order_view.amount = crypto_amount

            self.place_order_view.place_order(bot_order=True)
        else:
            self.send_telegram_message(f"No open trade for {symbol} found!")

    def get_performance(self, coin):
        symbol = coin['symbol'].replace('/USDT', '')
        total = coin['total_amount']
        total_usd = coin['total_amount_usd']
        opening_price = self.get_average_buyprice(coin)
        current_price = self.prices[f"{coin['symbol']}"]

        total_in_usd = current_price * total  
        profit_loss = (current_price - opening_price) * total  
        return profit_loss


    # Export related.
    # Export the trade data for the trade-history or active trades.
    def export_trade_data(self, instance, source):
        trade_dataframes = []
        total_result = 0 

        if source == 'trade_history':
            trades = self.trades['trade_history']
        elif source == 'active_trades':
            trades = self.trades['active_trades']
        else:
            trades = []

        if trades:
            for i in trades:
                rows = []
                total_invested = sum(buy['amount_usd'] for buy in i['buys'])
                total_sold = 0

                # process buy entries
                for buy in i['buys']:
                    buy_date = buy['date']
                    buy_price = buy['buy_price']
                    amount_bought = buy['amount']
                    invested_usd = buy['amount_usd']

                    rows.append({
                            'symbol': i['symbol'],
                            'buy-date': buy_date,
                            '$invested': invested_usd,
                            'buy-amount': amount_bought,
                            'buy-price': buy_price,
                            'sell-date': None,
                            '$gained': None,
                            'sell-amount': None, 
                            'profit': None
                        })
                    
                # process sell entries
                for sale in i['sales']:
                    sell_price = sale['sell_price']
                    amount_sold = sale['amount']
                    total_sold += sell_price * amount_sold

                    rows.append({
                            'symbol': i['symbol'],
                            'buy-date': None,
                            '$invested': None,
                            'buy-amount': None,
                            'buy-price': None,
                            'sell-date': sale['date'],
                            '$gained': total_sold,
                            'sell-amount': amount_sold, 
                            'profit': None
                        })

                profit = (total_sold - total_invested)
                fees = i['buy_fees'] + i['sell_fees']
                profit -= fees
                
                total_result += profit
                
                # Include performance for history-entries.
                if source == 'trade_history':
                    rows.append({
                                'symbol': 'profit',
                                'buy-date': None,
                                '$invested': None,
                                'buy-amount': None,
                                'buy-price': None,
                                'sell-date': None,
                                '$gained': None,
                                'sell-amount': None,
                                'profit': f"{profit:.2f}$"
                            })

                # Add separator between trades
                rows.append({
                            'symbol': None,
                            'buy-date': None,
                            '$invested': None,
                            'buy-amount': None,
                            'buy-price': None,
                            'sell-date': None,
                            '$gained': None,
                            'sell-amount': None,
                            'profit': None
                        })

                df = pd.DataFrame(rows, columns=['symbol', 'buy-date', '$invested', 'buy-amount', 'buy-price', 'sell-date', '$gained', 'sell-amount', 'profit'])
                trade_dataframes.append(df)

                print(f"\nTrade Symbol: {i['symbol']}")
                print(f"Total Invested: ${total_invested:.2f}")
                print(f"Total Sold: ${total_sold:.2f}")
                print(f"Total Profit/Loss: ${profit:.2f}")

            if source == 'trade_history':
                # Add the overall total profit for history-export.
                total_row = {
                    'symbol': None,
                    'buy-date': None,
                    '$invested': None,
                    'buy-amount': None,
                    'buy-price': None,
                    'sell-date': None,
                    '$gained': None,
                    'sell-amount': None,
                    'profit': f"{total_result:.2f}$"
                }

                # Create DataFrame for the total profit/loss
                total_df = pd.DataFrame([total_row], columns=['symbol', 'buy-date', '$invested', 'buy-amount', 'buy-price', 'sell-date', '$gained', 'sell-amount', 'profit'])
                trade_dataframes.append(total_df)

                print(f"\nTotal Profit across all trades: ${total_result:.2f}")

            combined_df = pd.concat(trade_dataframes, ignore_index=True)
            self.save_export_data(combined_df, source)

    def save_export_data(self, data, source):
        folder_name = 'data_export'
        if not os.path.exists(folder_name):
            os.makedirs(folder_name)
        
        if isinstance(data, pd.DataFrame):
            if source == 'trade_history':
                filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_trade_history"
            elif source == 'active_trades':
                filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_active_trades"

            data.to_csv(os.path.join(folder_name, f"{filename}.csv"), index=False)
        
        popup = Popup(title='trade data export in csv format', size_hint=(0.8, 0.2),
                            title_align='center', content=Label(
                            text='saved csv-file in the data_export folder'))

        popup.open()
        Clock.schedule_once(lambda dt: popup.dismiss(), 2)
     

if __name__ == '__main__':
    KivyBot().run()
