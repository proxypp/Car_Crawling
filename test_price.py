import argostranslate.package
import argostranslate.translate
import os
import time
import traceback
import pandas as pd
import glob
import pymysql
import datetime
import requests

PRICE_ADJUST_RULES = []
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0

def log_msg(msg):
    # 오류 발생시 저장
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{timestamp}] {msg}")

def dbconncet():
    conn = pymysql.connect(
        host='112.185.250.123',
        user='root',
        password='!@#$swit5678',
        port=3348,
        db='hub_one',
        charset='utf8',
        autocommit=True  # 자동 커밋 설정
    )
    return conn

def check_db_connection(conn):
    try:
        conn.ping(reconnect=True)
        return conn
    except Exception as e:
        log_msg(f"DB ping 실패, 재연결 시도: {e}")
        try:
            new_conn = dbconncet()
            if new_conn:
                log_msg("DB 재연결 성공")
                return new_conn
        except:
            pass
        return conn  # 실패해도 None 방지


def load_price_adjust_rules(conn):
    """TB_BASE_CODE PRICE_ENCAR 구간별 조정값 로드. [(상한, 조정값)] 오름차순"""
    rules = []
    try:
        conn = check_db_connection(conn)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT SUB_CODE, REF_NUM1 FROM TB_BASE_CODE "
                "WHERE MAIN_CODE = 'PRICE_ENCAR' ORDER BY CAST(SUB_CODE AS UNSIGNED) ASC"
            )
            for sub_code, ref in cur.fetchall():
                upper = float(sub_code)
                adjust = float(ref) if ref not in (None, "") else 0.0
                rules.append((upper, adjust))
        log_msg(f"가격 조정 규칙 로드: {rules}")
    except Exception as e:
        log_msg(f"가격 조정 규칙 로드 실패: {e}")
    return rules

def get_price_adjust(price_value, rules):
    """price_value(숫자)가 속한 구간의 조정값 반환"""
    if not rules:
        return 0.0
    for upper, adjust in rules:
        if price_value <= upper:
            return adjust
    return rules[-1][1]

def calc_price_usd(price_man, rate):
    """price_man: '만원' 제거된 문자열/숫자, rate: 환율(USD→KRW). 조정값 적용된 USD 반환"""
    if not rate:
        return "Ask"
    try:
        krw_amount = int(price_man) * 10000          # 만원 → 원
        usd_amount = round(krw_amount / rate)         # 원 → USD
        adjust = get_price_adjust(usd_amount, PRICE_ADJUST_RULES)  # USD 기준 구간 판정
        usd_amount += int(adjust)                     # 조정값 가산 (예: +500/+300/+200/0)
        return usd_amount
    except:
        return "Ask"

def get_exchange_rate():
    global CURRENT_EXCHANGE_RATE, LAST_EXCHANGE_UPDATE

    if CURRENT_EXCHANGE_RATE is not None and (time.time() - LAST_EXCHANGE_UPDATE < 86400):
        return CURRENT_EXCHANGE_RATE

    url = "https://open.er-api.com/v6/latest/USD"
    try:
        response = requests.get(url, timeout=5)
        data = response.json()

        if data["result"] == "success":
            rate = data["rates"]["KRW"]
            CURRENT_EXCHANGE_RATE = rate
            LAST_EXCHANGE_UPDATE = time.time()
            return rate

    except Exception as e:
        log_msg(f"환율 조회 실패 (API 에러): {e}")

    if CURRENT_EXCHANGE_RATE is not None:
        log_msg("기존에 저장된 환율을 사용합니다.")
        return CURRENT_EXCHANGE_RATE
    else:
        return 0

conn = dbconncet()
Price = "7100"
rate = get_exchange_rate()
print(rate)
if not PRICE_ADJUST_RULES:  # None → "비어 있으면"
    PRICE_ADJUST_RULES = load_price_adjust_rules(conn)
print(PRICE_ADJUST_RULES)
PRICE_USD = calc_price_usd(Price, rate)
print(PRICE_USD)