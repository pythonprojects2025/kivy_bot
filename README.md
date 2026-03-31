# Kivy Bot 2.0

## ⚠️ IMPORTANT LEGAL NOTICE
**Please read first:** [DISCLAIMER.md](./DISCLAIMER.md)

This repository contains code I wrote while practicing Python programming.
It serves as a demonstration of my self-taught skills in software development.

## Project Overview

### This is the Kivy Bot 2.0

THIS IS A LEARNING PROJECT ONLY. It is NOT designed for real-world trading.

This project creates a simple trading-bot using Kivy and the ccxt module to
communicate with the Binance-API. Place market buy-/sellorders or limit buyorders manually and set a Stoploss/Trailing-Stoploss and/or Take-Profit threshold to sell the trade. It is possible to set up a DCA-automation to buy tranches in intervals.
Enable Email- and Telegram notifications for automated buying/selling
actions if desired. The Kivybot can also be controlled by sending buy, sell
and other commands from your portable device, using a Telegram-bot.
Export an evaluation of the trade-history to a csv-file if needed.

<p>
  <img src="./assets/manualbuy_1.gif" width="60%" style="max-width: 640px; height: auto; margin-right: 20px;" />
  <img src="./assets/manualbuy_2.gif" width="60%" style="max-width: 640px; height: auto;" />
</p>


### Features:

  - Place market buy-/sellorders or limit buyorders manually.
  - Set a Stoploss/Trailing-Stoploss and/or Take-Profit threshold to sell the trade.
  - Set up a DCA-automation to buy tranches in desired intervals automatically.
  - Simple visualisazion for pricedata and the sell-/buy levels for each trade if available.
  - Enable Email- and Telegram notifications for automated buying/selling
  - Control the bot by sending commands from a portable device using a Telegram-bot.
  - Export an evaluation of the trade-history to a csv-file if needed.

<p>
  <img src="./assets/limitorder.gif" width="60%" style="max-width: 640px; height: auto; margin-right: 20px;" />
  <img src="./assets/manualsell.gif" width="60%" style="max-width: 640px; height: auto;" />
</p>

## What I Learned

- Built the GUI with **Kivy** and **Kivy ScreenManager**.
- Using Requests and Threading modules.
- Errorhandling for I/O Data.
- Using a .env file to store the sensitive data like api keys and passwords.
- Creating visualisazions with Matplotlib and Plotly
- Creating an evaluation of the trades using Pandas Dataframe.
- Using Popups to inform the user about success and failures.
- Sending Emails and Telegram messages with Python.
- Sending commands with Telegram from a portable device to control the bot.

<p>
<img src="./assets/tradeview.gif" width="55%" style="max-width: 640px; height: auto; margin-right: 40px;" />
  <img src="./assets/dcainit.gif" width="60%" style="max-width: 640px; height: auto;" />
</p>

<p>
  <img src="./assets/sell.gif" width="22%" style="max-width: 640px; height: auto; margin-right: 40px;" />
  <img src="./assets/app_sell.gif" width="60%" style="max-width: 640px; height: auto;" />
</p>

## How to Run
### Running from Source (Linux)

#### Store the sensitive data
Update the .env file with your API-Key/API-Secret to connect to your Binance Account and to the Exchange (only Binance Testnet for papertrading recommended). You can add your Email/Telegram credencials as well if desired.

#### Update System
    sudo apt update
    sudo apt upgrade

#### Navigate to the project folder
    cd path/to/project

#### Create a virtual environment
    python3 -m venv venv

#### Activate the environment
    python venv/bin/activate

#### Install dependencies
    pip install -r requirements.txt

#### Sell all coins for USDT
When using the Binance Testnet for simulated trading, there will be an initial balance for many currencies available in your account. So you will have to sell all existing coins on your Account for USDT to start papertrading on a proper basis. You can do this by running the init_sell.py script.

    python init_sell.py

#### Run the application
    python main.py


**For detailed documentation, including screenshots, please refer to the German documentation in the docs folder.**


