import os
import re
import requests
import subprocess
import traceback
import multiprocessing
from selenium.common import ElementClickInterceptedException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
import time, random
from urllib.parse import quote_plus, urlparse, quote
import csv
import pymysql
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import datetime
#from googletrans import Translator
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.core.os_manager import ChromeType
import shutil
import uuid
import stat
import glob
import gc
import json

# argos 번역 라이브러리 추가
import argostranslate.package
import argostranslate.translate

# 1. 전역 변수 초기화 (처음에는 None으로 설정)
BATCH_SIZE = 5  # 한 번의 브라우저 세션으로 처리할 페이지 수
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "korea2_kb"
IS_TRANSLATE_READY = False

def log_msg(msg):
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{timestamp}] {msg}")

def cleanup_temp_folders():
    """자신이 생성한 임시 폴더만 삭제 (다른 프로그램 것은 건드리지 않음)"""
    log_msg("임시 폴더 정리 시작...")
    base_path = r"C:\temp"

    # 수정: PROGRAM_ID로 시작하는 폴더만 찾기
    targets = glob.glob(os.path.join(base_path, f"{PROGRAM_ID}_*"))

    deleted_count = 0
    for target in targets:
        try:
            # 10분 이상 된 것만 삭제 (안전장치)
            create_time = os.path.getctime(target)
            if time.time() - create_time > 600:  # 10분
                shutil.rmtree(target, onerror=remove_readonly)
                deleted_count += 1
        except:
            pass
    if deleted_count > 0:
        log_msg(f"이전 잔여 폴더 {deleted_count}개 삭제 완료")

# 번역기 초기화 함수 (프로그램 시작 시 1회 실행)
def setup_argos_translate():
    global IS_TRANSLATE_READY
    try:
        log_msg("번역 엔진(Argos) 상태 확인 중...")

        # 패키지 인덱스 업데이트
        argostranslate.package.update_package_index()
        available_packages = argostranslate.package.get_available_packages()

        # 한국어(ko) -> 영어(en) 패키지 찾기
        package_to_install = next(
            filter(lambda x: x.from_code == "ko" and x.to_code == "en", available_packages), None
        )

        if package_to_install:
            # 이미 설치되어 있는지 확인
            if package_to_install in argostranslate.package.get_installed_packages():
                log_msg("번역 데이터가 이미 설치되어 있습니다.")
            else:
                log_msg("번역 데이터 다운로드 시작 (약 150MB)... 잠시만 기다려주세요.")
                argostranslate.package.install_from_path(package_to_install.download())
                log_msg("번역 데이터 설치 완료!")
            IS_TRANSLATE_READY = True
        else:
            log_msg("한국어 번역 패키지를 찾을 수 없습니다.")
            IS_TRANSLATE_READY = False

    except Exception as e:
        log_msg(f"번역 설정 중 오류 발생: {e}")
        IS_TRANSLATE_READY = False

### 이미지 경로 로컬 변경
DOMAIN_MAP = {
    'img.kbchachacha.com': 'korea2',
}

BASE_URL = "https://link-tracker.pages-in.workers.dev"

def convert_to_short_url(original_url):
    try:
        parsed = urlparse(original_url)
        keyword = DOMAIN_MAP.get(parsed.hostname)
        if not keyword:
            return original_url

        suffix = parsed.path.lstrip('/')
        query  = parsed.query

        # query 안에 포함된 도메인도 keyword로 치환
        for domain, kw in DOMAIN_MAP.items():
            query = query.replace(domain, kw)

        short = f"{BASE_URL}/go/{keyword}"
        if suffix:
            short += f"?path={quote(suffix, safe='')}"
        if query:
            short += f"{'&' if suffix else '?'}query={quote(query, safe='')}"

        return short
    except:
        return original_url

### 영문 번역
def load_custom_dict_from_db(conn):
    """DB의 TB_BASE_CODE에서 카테고리별 번역 데이터를 가져와 CUSTOM_DICT를 업데이트합니다."""
    global CUSTOM_DICT
    conn = check_db_connection(conn)
    cur = None
    try:
        cur = conn.cursor(pymysql.cursors.DictCursor)
        # 알려주신 쿼리 적용
        sql = "SELECT SUB_CODE, CODE_NAME, REF_STR1 as ENG_CODE FROM tb_base_code WHERE MAIN_CODE IN ('CAR_OPT', 'COLOR', 'CITY', 'FUEL_TYPE', 'MAKE', 'MODEL', 'TRANSMISSION', 'VEHICLE_TYPE') AND SUB_CODE <> 'MAIN' AND IFNULL(SUB_CODE, '') <> '' AND IFNULL(REF_STR1, '') <> ''"
        cur.execute(sql)
        rows = cur.fetchall()

        added_count = 0
        for row in rows:
            # 한글 명칭(CODE_NAME)을 키로, 영문 명칭(ENG_CODE)을 값으로 설정
            ko_term = row['SUB_CODE'].strip() if row['SUB_CODE'] else ""
            en_term = row['ENG_CODE'].strip() if row['ENG_CODE'] else ""

            if ko_term and en_term:
                CUSTOM_DICT[ko_term] = en_term
                added_count += 1

        log_msg(f"DB 사전 동기화 완료: {added_count}개의 항목이 로드되었습니다.")

    except Exception as e:
        log_msg(f"DB 사전 로드 중 오류 발생: {e}")
    finally:
        if cur:
            cur.close()

# 사용자 정의 번역 사전 (이 단어들은 번역기보다 우선 적용됨)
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

# [추가] 실제 번역 수행 함수
def do_translate(text):
    """
    1. 사용자 정의 사전(CUSTOM_DICT)에 있는 단어를 먼저 영어로 치환
    2. 남은 한글이 있다면 Argos 번역기 실행
    3. 모두 영어라면 그대로 반환
    """
    if not text: return ""

    # 1단계: 사용자 정의 단어 먼저 치환 (Priority Replacement)
    for ko_word, en_word in CUSTOM_DICT.items():
        if ko_word in text:
            text = text.replace(ko_word, en_word)

    # 2단계: 아직 한글이 남아있는지 확인
    # (한글이 하나도 없으면 번역기 돌릴 필요 없음 -> 속도 향상)
    has_korean = any(ord('가') <= ord(c) <= ord('힣') for c in text)

    if not has_korean:
        return text

    # 3단계: 남은 한글이 있다면 번역기(Argos) 실행
    if not IS_TRANSLATE_READY: return text
    try:
        return argostranslate.translate.translate(text, "ko", "en")
    except:
        return text

