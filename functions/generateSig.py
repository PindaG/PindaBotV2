import config.keys as keys
import hmac
import hashlib

api_key = keys.API_KEY_MEXC
secret_key = keys.API_SECRET_MEXC

def generateSignature(params):
    # Sorteer parameters en maak query string
    query_string = '&'.join(f"{key}={params[key]}" for key in sorted(params))

    # Genereer signature
    signature = hmac.new(secret_key.encode(), query_string.encode(), hashlib.sha256).hexdigest()

    # Voeg signature toe aan meegegeven params
    params['signature'] = signature

    return params