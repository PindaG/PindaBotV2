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
    sql = "insert into open_trades(symbol, type, entry_time, entry_price, tp1, stoploss, quantity, equity) values(:symbol, :type, :entry_time, :entry_price, :tp1, :stoploss, :quantity, :equity)"

    cursor.execute(sql, vals)

    connection.commit()
    connection.close()