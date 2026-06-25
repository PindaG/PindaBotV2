import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from telegram.ext import ContextTypes
import telegram

import mexc_sdk
from config import keys
from database import connection
import exchange.mexcData as mexcData
from functions import telegramCommands
import functions.indicators as indicators
import functions.otherFunctions as otherFunctions

spot = mexc_sdk.Spot(api_key=keys.API_KEY_MEXC, api_secret=keys.API_SECRET_MEXC)

# Shared executor and lock
_executor = ThreadPoolExecutor(max_workers=10)
_trades_lock = threading.Lock()

pending_trades = []  # FVG signals waiting for price to enter
open_trades = []     # Entered trades waiting for TP/SL


def stochAndRSI(coinpair):
    coinPrices = mexcData.getCoinPairsPrices(coinpair)
    stochastic = indicators.calculateStochastic(coinPrices[1], coinPrices[2], coinPrices[3])
    rsi = indicators.calculateRSI(coinPrices[3])

    if (stochastic[0][-2] and stochastic[1][-2]) < 20 and rsi[-2] < 30:
        with _trades_lock:
            pending_trades.append({"coinpair": coinpair, "slowk": stochastic[0][-2], "slowd": stochastic[1][-2], "rsi": rsi[-2]})
    elif (stochastic[0][-2] and stochastic[1][-2]) > 80 and rsi[-2] > 70:
        with _trades_lock:
            pending_trades.append({"coinpair": coinpair, "slowk": stochastic[0][-2], "slowd": stochastic[1][-2], "rsi": rsi[-2]})

def fairValueGap(coinpair):
    coinPrices = mexcData.getCoinPairsPrices(coinpair)

    timestamp = [d['timestamp'] for d in coinPrices]
    highPrices = [d['highPrice'] for d in coinPrices]
    lowPrices = [d['lowPrice'] for d in coinPrices]
    openPrices = [d['openPrice'] for d in coinPrices]
    closePrices = [d['closePrice'] for d in coinPrices]

    if len(coinPrices) >= 200:
        for i in range(2, 198):
            j = i + 1
            h = i + 2
            if lowPrices[-i] > highPrices[-h] and closePrices[-j] > openPrices[-j] and closePrices[-j] > highPrices[-h] and (((lowPrices[-i] - highPrices[-h]) / highPrices[-h]) * 100) > 0.3:
                lowPriceAfterFVG = [d['lowPrice'] for d in coinPrices if d['timestamp'] > timestamp[-i]]

                if all(lowPrices[-i] < price for price in lowPriceAfterFVG):
                    fairValueGap = ((lowPrices[-i] - highPrices[-h]) / highPrices[-h]) * 100
                    with _trades_lock:
                        pending_trades.append({"type": 'LONG', "coinpair": coinpair, "timestamp": timestamp[-j], "fairValueGap": fairValueGap, "triggerPrice": lowPrices[-i]})
                    break


async def highsLows(context: ContextTypes.DEFAULT_TYPE):
    coinPrices = mexcData.getCoinPairsPrices('SOLUSDT')
    prices = indicators.calculateHighsLows(coinPrices)
    await context.bot.send_message(chat_id=context.job.chat_id, text=f'Highs:\n{prices[0]}\n\nLows:\n{prices[1]}')

async def startWGHMstrategy(context: ContextTypes.DEFAULT_TYPE):
    print('scan started for WGHM')

    with _trades_lock:
        pending_trades.clear()

    coinpairs = await asyncio.get_event_loop().run_in_executor(
        _executor, mexcData.getCoinPairsOnVolume
    )

    loop = asyncio.get_event_loop()
    await asyncio.gather(*[
        loop.run_in_executor(_executor, stochAndRSI, coinpair['symbol'])
        for coinpair in coinpairs
    ])

    messageLong = otherFunctions.setMessage(pending_trades, 'WGHM')
    messageShort = otherFunctions.setMessage(pending_trades, 'WGHM')
    await context.bot.send_message(chat_id=context.job.chat_id, text=f'<b>🔔 Mogelijke trades 🔔</b>\n\n<b>Long trades 📈</b>\n{messageLong}\n<b>Short trades 📉</b>\n{messageShort}', parse_mode=telegram.constants.ParseMode.HTML, link_preview_options={'is_disabled': True})
    print('scan for WGHM done')