####################### KB 차차차 크롤링
# DB CONNECT 함수
def dbconncet():
    try:
        conn = pymysql.connect(
            host='192.168.10.120',
            user='root',
            password='!@#$swit5678',
            port=3348,
            db='hub_one',
            charset='utf8',
            autocommit=True
        )
        # conn = pymysql.connect(
        #     host='112.185.250.123',
        #     user='root',
        #     password='!@#$swit5678',
        #     port=3348,
        #     db='hub_one',
        #     charset='utf8',
        #     autocommit=True  # 자동 커밋 설정
        # )
        return conn
    except Exception as e:
        log_msg(f"DB 연결 실패: {e}")
        return None

def check_db_connection(conn):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            conn.ping(reconnect=True)
            return conn                  # conn 객체 반환
        except Exception as e:
            log_msg(f"DB 재연결 시도 {attempt+1}/{max_retries}: {e}")
            if attempt < max_retries - 1:
                time.sleep(5)
            else:
                try:
                    new_conn = dbconncet()
                    if new_conn:
                        log_msg("DB 재연결 성공")
                        return new_conn  # 새 conn 반환
                except:
                    log_msg("DB 재연결 완전 실패")
    return conn  # 실패해도 None 방지

# DB SELECT 함수
def select_info_data(conn, id_no, site):
    conn = check_db_connection(conn)
    cur = conn.cursor()
    sql = "SELECT COUNT(*) FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s"
    cur.execute(sql, (id_no, site,))
    row = cur.fetchone()
    if row and int(row[0]) > 0:
        return "O"
    return "X"

# MODEL_ENG 가져오기
def select_info_data_excelOutData(conn, id_no, site):
    conn = check_db_connection(conn)
    cur = conn.cursor(pymysql.cursors.DictCursor)
    sql = "SELECT MODEL_ENG FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s LIMIT 1"
    cur.execute(sql, (id_no, site,))
    row = cur.fetchone()
    return row["MODEL_ENG"] if row else ""

# 정해진 가격 함수 가져오기
def select_info_Price(conn):
    cur = conn.cursor(pymysql.cursors.DictCursor)
    sql = "SELECT REF_NUM1 FROM TB_BASE_CODE WHERE MAIN_CODE = 'PRICE' AND SUB_CODE <> 'MAIN' ORDER BY REF_NUM1"
    cur.execute(sql)
    rows = cur.fetchall()
    result_list = []
    for row in rows:
        result_list.append(int(row['REF_NUM1']))
    return result_list

# 크롤링 재시작 시간 받아오기
def select_restart_time(conn):
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            sql = "SELECT CAST(REF_STR1 AS CHAR) as 시, CAST(REF_STR2 AS CHAR) as 분, CAST(REF_STR3 AS CHAR) as 초 FROM TB_BASE_CODE WHERE MAIN_CODE = 'TIME' AND SUB_CODE = 'KB'"
            cur.execute(sql)
            rows = cur.fetchall()
            result = []
            for row in rows:
                h = str(row['시']).zfill(2)
                m = str(row['분']).zfill(2)
                s = str(row['초']).zfill(2)
                time_str = f"{h}:{m}:{s}"
                result.append(time_str)
                print(f"재시작 시각: {time_str}")
            return result
    except Exception as e:
        print(f"시간 조회 중 오류 발생: {e}")
        return []

def is_restart_time(restart_times):
    """현재 시각(HH:MM)이 DB 재시작 시각 목록과 일치하면 True — 초 단위 누락 방지"""
    if not restart_times:
        return False
    now_hm = datetime.datetime.now().strftime('%H:%M')
    for t in restart_times:
        if t[:5] == now_hm:   # "15:00:00" → "15:00" 앞 5자리만 비교
            return True
    return False

# 검색 조건 받아오기
def select_MAKE(conn):
    try:
        cur = conn.cursor(pymysql.cursors.DictCursor)
        sql = "SELECT MAKE FROM CAR_SAVE_CON ORDER BY `INDEX` DESC LIMIT 1;"
        cur.execute(sql)
        row = cur.fetchone()  # 1건만 가져오기
        return str(row['MAKE']).strip() if row else ""
    except Exception as e:
        log_msg(f"MAKE 조회 오류: {e}")
        return ""

