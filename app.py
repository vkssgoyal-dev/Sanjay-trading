from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
import hmac
import hashlib
import base64
import time
import struct
import json

app = Flask(__name__)
CORS(app, origins="*")

def generate_totp(secret):
    secret = secret.upper()
    alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
    bits = ''
    for char in secret:
        val = alphabet.find(char)
        if val < 0: continue
        bits += format(val, '05b')
    
    byte_arr = []
    for i in range(0, len(bits) - 7, 8):
        byte_arr.append(int(bits[i:i+8], 2))
    
    counter = int(time.time()) // 30
    counter_bytes = counter.to_bytes(8, 'big')
    
    mac = hmac.new(bytes(byte_arr), counter_bytes, hashlib.sha1).digest()
    offset = mac[-1] & 0x0f
    code = ((mac[offset] & 0x7f) << 24 |
            (mac[offset+1] & 0xff) << 16 |
            (mac[offset+2] & 0xff) << 8 |
            (mac[offset+3] & 0xff)) % 1000000
    return str(code).zfill(6)

@app.route('/')
def home():
    return jsonify({"status": "Sanjay Trading Backend Running!", "version": "1.0"})

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    client_id = data.get('clientcode')
    password = data.get('password')
    api_key = data.get('apikey')
    totp_secret = data.get('totpsecret')
    
    totp = generate_totp(totp_secret)
    
    url = "https://apiconnect.angelone.in/rest/auth/angelbroking/user/v1/loginByPassword"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-UserType": "USER",
        "X-SourceID": "WEB",
        "X-ClientLocalIP": "192.168.1.1",
        "X-ClientPublicIP": "106.193.147.98",
        "X-MACAddress": "fe80::1",
        "X-PrivateKey": api_key
    }
    payload = {
        "clientcode": client_id,
        "password": password,
        "totp": totp
    }
    
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 500

@app.route('/quote', methods=['POST'])
def get_quote():
    data = request.json
    jwt_token = data.get('token')
    api_key = data.get('apikey')
    symbols = data.get('symbols', [])
    
    url = "https://apiconnect.angelone.in/rest/secure/angelbroking/market/v1/quote/"
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-UserType": "USER",
        "X-SourceID": "WEB",
        "X-ClientLocalIP": "192.168.1.1",
        "X-ClientPublicIP": "106.193.147.98",
        "X-MACAddress": "fe80::1",
        "X-PrivateKey": api_key
    }
    
    try:
        resp = requests.post(url, headers=headers, json=symbols, timeout=10)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 500

@app.route('/positions', methods=['POST'])
def get_positions():
    data = request.json
    jwt_token = data.get('token')
    api_key = data.get('apikey')
    
    url = "https://apiconnect.angelone.in/rest/secure/angelbroking/order/v1/getPosition"
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-UserType": "USER",
        "X-SourceID": "WEB",
        "X-PrivateKey": api_key
    }
    
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 500

@app.route('/search', methods=['POST'])
def search_stock():
    data = request.json
    jwt_token = data.get('token')
    api_key = data.get('apikey')
    query = data.get('query', '')
    
    url = "https://apiconnect.angelone.in/rest/secure/angelbroking/order/v1/searchscrip"
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-UserType": "USER",
        "X-SourceID": "WEB",
        "X-PrivateKey": api_key
    }
    
    payload = {"exchange": "NSE", "searchscrip": query}
    
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 500

@app.route('/candle', methods=['POST'])  
def get_candle():
    data = request.json
    jwt_token = data.get('token')
    api_key = data.get('apikey')
    
    url = "https://apiconnect.angelone.in/rest/secure/angelbroking/historical/v1/getCandleData"
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-UserType": "USER",
        "X-SourceID": "WEB",
        "X-PrivateKey": api_key
    }
    
    try:
        resp = requests.post(url, headers=headers, json=data.get('params'), timeout=10)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)

@app.route('/nse-price', methods=['POST'])
def get_nse_price():
    data = request.json
    symbols = data.get('symbols', [])
    results = {}
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept': '*/*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.nseindia.com/',
    }
    
    session = requests.Session()
    
    try:
        # Get NSE cookies first
        session.get('https://www.nseindia.com', headers=headers, timeout=5)
        
        for symbol in symbols[:10]:  # Max 10 at a time
            try:
                url = f'https://www.nseindia.com/api/quote-equity?symbol={symbol}'
                resp = session.get(url, headers=headers, timeout=5)
                d = resp.json()
                
                price_data = d.get('priceInfo', {})
                ltp = price_data.get('lastPrice', 0)
                prev = price_data.get('previousClose', 0)
                chg = ltp - prev if prev else 0
                pct = (chg / prev * 100) if prev else 0
                
                results[symbol] = {
                    'symbol': symbol,
                    'ltp': ltp,
                    'change': round(chg, 2),
                    'pct': round(pct, 2),
                    'high': price_data.get('intraDayHighLow', {}).get('max', 0),
                    'low': price_data.get('intraDayHighLow', {}).get('min', 0),
                    'volume': d.get('marketDeptOrderBook', {}).get('tradeInfo', {}).get('totalTradedVolume', 0),
                    'open': price_data.get('open', 0),
                }
            except Exception as e:
                results[symbol] = {'symbol': symbol, 'ltp': 0, 'error': str(e)}
    except Exception as e:
        return jsonify({'status': False, 'message': str(e)}), 500
    
    return jsonify({'status': True, 'data': results})


@app.route('/nse-gainers', methods=['GET'])
def get_nse_gainers():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept': '*/*',
        'Referer': 'https://www.nseindia.com/',
    }
    session = requests.Session()
    try:
        session.get('https://www.nseindia.com', headers=headers, timeout=5)
        resp = session.get('https://www.nseindia.com/api/live-analysis-variations?index=gainers', 
                          headers=headers, timeout=5)
        data = resp.json()
        return jsonify({'status': True, 'data': data})
    except Exception as e:
        return jsonify({'status': False, 'message': str(e)}), 500
