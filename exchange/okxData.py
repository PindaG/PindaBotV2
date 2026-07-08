import config.config as config

import requests

BASE_URL = 'https://www.okx.com'


# Zet het ingestelde minuten-interval om naar een OKX 'bar' waarde
def _intervalToBar(minutes):
    if minutes >= 60 and minutes % 60 == 0:
        return f'{minutes // 60}H'
    return f'{minutes}m'


# Geeft muntparen terug welke een hoger 24u quote-volume hebben dan ingesteld
def getCoinPairsOnVolume():
    resp = requests.get(f'{BASE_URL}/api/v5/market/tickers', params={'instType': 'SPOT'})
    tickers = resp.json().get('data', [])
    resp.close()

    coinpairs = []

    for ticker in tickers:
        # OKX instId ziet er uit als 'BTC-USDT'; filter op de basismunt (quote)
        if ticker['instId'].endswith(f'-{config.baseCoin}') and float(ticker['volCcy24h']) > config.baseVolume:
            coinpairs.append(
                {'symbol': ticker['instId'], 'lastPrice': ticker['last'], 'turnover24h': ticker['volCcy24h']})

    return coinpairs


# Geeft de laatst bekende prijs van een muntpaar terug
def getPrice(coinpair):
    resp = requests.get(f'{BASE_URL}/api/v5/market/ticker', params={'instId': coinpair})
    data = resp.json().get('data', [])
    resp.close()

    return float(data[0]['last'])


# Geeft de hoogste, laagste en sluitprijs van een muntpaar terug
def getCoinPairsPrices(coinpair, startTime=None, endTime=None):
    prices = []

    params = {
        'instId': coinpair,
        'bar': _intervalToBar(config.interval),
        'limit': 200,
    }

    if endTime is not None:
        params['after'] = endTime
    if startTime is not None:
        params['before'] = startTime

    resp = requests.get(f'{BASE_URL}/api/v5/market/candles', params=params)
    # OKX geeft candles nieuw -> oud terug; draai om zodat oud -> nieuw (zoals MEXC)
    candles = list(reversed(resp.json().get('data', [])))
    resp.close()

    for kline in candles:
        # kline = [ts, open, high, low, close, vol, volCcy, volCcyQuote, confirm]
        prices.append(
            {'timestamp': int(kline[0]), 'openPrice': float(kline[1]), 'highPrice': float(kline[2]), 'lowPrice': float(kline[3]), 'closePrice': float(kline[4])})

    return prices


# Geeft de markttrend van een muntpaar terug over de afgelopen 24 uur op basis van swing highs/lows
def getMarketTrend(coinpair):
    tickerResp = requests.get(f'{BASE_URL}/api/v5/market/ticker', params={'instId': coinpair})
    ticker = tickerResp.json()['data'][0]
    tickerResp.close()

    # Haal 5m kaarsen op van de afgelopen 24 uur (288 kaarsen)
    candleResp = requests.get(f'{BASE_URL}/api/v5/market/candles', params={
        'instId': coinpair,
        'bar': '5m',
        'limit': 288,
    })
    rawCandles = list(reversed(candleResp.json().get('data', [])))
    candleResp.close()

    candles = [
        {
            'timestamp': int(k[0]),
            'openPrice': float(k[1]),
            'highPrice': float(k[2]),
            'lowPrice': float(k[3]),
            'closePrice': float(k[4]),
        }
        for k in rawCandles
    ]

    highs = [c['highPrice'] for c in candles]
    lows = [c['lowPrice'] for c in candles]

    # Aantal kaarsen aan elke kant dat lager/hoger moet zijn om als
    # significante swing te tellen. Hoger = alleen de grotere toppen/bodems.
    swing_window = 5

    # Swing high: hoogste kaars binnen swing_window aan beide kanten
    swing_highs = [
        {'index': i, 'price': highs[i]}
        for i in range(swing_window, len(highs) - swing_window)
        if all(highs[i] > highs[i - j] for j in range(1, swing_window + 1))
        and all(highs[i] > highs[i + j] for j in range(1, swing_window + 1))
    ]

    # Swing low: laagste kaars binnen swing_window aan beide kanten
    swing_lows = [
        {'index': i, 'price': lows[i]}
        for i in range(swing_window, len(lows) - swing_window)
        if all(lows[i] < lows[i - j] for j in range(1, swing_window + 1))
        and all(lows[i] < lows[i + j] for j in range(1, swing_window + 1))
    ]

    # Bepaal trend op basis van opeenvolgende swing highs en lows
    higher_highs = all(swing_highs[i]['price'] > swing_highs[i - 1]['price'] for i in range(1, len(swing_highs))) if len(swing_highs) >= 2 else None
    higher_lows = all(swing_lows[i]['price'] > swing_lows[i - 1]['price'] for i in range(1, len(swing_lows))) if len(swing_lows) >= 2 else None
    lower_highs = all(swing_highs[i]['price'] < swing_highs[i - 1]['price'] for i in range(1, len(swing_highs))) if len(swing_highs) >= 2 else None
    lower_lows = all(swing_lows[i]['price'] < swing_lows[i - 1]['price'] for i in range(1, len(swing_lows))) if len(swing_lows) >= 2 else None

    if higher_highs and higher_lows:
        trend = 'STRONG_UPTREND'
    elif higher_highs or higher_lows:
        trend = 'WEAK_UPTREND'
    elif lower_highs and lower_lows:
        trend = 'STRONG_DOWNTREND'
    elif lower_highs or lower_lows:
        trend = 'WEAK_DOWNTREND'
    else:
        trend = 'SIDEWAYS'

    last_price = float(ticker['last'])
    open_24h = float(ticker['open24h'])
    high_24h = float(ticker['high24h'])
    low_24h = float(ticker['low24h'])
    # OKX levert geen kant-en-klaar percentage; bereken t.o.v. open van 24u geleden
    price_change_pct = ((last_price - open_24h) / open_24h * 100) if open_24h > 0 else 0.0
    price_range = high_24h - low_24h
    price_position = round(((last_price - low_24h) / price_range * 100), 1) if price_range > 0 else 50.0

    return {
        'coinpair': coinpair,
        'trend': trend,
        'higherHighs': higher_highs,
        'higherLows': higher_lows,
        'lowerHighs': lower_highs,
        'lowerLows': lower_lows,
        'swingHighs': [s['price'] for s in swing_highs],
        'swingLows': [s['price'] for s in swing_lows],
        'priceChangePct24h': price_change_pct,
        'lastPrice': last_price,
        'high24h': high_24h,
        'low24h': low_24h,
        'pricePosition': price_position,  # % van low naar high waar prijs nu staat
        'quoteVolume24h': float(ticker['volCcy24h']),
    }