def wait_until_restart_time(restart_times):
    """다음 재시작 시각이 될 때까지 대기"""
    if not restart_times:
        log_msg("재시작 시각이 설정되지 않아 즉시 재시작합니다.")
        return

    log_msg(f"수집 완료. 다음 재시작 시각({restart_times}) 까지 대기 중...")
    log_msg("=" * 60)

    check_interval = 60
    log_interval   = 60 * 60
    last_log_time  = 0

    while True:
        now    = datetime.datetime.now()
        now_hm = now.strftime('%H:%M')

        for t in restart_times:
            if t[:5] == now_hm:
                log_msg("=" * 60)
                log_msg(f"  재시작 시각 [{t}] 도달!")
                log_msg(f"  현재 시각  : {now.strftime('%Y-%m-%d %H:%M:%S')}")
                log_msg(f"  65초 후 크롤링을 재시작합니다...")
                log_msg("=" * 60)
                time.sleep(65)
                return

        next_times = []
        for t in restart_times:
            h, m, s = map(int, t.split(':'))
            target = now.replace(hour=h, minute=m, second=0, microsecond=0)
            if target <= now:
                target += datetime.timedelta(days=1)
            next_times.append((target, t))

        nearest_dt, nearest_t = min(next_times, key=lambda x: x[0])
        remaining     = nearest_dt - now
        total_minutes = int(remaining.total_seconds() // 60)
        hours         = total_minutes // 60
        minutes       = total_minutes % 60

        current_time = time.time()
        if current_time - last_log_time >= log_interval:
            log_msg("=" * 60)
            log_msg(f"[대기 중] 현재 시각        : {now.strftime('%Y-%m-%d %H:%M:%S')}")
            log_msg(f"[대기 중] 다음 재시작 시각 : {nearest_dt.strftime('%Y-%m-%d %H:%M:%S')}")
            log_msg(f"[대기 중] 남은 시간        : {hours}시간 {minutes}분 ({total_minutes}분)")
            if len(restart_times) > 1:
                log_msg(f"[대기 중] 전체 재시작 목록 : {restart_times}")
            log_msg("=" * 60)
            last_log_time = current_time

        time.sleep(check_interval)

# 현재 환율 계산 (캐싱 적용)
def get_exchange_rate():
    global CURRENT_EXCHANGE_RATE, LAST_EXCHANGE_UPDATE

    # 1. 갱신 주기 설정 (예: 24시간 = 86400초)
    if CURRENT_EXCHANGE_RATE is not None and (time.time() - LAST_EXCHANGE_UPDATE < 86400):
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

# DB INSERT CALL 함수
def db_insert(conn, car_info, car_opt, car_img, chk_col, rate):
    conn = check_db_connection(conn)
    try:
        insert_info_data(conn, car_info, chk_col, rate)
    except Exception as e:
        log_msg(f"INFO Insert Error: {e}")
    try:
        insert_opt_data(conn, car_opt, chk_col)
    except Exception as e:
        log_msg(f"OPT Insert Error: {e}")
    try:
        insert_img_data(conn, car_img, chk_col)
    except Exception as e:
        log_msg(f"IMG Insert Error: {e}")

# DB INFO INSERT 함수
def insert_info_data(conn, car_info, chk_cols, rate):
    cur = conn.cursor()
    # translator = Translator()
    now = datetime.datetime.now()

    for ind, row in enumerate(car_info):
        ### 차량 정보 저장.
        try:
            site = row[0]
            id_no = row[1]
            if chk_cols[ind][1] in 'O':
                try:
                    Price = row[4].replace("만원", "").replace(",", "")

                    if rate:
                        try:
                            # 만원 당 달러 계산 시에도 소수점 적용
                            krw_amount = Price
                            krw_amount = int(krw_amount) * 10000  # ex) 3790만원 -> 37,900,000원
                            usd_amount = round(krw_amount / rate)

                            # 금액 구간별 수수료 추가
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

                    sql = "UPDATE CAR_INFO SET UPD_DT = %s, PRICE = %s, PRICE_JPY = %s WHERE ID_NO = %s AND SITE = %s"
                    cur.execute(sql, [now, Price, PRICE_USD, id_no, site,])

                except:
                    pass
                continue
            elif chk_cols[ind][1] in 'X':
                try:
                    DATE = ""
                    YEAR = ""
                    Price = ""
                    C_Price = ""
                    if row[9] != "":
                        CAR_YEAR = row[9].split("년")[0]
                        CAR_YEAR = "20" + str(CAR_YEAR)
                        CAR_MONTH = row[9].split("년")[1].split("월")[0]
                        DATE = CAR_YEAR + CAR_MONTH
                        YEAR = row[9].split("(")[1].split("년")[0]
                        YEAR = "20" + str(YEAR)
                        Price = row[4].replace("만원", "").replace(",", "")

                    PRICE_USD = "Ask"
                    if rate:
                        # 소수점 둘째자리까지 출력
                        print(f"현재 엔화 환율: {rate:.2f}원")
                        try:
                            # 만원 당 달러 계산 시에도 소수점 적용
                            krw_amount = Price
                            krw_amount = int(krw_amount) * 10000  # ex) 3790만원 -> 37,900,000원
                            usd_amount = round(krw_amount / rate)

                            # 금액 구간별 수수료 추가
                            if krw_amount <= 10000000:  # 1000만원 이하
                                usd_amount += 300
                            elif krw_amount <= 20000000:  # 1000만원 초과 ~ 2000만원 이하
                                usd_amount += 200

                            print(str(usd_amount) + "달러 변환")
                            PRICE_USD = usd_amount
                        except:
                            print("환율 정보를 가져오지 못했습니다.")
                            PRICE_USD = "Ask"

                    MILEAGE = ""
                    if row[10] != "":
                        MILEAGE = row[10].replace(",", "").replace("km", "")
                    CC = ''
                    if row[15] != "":
                        CC = row[15].replace(",", "").replace("cc", "")

                    make = row[2]
                    model = row[3]
                    # [변경] 번역 적용
                    # model_eng = translator.translate(row[3], src='ko', dest='en')
                    # model_eng = model_eng.text
                    model_eng = do_translate(row[3])
                    price = Price
                    car_no = row[8]
                    model_year = DATE
                    status = row[6]
                    vehicle_type = row[14]
                    fuel_type = row[11]
                    drive_type = row[5]
                    engine_power = CC
                    transmission = row[12]
                    steering = row[7]
                    color = row[16]
                    mileage = MILEAGE
                    location = row[18]
                    city = ""
                    seats = ""          # 필요함
                    doors = row[19]     # 필요함
                    lien = ""
                    Chassis_No_info = row[20]
                    Length_info = row[21]
                    Width_info = row[22]
                    Height_info = row[23]

                    #car_info insert
                    sql = "INSERT INTO CAR_INFO(SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, LIEN, CRE_DT, CHASSIS_NO, LENGTH, WIDTH, HEIGHT, MODEL_ENG, PRICE_JPY) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    cur.execute(sql, [site, id_no, make, model, price, car_no, model_year, status, vehicle_type, fuel_type, drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors, lien, now, Chassis_No_info, Length_info, Width_info, Height_info, model_eng, PRICE_USD])
                    conn.commit()
                except Exception as e:
                    log_msg(f"Info Insert Row Error: {e}")
        except Exception as e:
               log_msg(f"Info Loop Error: {e}")
# DB OPT INSERT 함수
def insert_opt_data(conn, car_opt, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(car_opt):
        if chk_cols[ind][1] in 'X':
            #car_opt insert
            try:
                sql = ("INSERT INTO CAR_OPT(ID_NO, OPT01, OPT02, OPT03, OPT04, OPT05, OPT06, OPT07, OPT08, OPT09, OPT10, OPT11, OPT12, OPT13, OPT14, OPT15, OPT16, OPT17, OPT18, OPT19, OPT20, OPT21, OPT22, OPT23, OPT24, OPT25, OPT26, OPT27, OPT28, OPT29, OPT30, OPT31, OPT32, OPT33, OPT34, OPT35, OPT36, OPT37, OPT38, OPT39, OPT40, OPT41, OPT42, OPT43, OPT44, OPT45, OPT46, OPT47, OPT48, OPT49, OPT50, OPT51, OPT52, OPT53, OPT54, OPT55, OPT56, OPT57, OPT58, OPT59, OPT60) "
                       "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
                cur.execute(sql, [row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10]
                                        , row[11], row[12], row[13], row[14], row[15], row[16], row[17], row[18], row[19], row[20]
                                        , row[21], row[22], row[23], row[24], row[25], row[26], row[27], row[28], row[29], row[30]
                                        , row[31], row[32], row[33], row[34], row[35], row[36], row[37], row[38], row[39], row[40]
                                        , row[41], row[42], row[43], row[44], row[45], row[46], row[47], row[48], row[49], row[50]
                                        , row[51], row[52], row[53], row[54], row[55], row[56], row[57], row[58], row[59], row[60]])
                conn.commit()
            except:
                pass

# DB IMG INSERT 함수
def insert_img_data(conn, car_img, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(car_img):
        if chk_cols[ind][1] in 'X':
            try:
                img_arr = []
                for i in range(0, 22):
                    try:
                        img_arr.append(row[i])
                    except:
                        img_arr.append("")

                #car_img insert
                sql = ("INSERT INTO CAR_IMG(ID_NO, IMG01, IMG02, IMG03, IMG04, IMG05, IMG06, IMG07, IMG08, IMG09, IMG10, IMG11, IMG12, IMG13, IMG14, IMG15, IMG16, IMG17, IMG18, IMG19, IMG20) "
                       "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
                cur.execute(sql, [img_arr[0], img_arr[1], img_arr[2], img_arr[3], img_arr[4], img_arr[5], img_arr[6], img_arr[7], img_arr[8], img_arr[9], img_arr[10]
                                            , img_arr[11], img_arr[12], img_arr[13], img_arr[14], img_arr[15], img_arr[16], img_arr[17], img_arr[18], img_arr[19], img_arr[20]])
                conn.commit()
            except:
                pass

# excel 등록 함수
def excel_insert_data(conns, car_info, car_opt, car_img, chk_col, rate):
    folder_path = r"D:\car_data"
    os.makedirs(folder_path, exist_ok=True)
    today_yyyymmdd = datetime.datetime.today().strftime("%Y%m%d")
    base_name = "_KOREA2"
    extension = ".csv"
    columns = ["Stock Id", "Chassis No", "Maker", "Model", "Year", "Registration", "Products Type", "Mileage", "Engine Capacity (cc)", "Fuel", "Transmission", "Color", "Steering", "Seats", "Number of doors", "Drive Type", "Price", "Accessories", "Image", "Length", "Width", "Height"]

    # 번역기 객체 생성
    # translator = Translator()

    ### 엑셀에 넣을 데이터
    data = []
    for inde, row in enumerate(car_info):
        # 임시 배열 선언
        arr = []
        try:
            # opt 합치기
            Accessories = ""
            try:
                values = [x for x in car_opt[inde][1:] if x]  # 빈 값 제거
                Accessories = "|".join(values)
                # Accessories = "" if not car_opt[ind][1:] else "|".join(car_opt[ind][1:])
            except:
                pass

            # img 합치기
            image = ""
            try:
                values = [x for x in car_img[inde][1:] if x]  # 빈 값 제거
                image = "|".join(values)
                # image = "" if not car_img[ind][1:] else "|".join(car_img[ind][1:])
            except:
                pass

            DATE = ""
            YEAR = ""
            Price = ""
            C_Price = ""
            if row[9] != "":
                CAR_YEAR = row[9].split("년")[0]
                CAR_YEAR = "20" + str(CAR_YEAR)
                CAR_MONTH = row[9].split("년")[1].split("월")[0]
                DATE = CAR_YEAR + CAR_MONTH
                YEAR = row[9].split("(")[1].split("년")[0]
                YEAR = "20" + str(YEAR)
                Price = row[4].replace("만원", "").replace(",", "")
                C_Price = Price
            MILEAGE = ""
            if row[10] != "":
                MILEAGE = row[10].replace(",", "").replace("km", "")
            CC = ''
            if row[15] != "":
                CC = row[15].replace(",", "").replace("cc", "")

            if rate:
                try:
                    # 만원 당 달러 계산
                    krw_amount = Price
                    krw_amount = int(krw_amount) * 10000  # ex) 3790만원 -> 37,900,000원
                    usd_amount = round(krw_amount / rate)

                    # 금액 구간별 수수료 추가
                    if krw_amount <= 10000000:  # 1000만원 이하
                        usd_amount += 300
                    elif krw_amount <= 20000000:  # 1000만원 초과 ~ 2000만원 이하
                        usd_amount += 200

                    print(str(usd_amount) + "달러 변환")
                    Price = usd_amount
                except:
                    print("환율 정보를 가져오지 못했습니다.")
                    Price = "Ask"
            else:
                print("환율 정보를 가져오지 못했습니다.")
                Price = "Ask"

            try:
                ### Model 영어 내역 가져오기
                model_name = select_info_data_excelOutData(conns, row[1], "KB")
                if model_name == "":
                    model_name = row[3]

                if row[9] != "":
                    # 데이터 순서대로 넣기
                    # Stock Id
                    arr.append(row[1])
                    # Chassis No
                    arr.append(row[20])

                    # Maker
                    #arr.append(row[2])
                    # Maker = translator.translate(row[2], src='ko', dest='en')
                    # arr.append(Maker.text)
                    Maker = do_translate(row[2])
                    arr.append(Maker)

                    # Model
                    #arr.append(model_name)
                    # Model = translator.translate(row[3], src='ko', dest='en')
                    # arr.append(Model.text)
                    Model = do_translate(row[3])
                    arr.append(Model)

                    # Year
                    arr.append(YEAR)
                    # Registration
                    arr.append(DATE)
                    # Products Type
                    #arr.append(row[14])
                    # ProductsType = translator.translate(row[14], src='ko', dest='en')
                    # arr.append(ProductsType.text)
                    ProductsType = do_translate(row[14])
                    arr.append(ProductsType)

                    # Mileage
                    arr.append(MILEAGE)
                    # Engine Capacity (cc)
                    arr.append(CC)

                    # Fuel
                    #arr.append(row[11])
                    # Fuel = translator.translate(row[11], src='ko', dest='en')
                    # arr.append(Fuel.text)
                    Fuel = do_translate(row[11])
                    arr.append(Fuel)

                    # Transmission
                    #arr.append(row[12])
                    # Transmission = translator.translate(row[12], src='ko', dest='en')
                    # arr.append(Transmission.text)
                    Transmission = do_translate(row[12])
                    arr.append(Transmission)

                    # Color
                    #arr.append(row[16])
                    # Color = translator.translate(row[16], src='ko', dest='en')
                    # arr.append(Color.text)

                    Color = row[16]
                    Color = Color.split('(')[0].strip()
                    Color = do_translate(Color)
                    arr.append(Color)

                    # Steering
                    arr.append(row[7])
                    # Seats
                    arr.append("")
                    # Number of doors
                    arr.append("")
                    # Drive Type
                    arr.append(row[5])
                    # Price
                    arr.append(Price)
                    # Accessories
                    arr.append(Accessories)
                    # Image
                    arr.append(image)
                    # Length
                    arr.append(row[21])
                    # Width
                    arr.append(row[22])
                    # Height
                    arr.append(row[23])

                    data.append(arr)
                    print("Excel 영문 변환 후 저장")
            except Exception as e:
                print(e)
                pass
        except Exception as e:
            log_msg(f"Excel Parsing Error: {e}")
            pass

    # 데이터가 있을 경우 excel 저장.
    if data:
        # 기존 kb 파일 리스트
        existing_files = [f for f in os.listdir(folder_path) if
                          f.startswith(base_name) and f.endswith(extension)]
        file_path = os.path.join(folder_path, f"{today_yyyymmdd}{base_name}{extension}")

        # 파일이 존재하는지 확인
        file_exists = os.path.isfile(file_path)

        # CSV 파일 저장
        with open(file_path, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(columns)
            writer.writerows(data)
        print(f"CSV 저장 완료: {file_path}")

# DRIVER 연결 함수
def setup_driver(headless=False):
    options = uc.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")

    #options.add_argument(r"--user-data-dir=C:\temp\chrome_data_korea2")
    random_dir = f"C:\\temp\\{PROGRAM_ID}_{uuid.uuid4()}"
    options.add_argument(f"--user-data-dir={random_dir}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")
    options.add_argument('--disable-popup-blocking')
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--start-maximized")
    options.page_load_strategy = 'eager'

    try:
        detected_version = None
        try:
            version_string = ChromeDriverManager(chrome_type=ChromeType.GOOGLE).driver.get_browser_version_from_os()
            detected_version = int(version_string.split('.')[0])
            log_msg(f"OS 설치 크롬 버전 감지됨: {detected_version}")
        except Exception as e:
            log_msg(f"크롬 버전 감지 실패(자동으로 진행): {e}")
            detected_version = None

        driver = uc.Chrome(
            options=options,
            use_subprocess=True,
            driver_executable_path=None,
            version_main=detected_version
        )

        driver.my_temp_dir = random_dir
        driver.program_id = PROGRAM_ID  # ← 추가
        time.sleep(2)
        return driver
    except Exception as e:
        log_msg(f"드라이버 초기화 실패: {e}")
        if os.path.exists(random_dir):
            try:
                shutil.rmtree(random_dir, ignore_errors=True)
            except:
                pass
        raise e

def remove_readonly(func, path, excinfo):
    """파일 삭제 시 권한 에러 해결을 위한 헬퍼 함수"""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except:
        pass


def force_close_driver(driver):
    if not driver:
        return

    temp_dir = getattr(driver, 'my_temp_dir', None)
    program_id = getattr(driver, 'program_id', None)

    driver_pid = None
    browser_pid = None

    # PID 먼저 수집 (quit 전에!)
    try:
        if driver.service and driver.service.process:
            driver_pid = driver.service.process.pid
        if hasattr(driver, 'browser_pid'):
            browser_pid = driver.browser_pid
    except:
        pass

    # 정상 종료 시도
    try:
        # 열린 탭 정리
        try:
            while len(driver.window_handles) > 1:
                driver.switch_to.window(driver.window_handles[-1])
                driver.close()
            driver.switch_to.window(driver.window_handles[0])
        except:
            pass

        driver.quit()
        time.sleep(2)
    except:
        pass

    # 강제 종료 (자기 PID만)
    try:
        if driver_pid:
            result = subprocess.run(
                f"taskkill /F /T /PID {driver_pid}",
                shell=True,
                capture_output=True,
                timeout=10
            )
        if browser_pid:
            subprocess.run(
                f"taskkill /F /T /PID {browser_pid}",
                shell=True,
                capture_output=True,
                timeout=10
            )
    except Exception as e:
        log_msg(f"프로세스 킬 중 에러: {e}")

    # 자기 임시 폴더만 삭제
    if temp_dir and os.path.exists(temp_dir):
        # 폴더명 검증 (안전장치)
        if program_id and program_id in os.path.basename(temp_dir):
            time.sleep(2)

            for i in range(10):  # 재시도 10회
                try:
                    shutil.rmtree(temp_dir, onerror=remove_readonly)
                    log_msg(f"임시 폴더 삭제 성공: {temp_dir}")
                    break
                except PermissionError:
                    time.sleep(2)
                except Exception as e:
                    if i == 9:
                        log_msg(f"폴더 삭제 실패: {e}")
                    break

            # 최종 실패 시
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)

CHECKPOINT_FILE = os.path.join(os.path.expanduser("~"), "Desktop", "crowling", "kb_checkpoint.json")

def save_checkpoint(current_page, total_pages, run_count):
    checkpoint = {
        "current_page": current_page,
        "total_pages": total_pages,
        "run_count": run_count,
        "saved_at": datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    os.makedirs(os.path.dirname(CHECKPOINT_FILE), exist_ok=True)
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, ensure_ascii=False, indent=2)
    print(f"[체크포인트 저장] page={current_page}/{total_pages}, run={run_count}회차")


def load_checkpoint():
    if not os.path.exists(CHECKPOINT_FILE):
        return None
    try:
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            checkpoint = json.load(f)
        print(f"[체크포인트 로드] {checkpoint['saved_at']} 시점 기록 발견")
        print(f"  → {checkpoint['run_count']}회차, {checkpoint['current_page']}/{checkpoint['total_pages']} 페이지부터 재시작")
        return checkpoint
    except Exception as e:
        print(f"[체크포인트 로드 실패] {e}")
        return None


def delete_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)
        print("[체크포인트 삭제] 전체 작업 완료로 체크포인트 파일 삭제")


def scrape_kb_selenium(keyword, conn, max_pages=1, items_per_page=40, start_page=1, run_count=1, total_pages_cached=None):
    #global conn

    while True:  # ← 재시작 외부 루프
        log_msg(f"크롤링 시작 시각: {datetime.datetime.now().strftime('%H:%M:%S')}")

        # 루프 진입마다 재시작 시각 갱신
        restart_times = select_restart_time(conn)
        log_msg(f"재시작 예정 시각 목록: {restart_times}")

        # 1. 전체 페이지 수 계산 (캐시된 값 있으면 재사용)
        if total_pages_cached:
            total_pages = total_pages_cached
            print(f"[이어서 시작] 캐시된 총 페이지: {total_pages}, 시작 페이지: {start_page}")
        else:
            print("전체 페이지 수 계산 시작...")
            total_pages = 1
            try:
                temp_driver = setup_driver(headless=True)
                base_url = "https://www.kbchachacha.com/public/search/main.kbc"
                if keyword:
                    kw = quote_plus(keyword)
                temp_driver.get(f"{base_url}#!?sort=-orderDate")
                time.sleep(3)
                try:
                    all_count = temp_driver.find_element(By.CSS_SELECTOR,
                                                         ".searchArea__content__info > .searchAreaTabContent > .initialize > div > span").text
                    all_count = int(all_count.replace(",", ""))
                    total_pages = (all_count // items_per_page) + 1
                    print(f"총 차량 수: {all_count}, 총 페이지: {total_pages}")
                except:
                    print("페이지 수 계산 실패, 기본값 1로 설정")
                finally:
                    force_close_driver(temp_driver)
            except Exception as e:
                print(f"초기화 단계 에러: {e}")
                raise

        restart_flag = False  # ← 감지 플래그
        no_items_flag = False

        # 2. 배치 단위 크롤링
        for start_chunk in range(start_page, total_pages + 1, BATCH_SIZE):
            if restart_flag:  # ← 유지
                log_msg("배치 루프 탈출")
                break
            if no_items_flag:  # ← 추가
                break

            end_chunk = min(start_chunk + BATCH_SIZE, total_pages + 1)
            print(f"\n>>> 배치 시작: {start_chunk} ~ {end_chunk - 1} 페이지")

            driver = None
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    driver = setup_driver(headless=False)
                    conn = check_db_connection(conn)
                    break
                except Exception as e:
                    print(f"드라이버 시작 실패 ({attempt + 1}/{max_retries}): {e}")
                    time.sleep(5)
                    if driver:
                        force_close_driver(driver)

            if not driver:
                print("드라이버 실행 최종 실패. 다음 배치로 넘어갑니다.")
                # 실패한 페이지를 체크포인트에 저장 후 종료
                save_checkpoint(start_chunk, total_pages, run_count)
                return

            main_window = driver.window_handles[0]
            end_value = 0
            try:
                for page in range(start_chunk, end_chunk):
                    price_table = select_info_Price(conn)
                    ### make 검색 조건 조회
                    sel_make = select_MAKE(conn)
                    if restart_flag:  # ← 유지
                        log_msg("페이지 루프 탈출")
                        break

                    print(f"--- Page {page} 처리 중 ---")

                    # 페이지 시작 전 체크포인트 저장
                    save_checkpoint(page, total_pages, run_count)

                    car_info = []
                    car_opt = []
                    car_img = []
                    chk_col = []

                    try:
                        # KB차차차 페이지 이동
                        url = f'https://www.kbchachacha.com/public/search/main.kbc#!?page={page}&sort=-orderDate'
                        driver.get(url)
                        time.sleep(random.uniform(2.5, 4.0))

                        # 매물이 없습니다 10번 이상 나오면 종료하고 다음 날로 대기, KB차차차가 250페이지 이상부터 안나옴.
                        items = driver.find_elements(By.CSS_SELECTOR, ".list-in.type-wd-list > .area")
                        if not items:
                            print("매물이 없습니다.")
                            end_value = end_value + 1
                            if end_value == 10:
                                log_msg("매물 없음 10회 도달 → 재시작 시각까지 대기 후 재시작")
                                no_items_flag = True  # ← 추가
                                end_value = 0
                                break
                            continue
                        else:
                            end_value = 0

                        # --- 아이템 루프 ---
                        for idx, item in enumerate(items[:items_per_page]):
                            # 지정 시간 도달 시 재시작
                            end_value = 0
                            if is_restart_time(restart_times):
                                log_msg(f"설정 시각 도달 (Page {page}, Item {idx}) → 현재까지 수집된 데이터 저장 후 재시작")
                                restart_flag = True
                                break

                            try:
                                #### 1. ID 추출
                                try:
                                    id_no = item.get_attribute("data-car-seq")
                                    print(id_no)
                                except:
                                    continue

                                # DB 중복 확인
                                sel_result = select_info_data(conn, id_no, "KB")
                                #chk_col.append([id_no, sel_result])
                                current_chk = [id_no, sel_result]

                                # 임시 저장소
                                arr_car_info = ["KB", id_no]
                                arr_car_opt = [id_no]
                                arr_car_img = [id_no]

                                d_name = ""
                                try:
                                    make = item.find_element(By.CSS_SELECTOR, "div.con > div > a > strong").text.strip().split(" ")[0]
                                    if sel_make and sel_make not in make:
                                        print(f"검색 조건 불일치 (DB: {sel_make} / 현재: {make}) → 스킵")
                                        time.sleep(1)
                                        continue

                                    d_name = item.find_element(By.CSS_SELECTOR, "div.con > div > a > strong").text
                                    arr_car_info.append(make)
                                    print("제조사 : " + make)
                                    arr_car_info.append(d_name)
                                    print("1. 차명 : " + d_name)
                                except:
                                    arr_car_info.append("")

                                #### 2. 상세 페이지
                                try:
                                    target = item.find_element(By.CSS_SELECTOR, ".owl-item.active > a.item")
                                    driver.execute_script("arguments[0].click();", target)
                                    time.sleep(random.uniform(1.5, 2.5))
                                except:
                                    print(f"클릭 실패 (ID: {id_no})")
                                    continue

                                WebDriverWait(driver, 5).until(EC.number_of_windows_to_be(2))
                                windows = driver.window_handles
                                detail_window = [w for w in windows if w != main_window][0]
                                driver.switch_to.window(detail_window)
                                time.sleep(1.5)

                                d_price = ""
                                try:
                                    d_price = driver.find_element(By.CSS_SELECTOR, ".car-buy-info > .car-buy-price > div > dl > dd").text
                                except:
                                    d_price = "0"

                                if '상담' in d_price or '계약' in d_price:
                                    driver.close()
                                    driver.switch_to.window(driver.window_handles[0])
                                    continue

                                arr_car_info.append(d_price)
                                print("2. 가격 : " + d_price)

                                # 구동방식
                                drive = "4WD" if "4WD" in d_name else "2WD"
                                arr_car_info.extend([drive, "Sale", "LHD"])

                                #### 상세 스펙 (연식, 주행거리 등 테이블)
                                try:
                                    detail_items = driver.find_elements(By.CSS_SELECTOR, ".detail-info-table > tbody > tr > td")
                                    count = 0
                                    for detail_item in detail_items:
                                        if count >= 10: break
                                        arr_car_info.append(detail_item.text.strip())
                                        print(detail_item.text.strip())
                                        count += 1
                                    while count < 10:
                                        arr_car_info.append("")
                                        count += 1
                                except:
                                    arr_car_info.extend([""] * 10)

                                arr_car_info.extend(["korea", ""])

                                #### 옵션 수집 (KB는 '더보기' 버튼 클릭 후 iframe/layer 처리 필요)
                                try:
                                    driver.find_element(By.CSS_SELECTOR, "#btnCarOptionMore").click()
                                    time.sleep(1)
                                    try:
                                        iframe = driver.find_element(By.CSS_SELECTOR, "#layerPop_layerCarOptionView")
                                        driver.switch_to.frame(iframe)
                                        opt_items = driver.find_elements(By.CSS_SELECTOR, ".toggle-list > .on")
                                        for opt in opt_items:
                                            try:
                                                # 텍스트 추출 시도
                                                txt = opt.text.strip()
                                                txt = opt.find_element(By.CSS_SELECTOR,
                                                                       ".toggle-header-wrap > .toggle-header > span").text
                                                if not txt:
                                                    txt = opt.find_element(By.CSS_SELECTOR, ".title").get_attribute(
                                                        "innerText")
                                                    # print("옵션 : " + txt)
                                                if txt:
                                                    # arr_car_opt.append(txt)
                                                    # print("옵션 : " + txt)
                                                    opt_text = do_translate(txt)
                                                    arr_car_opt.append(opt_text)
                                                    print("옵션 : " + opt_text)
                                            except:
                                                continue

                                        driver.switch_to.default_content()
                                        time.sleep(0.5)

                                        # 5. 팝업 닫기 (여러 방법 시도)
                                        try:
                                            close_btn = WebDriverWait(driver, 3).until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".pop-close")))
                                            close_btn.click()
                                            time.sleep(1)
                                        except:
                                            try:
                                                from selenium.webdriver.common.keys import Keys
                                                driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                                                time.sleep(1)
                                            except:
                                                pass
                                    except Exception as e:
                                        try:
                                            driver.switch_to.default_content()
                                        except:
                                            pass
                                except:
                                    pass

                                while len(arr_car_opt) < 61: arr_car_opt.append("")

                                #### 12. 이미지 수집
                                try:
                                    imgs = driver.find_elements(By.CSS_SELECTOR, "#bx-pager > .page01 > a > img")
                                    for img in imgs[:20]:
                                        src = img.get_attribute("src")
                                        src = convert_to_short_url(src)
                                        arr_car_img.append(src)
                                        print(src)
                                except:
                                    pass

                                while len(arr_car_img) < 21: arr_car_img.append("")

                                #### 13. 차대 번호 조회
                                chassis_no = ""
                                try:
                                    possible_selectors = [
                                        ".car-used-info > .used01 > a",
                                        ".used01 > a",
                                        "a[onclick*='차대']",
                                        "a[onclick*='chassis']",
                                        ".chassis-btn",
                                        "button.chassis"
                                    ]
                                    btn_chassis = None
                                    for selector in possible_selectors:
                                        try:
                                            btn_chassis = WebDriverWait(driver, 3).until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                                            break
                                        except:
                                            continue

                                    if btn_chassis and btn_chassis.is_displayed() and btn_chassis.is_enabled():
                                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn_chassis)
                                        time.sleep(0.5)
                                        btn_chassis.click()
                                        time.sleep(2)

                                        if len(driver.window_handles) >= 3:
                                            WebDriverWait(driver, 10).until(EC.number_of_windows_to_be(3))
                                            windows_now = driver.window_handles
                                            popup_window = [w for w in windows_now if w not in [main_window, detail_window]][0]
                                            driver.switch_to.window(popup_window)
                                            time.sleep(1.5)

                                            try:
                                                chassis_no = driver.find_element(By.XPATH, "//td[contains(text(),'차대번호')]/following-sibling::td").text.strip()
                                            except:
                                                pass
                                            if not chassis_no:
                                                try:
                                                    chassis_no = driver.find_element(By.CSS_SELECTOR, "input[name='carIdNo']").get_attribute("value").strip()
                                                except:
                                                    pass
                                            if not chassis_no:
                                                try:
                                                    body_text = driver.find_element(By.TAG_NAME, "body").text
                                                    match = re.search(r'[A-Z0-9]{17}', body_text)
                                                    if match:
                                                        chassis_no = match.group(0)
                                                except:
                                                    pass

                                            try:
                                                driver.close()
                                                driver.switch_to.window(detail_window)
                                            except:
                                                try:
                                                    driver.switch_to.window(detail_window)
                                                except:
                                                    pass
                                except:
                                    pass

                                print(f"차대번호: {chassis_no}")
                                arr_car_info.extend([chassis_no, "0", "0", "0"])

                                # 차량 변환 값 다시 가져오기
                                # Price = int(d_price.replace("만원", "").replace(",", ""))
                                # #arr = select_info_Price(conn)
                                # print("가격 : " + str(Price) + "에서")
                                # # for i in arr:
                                # #     if i < Price:
                                # #         pass
                                # #     elif i >= Price:
                                # #         Price = i
                                # #         break
                                # # arr_car_info.append(Price)
                                # converted_price = Price  # 기본값
                                # for p in price_table:
                                #     if p >= Price:
                                #         converted_price = p
                                #         break
                                # arr_car_info.append(converted_price)
                                # print(str(converted_price) + "으로 변환")

                                time.sleep(random.uniform(1.5, 2.0))

                                if driver.current_window_handle != driver.window_handles[0]:
                                    driver.close()
                                driver.switch_to.window(driver.window_handles[0])

                                car_info.append(arr_car_info)
                                car_opt.append(arr_car_opt)
                                car_img.append(arr_car_img)
                                chk_col.append(current_chk)

                            except Exception as e:
                                print(f"개별 차량 처리 중 에러 (ID: {id_no}): {e}")
                                while len(driver.window_handles) > 1:
                                    driver.switch_to.window(driver.window_handles[-1])
                                    driver.close()
                                driver.switch_to.window(driver.window_handles[0])
                                continue

                        # --- 페이지 단위 저장
                        if car_info:
                            rate = get_exchange_rate()
                            print(f"페이지 {page} 저장 시작 (데이터 {len(car_info)}건)")
                            db_insert(conn, car_info, car_opt, car_img, chk_col, rate)
                            excel_insert_data(conn, car_info, car_opt, car_img, chk_col, rate)

                        # 메모리 정리
                        car_info.clear()
                        car_opt.clear()
                        car_img.clear()
                        chk_col.clear()
                        gc.collect()

                    except Exception as e:
                        print(f"페이지 {page} 전체 에러: {traceback.format_exc()}")
                        # 에러 발생 페이지 체크포인트 저장 후 상위로 전파
                        save_checkpoint(page, total_pages, run_count)
                        while len(driver.window_handles) > 1:
                            driver.switch_to.window(driver.window_handles[-1])
                            driver.close()
                        driver.switch_to.window(driver.window_handles[0])

            except Exception as e:
                print(f"드라이버/네트워크 치명적 에러: {e}")
                save_checkpoint(start_chunk, total_pages, run_count)
                raise

            finally:
                if driver:
                    try:
                        force_close_driver(driver)
                        time.sleep(3)
                    except Exception as e:
                        print(f"정리 과정 중 에러: {e}")
                    time.sleep(10)

        # ── while True 하단 판단 ──────────────────────────
        delete_checkpoint()
        start_page = 1
        total_pages_cached = None

        if no_items_flag:  # ← 추가 (매물 없음으로 조기 종료된 경우)
            log_msg("매물 없음으로 수집 종료 → 다음 재시작 시각까지 대기...")
            wait_until_restart_time(restart_times)

        if not restart_flag:
            # 정상 완료 → 설정 시각까지 대기
            log_msg("전체 페이지 크롤링 완료.")
            wait_until_restart_time(restart_times)
        else:
            # 수집 중 시각 감지 → 65초 대기 후 즉시 재시작
            log_msg(f"재시작 시각({restart_times}) 도달 → 65초 대기 후 1페이지부터 재시작...")
            time.sleep(65)

