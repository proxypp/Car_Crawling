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

import argostranslate.package
import argostranslate.translate
import os
import time
import traceback
import pandas as pd

import pymysql
import datetime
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

BATCH_SIZE = 5
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "korea1_encar"
IS_TRANSLATE_READY = False
CYCLE_COUNT = 0                 # 이번 사이클(SEQ)에 INSERT/UPDATE된 차량 누적 수
MAX_COUNT = 30000               # 사이클당 최대 차량 수
CSV_SAVED_DATES = set()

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

# 크롤링 재시작 시간 받아오기
# def select_restart_time(conn):
#     # 예외 처리를 통해 DB 에러 발생 시 크롤러 중단 방지
#     try:
#         # with문을 사용하여 커서가 자동으로 닫히도록 처리
#         with conn.cursor(pymysql.cursors.DictCursor) as cur:
#             sql = "SELECT CAST(REF_STR1 AS CHAR) as 시, CAST(REF_STR2 AS CHAR) as 분, CAST(REF_STR3 AS CHAR) as 초 FROM TB_BASE_CODE WHERE MAIN_CODE = 'TIME' AND SUB_CODE = 'ENCAR'"
#             cur.execute(sql)
#             rows = cur.fetchall()
#             result = []
#             for row in rows:
#                 h = str(row['시']).zfill(2)
#                 m = str(row['분']).zfill(2)
#                 s = str(row['초']).zfill(2)
#                 time_str = f"{h}:{m}:{s}"
#                 result.append(time_str)
#                 print(f"재시작 시각: {time_str}")
#
#             return result
#     except Exception as e:
#         print(f"시간 조회 중 오류 발생: {e}")
#         return None  # 오류 발생 시 None이나 빈 리스트([])를 반환하도록 처리
#
#
#
# if __name__ == "__main__":
#     conn = None
#     try:
#         conn = dbconncet()
#         if conn:
#             log_msg("DB 연결 성공")
#             #test()
#             print(select_restart_time(conn))
#             print()
#
#         else:
#             log_msg("DB 연결 실패로 프로그램 종료")
#     except KeyboardInterrupt:
#         log_msg("사용자에 의해 중단됨")
#     except Exception as e:
#         log_msg(f"알 수 없는 치명적 에러: {e}")
#     finally:
#         if conn: conn.close()

# import requests
# def get_exchange_rate():
#     # 무료 API 예시 (조금 지연될 수 있음)
#     url = "https://open.er-api.com/v6/latest/USD"
#     response = requests.get(url).json()
#
#     if response["result"] == "success":
#         rate_to_krw = response["rates"]["JPY"]
#         return rate_to_krw
#     return None
#
# rate = get_exchange_rate()
#
# print(int((52900 * 155.09 / 10000) + 20) * 10000)
#
# print(rate)
# usd_amount = int(round(float(((52900 * rate) / 10000) + 20), 2) * 10000)
# print(usd_amount)


# CHAR_CODE_MAP = {
#     '0': '30', '1': '31', '2': '32', '3': '33', '4': '34',
#     '5': '35', '6': '36', '7': '37', '8': '38', '9': '39',
#     'A': '41', 'B': '42', 'C': '43', 'D': '44', 'E': '45',
#     'F': '46', 'G': '47', 'H': '48', 'I': '49', 'J': '4A',
#     'K': '4B', 'L': '4C', 'M': '4D', 'N': '4E', 'O': '4F',
#     'P': '50', 'Q': '51', 'R': '52', 'S': '53', 'T': '54',
#     'U': '55', 'V': '56', 'W': '57', 'X': '58', 'Y': '59',
#     'Z': '60'
# }
#
# def convert_id_no(id_no):
#     result = []
#     for char in str(id_no).upper():
#         code = CHAR_CODE_MAP.get(char, '')
#         result.append(code)
#     return ''.join(result)
#
# id_no = "DBC37"
#
# id_no = convert_id_no(id_no)
# id_no = "T" + id_no
# print(id_no)

