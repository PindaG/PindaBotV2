import threading

import mexc_sdk
from config import keys

from database import connection
import exchange.mexcData as mexcData
from functions import telegramCommands
import functions.indicators as indicators
import telegram
import functions.otherFunctions as otherFunctions

from concurrent.futures import ThreadPoolExecutor
from telegram.ext import ContextTypes

spot = mexc_sdk.Spot(api_key=keys.API_KEY_MEXC,
                     api_secret=keys.API_SECRET_MEXC)

trades = []

# Kijkt of Stochastic lijnen en RSI lijn in oversold status zitten
def stochAndRSI(coinpair):
    coinPrices = mexcData.getCoinPairsPrices(coinpair)
    stochastic = indicators.calculateStochastic(coinPrices[1], coinPrices[2], coinPrices[3])
    rsi = indicators.calculateRSI(coinPrices[3])

    if (stochastic[0][-2] and stochastic[1][-2]) < 20 and rsi[-2] < 30:
        trades.append({"coinpair": coinpair, "slowk": stochastic[0][-2], "slowd": stochastic[1][-2], "rsi": rsi[-2]})
        # return f'<b>🔔 Mogelijke trade 🔔\n\nLong trade 📈</b>\n<a href="https://futures.mexc.com/nl-NL/exchange/{coinpair[:-4:]}_{coinpair[-4::]}">{coinpair}</a> | <b>Stoch:</b> {stochastic[0][-2]:.2f}% / {stochastic[1][-2]:.2f}% | <b>RSI:</b> {rsi[-2]:.2f}%\n'
    elif (stochastic[0][-2] and stochastic[1][-2]) > 80 and rsi[-2] > 70:
        trades.append({"coinpair": coinpair, "slowk": stochastic[0][-2], "slowd": stochastic[1][-2], "rsi": rsi[-2]})
        # return f'<b>🔔 Mogelijke trade 🔔\n\nShort trade 📉</b>\n<a href="https://futures.mexc.com/nl-NL/exchange/{coinpair[:-4:]}_{coinpair[-4::]}">{coinpair}</a> | <b>Stoch:</b> {stochastic[0][-2]:.2f}% / {stochastic[1][-2]:.2f}% | <b>RSI:</b> {rsi[-2]:.2f}%\n'

# Kijkt of er een Fair Value Gap aanwezig is bij de laatste candles
def fairValueGap(coinpair):
    coinPrices = mexcData.getCoinPairsPrices(coinpair)

    timestamp = [d['timestamp'] for d in coinPrices]
    highPrices = [d['highPrice'] for d in coinPrices]
    lowPrices = [d['lowPrice'] for d in coinPrices]
    openPrices = [d['openPrice'] for d in coinPrices]
    closePrices = [d['closePrice'] for d in coinPrices]

    # Calculate valid FVG
    if len(coinPrices) >= 200:
        for i in range(2, 198):
            j = i + 1
            h = i + 2
            if lowPrices[-i] > highPrices[-h] and closePrices[-j] > openPrices[-j] and closePrices[-j] > highPrices[-h] and (((lowPrices[-i] - highPrices[-h]) / highPrices[-h]) * 100) > 0.3:
                lowPriceAfterFVG = [d['lowPrice'] for d in coinPrices if d['timestamp'] > timestamp[-i]]

                if all(lowPrices[-i] < price for price in lowPriceAfterFVG):
                    fairValueGap = ((lowPrices[-i] - highPrices[-h]) / highPrices[-h]) * 100
                    trades.append({"type": 'LONG', "coinpair": coinpair, "timestamp": timestamp[-j], "fairValueGap": fairValueGap, "triggerPrice": lowPrices[-i]})
                    break
            # elif highPrices[-i] < lowPrices[-h] and closePrices[-j] < openPrices[-j] and closePrices[-j] < lowPrices[-h] and (((lowPrices[-h] - highPrices[-i]) / highPrices[-i]) * 100) > 0.3:
            #     highPriceAfterFVG = [d['highPrice'] for d in coinPrices if d['timestamp'] > timestamp[-i]]
                
            #     if all(highPrices[-i] > price for price in highPriceAfterFVG):
            #         fairValueGap = ((lowPrices[-h] - highPrices[-i]) / highPrices[-i]) * 100
            #         trades.append({"type": 'SHORT', "coinpair": coinpair, "timestamp": timestamp[-j], "fairValueGap": fairValueGap, "triggerPrice": highPrices[-i]})
            #         break

async def highsLows(context: ContextTypes.DEFAULT_TYPE):
    coinPrices = mexcData.getCoinPairsPrices('SOLUSDT')
    # highPrices = coinPrices[1]
    # lowPrices = coinPrices[2]

    prices = indicators.calculateHighsLows(coinPrices)

    await context.bot.send_message(chat_id=context.job.chat_id, text=f'Highs:\n{prices[0]}\n\nLows:\n{prices[1]}')


