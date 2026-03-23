import config.keys as keys
import config.config as config
import functions.generateSig as generateSig
import time
import requests

import mexc_sdk

# Initialiseert de HTTP connectie
spot = mexc_sdk.Spot(api_key=keys.API_KEY_MEXC, api_secret=keys.API_SECRET_MEXC)

# Geeft muntparen terug welke een hoger volume hebben dan ingesteld
def getCoinPairsOnVolume():
    tickers = spot.ticker24hr()
    coinpairs = []

    for ticker in tickers:
        if ticker['symbol'][-len(config.baseCoin):] == config.baseCoin and float(ticker['quoteVolume']) > config.baseVolume:
            coinpairs.append(
                {'symbol': ticker['symbol'], 'lastPrice': ticker['lastPrice'], 'turnover24h': ticker['quoteVolume']})

    return coinpairs

# Geeft de hoogste, laagste en sluitprijs van een muntpaar terug
def getCoinPairsPrices(coinpair, startTime = None, endTime = None):
    prices = []

    params = {
        'symbol': coinpair,
        'interval': str(config.interval) + 'm',
        'limit': 200,
        'startTime': startTime,
        'endTime': endTime,
        'timestamp': int(time.time() * 1000)
    }

    params = generateSig.generateSignature(params)

    klines = requests.get('https://api.mexc.com/api/v3/klines', params=params)

    for kline in klines.json():
        # dateFromTimestamp = datetime.fromtimestamp(kline[0] / 1e3)
        prices.append(
                {'timestamp': int(kline[0]), 'openPrice': float(kline[1]), 'highPrice': float(kline[2]), 'lowPrice': float(kline[3]), 'closePrice': float(kline[4])})

    klines.close()

    return prices