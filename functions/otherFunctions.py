import datetime

import config.config as config


# Rond de tijd af zodat deze bij de volgende candle begint met scannen op het ingestelde interval
def roundUpDateTime(dt):
    delta_min = dt.minute % config.interval
    if (dt.minute - delta_min) >= (60 - config.interval):
        if (dt.hour == 23):
            hour = 0
            minute = 0
        else:
            hour = dt.hour + 1
            minute = 0
    else:
        hour = dt.hour
        minute = dt.minute - delta_min + config.interval

    return datetime.time(hour, minute, second=10)

# Zorgt ervoor dat de valide coinpairs gesorteerd in het juiste bericht zijn verwerkt
def setMessage(coinpairList, strategy):
    sortedList = sorted(coinpairList, key=lambda x: (x['type'], x['fairValueGap']), reverse=True)
    message = ''

    for item in sortedList:
        if strategy == 'WGHM':
            message += f'<a href="https://futures.mexc.com/nl-NL/exchange/{item["coinpair"][:-4:]}_{item["coinpair"][-4::]}">{item["coinpair"]}</a> | <b>Stoch:</b> {item["slowk"]:.2f}% / {item["slowd"]:.2f}% | <b>RSI:</b> {item["rsi"]:.2f}%\n'
        elif strategy == 'FVG':
            message += f'<a href="https://futures.mexc.com/nl-NL/exchange/{item["coinpair"][:-4:]}_{item["coinpair"][-4::]}">{item["coinpair"]}</a> | Type: {item["type"]} | Timestamp: {datetime.datetime.fromtimestamp(item["timestamp"] / 1e3)} |\n FVG candle: {item["fairValueGap"]:.2f}% | TriggerPrice: {item["triggerPrice"]} |\n Wachtend op koopmoment!\n\n'
            
    if message == '':
        message = 'Er zijn geen muntparen gevonden\n'

    return message