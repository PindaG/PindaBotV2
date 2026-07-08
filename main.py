import logging
import config.keys as keys
import functions.telegramCommands as telegramCommands

from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ConversationHandler, filters

# Loggen van eventuele fouten en waarschuwingen
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.WARNING
)

SETVOLUME, SETCOIN, SETINTERVAL, SETCOINTREND, SETCOINRR = range(5)
END = ConversationHandler.END

def main():
    # Maak de applicatie aan met de telegram bot token
    application = ApplicationBuilder().token(keys.TELEGRAM_KEY).build()

    # De conversation handler om het volume te veranderen
    updateVolume = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r'^updateVolume$'), telegramCommands.updateVolume)],
        states={
            SETVOLUME: [MessageHandler(filters.Regex(r'^\d+$'), telegramCommands.setVolume)],
        },
        fallbacks=[MessageHandler(filters.Regex(r'^annuleren$'), telegramCommands.cancelUpdate)],
    )

    # De conversation handler om de basismunt te veranderen
    updateCoin = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r'^updateCoin$'), telegramCommands.updateCoin)],
        states={
            SETCOIN: [MessageHandler(filters.TEXT & filters.Regex(r'^(?!annuleren$)'), telegramCommands.setCoin)],
        },
        fallbacks=[MessageHandler(filters.Regex(r'^annuleren$'), telegramCommands.cancelUpdate)],
    )

    # De conversation handler om de basismunt te veranderen
    updateInterval = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r'^updateInterval$'), telegramCommands.updateInterval)],
        states={
            SETINTERVAL: [MessageHandler(filters.TEXT & filters.Regex(r'^(?!annuleren$)'), telegramCommands.setInterval)],
        },
        fallbacks=[MessageHandler(filters.Regex(r'^annuleren$'), telegramCommands.cancelUpdate)],
    )

    # De conversation handler om de markttrend op te vragen
    marketTrend = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r'^markettrend$'), telegramCommands.marketTrend)],
        states={
            SETCOINTREND: [MessageHandler(filters.TEXT & filters.Regex(r'^(?!annuleren$)'), telegramCommands.setMarketTrend)],
        },
        fallbacks=[MessageHandler(filters.Regex(r'^annuleren$'), telegramCommands.cancelUpdate)],
    )

    # De conversation handler om de risk/reward-ratio op te vragen
    riskReward = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(r'^riskreward$'), telegramCommands.riskReward)],
        states={
            SETCOINRR: [MessageHandler(filters.TEXT & filters.Regex(r'^(?!annuleren$)'), telegramCommands.setRiskReward)],
        },
        fallbacks=[MessageHandler(filters.Regex(r'^annuleren$'), telegramCommands.cancelUpdate)],
    )

    # Specifieke teksten beschikbaar maken om acties uit te voeren
    application.add_handler(MessageHandler(filters.Regex(r'^startWGHM$'), telegramCommands.startWGHM))
    application.add_handler(MessageHandler(filters.Regex(r'^startFVG$'), telegramCommands.startFVG))
    application.add_handler(MessageHandler(filters.Regex(r'^stop$'), telegramCommands.stop))
    application.add_handler(MessageHandler(filters.Regex(r'^settings$'), telegramCommands.settings))
    application.add_handler(MessageHandler(filters.Regex(r'^highslows$'), telegramCommands.highslows))
    application.add_handler(MessageHandler(filters.Regex(r'^opentrades$'), telegramCommands.openTrades))
    application.add_handler(MessageHandler(filters.Regex(r'^closedtrades$'), telegramCommands.closedTrades))

    # Conversations handlers toevoegen zodat deze beschikbaar zijn in telegram
    application.add_handler(updateVolume)
    application.add_handler(updateCoin)
    application.add_handler(updateInterval)
    application.add_handler(marketTrend)
    application.add_handler(riskReward)

    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()