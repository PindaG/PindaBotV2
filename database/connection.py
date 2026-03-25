from datetime import datetime
import sqlite3

def dict_factory(cursor, row):
    fields = [x[0] for x in cursor.description]
    return {key: value for key, value in zip(fields,row)}

def openTrade(type, coinpair, entry_price, stoploss, take_profit):
    connection = sqlite3.connect(r'.\database\PindaDatabase.db')
    connection.row_factory = dict_factory

    cursor = connection.cursor()

    vals = ({'type': type, 'entry_time': datetime.now().isoformat(), 'symbol': coinpair, 'entry_price': entry_price, 'stoploss': stoploss, 'tp1': take_profit})
    sql = "insert into open_trades(symbol, type, entry_time, entry_price, tp1, stoploss) values(:symbol, :type, :entry_time, :entry_price, :tp1, :stoploss)"

    cursor.execute(sql, vals)

    connection.commit()
    connection.close()

def closeTrade(type, coinpair, close_price):
    connection = sqlite3.connect(r'.\database\PindaDatabase.db')
    connection.row_factory = dict_factory

    cursor = connection.cursor()
    cursor.execute(f'select entry_time, entry_price from open_trades where symbol="{coinpair}"')

    row = cursor.fetchone()
    profit_loss = ((close_price - row['entry_price']) / row['entry_price'])*100

    vals = ({'type': type, 'entry_time': row['entry_time'], 'close_time': datetime.now().isoformat(), 'symbol': coinpair, 'entry_price': row['entry_price'], 'close_price': close_price, 'profit_loss': profit_loss})
    sql = "insert into closed_trades(symbol, type, entry_time, close_time, entry_price, close_price, profit_loss) values(:symbol, :type, :entry_time, :close_time, :entry_price, :close_price, :profit_loss)"

    cursor.execute(sql, vals)
    cursor.execute(f'delete from open_trades where symbol="{coinpair}"')

    connection.commit()
    connection.close()

def getTrades(query):
    connection = sqlite3.connect(r'.\database\PindaDatabase.db')
    connection.row_factory = dict_factory

    cursor = connection.cursor()
    cursor.execute(query)
    trades = cursor.fetchall()

    connection.close()
    return trades