# def normalize_year(year_str):
#     if "/" in year_str:
#         y, m = year_str.split("/")
#         return y + m.zfill(2)  # 7 → 07
#     return year_str
#
#
# texts = "2021/7 FORD Ranger 2.0 RAPTOR BI-TURBO 4WD DOUBLE CAB"
# year, model, name = texts.split(" ", 2)
# print(year, "|", model, "|", name)
#
# print(normalize_year(year))
#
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
CUSTOM_DICT = {
    # "전동접이식 사이드 미러": "Power folding side mirrors",
    # "방향지시등 일체형 사이드 미러": "Side mirrors with integrated turn signals",
    # "풀오토에어컨": "Full auto air conditioning",
    # "가죽시트": "Leather seat",
    # "내비게이션": "Navigation",
    # "순정": "Genuine",
    # "비순정": "Non-genuine",
    # "헤드램프" : "Head ramp",
    # "후진각도조절" : "Rear angle adjustment",
    # "세이프티 윈도우": "Safety Window",
    # "전동시트": "Power seats",
    # "운전석": "Driver",
    # "동승석": "Passenger",
    # "스마트키": "Smart Key",
    # "썬루프": "Sunroof",
    # "파노라마": "Panorama",
    # "후방카메라": "Rear camera",
    # "레인센서와이퍼" : "Rain sensor wiper",
    # "가솔린" : "Gasoline",
    # "디젤" : "Diesel",
    # "수소" : "Hydro",
    # "수동" : "manual",
    # "오토" : "Auto",
    # "전기" : "Electornic",
    # "하이브리드(가솔린)" : "HEV",
    # "경차" : "small car",
    # "대형차" : "large car",
    # "대형" : "large car",
    # "소형차" : "compact car",
    # "소형" : "compact car",
    # "스포츠카" : "Sports car",
    # "승합차" : "van",
    # "승합" : "van",
    # "준중형차" : "Subcompact car",
    # "준중형" : "Subcompact car",
    # "중형차" : "midsize car",
    # "화물차" : "truck",
}

def do_translate(text):
    """
    1. 사용자 정의 사전(CUSTOM_DICT)에 있는 단어를 먼저 영어로 치환
    2. 남은 한글이 있다면 Argos 번역기 실행
    3. 모두 영어라면 그대로 반환
    """
    if not text: return ""

    for ko_word, en_word in CUSTOM_DICT.items():
        if ko_word in text:
            text = text.replace(ko_word, en_word)

    has_korean = any(ord('가') <= ord(c) <= ord('힣') for c in text)

    if not has_korean:
        return text

    # 3단계: 남은 한글이 있다면 번역기(Argos) 실행
    if not IS_TRANSLATE_READY: return text
    try:
        return argostranslate.translate.translate(text, "ko", "en")
    except:
        return text


