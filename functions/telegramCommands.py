from database import connection
import functions.signals as signals
from config import config, keys
import functions.otherFunctions as otherFunctions

import datetime
import locale
import telegram
from telegram import Update
from telegram.ext import ContextTypes
from main import SETVOLUME, SETCOIN, SETINTERVAL, END

import mexc_sdk

# Initialiseert de HTTP connectie
spot = mexc_sdk.Spot(api_key=keys.API_KEY_MEXC,
                     api_secret=keys.API_SECRET_MEXC)

locale.setlocale(locale.LC_ALL, 'nl_NL.UTF-8')

# Welkomstbericht en start de Fair Value Gap strategie


async def startFVG(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="✋🏽 <b>Welkom bij de PindaScanner!</b>\n\nDe scanner zal elke 5de minuut kijken of er een goed instapmoment is!\n\nHappy Trading!", parse_mode=telegram.constants.ParseMode.HTML)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f'<b>Instellingen van de scanner</b>\n\n<b>Basismunt:</b> {config.baseCoin}\n<b>Volume hoger dan:</b> {config.baseVolume:n} USDT\n<b>Interval:</b> {config.interval} minuten', parse_mode=telegram.constants.ParseMode.HTML)

    context.job_queue.run_once(
        signals.startFVGstrategy, when=0, name='FirstFVG', chat_id=update.effective_chat.id)
    context.job_queue.run_repeating(signals.startFVGstrategy, name='FVGstrategy', interval=datetime.timedelta(
        minutes=config.interval), first=otherFunctions.roundUpDateTime(datetime.datetime.now(datetime.timezone.utc)), chat_id=update.effective_chat.id)

    await context.bot.send_message(chat_id=update.effective_chat.id, text=f'De scanner zal beginnen met scannen om {otherFunctions.roundUpDateTime(datetime.datetime.now()).strftime("%H:%M")}')

# Welkomstbericht en start de 'We Gaan Het Meemaken' strategie


async def startWGHM(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="✋🏽 <b>Welkom bij de PindaScanner!</b>\n\nDe scanner zal elke 5de minuut kijken of er een goed instapmoment is!\n\nHappy Trading!", parse_mode=telegram.constants.ParseMode.HTML)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f'<b>Instellingen van de scanner</b>\n\n<b>Basismunt:</b> {config.baseCoin}\n<b>Volume hoger dan:</b> {config.baseVolume:n} USDT\n<b>Interval:</b> {config.interval} minuten', parse_mode=telegram.constants.ParseMode.HTML)

    context.job_queue.run_once(signals.startWGHMstrategy, when=0,
                               name='FirstWGHM', chat_id=update.effective_chat.id)
    context.job_queue.run_repeating(signals.startWGHMstrategy, name='WGHMstrategy', interval=datetime.timedelta(
        minutes=config.interval), first=otherFunctions.roundUpDateTime(datetime.datetime.now(datetime.timezone.utc)), chat_id=update.effective_chat.id)

    await context.bot.send_message(chat_id=update.effective_chat.id, text=f'De scanner zal beginnen met scannen om {otherFunctions.roundUpDateTime(datetime.datetime.now()).strftime("%H:%M")}')

# Analyze for highs and lows


async def highslows(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f'Scannen van SOLUSDT voor highs and lows (elke {config.interval} minuten)')
    context.job_queue.run_once(
        signals.highsLows, when=0, name='FirstHighsLows', chat_id=update.effective_chat.id)
    context.job_queue.run_repeating(signals.highsLows, name='HighsLows', interval=datetime.timedelta(
        minutes=config.interval), first=otherFunctions.roundUpDateTime(datetime.datetime.now(datetime.timezone.utc)), chat_id=update.effective_chat.id)

# Verwijderd alle jobs uit de jobqueue


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for job in context.job_queue.jobs():
        job.schedule_removal()

    await context.bot.send_message(chat_id=update.effective_chat.id, text="🏁 Bedankt voor het gebruiken van de PindaScanner!\n\nTot de volgende keer!")
    print(f'Jobs left in jobqueue: {context.job_queue.jobs()}')

# Annuleert de update na het aanroepen van een functie om een instelling aan te passen (updateCoin, updateVolume, updateInterval)


async def cancelUpdate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await context.bot.send_message(chat_id=update.effective_chat.id, text="De handeling is geannuleerd, er zijn geen instellingen aangepast")
    return END

# Toont de config variabelen


async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f'De bot is als volgt ingesteld:\n\n<b>Basismunt: </b>{config.baseCoin}\n<b>Volume: </b>{config.baseVolume:n}\n<b>Interval: </b>{config.interval} minuten', parse_mode=telegram.constants.ParseMode.HTML)

# Samen met setVolume() zorgt deze voor het updaten van het volume waarmee gescant wordt


async def updateVolume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Het huidige volume is ingesteld op {config.baseVolume:n}.\nStel nu het nieuwe volume in door een getal te typen.")
    return SETVOLUME


async def setVolume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config.baseVolume = int(update.message.text)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Het nieuwe volume is ingesteld op {config.baseVolume:n}.")
    return END

# Samen met setCoin() zorgt deze voor het updaten van de basismunt waarmee gescant wordt


async def updateCoin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"de huidige basismunt is ingesteld op {config.baseCoin}.\nStel nu de nieuwe basismunt in door de afkorting te typen (bijvoorbeeld BTC)")
    return SETCOIN


async def setCoin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config.baseCoin = update.message.text
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"De nieuwe basismunt is ingesteld op {config.baseCoin}.")
    return END

