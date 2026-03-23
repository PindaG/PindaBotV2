import numpy as np
import talib

# Geeft de waarden terug van de Stochastics slowk en slowd
def calculateStochastic(highPrices, lowPrices, closePrices):
    slowk, slowd = talib.STOCH(highPrices, lowPrices, closePrices, fastk_period=14,
                               slowk_period=1, slowk_matype=0, slowd_period=3, slowd_matype=0)

    return slowk, slowd

# Geeft de RSI waarden terug
def calculateRSI(closePrices):
    real = talib.RSI(closePrices, timeperiod=14)

    return real

# Geeft Highs and Lows terug
def calculateHighsLows(coinPrices):
    highPrices = [(d['timestamp'], d['highPrice']) for d in coinPrices]
    high = []
    dominantHigh = []

    lowPrices = [(d['timestamp'], d['lowPrice']) for d in coinPrices]
    low = []
    dominantLow = []

    for i in range(3, len(highPrices) - 2):
        isHigh = all(highPrices[i][1] >= highPrices[i - j][1] for j in range(1, 3)) and all(highPrices[i][1] >= highPrices[i + j][1] for j in range(1, 3))
        if isHigh: high.append(highPrices[i])

    for i in range(1, len(high) - 1):
        if (high[i][1] >= high[i - 1][1] and high[i][1] >= high[i + 1][1]):
            dominantHigh.append(high[i])

    for i in range(3, len(lowPrices) - 2):
        isLow = all(lowPrices[i][1] <= lowPrices[i - j][1] for j in range(1, 3)) and all(lowPrices[i][1] <= lowPrices[i + j][1] for j in range(1, 3))
        if isLow: low.append(lowPrices[i])         

    for i in range(1, len(low) - 1):
        if (low[i][1] < low[i - 1][1] and low[i][1] < low[i + 1][1]):
            dominantLow.append(low[i])

    return dominantHigh, dominantLow