async def startFVGstrategy(context: ContextTypes.DEFAULT_TYPE):
    print('scan started for FVG')

    with _trades_lock:
        pending_trades.clear()  # Only clear pending, not open trades!

    coinpairs = await asyncio.get_event_loop().run_in_executor(
        _executor, mexcData.getCoinPairsOnVolume
    )

    loop = asyncio.get_event_loop()
    await asyncio.gather(*[
        loop.run_in_executor(_executor, fairValueGap, coinpair['symbol'])
        for coinpair in coinpairs
    ])

    jobExists = context.job_queue.get_jobs_by_name('checkAllPrices')
    if not jobExists:
        context.job_queue.run_repeating(checkAllPrices, name='checkAllPrices', interval=10, first=1, chat_id=context.job.chat_id)

    message = otherFunctions.setMessage(pending_trades, 'FVG')
    await context.bot.send_message(chat_id=context.job.chat_id, text=f'<b>🔔 Openstaande fair value gaps 🔔</b>\n\n{message}', parse_mode=telegram.constants.ParseMode.HTML, link_preview_options={'is_disabled': True})
    print('scan for FVG done')

def checkPrice(coinpair):
    print(f'{coinpair["coinpair"]} - Running in thread: {threading.current_thread().name}')
    actualPrice = float(spot.ticker_price(coinpair['coinpair'])['price'])

    if coinpair['type'] == 'LONG':
        if actualPrice <= float(coinpair['triggerPrice']):
            return ('buy', coinpair, actualPrice)

    return None


def checkOpenTrade(trade):
    print(f'{trade["coinpair"]} - Checking open trade in thread: {threading.current_thread().name}')
    actualPrice = float(spot.ticker_price(trade['coinpair'])['price'])

    if trade['type'] == 'LONG':
        if actualPrice >= float(trade['take_profit']):
            return ('sell_profit', trade, actualPrice)
        elif actualPrice <= float(trade['stoploss']):
            return ('sell_loss', trade, actualPrice)

    return None


async def checkAllPrices(context: ContextTypes.DEFAULT_TYPE):
    loop = asyncio.get_event_loop()

    # Check pending trades for entry
    if pending_trades:
        with _trades_lock:
            current_pending = list(pending_trades)

        pending_results = await asyncio.gather(*[
            loop.run_in_executor(_executor, checkPrice, coinpair)
            for coinpair in current_pending
        ])

        for result in pending_results:
            if result is None:
                continue

            action, coinpair, actualPrice = result

            if action == 'buy':
                stoploss = float(coinpair['triggerPrice']) * 0.99
                take_profit = float(coinpair['triggerPrice']) * 1.01
                connection.openTrade(coinpair['type'], coinpair['coinpair'], actualPrice, stoploss, take_profit)

                with _trades_lock:
                    pending_trades.remove(coinpair)
                    open_trades.append({
                        'type': coinpair['type'],
                        'coinpair': coinpair['coinpair'],
                        'entry_price': actualPrice,
                        'stoploss': stoploss,
                        'take_profit': take_profit
                    })

                await context.bot.send_message(
                    chat_id=context.job.chat_id,
                    text=f'{coinpair["coinpair"]}: Actuele prijs ({actualPrice}) zit in de FVG zone ({coinpair["triggerPrice"]})! Kopen, kopen, kopen!'
                )

    # Check open trades for TP/SL
    if open_trades:
        with _trades_lock:
            current_open = list(open_trades)

        open_results = await asyncio.gather(*[
            loop.run_in_executor(_executor, checkOpenTrade, trade)
            for trade in current_open
        ])

        for result in open_results:
            if result is None:
                continue

            action, trade, actualPrice = result

            if action == 'sell_profit':
                connection.closeTrade(trade['type'], trade['coinpair'], actualPrice)
                with _trades_lock:
                    open_trades.remove(trade)
                await context.bot.send_message(
                    chat_id=context.job.chat_id,
                    text=f'{trade["coinpair"]}: Actuele prijs ({actualPrice}) zit boven de take profit ({trade["take_profit"]:.6f})! Verkopen met winst!'
                )

            elif action == 'sell_loss':
                connection.closeTrade(trade['type'], trade['coinpair'], actualPrice)
                with _trades_lock:
                    open_trades.remove(trade)
                await context.bot.send_message(
                    chat_id=context.job.chat_id,
                    text=f'{trade["coinpair"]}: Actuele prijs ({actualPrice}) zit onder de stoploss ({trade["stoploss"]:.6f})! Verkopen met verlies!'
                )