import requests
import time, random

BATCH_SIZE = 5
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "korea1_encar"
IS_TRANSLATE_READY = False

# 현재 환율 계산
def get_exchange_rate():
    global CURRENT_EXCHANGE_RATE, LAST_EXCHANGE_UPDATE

    # 1. 갱신 주기 설정 (예: 12시간 = 43200초)
    if CURRENT_EXCHANGE_RATE is not None and (time.time() - LAST_EXCHANGE_UPDATE < 43200):
        return CURRENT_EXCHANGE_RATE

    # 2. API 호출 시도 (USD 기준으로 변경)
    url = "https://open.er-api.com/v6/latest/USD"
    try:
        response = requests.get(url, timeout=5)
        data = response.json()

        if data["result"] == "success":
            rate = data["rates"]["KRW"]  # 1달러 = 약 1300원

            # 값 갱신
            CURRENT_EXCHANGE_RATE = rate
            LAST_EXCHANGE_UPDATE = time.time()
            return rate

    except Exception as e:
        print(f" 환율 조회 실패 (API 에러): {e}")

    # 3. 실패 시 안전장치 (Fallback)
    if CURRENT_EXCHANGE_RATE is not None:
        print("기존에 저장된 환율을 사용합니다.")
        return CURRENT_EXCHANGE_RATE
    else:
        return 0

rate = get_exchange_rate()

if rate:
    try:
        krw_amount = "790"
        krw_amount = int(krw_amount) * 10000
        usd_amount = int(krw_amount / rate) # 원 -> 달러

        print(str(usd_amount) + "달러 변환")

        if krw_amount <= 10000000:  # 1000만원 이하
            usd_amount += 300
        elif krw_amount <= 20000000:  # 1000만원 초과 ~ 2000만원 이하
            usd_amount += 200

        print(str(usd_amount) + "달러 변환")
        PRICE_USD = usd_amount
    except:
        print("환율 정보를 가져오지 못했습니다.")
        PRICE_USD = "Ask"
else:
    print("환율 정보를 가져오지 못했습니다.")
    PRICE_USD = "Ask"
