# Not part of the KivyBot!
# Functions to cancel all trades and sell all currencies on binance testnet
# for usdt. Used to cancel open trades and reset balances when developing or
# when using the Binance Testnet.

import ccxt
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv('test_api_key')
api_secret = os.getenv('test_api_secret')

exchange = ccxt.binance({
    'apiKey': api_key,
    'secret': api_secret,
    'enableRateLimit': True,
    'options': {
        'defaultType': 'spot',
    },
})

exchange.set_sandbox_mode(True)

def cancel_all_trades():
    try:
        # Fetch all open orders
        open_orders = exchange.fetch_open_orders('ETH/USDT')
        print(open_orders)
        for order in open_orders:
            symbol = order['symbol']
            print(f"Cancelling order {order['id']} for {symbol}...")
            exchange.cancel_all_orders(symbol='ETH/USDT')
            print(f"Order {order['id']} cancelled.")
    except Exception as e:
        print(f"Error cancelling orders: {str(e)}")

# def sell_to_usdt():
#     balance = exchange.fetch_balance()
#     for currency, info in balance['total'].items():
#         if currency == 'ETH':
#             print(f"Selling {info} {currency} to USDT...")
#             try:
#                 symbol = f'{currency}/USDT'
#                 amount = info
#                 order = exchange.create_market_sell_order(symbol, amount)
#                 print(f"Order successful: {order}")
#             except Exception as e:
#                 print(f"Error selling {currency}: {str(e)}")

def sell_to_usdt():
    balance = exchange.fetch_balance()
    for currency, info in balance['total'].items():
        if currency != 'USDT' and info > 0:
            print(f"Selling {info} {currency} to USDT...")
            try:
                symbol = f'{currency}/USDT'
                amount = info
                order = exchange.create_market_sell_order(symbol, amount)
                print(f"Order successful: {order}")
            except Exception as e:
                print(f"Error selling {currency}: {str(e)}")

if __name__ == "__main__":
    cancel_all_trades()
    sell_to_usdt()