#### 메인 실행
if __name__ == "__main__":
    multiprocessing.freeze_support()

    MAX_RETRIES = 3

    cleanup_temp_folders()
    setup_argos_translate()

    retry_count = 0

    while retry_count < MAX_RETRIES:
        conn = None
        try:
            conn = dbconncet()
            if not conn:
                log_msg("DB 연결 실패. 5분 후 재시도...")
                retry_count += 1
                time.sleep(300)
                continue

            retry_count = 0  # ← 성공 시 리셋 추가
            log_msg(f"DB 연결 성공. KB 크롤링 시작합니다. (시도 {retry_count + 1}/{MAX_RETRIES})")
            load_custom_dict_from_db(conn)

            scrape_kb_selenium("", conn, items_per_page=40)

        except KeyboardInterrupt:
            log_msg("사용자에 의해 중단됨")
            break

        except Exception as e:
            retry_count += 1
            log_msg("=" * 60)
            log_msg(f"치명적 에러 발생! ({retry_count}/{MAX_RETRIES}회)")
            log_msg(f"에러 내용: {e}")
            log_msg(traceback.format_exc())

            if retry_count < MAX_RETRIES:
                wait_min = random.uniform(20, 30)
                time.sleep(wait_min * 60)
            else:
                log_msg("최대 재시도 횟수 초과. 프로그램을 종료합니다.")
                log_msg("=" * 60)

        finally:
            if conn:
                try:
                    conn.close()
                except:
                    pass
            cleanup_temp_folders()
            gc.collect()

    print("전체 수집 완료")
    input("아무 키나 눌러 종료...")