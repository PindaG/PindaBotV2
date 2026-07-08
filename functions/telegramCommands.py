from database import connection
import functions.signals as signals
from config import config
import functions.otherFunctions as otherFunctions
import exchange.okxData as okxData

import datetime
import locale
import telegram
from telegram import Update
from telegram.ext import ContextTypes
from main import SETVOLUME, SETCOIN, SETINTERVAL, SETCOINTREND, SETCOINRR, END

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


async def marketTrend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="Voor welk muntpaar wil je de markttrend zien? (bijvoorbeeld BTC-USDT)")
    return SETCOINTREND


async def setMarketTrend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    coinpair = update.message.text.upper()
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Markttrend ophalen voor {coinpair}...")

    try:
        trend = okxData.getMarketTrend(coinpair)

        trend_labels = {
            'STRONG_UPTREND': '🟢 Sterke opwaartse trend',
            'WEAK_UPTREND': '🟡 Zwakke opwaartse trend',
            'SIDEWAYS': '⬜ Zijwaartse markt',
            'WEAK_DOWNTREND': '🟠 Zwakke neerwaartse trend',
            'STRONG_DOWNTREND': '🔴 Sterke neerwaartse trend',
        }

        highs_str = ', '.join(str(h) for h in trend['swingHighs']) if trend['swingHighs'] else 'geen'
        lows_str = ', '.join(str(l) for l in trend['swingLows']) if trend['swingLows'] else 'geen'
        hh = '✅' if trend['higherHighs'] else ('❌' if trend['higherHighs'] is False else '➖')
        hl = '✅' if trend['higherLows'] else ('❌' if trend['higherLows'] is False else '➖')
        lh = '✅' if trend['lowerHighs'] else ('❌' if trend['lowerHighs'] is False else '➖')
        ll = '✅' if trend['lowerLows'] else ('❌' if trend['lowerLows'] is False else '➖')

        pct_emoji = '📈' if trend['priceChangePct24h'] >= 0 else '📉'

        message = (
            f'<b>📊 Markttrend: {coinpair}</b>\n\n'
            f'<b>Trend:</b> {trend_labels.get(trend["trend"], trend["trend"])}\n\n'
            f'<b>Swing structuur:</b>\n'
            f'  Higher Highs: {hh}\n'
            f'  Higher Lows: {hl}\n'
            f'  Lower Highs: {lh}\n'
            f'  Lower Lows: {ll}\n\n'
            f'<b>Swing Highs (24u):</b> {highs_str}\n'
            f'<b>Swing Lows (24u):</b> {lows_str}\n\n'
            f'<b>24u prijsverandering:</b> {pct_emoji} {trend["priceChangePct24h"]:.2f}%\n'
            f'<b>Laatste prijs:</b> {trend["lastPrice"]}\n'
            f'<b>24u High:</b> {trend["high24h"]}\n'
            f'<b>24u Low:</b> {trend["low24h"]}\n'
            f'<b>Positie in range:</b> {trend["pricePosition"]}%\n'
            f'<b>Volume (24u):</b> {trend["quoteVolume24h"]:,.0f} USDT'
        )

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=message,
            parse_mode=telegram.constants.ParseMode.HTML
        )
    except Exception as e:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Fout bij ophalen van markttrend voor {coinpair}: {e}")

    return END


async def riskReward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="Voor welk muntpaar wil je de risk/reward-ratio zien? (bijvoorbeeld BTC-USDT)")
    return SETCOINRR


async def setRiskReward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    coinpair = update.message.text.upper()
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Risk/reward berekenen voor {coinpair}...")

    try:
        rr = okxData.calculateRiskReward(coinpair)

        if rr['riskRewardRatio'] is None:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"Geen bruikbare swing-structuur (support/resistance) gevonden voor {coinpair} in de afgelopen 24u.",
            )
            return END

        rr_emoji = '🟢' if rr['riskRewardRatio'] >= 2 else ('🟡' if rr['riskRewardRatio'] >= 1 else '🔴')

        message = (
            f'<b>⚖️ Risk/Reward: {coinpair}</b>\n\n'
            f'<b>Instap:</b> {rr["entry"]}\n'
            f'<b>Stop-loss:</b> {rr["stop"]} (−{rr["riskPct"]}%)\n'
            f'<b>Target:</b> {rr["target"]} (+{rr["rewardPct"]}%)\n\n'
            f'<b>R/R-ratio:</b> {rr_emoji} {rr["riskRewardRatio"]} : 1'
        )

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=message,
            parse_mode=telegram.constants.ParseMode.HTML
        )
    except Exception as e:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Fout bij berekenen van risk/reward voor {coinpair}: {e}")

    return END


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