def save_csv_for_date(conn, current_seq, date_str, reason="정상"):

    log_msg("=" * 60)
    log_msg(f"[{reason}] CSV 저장 시작 (SEQ={current_seq}, 파일일자={date_str})")

    folder_path = r"D:\car_data"
    os.makedirs(folder_path, exist_ok=True)
    file_path = os.path.join(folder_path, f"{date_str}_KOREA1.csv")

    opt_args = ", ".join([f"NULLIF(o.OPT{str(i).zfill(2)}, '')" for i in range(1, 61)])
    img_args = ", ".join([f"NULLIF(g.IMG{str(i).zfill(2)}, '')" for i in range(1, 21)])

    sql = f"""
        SELECT 
            i.ID_NO AS `Stock Id`,
            COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
            COALESCE(i.MAKE, '') AS Maker,
            COALESCE(NULLIF(i.MODEL_ENG, ''), i.MODEL, '') AS Model,
            COALESCE(SUBSTRING(i.MODEL_YEAR, 1, 4), '') AS Year,
            COALESCE(i.MODEL_YEAR, '') AS Registration,
            COALESCE(i.VEHICLE_TYPE, '') AS `Products Type`,
            COALESCE(i.MILEAGE, '') AS Mileage,
            COALESCE(i.ENGINE_POWER, '') AS `Engine Capacity (cc)`,
            COALESCE(i.FUEL_TYPE, '') AS Fuel,
            COALESCE(i.TRANSMISSION, '') AS Transmission,
            COALESCE(i.COLOR, '') AS Color,
            COALESCE(i.STEERING, '') AS Steering,
            COALESCE(i.SEATS, '') AS Seats,
            COALESCE(i.DOORS, '') AS `Number of doors`,
            COALESCE(i.DRIVE_TYPE, '') AS `Drive Type`,
            CASE 
		        WHEN COALESCE(i.PRICE_JPY, 0) <= 10000 THEN COALESCE(i.PRICE_JPY, 0) + 500
		        WHEN COALESCE(i.PRICE_JPY, 0) <= 20000 THEN COALESCE(i.PRICE_JPY, 0) + 300
		        WHEN COALESCE(i.PRICE_JPY, 0) <= 30000 THEN COALESCE(i.PRICE_JPY, 0) + 200
		        ELSE COALESCE(i.PRICE_JPY, 0) -- 30000 초과일 때 원래 가격을 유지하도록 ELSE 추가
		    END AS Price,
            COALESCE(CONCAT_WS('|', {opt_args}), '') AS Accessories,
            COALESCE(CONCAT_WS('|', {img_args}), '') AS Image,
            COALESCE(i.`LENGTH`, '') AS Length,
            COALESCE(i.`WIDTH`, '')  AS Width,
            COALESCE(i.`HEIGHT`, '') AS Height
        FROM CAR_INFO i
        LEFT JOIN CAR_OPT o ON i.ID_NO = o.ID_NO
        LEFT JOIN CAR_IMG g ON i.ID_NO = g.ID_NO
        WHERE i.SITE = 'Encar'
          AND i.CROWRING_SEQ = %s
          AND i.CUR_USE_YN = 'Y'
          AND PRICE > 0
          AND IFNULL(i.MODEL_YEAR, '') <> ''
    """

    conn = check_db_connection(conn)
    try:
        start_time = time.time()
        df = pd.read_sql_query(sql, conn, params=[current_seq])
        load_sec = time.time() - start_time
        log_msg(f"DB 조회 완료: {len(df)}건 ({load_sec:.1f}초)")

        if len(df) == 0:
            log_msg(f"SEQ={current_seq}에 해당하는 데이터가 없습니다. CSV 생성 안 함.")
            return

        # === 번역 처리 (unique → map 방식으로 호출 최소화) ===
        trans_start = time.time()

        # Color는 괄호 앞만 살리고 번역
        if 'Color' in df.columns:
            unique_colors = df['Color'].dropna().astype(str).unique()
            color_map = {v: do_translate(v.split('(')[0].strip()) for v in unique_colors}
            df['Color'] = df['Color'].astype(str).map(color_map).fillna(df['Color'])

        # 그 외 번역 대상 컬럼 (Model은 MODEL_ENG로 이미 영문이지만, 빈값일 때 한글일 수도 있어 함께 처리)
        for col in ['Maker', 'Model', 'Fuel', 'Transmission', 'Products Type']:
            if col in df.columns:
                unique_vals = df[col].dropna().astype(str).unique()
                trans_map = {v: do_translate(v) for v in unique_vals}
                df[col] = df[col].astype(str).map(trans_map).fillna(df[col])

        trans_sec = time.time() - trans_start
        log_msg(f"번역 적용 완료 ({trans_sec:.1f}초)")

        # === CSV 저장 ===
        write_start = time.time()
        # 누적 출력이므로 같은 일자 파일이 이미 있어도 overwrite (덮어쓰기)
        df.to_csv(
            file_path,
            mode='w',
            index=False,
            header=True,
            encoding='utf-8-sig'
        )
        write_sec = time.time() - write_start
        log_msg(f"CSV 저장 완료: {file_path} ({len(df)}건, SEQ={current_seq}, 쓰기 {write_sec:.1f}초)")

    except Exception as e:
        log_msg(f"CSV 저장 실패: {e}")
        log_msg(traceback.format_exc())

    log_msg("=" * 60)

conn = dbconncet()

save_csv_for_date(conn, 2,'20260601')