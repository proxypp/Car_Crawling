import os
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time, random
#from urllib.parse import quote_plus
import subprocess
import multiprocessing
import csv
import pymysql
import datetime
import traceback
import undetected_chromedriver as uc
from fake_useragent import UserAgent
#from googletrans import Translator
import shutil
import uuid
import stat
import glob
import gc
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.core.os_manager import ChromeType
from urllib.parse import urlparse, quote
import argostranslate.package
import argostranslate.translate


# 1. 전역 변수 설정 (처음에는 None으로 설정)
BATCH_SIZE = 5
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "korea1_encar"
IS_TRANSLATE_READY = False

def log_msg(msg):
    # 오류 발생시 저장
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{timestamp}] {msg}")

# 번역기 초기화 함수 (프로그램 시작 시 1회 실행)
def setup_argos_translate():
    ##Argos 번역 라이브러리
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
    'ci.encar.com':        'korea1',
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


### 영문 기초 코드 값 받아오기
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

################################## 엔카 크롤링
# DB CONNECT 함수
# 2. DB 관련 함수 (안정성 강화)
def dbconncet():
    try:
        conn = pymysql.connect(
            host='192.168.10.120',
            user='root',
            password= '!@#$swit5678',
            port=3348,
            db='hub_one',
            charset='utf8',
            autocommit=True  # 자동 커밋 설정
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


def cleanup_temp_folders():
    """자신이 생성한 임시 폴더만 삭제 (다른 프로그램 것은 건드리지 않음)"""
    log_msg("임시 폴더 정리 시작...")
    base_path = r"C:\temp"

    # PROGRAM_ID로 시작하는 폴더만 찾기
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

def check_db_connection(conn):
    """DB 연결 상태 확인 및 재연결"""
    try:
        conn.ping(reconnect=True)
        return conn  # 정상이면 그대로 반환
    except Exception as e:
        log_msg(f"DB ping 실패, 재연결 시도: {e}")
        try:
            new_conn = dbconncet()
            if new_conn:
                log_msg("DB 재연결 성공")
                return new_conn  # 새 연결 반환
        except Exception as e2:
            log_msg(f"DB 재연결도 실패: {e2}")
        return conn  # 모든 게 실패해도 None 반환은 방지

# DB SELECT 함수
def select_info_data(conn, id_no, site):
    conn = check_db_connection(conn)
    id_no = str(id_no).strip() if id_no else ""
    site = str(site).strip() if site else ""
    if not id_no or not site:
        return "X"
    cur = None
    try:
        cur = conn.cursor()
        try:
            id_no_int = int(id_no)
            sql = "SELECT COUNT(*) FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s"
            cur.execute(sql, (id_no_int, site))
        except ValueError:
            sql = "SELECT COUNT(*) FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s"
            cur.execute(sql, (id_no, site))
        row = cur.fetchone()
        if row:
            count = int(row[0])
            if count > 0:
                return "O"
            else:
                return "X"
        else:
            return "X"
    except Exception as e:
        return "X"
    finally:
        if cur:
            try:
                cur.close()
            except:
                pass

# MODEL_ENG 가져오기
def select_info_data_excelOutData(conn, id_no, site):
    conn = check_db_connection(conn)
    cur = conn.cursor(pymysql.cursors.DictCursor)
    sql = "SELECT MODEL_ENG FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s LIMIT 1"
    cur.execute(sql, (id_no,site,))

    # 결과 가져오기
    row = cur.fetchone()
    return row["MODEL_ENG"] if row else ""

# # 정해진 가격 함수 가져오기
# def select_info_Price(conn):
#     cur = conn.cursor(pymysql.cursors.DictCursor)
#     sql = "SELECT REF_NUM1 FROM TB_BASE_CODE WHERE MAIN_CODE = 'PRICE' AND SUB_CODE <> 'MAIN' ORDER BY REF_NUM1"
#     cur.execute(sql)
#     rows = cur.fetchall()
#     result_list = []
#     for row in rows:
#         result_list.append(int(row['REF_NUM1']))
#     return result_list

# 크롤링 재시작 시간 받아오기
def select_restart_time(conn):
    # 예외 처리를 통해 DB 에러 발생 시 크롤러 중단 방지
    try:
        # with문을 사용하여 커서가 자동으로 닫히도록 처리
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            sql = "SELECT CAST(REF_STR1 AS CHAR) as 시, CAST(REF_STR2 AS CHAR) as 분, CAST(REF_STR3 AS CHAR) as 초 FROM TB_BASE_CODE WHERE MAIN_CODE = 'TIME' AND SUB_CODE = 'ENCAR'"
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
        return None  # 오류 발생 시 None이나 빈 리스트([])를 반환하도록 처리

# ① scrape_encar_selenium 함수 시작 직전 - 헬퍼 함수 추가
def is_restart_time(restart_times):
    """현재 시각이 DB 재시작 시각(HH:MM)과 일치하면 True — 초 단위 누락 방지"""
    if not restart_times:
        return False
    now_hm = datetime.datetime.now().strftime('%H:%M')   # ← 초 제거
    for t in restart_times:
        if t[:5] == now_hm:
            return True
    return False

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
                log_msg(f"★ 재시작 시각 [{t}] 도달!")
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
            log_msg(f"[대기 중] 남은 시간        : {hours}시간 {minutes}분 ({total_minutes}분)")
            if len(restart_times) > 1:
                log_msg(f"[대기 중] 전체 재시작 목록 : {restart_times}")
            log_msg("=" * 60)
            last_log_time = current_time

        time.sleep(check_interval)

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

# 현재 환율 계산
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
    ### 엔카 info 저장.
    try:
        insert_info_data(conn, car_info, chk_col, rate)
    except Exception as e:
        log_msg(f"INFO Insert Error: {e}")

    ### 엔카 opt 저장.
    try:
        insert_opt_data(conn, car_opt, chk_col)
    except Exception as e:
        log_msg(f"OPT Insert Error: {e}")

    ### 엔카 img 저장.
    try:
        insert_img_data(conn, car_img, chk_col)
    except Exception as e:
        log_msg(f"IMG Insert Error: {e}")

def insert_info_data(conn, car_info, chk_cols, rate):
    cur = conn.cursor()

    # 번역기 객체 생성
    # translator = Translator()

    now = datetime.datetime.now()
    for ind, row in enumerate(car_info):
        ### 차량 정보 저장.
        try:
            site = row[0]
            id_no = row[1]

            # 이미 존재하는 데이터 처리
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
                except Exception as e:
                    pass  # 업데이트 실패는 치명적이지 않음
                continue
            elif chk_cols[ind][1] in 'X':
                try:
                    # 데이터 전처리
                    CAR_YEAR = row[9].split("년")[0]
                    CAR_YEAR = "20" + str(CAR_YEAR)
                    CAR_MONTH = row[9].split("년")[1].split("월")[0]
                    DATE = CAR_YEAR + CAR_MONTH
                    DATE = DATE.replace(" ", "")
                    MILEAGE = row[10].replace(",", "").replace("km", "")
                    CC = row[11].replace(",", "").replace("cc", "")
                    Seats = row[17].replace("인승", "")
                    Price = row[4].replace("만원", "").replace(",", "")
                    PRICE_USD = "Ask"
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

                    make = row[2]
                    model = row[3]
                    # model_eng = translator.translate(row[3], src='ko', dest='en')
                    # model_eng = model_eng.text
                    # [변경] 번역 적용 (Argos)
                    model_eng = do_translate(row[3])
                    price = Price
                    car_no = row[8]
                    model_year = DATE
                    status = row[6]
                    vehicle_type = row[14]
                    fuel_type = row[12]
                    drive_type = row[5]
                    engine_power = CC
                    transmission = row[13]
                    steering = row[7]
                    color = row[15]
                    mileage = MILEAGE
                    location = row[19]
                    city = row[16]
                    seats = Seats
                    doors = row[20]
                    lien = row[18]
                    Chassis_No_info = row[21]
                    Length_info = row[22]
                    Width_info = row[23]
                    Height_info = row[24]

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
            except Exception as e:
                pass

# DB IMG INSERT 함수
def insert_img_data(conn, car_img, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(car_img):
        if chk_cols[ind][1] in 'X':
            try:
                img_arr = []
                img_arr = list(row)
                while len(img_arr) < 21:
                      img_arr.append("")
                sql = ("INSERT INTO CAR_IMG(ID_NO, IMG01, IMG02, IMG03, IMG04, IMG05, IMG06, IMG07, IMG08, IMG09, IMG10, IMG11, IMG12, IMG13, IMG14, IMG15, IMG16, IMG17, IMG18, IMG19, IMG20) "
                       "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
                cur.execute(sql, [img_arr[0], img_arr[1], img_arr[2], img_arr[3], img_arr[4], img_arr[5], img_arr[6], img_arr[7], img_arr[8], img_arr[9], img_arr[10]
                                            , img_arr[11], img_arr[12], img_arr[13], img_arr[14], img_arr[15], img_arr[16], img_arr[17], img_arr[18], img_arr[19], img_arr[20]])
                conn.commit()
            except Exception as e:
                pass

# 3. 엑셀파일 저장 함수
def excel_insert_data(conns, car_info, car_opt, car_img, chk_col, rate):
    ### csv 파일로 저장.
    folder_path = r"D:\car_data"
    os.makedirs(folder_path, exist_ok=True)
    today_yyyymmdd = datetime.datetime.today().strftime("%Y%m%d")
    base_name = "_KOREA1"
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

            #데이터 전처리
            CAR_YEAR = row[9].split("년")[0]
            CAR_YEAR = "20" + str(CAR_YEAR)
            CAR_MONTH = row[9].split("년")[1].split("월")[0]
            DATE = CAR_YEAR + CAR_MONTH
            DATE = DATE.replace(" ", "")
            MILEAGE = row[10].replace(",", "").replace("km", "")
            CC = row[11].replace(",", "").replace("cc", "")
            Seats = row[17].replace("인승", "")
            Price = row[4].replace("만원", "").replace(",", "")

            if rate and rate != 0 and Price != 0:
                try:
                    # 만원 당 달러 계산
                    krw_amount = Price
                    krw_amount = int(krw_amount) * 10000
                    usd_amount = round(krw_amount / rate)

                    # 금액 구간별 수수료 추가
                    if krw_amount <= 10000000:  # 1000만원 이하
                        usd_amount += 300
                    elif krw_amount <= 20000000:  # 1000만원 초과 ~ 2000만원 이하
                        usd_amount += 200
                    Price = usd_amount
                except:
                    print("환율 정보를 가져오지 못했습니다.")
                    Price = "Ask"
            else:
                print("환율 정보를 가져오지 못했습니다.")
                Price = "Ask"

            try:
                ### Model 영어 내역 가져오기
                model_name = select_info_data_excelOutData(conns, row[1], "Encar")
                if model_name == "":
                    model_name = row[3]

                ## 데이터 순서대로 넣기
                # Stock Id
                arr.append(row[1])
                # Chassis No
                arr.append(row[21])
                # Maker
                # arr.append(row[2])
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
                arr.append(CAR_YEAR)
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
                #arr.append(row[12])
                # Fuel = translator.translate(row[12], src='ko', dest='en')
                # arr.append(Fuel.text)

                Fuel = do_translate(row[12])
                arr.append(Fuel)

                # Transmission
                #arr.append(row[13])
                # Transmission = translator.translate(row[13], src='ko', dest='en')
                # arr.append(Transmission.text)

                Transmission = do_translate(row[13])
                arr.append(Transmission)

                # Color
                #arr.append(row[15])
                # Color = translator.translate(row[15], src='ko', dest='en')
                # arr.append(Color.text)

                Color = row[15]
                Color = Color.split('(')[0].strip()
                Color = do_translate(Color)
                arr.append(Color)

                # Steering
                arr.append(row[7])
                # Seats
                arr.append(Seats)
                # Number of doors
                arr.append(row[20])
                # drive type
                arr.append(row[5])
                # Price
                arr.append(Price)
                # Accessories
                arr.append(Accessories)
                # Image
                arr.append(image)
                # Length
                arr.append(row[22])
                # Width
                arr.append(row[23])
                # Height
                arr.append(row[24])

                ### data row에 추가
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
        # 기존 encar 파일 리스트
        # existing_files = [f for f in os.listdir(folder_path) if f.startswith(base_name) and f.endswith(extension)]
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

# 4. 크롤링 로직 (구조 개선)
# DRIVER 연결 함수
def setup_driver(headless=False):
    options = uc.ChromeOptions()

    #headless 모드 = 실행시 크롬 실행 안하고 동작
    if headless:
        options.add_argument("--headless=new")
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

# 함수 시작
def scrape_encar_selenium(keyword, conn, items_per_page=20):
    #global conn

    while True:  # 재시작을 위한 외부 루프
        start_time = datetime.datetime.now()  # 시작 시각 기록
        log_msg(f"크롤링 시작 시각: {start_time.strftime('%H:%M:%S')}")

        restart_times = select_restart_time(conn)
        log_msg(f"재시작 예정 시각: {restart_times}")

        # 1. 전체 페이지 수 계산 (임시 드라이버 사용)
        log_msg("전체 페이지 수 계산 시작...")
        total_pages = 1
        try:
            temp_driver = setup_driver(headless=True)  # 계산은 헤드리스로 빠르게
            temp_driver.get("https://www.encar.com/dc/dc_carsearchlist.do?carType=kor")
            time.sleep(3)
            try:
                all_count = temp_driver.find_element(By.CSS_SELECTOR, ".allcount > em").text
                all_count = int(all_count.replace(",", ""))
                total_pages = (all_count // items_per_page) + 1
                log_msg(f"총 차량 수: {all_count}, 총 페이지: {total_pages}")
            except:
                log_msg("페이지 수 계산 실패, 기본값 1로 설정")
            finally:
                force_close_driver(temp_driver)
        except Exception as e:
            log_msg(f"초기화 단계 에러: {e}")
            raise

        restart_flag = False  # ← 재시작 감지 플래그

        # 2. 배치 단위 크롤링 (드라이버 재시작 로직 적용)
        # BATCH_SIZE(5) 페이지씩 끊어서 실행
        for start_chunk in range(1, total_pages + 1, BATCH_SIZE):
            if restart_flag:
                log_msg("배치 루프 탈출, 1페이지부터 재시작")
                break

            end_chunk = min(start_chunk + BATCH_SIZE, total_pages + 1)
            log_msg(f"\n>>> 배치 시작: {start_chunk} ~ {end_chunk - 1} 페이지 (메모리 초기화)")

            driver = None
            try:
                # DB 연결 재확인
                conn = check_db_connection(conn)

                # 드라이버 실행 재시도(Retry) 로직 추가
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        driver = setup_driver(headless=False)
                        break  # 성공 시 탈출
                    except Exception as e:
                        log_msg(f"드라이버 시작 실패 ({attempt + 1}/{max_retries}): {e}")
                        time.sleep(5)
                        # 실패한 드라이버 정리 후 재시도
                        if driver: force_close_driver(driver)

                if not driver:
                    log_msg("드라이버 실행 최종 실패. 다음 배치로 넘어갑니다.")
                    continue

                # --- 페이지 루프 ---
                for page in range(start_chunk, end_chunk):
                    ###price_table = select_info_Price(conn)
                    ### 페이지 검색 조건
                    sel_make = select_MAKE(conn)

                    if restart_flag:
                        log_msg("페이지 루프 탈출")
                        break

                    log_msg(f"--- Page {page} 처리 중 ---")

                    # 데이터 담을 그릇 초기화
                    car_info = []
                    car_opt = []
                    car_img = []
                    chk_col = []

                    try:
                        base_url = f"https://www.encar.com/dc/dc_carsearchlist.do"
                        url = f'{base_url}#!{{"action": "(And.Hidden.N._.CarType.Y.)", "toggle": {{}}, "layer": "", "sort": "ModifiedDate", "page": {page}, "limit": {items_per_page}}}'
                        driver.get(url)

                        # 로딩 대기 (랜덤 딜레이)
                        time.sleep(random.uniform(2.5, 4.0))

                        items = driver.find_elements(By.CSS_SELECTOR, "#sr_normal > tr")
                        if not items:
                            log_msg("매물이 없습니다. (로딩 실패 또는 끝)")
                            continue

                        # --- 아이템 루프 ---
                        for idx, item in enumerate(items):
                            # 아이템 처리 시작 전 시간 체크
                            if is_restart_time(restart_times):
                                log_msg(f"설정 시각 도달 (Page {page}, Item {idx}) → 현재까지 수집된 데이터 저장 후 재시작")
                                restart_flag = True
                                break

                            id_no = ""
                            try:
                                # 1. 기본 정보 추출 (ID, Make 등)
                                try:
                                    id_no = item.get_attribute("data-impression").split("|")[0]
                                    ###############################################################################
                                    print(id_no)
                                except:
                                    continue  # ID 없으면 스킵

                                # 이미 DB에 있는지 확인
                                sel_result = select_info_data(conn, id_no, "Encar")

                                # 중복 체크 배열 저장
                                current_chk = [id_no, sel_result]

                                # 임시 저장소 생성
                                arr_car_info = ["Encar", id_no]
                                arr_car_opt = [id_no]
                                arr_car_img = [id_no]

                                # 제조사
                                try:
                                    make = item.find_element(By.CSS_SELECTOR, ".cls > strong").text
                                    print(make)
                                    if sel_make and sel_make not in make:
                                        print(f"검색 조건 불일치 (DB: {sel_make} / 현재: {make}) → 스킵")
                                        continue
                                except:
                                    make = ""
                                arr_car_info.append(make)

                                # 2. 상세 페이지 진입 (새 탭)
                                try:
                                    item.find_element(By.CSS_SELECTOR, ".inf > a").click()
                                    time.sleep(random.uniform(1.0, 1.5))
                                except:
                                    log_msg(f"클릭 실패 (ID: {id_no})")
                                    continue

                                # 탭 전환
                                if len(driver.window_handles) > 1:
                                    driver.switch_to.window(driver.window_handles[-1])

                                # === 상세 데이터 수집 ===
                                # 차명
                                d_name = ""
                                try:
                                    d_name = driver.find_element(By.CSS_SELECTOR, ".oZ_MhJKzq4").text
                                except:
                                    d_name = ""

                                arr_car_info.append(d_name)
                                print("1. 차명 : " + d_name)

                                #########################################################################
                                # 이미지 (최대 20개)
                                try:
                                    img_items = driver.find_elements(By.CSS_SELECTOR, ".swiper-wrapper > div")
                                    for img_item in img_items[1:21]:
                                        try:
                                            img_src = img_item.find_element(By.CSS_SELECTOR, "button > img").get_attribute(
                                                "data-src") or \
                                                      img_item.find_element(By.CSS_SELECTOR, "button > img").get_attribute(
                                                          "src")

                                            img_src = convert_to_short_url(img_src)
                                            arr_car_img.append(img_src)
                                            ###############################################################################
                                            print(img_src)
                                        except:
                                            arr_car_img.append("")
                                except:
                                    pass

                                # 이미지 갯수 맞추기
                                while len(arr_car_img) < 21: arr_car_img.append("")

                                # 가격
                                Price = 0
                                d_price = "0만원"
                                try:
                                    d_price = driver.find_element(By.CSS_SELECTOR, ".is4Ms_K_3M").text
                                    Price = int(d_price.replace("만원", "").replace(",", ""))
                                except:
                                    d_price = "0"

                                # 계약중 체크
                                if '계약' in d_price or '9999' in d_price:
                                    # 탭 닫고 스킵
                                    driver.close()
                                    driver.switch_to.window(driver.window_handles[0])
                                    continue

                                arr_car_info.append(d_price)
                                ########################################################################
                                print("2. 가격 : " + d_price)

                                # 구동 방식
                                drive = "4WD" if "4WD" in d_name else "2WD"
                                ########################################################################
                                arr_car_info.extend([drive, "Sale", "LHD"])
                                print("2륜/4륜 구분 : " + drive)

                                # 상세 스펙 (연식, 주행거리 등)
                                try:
                                    driver.find_element(By.CSS_SELECTOR, ".rwLLFeYcq5").click()
                                    specs = driver.find_elements(By.CSS_SELECTOR,
                                                                 ".DovpSUTlOX > ul > li")
                                    for spec in specs[:11]:
                                        d_spec = spec.find_element(By.CSS_SELECTOR, "span").text
                                        if "LPG" in d_spec:
                                            split_d_spec = d_spec.split("(")
                                            d_spec = split_d_spec[0]
                                        arr_car_info.append(d_spec)
                                        #######################################################################
                                        print(d_spec)
                                    try:
                                        driver.find_element(By.CSS_SELECTOR, ".BottomSheet-module_close_btn__FNC9C").click()
                                    except:
                                        pass
                                except:
                                    arr_car_info.extend([""] * 11)

                                arr_car_info.extend(["korea", ""])  # Location, Door

                                # 옵션 (최대 60개)
                                try:
                                    target_xpath = "//button[contains(., '옵션 모두보기')]"
                                    btn = driver.find_element(By.XPATH, target_xpath)

                                    for _ in range(5):  # 최대 10번 정도 스크롤 시도
                                        try:
                                            # 버튼이 화면에 존재하는지 체크
                                            btn = driver.find_element(By.XPATH, target_xpath)
                                            element_found = True
                                            break
                                        except:
                                            # 못 찾았으면 스크롤을 조금 더 내림
                                            driver.execute_script("window.scrollBy(0, 500);")
                                            time.sleep(0.5)

                                    # 클릭 실행
                                    driver.execute_script("arguments[0].click();", btn)

                                    time.sleep(1)
                                    if len(driver.window_handles) > 2:  # 옵션창이 새 탭이나 팝업인 경우
                                        driver.switch_to.window(driver.window_handles[-1])

                                    driver.find_element(By.CSS_SELECTOR, ".CZzs7VT1ci").click()
                                    #opts = driver.find_elements(By.CSS_SELECTOR, ".Ecs7uRHyva > li")

                                    xpath = "//button[contains(., '전체 옵션 보기')]/..//li[descendant::a]"

                                    # 요소들 찾기
                                    opts = driver.find_elements(By.XPATH, xpath)
                                    for opt in opts:
                                        try:
                                            if opt.text != "":
                                                t1 = opt.find_element(By.CSS_SELECTOR, "a > span:nth-child(2)").text
                                                t2 = opt.find_element(By.CSS_SELECTOR, "a > span:nth-child(3)").text
                                                opt_text = do_translate(t1 + " " + t2)
                                                arr_car_opt.append(opt_text)
                                                print(f"옵션 : " + opt_text)

                                                # arr_car_opt.append(f"{t1} {t2}")
                                                # print(f"옵션 : {t1} {t2}")
                                        except:
                                            pass
                                except:
                                    pass

                                while len(arr_car_opt) < 61: arr_car_opt.append("")

                                # 옵션창 닫기 시도 (뒤로가기 또는 탭닫기)
                                try:
                                    if len(driver.window_handles) > 2:
                                        driver.close()
                                        driver.switch_to.window(driver.window_handles[-1])
                                    else:
                                        # 상세페이지 내 레이어라면 닫기 버튼
                                        try:
                                            driver.find_element(By.CSS_SELECTOR, ".Header-module_btn__O8vtr Header-module_left__5GJVY_Header-module_ico_back__3L3ae").click()
                                        except:
                                            pass
                                except:
                                    pass

                                # 차대번호 등 기타
                                # (성능기록부 로직은 너무 복잡하고 에러가 많아 차대번호만 추출 시도)
                                chassis = ""
                                try:
                                    # 차대번호가 있으면 여기서 추출 (로직 단순화)
                                    pass
                                except:
                                    pass

                                arr_car_info.extend([chassis, "0", "0", "0"])  # Chassis, L, W, H

                                # 차량 변환 값 다시 가져오기
                                #Price = int(d_price.replace("만원", "").replace(",", ""))
                                # #arr = select_info_Price(conn)
                                # print("가격 : " + str(Price) + "에서")
                                # # for i in arr:
                                # #     if i < Price:
                                # #         pass
                                # #     elif i >= Price:
                                # #         Price = i
                                # #         break
                                # # arr_car_info.append(Price)
                                # converted_price = Price  # 기본값: 변환 못해도 원래 가격 유지
                                # for p in price_table:
                                #     if p >= Price:
                                #         converted_price = p
                                #         break  # 찾으면 즉시 탈출
                                # # break 없이 끝나도 converted_price = Price 로 안전
                                # arr_car_info.append(converted_price)
                                # print(str(converted_price) + "으로 변환")

                                # 잠시 대기
                                time.sleep(random.uniform(1.5, 2.0))

                                # === 상세 탭 닫기 ===
                                if driver.current_window_handle != driver.window_handles[0]:
                                    driver.close()
                                driver.switch_to.window(driver.window_handles[0])

                                # 데이터 수집 완료
                                car_info.append(arr_car_info)
                                car_opt.append(arr_car_opt)
                                car_img.append(arr_car_img)
                                chk_col.append(current_chk)

                            except Exception as e:
                                log_msg(f"개별 차량 처리 중 에러 (ID: {id_no}): {e}")
                                # 에러나면 탭 정리하고 메인으로 복귀
                                while len(driver.window_handles) > 1:
                                    driver.switch_to.window(driver.window_handles[-1])
                                    driver.close()
                                driver.switch_to.window(driver.window_handles[0])
                                continue

                        # --- 페이지 단위 저장 (Page End) ---
                        if car_info:
                            rate = get_exchange_rate()
                            log_msg(f"페이지 {page} 저장 시작 (데이터 {len(car_info)}건)")
                            db_insert(conn, car_info, car_opt, car_img, chk_col, rate)
                            excel_insert_data(conn, car_info, car_opt, car_img, chk_col, rate)

                    except Exception as e:
                        log_msg(f"페이지 {page} 전체 에러: {traceback.format_exc()}")
                        # 페이지 에러 시에도 브라우저 탭 정리
                        while len(driver.window_handles) > 1:
                            driver.switch_to.window(driver.window_handles[-1])
                            driver.close()
                        driver.switch_to.window(driver.window_handles[0])

            except Exception as e:
                log_msg(f"드라이버/네트워크 치명적 에러: {e}")
                log_msg("크롤링을 중단하고 메인으로 반환합니다...")
                raise

            finally:
                # 배치 종료 후 반드시 드라이버 종료 (메모리 해제)
                if driver:
                    try:
                        force_close_driver(driver)
                        time.sleep(3)
                        log_msg("드라이버 정상 종료 (메모리 정리)")
                    except:
                        pass
                time.sleep(10)

        # ── 외부 루프 판단 ──────────────────────────────────────
        if not restart_flag:
            log_msg("전체 페이지 크롤링 완료.")
            wait_until_restart_time(restart_times)  # ★ 설정 시각까지 대기
        else:
            log_msg(f"재시작 시각({restart_times}) 도달 → 65초 대기 후 1페이지부터 재시작...")
            time.sleep(65)


# ==========================================
# 5. 메인 실행부
# ==========================================
if __name__ == "__main__":
    multiprocessing.freeze_support()
    cleanup_temp_folders()
    setup_argos_translate()

    MAX_RETRIES = 3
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

            log_msg(f"DB 연결 성공. Encar 크롤링 시작합니다. (시도 {retry_count + 1}/{MAX_RETRIES})")
            retry_count = 0
            load_custom_dict_from_db(conn)
            scrape_encar_selenium("", conn, items_per_page=20)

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
                log_msg(f"{wait_min:.1f}분 후 재시작 시도...")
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

    print("전체 수집 완료!")
    input("아무 키나 눌러 종료...")