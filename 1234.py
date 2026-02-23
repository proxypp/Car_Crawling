# # from googletrans import Translator
# #
# # # 번역기 객체 생성
# # translator = Translator()
# #
# # # 번역할 한글 문장
# # korean_text = "기아 더 뉴 쏘렌토 디젤 2.0 2WD 노블레스."
# #
# # # 번역 실행
# # # src='ko'는 원본 언어가 한국어임을 명시 (생략 가능, 자동 감지됨)
# # # dest='en'은 목적 언어가 영어임을 명시
# # translation = translator.translate(korean_text, src='ko', dest='en')
# #
# # # 결과 출력
# # print(f"원본: {korean_text}")
# # print(f"번역: {translation.text}")
# # print(f"소스 언어: {translation.src}")
# # print(f"목적 언어: {translation.dest}")
# #
# # text = "9999 (계약중)"
# # print('계약중' in text)  # True
# # text2 = ['9999', 'text', '계약중', 'end']
# # for row in text2:
# #     if '계약중' in row or '계약 중' in row or '9999' in row:
# #         print("넘어감")
# #         continue
# #     print("들어감")
# #
#
# import requests
#
# #
# # # 현재 환율 계산
# # def get_exchange_rate():
# #     # 무료 API 예시 (조금 지연될 수 있음)
# #     url = "https://open.er-api.com/v6/latest/USD"
# #     response = requests.get(url).json()
# #
# #     if response["result"] == "success":
# #         rate_to_krw = response["rates"]["JPY"]
# #         return rate_to_krw
# #     return None
# # Price = ""
# # rate = get_exchange_rate()
# #
# # if rate:
# #     # 소수점 둘째자리까지 출력
# #     print(f"현재 엔화 환율: {rate:.2f}")
# #
# #     # 만원 당 엔화 계산 시에도 소수점 적용
# #     usd_amount = "22000"
# #     usd_amount = int(usd_amount)
# #     usd_amount = round(float(((usd_amount * rate) / 100000) + 20), 2)
# #     Price = usd_amount
# #     print(Price)
# # else:
# #     print("환율 정보를 가져오지 못했습니다.")
#
# import pymysql
# import datetime
# def log_msg(msg):
#     # 오류 발생시 저장
#     timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#     print(f"[{timestamp}] {msg}")
#
# def dbconncet():
#     conn = pymysql.connect(
#         host='112.185.250.123',
#         user='root',
#         password='!@#$swit5678',
#         port=3348,
#         db='hub_one',
#         charset='utf8',
#         autocommit=True  # 자동 커밋 설정
#     )
#     return conn
#
# # MODEL_ENG 가져오기
# def select_info_Price(conn):
#     cur = conn.cursor(pymysql.cursors.DictCursor)
#     sql = "SELECT REF_NUM1 FROM TB_BASE_CODE WHERE MAIN_CODE = 'PRICE' AND SUB_CODE <> 'MAIN' ORDER BY REF_NUM1"
#     cur.execute(sql)
#     rows = cur.fetchall()
#     result_list = []
#     for row in rows:
#         result_list.append(int(row['REF_NUM1']))
#     return result_list
#
#
# def test():
#     d_price = "340만원"
#     Price = int(d_price.replace("만원", "").replace(",", ""))
#     arr = select_info_Price(conn)
#     print(arr)
#     print(Price)
#     for i in arr:
#         if i < Price:
#             pass
#         elif i >= Price:
#             Price = i
#             break
#     print(Price)
#
#
#
# if __name__ == "__main__":
#     conn = None
#     try:
#         conn = dbconncet()
#         if conn:
#             log_msg("DB 연결 성공")
#             test()
#         else:
#             log_msg("DB 연결 실패로 프로그램 종료")
#     except KeyboardInterrupt:
#         log_msg("사용자에 의해 중단됨")
#     except Exception as e:
#         log_msg(f"알 수 없는 치명적 에러: {e}")
#     finally:
#         if conn: conn.close()

import requests
def get_exchange_rate():
    # 무료 API 예시 (조금 지연될 수 있음)
    url = "https://open.er-api.com/v6/latest/USD"
    response = requests.get(url).json()

    if response["result"] == "success":
        rate_to_krw = response["rates"]["JPY"]
        return rate_to_krw
    return None

rate = get_exchange_rate()

print(int((52900 * 155.09 / 10000) + 20) * 10000)

print(rate)
usd_amount = int(round(float(((52900 * rate) / 10000) + 20), 2) * 10000)
print(usd_amount)