# Hier wordt de WGHM strategie per muntpaar verdeeld over verschillende threads en gekeken of er een valide muntpaar is
async def startWGHMstrategy(context: ContextTypes.DEFAULT_TYPE):
    print('scan started for WGHM')

    trades.clear()
    trades.clear()

    coinpairs = mexcData.getCoinPairsOnVolume()

    runThreads(coinpairs, stochAndRSI)

    messageLong = otherFunctions.setMessage(trades, 'WGHM')
    messageShort = otherFunctions.setMessage(trades, 'WGHM')
    await context.bot.send_message(chat_id=context.job.chat_id, text=f'<b>🔔 Mogelijke trades 🔔</b>\n\n<b>Long trades 📈</b>\n{messageLong}\n<b>Short trades 📉</b>\n{messageShort}', parse_mode=telegram.constants.ParseMode.HTML, link_preview_options={'is_disabled': True})
    print('scan for WGHM done')

# Hier wordt de FVG strategie per muntpaar verdeeld over verschillende threads en gekeken of er een valide muntpaar is
async def startFVGstrategy(context: ContextTypes.DEFAULT_TYPE):
    print('scan started for FVG')

    trades.clear()

    coinpairs = mexcData.getCoinPairsOnVolume()

    runThreads(coinpairs, fairValueGap)

    jobExists = context.job_queue.get_jobs_by_name('checkAllPrices')
    if not jobExists:
        context.job_queue.run_repeating(checkAllPrices, name='checkAllPrices', interval=10, first=1, chat_id=context.job.chat_id)

    message = otherFunctions.setMessage(trades, 'FVG')
    # messageShort = otherFunctions.setMessage(short, 'FVG')
    await context.bot.send_message(chat_id=context.job.chat_id, text=f'<b>🔔 Openstaande fair value gaps 🔔</b>\n\n{message}', parse_mode=telegram.constants.ParseMode.HTML, link_preview_options={'is_disabled': True})
    print('scan for FVG done')

def runThreads(coinpairs, function):
    with ThreadPoolExecutor(max_workers=5) as executor:
        executor.map(lambda coinpair: function(coinpair['symbol']), coinpairs)

async def checkAllPrices(context: ContextTypes.DEFAULT_TYPE):
    if not trades:
        return

    def checkPrice(coinpair):
        print(f'{coinpair["coinpair"]} - Running in thread: {threading.current_thread().name}')
        actualPrice = float(spot.ticker_price(coinpair['coinpair'])['price'])
        tp_sl = connection.getTrades(f'SELECT tp1, stoploss FROM open_trades WHERE symbol="{coinpair["coinpair"]}"')
        
        if not tp_sl:
            return None
            
        if coinpair['type'] == 'LONG':
            if actualPrice < coinpair['triggerPrice']:
                return ('buy', coinpair, actualPrice)
            elif actualPrice > tp_sl[0]['tp1']:
                return ('sell_profit', coinpair, actualPrice)
            elif actualPrice < tp_sl[0]['stoploss']:
                return ('sell_loss', coinpair, actualPrice)
        
        return None

    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(checkPrice, trades))

    for result in results:
        if result is None:
            continue

        action, coinpair, actualPrice = result

        if action == 'buy':
            await context.bot.send_message(chat_id=context.job.chat_id, text=f'{coinpair["coinpair"]}: Actuele prijs ({actualPrice}) zit in de FVG zone ({coinpair["triggerPrice"]})! Kopen, kopen, kopen!')
            stoploss = float(coinpair['triggerPrice']) * 0.99
            take_profit = float(coinpair['triggerPrice']) * 1.01
            connection.openTrade(coinpair['type'], coinpair['coinpair'], coinpair['triggerPrice'], stoploss, take_profit)
            trades.remove(coinpair)

        elif action == 'sell_profit':
            await context.bot.send_message(chat_id=context.job.chat_id, text=f'{coinpair["coinpair"]}: Actuele prijs ({actualPrice}) zit 1% boven de inkoopprijs! Verkopen met winst!')
            connection.closeTrade(coinpair['type'], coinpair['coinpair'], actualPrice)
            trades.remove(coinpair)

        elif action == 'sell_loss':
            await context.bot.send_message(chat_id=context.job.chat_id, text=f'{coinpair["coinpair"]}: Actuele prijs ({actualPrice}) zit 1% onder de inkoopprijs! Verkopen met verlies!')
            connection.closeTrade(coinpair['type'], coinpair['coinpair'], actualPrice)
            trades.remove(coinpair)