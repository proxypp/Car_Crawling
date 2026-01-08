# from googletrans import Translator
#
# # 번역기 객체 생성
# translator = Translator()
#
# # 번역할 한글 문장
# korean_text = "기아 더 뉴 쏘렌토 디젤 2.0 2WD 노블레스."
#
# # 번역 실행
# # src='ko'는 원본 언어가 한국어임을 명시 (생략 가능, 자동 감지됨)
# # dest='en'은 목적 언어가 영어임을 명시
# translation = translator.translate(korean_text, src='ko', dest='en')
#
# # 결과 출력
# print(f"원본: {korean_text}")
# print(f"번역: {translation.text}")
# print(f"소스 언어: {translation.src}")
# print(f"목적 언어: {translation.dest}")
#
# text = "9999 (계약중)"
# print('계약중' in text)  # True
# text2 = ['9999', 'text', '계약중', 'end']
# for row in text2:
#     if '계약중' in row or '계약 중' in row or '9999' in row:
#         print("넘어감")
#         continue
#     print("들어감")
#

import requests


def get_exchange_rate():
    # 무료 API 예시 (조금 지연될 수 있음)
    url = "https://open.er-api.com/v6/latest/JPY"
    response = requests.get(url).json()

    if response["result"] == "success":
        rate_to_krw = response["rates"]["KRW"]
        return rate_to_krw
    return None
Price = ""
rate = get_exchange_rate()

if rate:
    # 소수점 둘째자리까지 출력
    print(f"현재 엔화 환율: {rate:.2f}원")

    # 만원 당 엔화 계산 시에도 소수점 적용
    krw_amount = "5387"
    krw_amount = int(krw_amount)
    jpy_amount = round(float((krw_amount / rate) + 20), 2)
    Price = jpy_amount
    print(Price)
else:
    print("환율 정보를 가져오지 못했습니다.")