# Berekent de beste risk/reward-ratio voor een long-instap op basis van de
# swing highs/lows van de afgelopen 24 uur. De stop wordt gelegd onder de
# dichtstbijzijnde support (swing low onder de prijs); vervolgens wordt elke
# resistance (swing low boven de prijs) als target getoetst en de hoogste
# haalbare reward/risk teruggegeven.
def calculateRiskReward(coinpair):
    tickerResp = requests.get(f'{BASE_URL}/api/v5/market/ticker', params={'instId': coinpair})
    ticker = tickerResp.json()['data'][0]
    tickerResp.close()

    # 5m kaarsen van de afgelopen 24 uur (288 kaarsen)
    candleResp = requests.get(f'{BASE_URL}/api/v5/market/candles', params={
        'instId': coinpair,
        'bar': '5m',
        'limit': 288,
    })
    rawCandles = list(reversed(candleResp.json().get('data', [])))
    candleResp.close()

    highs = [float(k[2]) for k in rawCandles]
    lows = [float(k[3]) for k in rawCandles]

    swing_window = 5

    swing_highs = [
        highs[i]
        for i in range(swing_window, len(highs) - swing_window)
        if all(highs[i] > highs[i - j] for j in range(1, swing_window + 1))
        and all(highs[i] > highs[i + j] for j in range(1, swing_window + 1))
    ]
    swing_lows = [
        lows[i]
        for i in range(swing_window, len(lows) - swing_window)
        if all(lows[i] < lows[i - j] for j in range(1, swing_window + 1))
        and all(lows[i] < lows[i + j] for j in range(1, swing_window + 1))
    ]

    entry = float(ticker['last'])

    # Support = dichtstbijzijnde swing low onder de instap -> stop-loss.
    supports = [p for p in swing_lows if p < entry]
    # Resistance = swing highs boven de instap -> mogelijke targets.
    resistances = sorted(p for p in swing_highs if p > entry)

    # Geen bruikbare structuur: geen geldige R/R te bepalen.
    if not supports or not resistances:
        return {
            'coinpair': coinpair,
            'entry': entry,
            'stop': None,
            'target': None,
            'riskRewardRatio': None,
            'riskPct': None,
            'rewardPct': None,
            'supports': supports,
            'resistances': resistances,
        }

    stop = max(supports)  # dichtstbijzijnde support onder de prijs
    risk = entry - stop

    # Toets elke resistance als target en kies de hoogste reward/risk.
    best = max(
        ((target, (target - entry) / risk) for target in resistances),
        key=lambda t: t[1],
    )
    target, ratio = best

    return {
        'coinpair': coinpair,
        'entry': entry,
        'stop': stop,
        'target': target,
        'riskRewardRatio': round(ratio, 2),
        'riskPct': round((risk / entry) * 100, 2),
        'rewardPct': round(((target - entry) / entry) * 100, 2),
        'supports': supports,
        'resistances': resistances,
    }