# Samen met setInterval() zorgt deze voor het updaten van het interval waarmee gescant wordt


async def updateInterval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Het huidige interval is ingesteld op {config.interval:n}.\nStel nu het nieuwe interval in door een getal te typen.")
    return SETINTERVAL


async def setInterval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config.interval = int(update.message.text)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Het nieuwe interval is ingesteld op {config.interval:n}.")
    return END


# async def shouldIBuy(context: ContextTypes.DEFAULT_TYPE):
#     coinpair = context.job.data
#     actualPrice = float(spot.ticker_price(coinpair['coinpair'])['price'])
#     print(coinpair['coinpair'], actualPrice)
#     if (coinpair['type'] == 'LONG' and actualPrice < coinpair['triggerPrice']):
#         await context.bot.send_message(chat_id=context.job.chat_id, text=f'{coinpair["coinpair"]}: Actuele prijs ({actualPrice}) zit in de FVG zone ({coinpair["triggerPrice"]})! Kopen, kopen, kopen!')
#         stoploss = float(coinpair['triggerPrice']) * 0.99
#         take_profit = float(coinpair['triggerPrice']) * 1.01
#         connection.openTrade(coinpair['type'], coinpair['coinpair'],
#                              coinpair['triggerPrice'], stoploss, take_profit)
#         check_price_jobs = context.job_queue.get_jobs_by_name(
#             f'checkPrice{coinpair["coinpair"]}{coinpair["type"]}')
#         for job in check_price_jobs:
#             job.schedule_removal()

#         context.job_queue.run_repeating(
#             shouldISell, name=f'Sell{coinpair["coinpair"]}{coinpair["type"]}', interval=10, first=1, chat_id=context.job.chat_id, data=coinpair)


# async def shouldISell(context: ContextTypes.DEFAULT_TYPE):
#     coinpair = context.job.data
#     actualPrice = float(spot.ticker_price(coinpair['coinpair'])['price'])
#     print(coinpair['coinpair'], actualPrice)

#     tppl = connection.getTrades(
#         f'SELECT tp1, stoploss FROM open_trades WHERE symbol="{coinpair["coinpair"]}"')

#     if (coinpair['type'] == 'LONG' and actualPrice > tppl[0]['tp1']):
#         message = f'{coinpair["coinpair"]}: Actuele prijs ({actualPrice}) zit 1% boven de inkoopprijs! Verkopen met winst!'
#         await context.bot.send_message(
#             chat_id=context.job.chat_id,
#             text=message
#         )

#         connection.closeTrade(
#             coinpair['type'], coinpair['coinpair'], actualPrice)

#         sell_jobs = context.job_queue.get_jobs_by_name(
#             f'Sell{coinpair["coinpair"]}{coinpair["type"]}')
#         for job in sell_jobs:
#             job.schedule_removal()
#     elif (coinpair['type'] == 'LONG' and actualPrice < tppl[0]['stoploss']):

#         message = f'{coinpair["coinpair"]}: Actuele prijs ({actualPrice}) zit 1% onder de inkoopprijs! Verkopen met verlies!'
#         await context.bot.send_message(
#             chat_id=context.job.chat_id,
#             text=message
#         )

#         connection.closeTrade(
#             coinpair['type'], coinpair['coinpair'], actualPrice)

#         sell_jobs = context.job_queue.get_jobs_by_name(
#             f'Sell{coinpair["coinpair"]}{coinpair["type"]}')
#         for job in sell_jobs:
#             job.schedule_removal()


async def openTrades(update: Update, context: ContextTypes.DEFAULT_TYPE):
    trades = connection.getTrades("SELECT * FROM open_trades")

    if not trades:
        await context.bot.send_message(chat_id=update.effective_chat.id, text="Er zijn geen open trades op dit moment.")
        return

    message = '<b>📊 Open Trades</b>\n\n'
    for trade in trades:
        message += (
            f'<b>{trade["symbol"]}</b> | {trade["type"]}\n'
            f'📅 Starttijd: {trade["entry_time"]}\n'
            f'💰 Instapprijs: {trade["entry_price"]}\n'
            f'🛑 Stoploss: {trade["stoploss"]}\n'
            f'✅ Take Profit: {trade["tp1"]}\n\n'
        )

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message,
        parse_mode=telegram.constants.ParseMode.HTML
    )


async def closedTrades(update: Update, context: ContextTypes.DEFAULT_TYPE):
    trades = connection.getTrades("SELECT * FROM closed_trades")

    if not trades:
        await context.bot.send_message(chat_id=update.effective_chat.id, text="Er zijn geen gesloten trades op dit moment.")
        return

    total_trades = len(trades)
    trades_in_profit = sum(1 for t in trades if t["profit_loss"] > 0)
    trades_in_loss = sum(1 for t in trades if t["profit_loss"] < 0)
    total_pnl = sum(t["profit_loss"] for t in trades)

    pnl_emoji = '📈' if total_pnl >= 0 else '📉'

    message = (
        f'<b>📊 Gesloten Trades</b>\n\n'
        f'🔢 <b>Totaal aantal trades:</b> {total_trades}\n'
        f'✅ <b>Winst trades:</b> {trades_in_profit}\n'
        f'❌ <b>Verlies trades:</b> {trades_in_loss}\n'
        f'{pnl_emoji} <b>Totale winst/verlies:</b> {total_pnl:.2f}%'
    )

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message,
        parse_mode=telegram.constants.ParseMode.HTML
    )
