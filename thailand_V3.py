import os
import requests
from selenium.common import ElementClickInterceptedException, StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
import time, random
from urllib.parse import urlparse, quote
import csv
import pymysql
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import multiprocessing
from selenium.webdriver.support import expected_conditions as EC
import datetime
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.core.os_manager import ChromeType
import shutil
import uuid
import stat
import gc
import subprocess
import traceback
import pandas as pd
import psutil
import re
import sys
import glob
import ctypes

sys.stdout.reconfigure(line_buffering=True)

# 1. 전역 변수 설정 (처음에는 None으로 설정)
BATCH_SIZE = 3
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "thailand_sbt"
#RESTART_TIME = "00:02:00"
CROWRING_SEQ = 1
CSV_SAVED_FOR_CURRENT_SEQ = False
LAST_RUN_DATE = None
PRICE_ADJUST_RULES = []
PRICE_ADJUST_RULES2 = []
PRICE_RULES_LOADED = False
PRICE_RULES2_LOADED = False
CHROME_MAIN_VERSION = 150

def disable_quickedit():
    """Windows CMD 빠른 편집 모드 비활성화 - 클릭으로 인한 멈춤 방지"""
    if sys.platform != "win32":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        STD_INPUT_HANDLE = -10
        ENABLE_EXTENDED_FLAGS = 0x0080
        ENABLE_QUICK_EDIT_MODE = 0x0040
        ENABLE_MOUSE_INPUT = 0x0010

        handle = kernel32.GetStdHandle(STD_INPUT_HANDLE)
        mode = ctypes.c_uint()
        kernel32.GetConsoleMode(handle, ctypes.byref(mode))

        # QuickEdit + Mouse input 끄고, Extended flags 켜기(이게 있어야 적용됨)
        new_mode = (mode.value & ~ENABLE_QUICK_EDIT_MODE & ~ENABLE_MOUSE_INPUT) | ENABLE_EXTENDED_FLAGS
        kernel32.SetConsoleMode(handle, new_mode)
        log_msg("빠른 편집 모드 비활성화 완료 (클릭 멈춤 방지)")
    except Exception as e:
        log_msg(f"빠른 편집 모드 비활성화 실패(무시): {e}")

def load_price_adjust_rules(conn):
    """TB_BASE_CODE PRICE_SBT 구간별 조정값 로드. [(상한, 조정값)] 오름차순"""
    rules = []
    try:
        conn = check_db_connection(conn)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT SUB_CODE, REF_NUM1 FROM TB_BASE_CODE "
                "WHERE MAIN_CODE = 'PRICE_SBT' ORDER BY CAST(SUB_CODE AS UNSIGNED) ASC"
            )
            for sub_code, ref in cur.fetchall():
                upper = float(sub_code)        # 10000, 20000, 30000, 99999
                adjust = float(ref) if ref not in (None, "") else 0.0
                rules.append((upper, adjust))
        log_msg(f"RU 가격 조정 규칙 로드: {rules}")
    except Exception as e:
        log_msg(f"RU 가격 조정 규칙 로드 실패: {e}")
    return rules

def load_price_adjust_rules2(conn):
    """TB_BASE_CODE PRICE_SBT 구간별 조정값 로드. [(상한, 조정값)] 오름차순"""
    rules = []
    try:
        conn = check_db_connection(conn)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT SUB_CODE, REF_NUM1 FROM TB_BASE_CODE "
                "WHERE MAIN_CODE = 'PRICE_SBT2' ORDER BY CAST(SUB_CODE AS UNSIGNED) ASC"
            )
            for sub_code, ref in cur.fetchall():
                upper = float(sub_code)        # 10000, 20000, 30000, 99999
                adjust = float(ref) if ref not in (None, "") else 0.0
                rules.append((upper, adjust))
        log_msg(f"DM 가격 조정 규칙 로드: {rules}")
    except Exception as e:
        log_msg(f"DM 가격 조정 규칙 로드 실패: {e}")
    return rules

def get_price_adjust(price_value, rules):
    """price_value(숫자)가 속한 구간의 조정값 반환"""
    if not rules:
        return 0.0
    for upper, adjust in rules:   # 오름차순
        if price_value <= upper:
            return adjust
    return rules[-1][1]

def calc_price_adj(price_str, rules):
    """SBT는 이미 USD 표기 → 환율 변환 없이 구간 조정값만 가산"""
    try:
        if price_str in ("", "Ask"):
            return "Ask"
        base = float(price_str)
        return str(int(round(base + get_price_adjust(base, rules))))
    except:
        return "Ask"

class MaintenanceDetected(Exception):
    """SBT 점검 페이지 감지 시 발생시키는 예외"""
    pass

def is_maintenance_page(driver):
    """SBT 점검(sorry) 페이지 감지"""
    try:
        current_url = driver.current_url.lower()
        if "sorry.sbtjapan" in current_url:
            return True
        # 추가 안전장치
        try:
            body_text = driver.find_element(By.TAG_NAME, "body").text.lower()
            if "please visit us again later" in body_text:
                return True
        except:
            pass
    except:
        pass
    return False

def init_crowring_seq(conn):
    """프로그램 시작 시 DB의 MAX SEQ + 1로 초기화 (재시작 안전)"""
    try:
        conn = check_db_connection(conn)
        cur = conn.cursor()
        cur.execute("SELECT COALESCE(MAX(CROWRING_SEQ), 0) + 1 FROM CAR_INFO WHERE SITE = 'SBT'")
        row = cur.fetchone()
        cur.close()
        next_seq = int(row[0]) if row and row[0] else 1
        log_msg(f"CROWRING_SEQ 초기화: {next_seq}")
        return next_seq
    except Exception as e:
        log_msg(f"SEQ 초기화 실패, 1로 시작: {e}")
        return 1

def save_csv_safely(conn, seq, reason="정상", date_str=None, force=False):
    """CSV 저장 + 중복 저장 방지.
       force=True면 플래그 무시하고 출력하되, 플래그를 세우지 않음(중간 출력용)."""
    global CSV_SAVED_FOR_CURRENT_SEQ

    if CSV_SAVED_FOR_CURRENT_SEQ and not force:
        log_msg(f"[{reason}] SEQ={seq}는 이미 CSV 저장됨 → 스킵")
        return

    # 정상 완주 / 자정 중간출력이 아니면 기존 파일 보존
    if reason not in ("정상 종료", "자정 중간출력"):
        log_msg(f"[{reason}] 비정상 종료 → CSV 덮어쓰기 스킵 (이전 파일 보존)")
        return

    log_msg("=" * 60)
    log_msg(f"[{reason}] CSV 저장 시작 (SEQ={seq}, 일자={date_str or '오늘'})")
    try:
        conn = check_db_connection(conn)
        # RU
        excel_insert_data(conn, seq, date_str, do_sweep=(reason == "정상 종료"))
        # DM
        excel_insert_data2(conn, seq, date_str)
        if not force:
            CSV_SAVED_FOR_CURRENT_SEQ = True
        log_msg(f"[{reason}] CSV 저장 완료 (SEQ={seq})")
    except Exception as e:
        log_msg(f"[{reason}] CSV 저장 실패: {e}")
        log_msg(traceback.format_exc())
    log_msg("=" * 60)

def log_msg(msg):
    """로그 출력 함수"""
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{timestamp}] {msg}")

### 이미지 경로 로컬 변경
DOMAIN_MAP = {
    'img.sbtjapan.com':    'thailand',
}

CHAR_CODE_MAP = {
    '0': '30', '1': '31', '2': '32', '3': '33', '4': '34',
    '5': '35', '6': '36', '7': '37', '8': '38', '9': '39',
    'A': '41', 'B': '42', 'C': '43', 'D': '44', 'E': '45',
    'F': '46', 'G': '47', 'H': '48', 'I': '49', 'J': '4A',
    'K': '4B', 'L': '4C', 'M': '4D', 'N': '4E', 'O': '4F',
    'P': '50', 'Q': '51', 'R': '52', 'S': '53', 'T': '54',
    'U': '55', 'V': '56', 'W': '57', 'X': '58', 'Y': '59',
    'Z': '5A'
}

def convert_id_no(id_no):
    result = []
    for char in str(id_no).upper():
        code = CHAR_CODE_MAP.get(char, '')
        result.append(code)
    return ''.join(result)

def normalize_year(year_str):
    if "/" in year_str:
        y, m = year_str.split("/", 1)
        return y + m.zfill(2)  # 7 → 07
    return year_str

def decode_id_no(converted_id_no):
    CHAR_CODE_MAP_REVERSE = {v: k for k, v in CHAR_CODE_MAP.items()}  # ← 누락됨
    result = []
    for i in range(0, len(converted_id_no), 2):
        code = converted_id_no[i:i+2]
        char = CHAR_CODE_MAP_REVERSE.get(code, '')
        result.append(char)
    return ''.join(result)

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

# # 크롤링 재시작 시간 받아오기
# def select_restart_time(conn):
#     try:
#         log_msg(f"재시작 시각(고정): {RESTART_TIME}")
#         return [RESTART_TIME]
#     except Exception as e:
#         log_msg(f"시간 조회 중 오류 발생: {e}")
#         return []
#
# def is_restart_time(restart_times):
#     """현재 시각(HH:MM)이 DB 재시작 시각 목록과 일치하면 True"""
#     if not restart_times:
#         return False
#     now_hm = datetime.datetime.now().strftime('%H:%M')
#     for t in restart_times:
#         if t[:5] == now_hm:
#             return True
#     return False
#
# def wait_until_restart_time(conn, restart_times):
#     """다음 재시작 시각이 될 때까지 대기"""
#     if not restart_times:
#         log_msg("재시작 시각이 설정되지 않아 즉시 재시작합니다.")
#         return
#
#     log_msg(f"수집 완료. 다음 재시작 시각({restart_times}) 까지 대기 중...")
#     log_msg("=" * 60)
#
#     check_interval = 60        # 1분마다 시각 체크 (정확도 유지)
#     log_interval   = 60 * 60   # 60분마다 로그 출력
#     last_log_time  = 0         # 마지막 로그 출력 시각 (epoch)
#
#     while True:
#         now     = datetime.datetime.now()
#         now_hm  = now.strftime('%H:%M')
#
#         # ── 재시작 시각 도달 체크 ──────────────────────────────
#         for t in restart_times:
#             if t[:5] == now_hm:
#                 log_msg("=" * 60)
#                 log_msg(f" 재시작 시각 [{t}] 도달!")
#                 log_msg(f" 현재 시각  : {now.strftime('%Y-%m-%d %H:%M:%S')}")
#                 log_msg(f" 65초 후 크롤링을 재시작합니다...")
#                 log_msg("=" * 60)
#                 time.sleep(65)  # 같은 분 중복 감지 방지
#                 return
#
#         # ── 다음 재시작 시각까지 남은 시간 계산 ────────────────
#         next_times = []
#         for t in restart_times:
#             h, m, s = map(int, t.split(':'))
#             target = now.replace(hour=h, minute=m, second=0, microsecond=0)
#             if target <= now:
#                 target += datetime.timedelta(days=1)  # 이미 지난 시각이면 내일로
#             next_times.append((target, t))
#
#         nearest_dt, nearest_t = min(next_times, key=lambda x: x[0])
#         remaining      = nearest_dt - now
#         total_seconds  = int(remaining.total_seconds())
#         total_minutes  = total_seconds // 60
#         hours          = total_minutes // 60
#         minutes        = total_minutes % 60
#
#         # ── 10분마다 로그 출력 ──────────────────────────────────
#         current_time = time.time()
#         if current_time - last_log_time >= log_interval:
#             log_msg(f"[대기 중] 남은 시간           : {hours}시간 {minutes}분 ({total_minutes}분)")
#             if len(restart_times) > 1:
#                 log_msg(f"[대기 중] 전체 재시작 목록 : {restart_times}")
#             log_msg("=" * 60)
#             last_log_time = current_time
#             try:
#                 new_times = select_restart_time(conn)
#                 if new_times and new_times != restart_times:
#                     log_msg(f"재시작 시각 변경 감지: {restart_times} → {new_times}")
#                     restart_times = new_times
#             except Exception as e:
#                 log_msg(f"재시작 시각 재조회 실패(무시): {e}")
#
#         time.sleep(check_interval)  # 1분마다 루프 체크

######################## SBT THAILAND 크롤링
# DB CONNECT 함수
def dbconncet():
    try:
        conn = pymysql.connect(
            host='192.168.219.101',
            user='root',
            password='!@#$swit5678',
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
        #     autocommit=True
        # )
        return conn
    except Exception as e:
        log_msg(f"DB 연결 실패: {e}")
        return None  # None 반환으로 안전하게 처리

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

# DB SELECT 함수
def select_info_data(conn, id_no, site):
    result = "X"
    try:
        with conn.cursor() as cur:
            sql = "SELECT COUNT(*) FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s"
            cur.execute(sql, (id_no, site))
            row = cur.fetchone()
            if row and int(row[0]) > 0:
                result = "O"
    except Exception as e:
        log_msg(f"select_info_data 에러 (id_no={id_no}): {e}")
    return result

def wait_until_midnight():
    """다음 00:02:00까지 대기"""
    now = datetime.datetime.now()
    # 오늘 00:02가 아직 안 지났으면 오늘, 지났으면 내일
    target = now.replace(hour=0, minute=2, second=0, microsecond=0)
    if target <= now:
        target += datetime.timedelta(days=1)

    log_msg("=" * 60)
    log_msg(f"다음 재시작 시각({target.strftime('%Y-%m-%d %H:%M:%S')})까지 대기")
    log_msg("=" * 60)

    check_interval = 60
    log_interval = 60 * 60
    last_log_time = 0

    while True:
        now = datetime.datetime.now()
        if now >= target:
            log_msg("=" * 60)
            log_msg(f" 재시작 시각 도달! 새 사이클 시작...")
            log_msg("=" * 60)
            return

        remaining = target - now
        total_seconds = int(remaining.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60

        current_time = time.time()
        if current_time - last_log_time >= log_interval:
            log_msg(f"[대기 중] 남은 시간: {hours}시간 {minutes}분 (00:02까지)")
            last_log_time = current_time

        time.sleep(check_interval)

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

# DB INSERT CALL 함수
def db_insert(conn, car_info, car_opt, car_img, chk_col):
    ### info 저장.
    conn = check_db_connection(conn)
    try:
        insert_info_data(conn, car_info, chk_col)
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
def insert_info_data(conn, car_info, chk_cols):
    global PRICE_ADJUST_RULES, PRICE_ADJUST_RULES2
    global PRICE_RULES_LOADED, PRICE_RULES2_LOADED

    if not PRICE_RULES_LOADED:
        PRICE_ADJUST_RULES = load_price_adjust_rules(conn)
        PRICE_RULES_LOADED = True
    if not PRICE_RULES2_LOADED:
        PRICE_ADJUST_RULES2 = load_price_adjust_rules2(conn)
        PRICE_RULES2_LOADED = True

    cur = conn.cursor()
    now = datetime.datetime.now()

    for ind, row in enumerate(car_info):
        ### 차량 정보 저장.
        id_no = ""
        try:
            site = row[0]
            id_no = row[1]
            upd_transmission = row[12]
            id_no_be = decode_id_no(id_no[1:] if id_no.startswith("T") else id_no)
            model = row[3]

            # Registration 추출 (arr_car_info[25])
            registration = ""
            try:
                registration = row[25] if len(row) > 25 else ""
            except:
                registration = ""

            # Grade 추출 (arr_car_info[26])
            Grade = ""
            try:
                Grade = row[26] if len(row) > 26 else ""
            except:
                Grade = ""

            # 이미 존재하면 날짜만 업데이트
            if chk_cols[ind][1] == 'O':
                # car_info update
                try:
                    PRICE = ""
                    if row[4] != "" and row[4] != "Ask":
                        PRICE = row[4].replace(",", "").replace("USD", "")

                    # 조정값 적용한 PRICE 계산
                    PRICE_RU = calc_price_adj(PRICE, PRICE_ADJUST_RULES)  # RU
                    PRICE_DM = calc_price_adj(PRICE, PRICE_ADJUST_RULES2)  # DM

                    sql = ("UPDATE CAR_INFO SET UPD_DT = %s, PRICE = %s, PRICE_RU = %s, PRICE_DM = %s, "
                           "CROWRING_SEQ = %s, CUR_USE_YN = %s, TRANSMISSION = %s, MODEL = %s, GRADE = %s, "
                           "REGISTRATION = COALESCE(NULLIF(REGISTRATION, ''), %s) "
                           "WHERE SITE = %s AND ID_NO = %s")
                    cur.execute(sql, [now, PRICE, PRICE_RU, PRICE_DM, CROWRING_SEQ, 'Y',
                                      upd_transmission, model, Grade, registration, 'SBT', id_no])
                    conn.commit()
                except Exception as e:
                    log_msg(f"Update Row Error (ID: {id_no}): {e}")
            # 신규 데이터 Insert
            elif chk_cols[ind][1] == 'X':
                try:
                    PRICE = ""
                    if row[4] != "" and row[4] != "Ask":
                        PRICE = row[4].replace(",", "").replace("USD", "")

                    MILEAGE = ""
                    if row[10] != "":
                        MILEAGE = row[10].replace(",", "").replace("km", "")
                    CC = ''
                    if row[15] != "":
                        CC = row[15].replace(",", "").replace("cc", "")

                    PRICE_RU = calc_price_adj(PRICE, PRICE_ADJUST_RULES)
                    PRICE_DM = calc_price_adj(PRICE, PRICE_ADJUST_RULES2)

                    make = row[2]
                    car_no = row[8]
                    model_year = row[9]
                    status = row[6]
                    vehicle_type = row[14]
                    fuel_type = row[11]
                    drive_type = row[5]
                    engine_power = CC
                    transmission = row[12]
                    steering = row[7]
                    color = row[16]
                    mileage = MILEAGE
                    location = row[19]
                    city = ""
                    seats = row[18]
                    doors = row[20]
                    lien = ""
                    Chassis_No_info = ""
                    Length_info = row[22]
                    Width_info = row[23]
                    Height_info = row[24]

                    #car_info insert
                    sql = "INSERT INTO CAR_INFO(SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, LIEN, CRE_DT, CHASSIS_NO, LENGTH, WIDTH, HEIGHT, PRICE_RU, PRICE_DM, ID_NO_SBT, CROWRING_SEQ, CUR_USE_YN, REGISTRATION, GRADE) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    cur.execute(sql, [site, id_no, make, model, PRICE, car_no, model_year, status, vehicle_type, fuel_type, drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors, lien, now, Chassis_No_info, Length_info, Width_info, Height_info, PRICE_RU, PRICE_DM, id_no_be, CROWRING_SEQ, 'Y', registration, Grade])
                    conn.commit()
                except Exception as e:
                    log_msg(f"Info Insert Row Error (ID: {id_no}): {e}")
        except Exception as e:
            log_msg(f"Info Loop Error (ID: {id_no}): {e}")


# DB OPT INSERT 함수
def insert_opt_data(conn, car_opt, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(car_opt):
        try:
            opt_arr = list(row)
            id_no = str(opt_arr[0]).strip() if opt_arr else ""

            # ID_NO 없으면 스킵
            if not id_no:
                log_msg("옵션 row에 ID_NO 없음 → 스킵")
                continue

            # 길이 보정 (IndexError 방지)
            while len(opt_arr) < 61:
                opt_arr.append("")

            # 옵션값이 전부 비어 있으면 기존 데이터 덮어쓰기 방지 → 스킵
            if not any(str(v).strip() for v in opt_arr[1:61]):
                log_msg(f"옵션 전부 빈 값 → UPSERT 스킵 (ID: {id_no})")
                continue

            cols = "ID_NO, " + ", ".join([f"OPT{str(i).zfill(2)}" for i in range(1, 61)])
            placeholders = ", ".join(["%s"] * 61)
            updates = ", ".join([f"OPT{str(i).zfill(2)} = VALUES(OPT{str(i).zfill(2)})" for i in range(1, 61)])
            sql = (f"INSERT INTO CAR_OPT({cols}) VALUES({placeholders}) "
                   f"ON DUPLICATE KEY UPDATE {updates}")
            cur.execute(sql, [opt_arr[i] for i in range(0, 61)])
            conn.commit()
        except Exception as e:
            log_msg(f"Opt Loop Error: {e}")

# DB IMG INSERT 함수
def insert_img_data(conn, car_img, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(car_img):
        try:
            img_arr = list(row)
            id_no = str(img_arr[0]).strip() if img_arr else ""

            # ID_NO 없으면 스킵
            if not id_no:
                log_msg("이미지 row에 ID_NO 없음 → 스킵")
                continue

            while len(img_arr) < 21:
                img_arr.append("")

            # 이미지가 전부 비어 있으면 기존 데이터 덮어쓰기 방지 → 스킵
            if not any(str(v).strip() for v in img_arr[1:21]):
                log_msg(f"이미지 전부 빈 값 → UPSERT 스킵 (ID: {id_no})")
                continue

            cols = "ID_NO, " + ", ".join([f"IMG{str(i).zfill(2)}" for i in range(1, 21)])
            placeholders = ", ".join(["%s"] * 21)
            updates = ", ".join([f"IMG{str(i).zfill(2)} = VALUES(IMG{str(i).zfill(2)})" for i in range(1, 21)])
            sql = (f"INSERT INTO CAR_IMG({cols}) VALUES({placeholders}) "
                   f"ON DUPLICATE KEY UPDATE {updates}")
            cur.execute(sql, [img_arr[i] for i in range(0, 21)])
            conn.commit()
        except Exception as e:
            log_msg(f"Img Loop Error: {e}")

def excel_insert_data(conn, current_seq, date_str=None, do_sweep=True):
    """현재 사이클(CROWRING_SEQ = current_seq, CUR_USE_YN = 'Y') 데이터를
       date_str(YYYYMMDD) 일자로 CSV 저장. 없으면 오늘 날짜."""

    if date_str is None:
        date_str = datetime.datetime.today().strftime("%Y%m%d")

    # 현재 CROWRING_SEQ 빼고는 USE_YN은 N으로 지정
    if do_sweep:
        try:
            cur = conn.cursor()
            sql = "UPDATE CAR_INFO SET CUR_USE_YN = 'N' WHERE SITE = 'SBT' AND CROWRING_SEQ != %s"
            cur.execute(sql, [current_seq])
            conn.commit()
        except Exception as e:
            log_msg(f"CUR_USE_YN 업데이트 중 에러 발생: {e}")
    else:
        log_msg("중간 출력 → CUR_USE_YN sweep 스킵 (재고 보호)")

    folder_path = r"D:\ru\car_data_tai"
    folder_path2 = r"D:\car_data"
    os.makedirs(folder_path, exist_ok=True)
    os.makedirs(folder_path2, exist_ok=True)
    file_path = os.path.join(folder_path, f"{date_str}_thailand.csv")
    file_path2 = os.path.join(folder_path2, f"{date_str}_thailand.csv")

    # SQL 단에서 OPT01~60, IMG01~20을 '|'로 합쳐서 가져오기 (네트워크 전송량 절감)
    opt_args = ", ".join([f"NULLIF(o.OPT{str(i).zfill(2)}, '')" for i in range(1, 61)])
    img_args = ", ".join([f"NULLIF(g.IMG{str(i).zfill(2)}, '')" for i in range(1, 21)])

    sql = f"""
        SELECT 
            i.ID_NO AS `Stock Id`,
            COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
            COALESCE(i.MAKE, '') AS Maker,
            COALESCE(i.MODEL, '') AS Model,
            COALESCE(i.GRADE, '') AS Grade,
            COALESCE(i.MODEL_YEAR, '') AS Year,
            COALESCE(i.REGISTRATION, '') AS Registration,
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
            COALESCE(i.PRICE_RU, '') AS Price,
            COALESCE(CONCAT_WS('|', {opt_args}), '') AS Accessories,
            COALESCE(CONCAT_WS('|', {img_args}), '') AS Image,
            COALESCE(i.LENGTH, '') AS Length,
            COALESCE(i.WIDTH, '') AS Width,
            COALESCE(i.HEIGHT, '') AS Height
        FROM CAR_INFO i
        LEFT JOIN CAR_OPT o ON i.ID_NO = o.ID_NO
        LEFT JOIN CAR_IMG g ON i.ID_NO = g.ID_NO
        WHERE i.SITE = 'SBT'
          AND i.CROWRING_SEQ = %s
          AND i.CUR_USE_YN = 'Y'
          AND IFNULL(i.MODEL_YEAR, '') <> ''
    """
    conn = check_db_connection(conn)

    try:
        start_time = time.time()
        df = pd.read_sql_query(sql, conn, params=[current_seq])
        load_sec = time.time() - start_time
        log_msg(f"DB 조회 완료: {len(df)}건 ({load_sec:.1f}초)")

        if len(df) == 0:
            log_msg(f"SEQ={current_seq}에 해당하는 데이터가 없습니다.")
            return

        write_start = time.time()
        # 1) D:\car_data_tai 에 저장 (여긴 1건만 유지)
        df.to_csv(
            file_path,
            mode='w',
            index=False,
            header=True,
            encoding='utf-8-sig'
        )

        # 2) D:\car_data 에 저장 (여긴 그냥 저장만, 삭제 없음)
        df.to_csv(
            file_path2,
            mode='w',
            index=False,
            header=True,
            encoding='utf-8-sig'
        )
        write_sec = time.time() - write_start
        log_msg(f"CSV 저장 완료: {file_path} ({len(df)}건, SEQ={current_seq}, 쓰기 {write_sec:.1f}초)")

        # 폴더 안에서 방금 저장한 파일 1건만 남기고 나머지 삭제
        try:
            keep = os.path.abspath(file_path)  # 방금 저장한 파일 (보존 대상)
            for f in glob.glob(os.path.join(folder_path, "*.csv")):
                if os.path.abspath(f) != keep:
                    os.remove(f)
                    log_msg(f"이전 파일 삭제: {f}")
        except Exception as e:
            log_msg(f"이전 파일 정리 실패: {e}")

    except Exception as e:
        log_msg(f"CSV 저장 실패: {e}")
        log_msg(traceback.format_exc())

def excel_insert_data2(conn, current_seq, date_str=None):
    """현재 사이클(CROWRING_SEQ = current_seq, CUR_USE_YN = 'Y') 데이터를
       date_str(YYYYMMDD) 일자로 CSV 저장. 없으면 오늘 날짜."""

    if date_str is None:
        date_str = datetime.datetime.today().strftime("%Y%m%d")

    folder_path = r"D:\dm\car_data_tai"
    os.makedirs(folder_path, exist_ok=True)
    file_path = os.path.join(folder_path, f"{date_str}_thailand.csv")

    # SQL 단에서 OPT01~60, IMG01~20을 '|'로 합쳐서 가져오기 (네트워크 전송량 절감)
    opt_args = ", ".join([f"NULLIF(o.OPT{str(i).zfill(2)}, '')" for i in range(1, 61)])
    img_args = ", ".join([f"NULLIF(g.IMG{str(i).zfill(2)}, '')" for i in range(1, 21)])

    sql = f"""
        SELECT 
            i.ID_NO AS `Stock Id`,
            COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
            COALESCE(i.MAKE, '') AS Maker,
            COALESCE(i.MODEL, '') AS Model,
            COALESCE(i.GRADE, '') AS Grade,
            COALESCE(i.MODEL_YEAR, '') AS Year,
            COALESCE(i.REGISTRATION, '') AS Registration,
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
            COALESCE(i.PRICE_DM, '') AS Price,
            COALESCE(CONCAT_WS('|', {opt_args}), '') AS Accessories,
            COALESCE(CONCAT_WS('|', {img_args}), '') AS Image,
            COALESCE(i.LENGTH, '') AS Length,
            COALESCE(i.WIDTH, '') AS Width,
            COALESCE(i.HEIGHT, '') AS Height
        FROM CAR_INFO i
        LEFT JOIN CAR_OPT o ON i.ID_NO = o.ID_NO
        LEFT JOIN CAR_IMG g ON i.ID_NO = g.ID_NO
        WHERE i.SITE = 'SBT'
          AND i.CROWRING_SEQ = %s
          AND i.CUR_USE_YN = 'Y'
          AND IFNULL(i.MODEL_YEAR, '') <> ''
    """
    conn = check_db_connection(conn)

    try:
        start_time = time.time()
        df = pd.read_sql_query(sql, conn, params=[current_seq])
        load_sec = time.time() - start_time
        log_msg(f"DB 조회 완료: {len(df)}건 ({load_sec:.1f}초)")

        if len(df) == 0:
            log_msg(f"SEQ={current_seq}에 해당하는 데이터가 없습니다.")
            return

        write_start = time.time()
        # 1) D:\car_data_tai 에 저장 (여긴 1건만 유지)
        df.to_csv(
            file_path,
            mode='w',
            index=False,
            header=True,
            encoding='utf-8-sig'
        )

        write_sec = time.time() - write_start
        log_msg(f"CSV 저장 완료: {file_path} ({len(df)}건, SEQ={current_seq}, 쓰기 {write_sec:.1f}초)")

        # 폴더 안에서 방금 저장한 파일 1건만 남기고 나머지 삭제
        try:
            keep = os.path.abspath(file_path)  # 방금 저장한 파일 (보존 대상)
            for f in glob.glob(os.path.join(folder_path, "*.csv")):
                if os.path.abspath(f) != keep:
                    os.remove(f)
                    log_msg(f"이전 파일 삭제: {f}")
        except Exception as e:
            log_msg(f"이전 파일 정리 실패: {e}")

    except Exception as e:
        log_msg(f"CSV 저장 실패: {e}")
        log_msg(traceback.format_exc())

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
    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")
    options.page_load_strategy = 'eager'

    try:
        # detected_version = None
        # try:
        #     version_string = ChromeDriverManager(chrome_type=ChromeType.GOOGLE).driver.get_browser_version_from_os()
        #     detected_version = int(version_string.split('.')[0])
        #     log_msg(f"OS 설치 크롬 버전 감지됨: {detected_version}")
        # except Exception as e:
        #     log_msg(f"크롬 버전 감지 실패(자동으로 진행): {e}")
        #     detected_version = None
        #
        # driver = uc.Chrome(
        #     options=options,
        #     use_subprocess=True,
        #     driver_executable_path=None,
        #     version_main=detected_version
        # )
        log_msg(f"크롬 버전 고정 사용: {CHROME_MAIN_VERSION}")

        driver = uc.Chrome(
            options=options,
            use_subprocess=True,
            driver_executable_path=None,
            version_main=CHROME_MAIN_VERSION  # ← 자동 감지 대신 150 고정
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

def kill_chrome_by_userdata(temp_dir):
    """user-data-dir 경로로 매칭되는 chrome/chromedriver 프로세스를 자식까지 종료."""
    if not temp_dir:
        return
    killed = 0
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            name = (proc.info['name'] or "").lower()
            if 'chrome' not in name:
                continue
            cmdline = " ".join(proc.info['cmdline'] or [])
            if temp_dir in cmdline:
                try:
                    for child in proc.children(recursive=True):
                        try:
                            child.kill()
                        except psutil.NoSuchProcess:
                            pass
                except psutil.NoSuchProcess:
                    pass
                proc.kill()
                killed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    if killed:
        log_msg(f"user-data-dir 매칭 프로세스 {killed}개 종료: {temp_dir}")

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

    # user-data-dir 기반 강제 종료 (taskkill로 못 잡은 프로세스 정리)
    if temp_dir:
        try:
            kill_chrome_by_userdata(temp_dir)
            time.sleep(1)
        except Exception as e:
            log_msg(f"psutil 기반 프로세스 정리 중 에러: {e}")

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

    # 메모리 정리
    try:
        gc.collect()
    except:
        pass

def scrape_sbt_selenium(conn, items_per_page=20):
    global CROWRING_SEQ, CSV_SAVED_FOR_CURRENT_SEQ, LAST_RUN_DATE
    global PRICE_ADJUST_RULES, PRICE_ADJUST_RULES2, PRICE_RULES_LOADED, PRICE_RULES2_LOADED

    # URL 정의
    base_url = f"https://www.sbtjapan.com/used-cars/search?is_new_available=3&s=-created_at&inventory_location=50&show_numbers=20"
    
    # CROWRING_SEQ 가져오기
    CROWRING_SEQ = init_crowring_seq(conn)
    
    while True:  # ← 재시작 외부 루프
        #restart_times = select_restart_time(conn)
        #log_msg(f"재시작 예정 시각 목록: {restart_times}")

        # 오늘 이미 전체 완료됐으면 수집 안 하고 다음 자정까지 대기 ──
        today = datetime.datetime.today().strftime("%Y%m%d")
        if LAST_RUN_DATE == today:
            log_msg(f"오늘({today})은 이미 전체 수집 완료 → 다음 재시작 시각까지 대기")
            wait_until_midnight()
            continue

        log_msg(f"이번 사이클 CROWRING_SEQ = {CROWRING_SEQ}")
        # 사이클 시작 시 CSV 저장 플래그 리셋
        CSV_SAVED_FOR_CURRENT_SEQ = False
        PRICE_ADJUST_RULES = []
        PRICE_ADJUST_RULES2 = []
        PRICE_RULES_LOADED = False
        PRICE_RULES2_LOADED = False
        last_check_date = datetime.datetime.now().strftime('%Y%m%d')

        cycle_success = False
        #restart_flag = False
        try: #사이클 본문 전체를 try로
            # 1. 전체 페이지 수 계산
            log_msg("전체 페이지 수 계산 시작...")
            total_pages = 1
            try:
                temp_driver = setup_driver(headless=False)  # SBT는 헤드리스 탐지가 심할 수 있어 False 권장
                temp_driver.get(base_url)
                time.sleep(4)

                # 점검 페이지 체크
                if is_maintenance_page(temp_driver):
                    log_msg(" SBT 점검 페이지 감지 (초기 진입). 다음 재시작 시각까지 대기")
                    force_close_driver(temp_driver)
                    raise MaintenanceDetected("초기 진입 시 점검 페이지")

                # 쿠키 동의
                try:
                    WebDriverWait(temp_driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "button#cookie-accept"))).click()
                except:
                    pass

                try:
                    all_count_elem = temp_driver.find_element(By.CSS_SELECTOR,
                                                              ".search-result__result-number-block > .search-result__result-number")
                    all_count = int(all_count_elem.text.replace(",", ""))
                    total_pages = (all_count // items_per_page) + 1
                    log_msg(f"총 차량 수: {all_count}, 총 페이지: {total_pages}")
                except:
                    log_msg("페이지 수 계산 실패, 기본값 1로 설정")
                finally:
                    force_close_driver(temp_driver)
            except Exception as e:
                log_msg(f"초기화 단계 에러: {e}")
                raise

            #restart_flag = False  # ← 자정 감지 플래그

            # 2. 배치 단위 크롤링
            for start_chunk in range(1, total_pages + 1, BATCH_SIZE):
                # if restart_flag:  # ← 유지
                #     log_msg("자정 감지 → 배치 루프 탈출")
                #     break

                end_chunk = min(start_chunk + BATCH_SIZE, total_pages + 1)
                log_msg(f"\n>>> 배치 시작: {start_chunk} ~ {end_chunk - 1} 페이지")

                driver = None
                # 재시도 로직 추가
                for attempt in range(3):
                    try:
                        driver = setup_driver(headless=False)
                        conn = check_db_connection(conn)
                        break
                    except Exception as e:
                        log_msg(f"드라이버 시작 실패({attempt + 1}/3): {e}")
                        time.sleep(5)
                        if driver: force_close_driver(driver)

                if not driver: continue

                try:
                    conn = check_db_connection(conn)

                    # --- 페이지 루프 ---
                    for page in range(start_chunk, end_chunk):
                        log_msg(f"--- Page {page} 처리 중 ---")

                        car_info = []
                        car_opt = []
                        car_img = []
                        chk_col = []

                        try:
                            url = f'{base_url}&page={page}'
                            driver.get(url)
                            time.sleep(random.uniform(4.0, 6.5))

                            # 점검 페이지 체크 (추가)
                            if is_maintenance_page(driver):
                                log_msg(f" Page {page} 진입 시 점검 페이지 감지. 사이클 중단")
                                raise MaintenanceDetected(f"Page {page}에서 점검 감지")

                            # 쿠키 동의 (매번 뜰 수 있음)
                            try:
                                driver.find_element(By.CSS_SELECTOR, "button#cookie-accept").click()
                            except:
                                pass

                            # 리스트 아이템 가져오기
                            try:
                                WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR,
                                                                                                ".search-result__list-inner > .search-result__list > .search-result__item")))
                                items = driver.find_elements(By.CSS_SELECTOR,
                                                             ".search-result__list-inner > .search-result__list > .search-result__item")
                            except:
                                log_msg("매물이 없거나 로딩 실패")
                                continue

                            success_count = 0
                            fail_count = 0

                            # --- 아이템 루프 ---
                            # 리스트를 순회하며 클릭 -> 새 탭 -> 수집 -> 닫기 방식을 사용 (back() 대신)
                            for idx in range(len(items)):
                                # if is_restart_time(restart_times):
                                #     log_msg(f"설정 시각 도달 (Page {page}, Item {idx}) → 현재까지 수집된 데이터 저장 후 재시작")
                                #     restart_flag = True
                                #     break

                                try:
                                    log_msg(f"   [{idx + 1}/{len(items)}] 차량 처리 중...")
                                    max_stale_retries = 3
                                    item = None

                                    for retry in range(max_stale_retries):
                                        try:
                                            driver.execute_script("window.scrollTo(0, 0);")
                                            time.sleep(0.5)

                                            # 리스트 아이템이 로드될 때까지 대기 후 재조회
                                            try:
                                                WebDriverWait(driver, 10).until(
                                                    EC.presence_of_element_located((By.CSS_SELECTOR,
                                                                                    ".search-result__list-inner > .search-result__list > .search-result__item"))
                                                )
                                            except:
                                                log_msg(f" 리스트 로딩 대기 실패 (retry={retry})")
                                                time.sleep(2)

                                            items = driver.find_elements(By.CSS_SELECTOR,
                                                                         ".search-result__list-inner > .search-result__list > .search-result__item")

                                            if idx >= len(items):
                                                log_msg(f" 인덱스 초과 (idx={idx}, len={len(items)})")
                                                break

                                            item = items[idx]
                                            driver.execute_script(
                                                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", item)
                                            time.sleep(1)
                                            break

                                        except StaleElementReferenceException:
                                            if retry < max_stale_retries - 1:
                                                log_msg(f" Stale Element 재시도 ({retry + 1}/{max_stale_retries})")
                                                time.sleep(1.5)
                                            else:
                                                raise

                                    if not item:
                                        fail_count += 1
                                        continue

                                    # 상세 페이지 진입 (재시도 로직)
                                    detail_opened = False
                                    for click_retry in range(3):
                                        try:
                                            target = item.find_element(By.CSS_SELECTOR,
                                                                       ".card-product__wrap > .card-product__image > img")
                                            driver.execute_script("arguments[0].click();", target)
                                            time.sleep(random.uniform(3.0, 4.5))  # 2.0~3.0 → 3.0~4.5
                                            detail_opened = True
                                            break

                                        except Exception as e:
                                            if click_retry < 2:
                                                log_msg(f" 클릭 재시도 ({click_retry + 1}/3)")
                                                time.sleep(2)
                                            else:
                                                log_msg(f" 클릭 최종 실패: {e}")

                                    if not detail_opened:
                                        fail_count += 1
                                        continue

                                    # 에러 페이지 체크 (판매 완료 등)
                                    try:
                                        if driver.find_elements(By.CSS_SELECTOR, ".error__head"):
                                            log_msg("판매 완료된 차량")
                                            if len(driver.window_handles) > 1:
                                                driver.close()
                                                driver.switch_to.window(driver.window_handles[0])
                                            else:
                                                driver.back()  # 같은 탭이면 뒤로가기
                                            time.sleep(random.uniform(2.0, 3.0))
                                            continue
                                    except:
                                        pass

                                    # 새 탭 전환 확인
                                    if len(driver.window_handles) > 1:
                                        driver.switch_to.window(driver.window_handles[-1])
                                        time.sleep(random.uniform(1.5, 2.5))

                                    # === 상세 데이터 수집 ===
                                    arr_car_info = ["SBT"]

                                    # ID_NO
                                    try:
                                        try:
                                            raw_id = driver.find_element(By.CSS_SELECTOR,
                                                                         ".product-detail__id-number span.product-detail__id-number").text.strip()
                                        except:
                                            # span 못 찾으면 dd 텍스트에서 "Stock Id:" 라벨만 제거
                                            raw_id = driver.find_element(By.CSS_SELECTOR,
                                                                         ".product-detail__id-number").text.strip()
                                            # 라벨이 있으면 떼고, 없으면 원본 그대로 (대소문자/공백 무관)
                                            raw_id = re.sub(r'^\s*stock\s*id\s*:?\s*', '', raw_id, flags=re.IGNORECASE)

                                        raw_id = re.sub(r'[^A-Za-z0-9]', '', raw_id)

                                        # raw_id가 비어 있으면 이 매물은 수집 불가 → 탭 닫고 다음 매물로
                                        if not raw_id:
                                            log_msg(f"   [idx={idx}] ID_NO 추출 실패(빈 값) → 이 매물 스킵")
                                            if len(driver.window_handles) > 1:
                                                driver.close()
                                                driver.switch_to.window(driver.window_handles[0])
                                            continue

                                        id_no = "T" + convert_id_no(raw_id)
                                    except:
                                        # ID를 못 찾으면 수집 불가 -> 탭 닫고 복귀
                                        if len(driver.window_handles) > 1: driver.close()
                                        driver.switch_to.window(driver.window_handles[0])
                                        continue

                                    arr_car_info.append(id_no)

                                    # DB 중복 체크
                                    sel_result = select_info_data(conn, id_no, "SBT")
                                    #chk_col.append([id_no, sel_result])
                                    current_chk = [id_no, sel_result]

                                    # 초기화
                                    arr_car_opt = [id_no]
                                    arr_car_img = [id_no]
                                    Registration = ""
                                    car_name = ""
                                    car_model = ""
                                    car_grade = ""
                                    match = ""
                                    # 제조사 및 모델
                                    try:
                                        detail_name = driver.find_element(By.CSS_SELECTOR,
                                                                          ".product-detail__name").get_attribute(
                                            "innerText")
                                    except:
                                        detail_name = ""

                                    detail_name = (detail_name or "").strip()

                                    # 2) "연식 메이커 모델+그레이드" → 토큰이 부족해도 ValueError 없이 안전 분리
                                    #    parts[0]=연식, parts[1]=메이커(아래 info 블록 make로 대체되므로 사용 안 함), parts[2:]=모델+그레이드
                                    parts = detail_name.split(" ", 2)
                                    Registration = parts[0] if len(parts) >= 1 else ""
                                    car_name     = parts[2] if len(parts) >= 3 else ""

                                    try:
                                        detail_items2 = driver.find_elements(By.CSS_SELECTOR,
                                                                             ".product-detail__info-inner .product-detail__info-item .product-detail__info-value")
                                        arr_detail_items2 = [x.text for x in detail_items2]
                                        make = arr_detail_items2[0] if len(arr_detail_items2) > 0 else ""
                                    except:
                                        make = ""
                                        arr_detail_items2 = []

                                    arr_car_info.append(make)
                                    print(make)
                                    #print("모델 명 : " +make)

                                    # 3) 모델/그레이드 분리 ('숫자.숫자' = 배기량 기준). idx 섀도잉 제거 → dot_pos 사용
                                    match = re.search(r'\d\.\d', car_name)
                                    if match:
                                        dot_pos = match.start()
                                        car_model = car_name[:dot_pos].strip()
                                        car_grade = car_name[dot_pos:].strip()
                                    else:
                                        car_model = car_name
                                        car_grade = ""

                                    arr_car_info.append(car_model)
                                    print("차명 : " + car_model)

                                    # 이미지 (최대 20개)
                                    try:
                                        img_items = driver.find_elements(By.CSS_SELECTOR,
                                                                         ".product-detail__thumbnails-list > .swiper-wrapper > .swiper-slide img")
                                        for img in img_items[:20]:
                                            try:
                                                src = img.get_attribute("src")
                                                src = convert_to_short_url(src)
                                                arr_car_img.append(src)
                                                #print(src)
                                            except:
                                                arr_car_img.append("")
                                    except:
                                        pass
                                    while len(arr_car_img) < 21: arr_car_img.append("")

                                    # 가격
                                    detail_price = ""
                                    try:
                                        price_el = WebDriverWait(driver, 5).until(
                                            EC.presence_of_element_located(
                                                (By.CSS_SELECTOR,
                                                 "p.product-detail__base-price-value .product-detail__base-price-range"))
                                        )
                                        detail_price = (price_el.text or "").strip()  # "36,700" / "42,127"
                                    except:
                                        detail_price = ""

                                    # 폴백: span을 못 찾으면 블록 텍스트에서 첫 숫자만 추출
                                    if not detail_price:
                                        try:
                                            block = driver.find_element(
                                                By.CSS_SELECTOR,
                                                "div.product-detail__place-inner > .product-detail__place-wrap > .product-detail__place-block"
                                            ).text
                                            m = re.search(r'[\d,]+', block or "")
                                            detail_price = m.group(0) if m else ""
                                        except:
                                            detail_price = ""

                                    arr_car_info.append(detail_price)
                                    print("가격 : " + detail_price)

                                    # 기타 고정값
                                    arr_car_info.append("")  # Drive type placeholder (will fill later)
                                    arr_car_info.append("Sale")  # Status
                                    arr_car_info.append("Right")  # Steering

                                    # CAR NO (Empty)
                                    arr_car_info.append("")

                                    # Year
                                    try:
                                        arr_car_info.append(detail_name[0:4])
                                    except:
                                        arr_car_info.append("")

                                    # 상세 스펙 (Mileage, Engine, Fuel, Trans etc)
                                    arr_detail_items = []
                                    try:
                                        status_vals = driver.find_elements(By.CSS_SELECTOR,
                                                                           ".product-detail__status-area > div > .product-detail__status-value")
                                        arr_detail_items = [x.text for x in status_vals]
                                    except:
                                        pass
                                    while len(arr_detail_items) < 8: arr_detail_items.append("")

                                    Transmission = ""
                                    if arr_detail_items[2] == "AT":
                                        Transmission = "Automatic"
                                    elif arr_detail_items[2] == "MT":
                                        Transmission = "Manual"
                                    else:
                                        Transmission = arr_detail_items[2]

                                    # Mapping (순서 주의: Mileage, Fuel, Trans, None, Type, CC, Color, City, Seats, Location, Door)
                                    arr_car_info.append(arr_detail_items[0])  # Mileage
                                    print(arr_detail_items[0])
                                    arr_car_info.append(arr_detail_items[5])  # Fuel
                                    print(arr_detail_items[5])
                                    arr_car_info.append(Transmission)  # Transmission
                                    print(Transmission)
                                    arr_car_info.append("")  # None

                                    try:
                                        arr_car_info.append(arr_detail_items2[3])  # Product Type
                                        #print(arr_detail_items2[3])
                                    except:
                                        arr_car_info.append("")

                                    arr_car_info.append(arr_detail_items[1])  # Engine Power (CC)
                                    #print(arr_detail_items[1])

                                    try:
                                        arr_car_info.append(arr_detail_items2[2])  # Color
                                        #print(arr_detail_items2[2])
                                    except:
                                        arr_car_info.append("")

                                    arr_car_info.append("")  # City
                                    arr_car_info.append(arr_detail_items[7])  # Seats
                                    #print(arr_detail_items[7])
                                    arr_car_info.append("ThaiLand")  # Location
                                    arr_car_info.append(arr_detail_items[6])  # Doors
                                    #print(arr_detail_items[6])

                                    # Drive Type Update (Index 5)
                                    arr_car_info[5] = arr_detail_items[3]
                                    #print(arr_detail_items[3])

                                    # 옵션 (최대 60개)
                                    try:
                                        opts = driver.find_elements(By.CSS_SELECTOR, ".product-detail__option-item.-available")
                                        for opt in opts:
                                            try:
                                                opt_value = opt.text.split('\n')[0].strip()
                                                arr_car_opt.append(opt.text.split('\n')[0].strip())
                                                #print("옵션 : " + opt_value)
                                            except:
                                                pass
                                    except:
                                        pass
                                    while len(arr_car_opt) < 61: arr_car_opt.append("")

                                    # 차대번호 (없음)
                                    arr_car_info.append("")  # Chassis No

                                    # 길이/너비/높이 파싱
                                    l, w, h = 0, 0, 0
                                    try:
                                        if len(arr_detail_items2) > 6:
                                            dims = arr_detail_items2[6].split("×")
                                            l = int(float(dims[0].replace("m", "")) * 1000)
                                            #print(l)
                                            w = int(float(dims[1].replace("m", "")) * 1000)
                                            #print(w)
                                            h = int(float(dims[2].replace("m", "")) * 1000)
                                            #print(h)
                                    except:
                                        pass
                                    arr_car_info.extend([l, w, h])

                                    ### Registration 추가.
                                    Registration = normalize_year(Registration)
                                    print(Registration)
                                    arr_car_info.append(Registration)

                                    ### grade 추가.
                                    arr_car_info.append(car_grade)
                                    print("GRADE : " + car_grade)

                                    time.sleep(random.uniform(1.0, 1.5))

                                    try:
                                        if len(driver.window_handles) > 1:
                                            driver.close()
                                            driver.switch_to.window(driver.window_handles[0])
                                        else:
                                            driver.back()

                                        time.sleep(random.uniform(2.5, 3.5))  # 중요!

                                    except Exception as e:
                                        log_msg(f" 탭 닫기 중 에러: {e}")
                                        try:
                                            driver.switch_to.window(driver.window_handles[0])
                                            time.sleep(2)
                                        except:
                                            pass

                                    # 리스트에 추가
                                    car_info.append(arr_car_info)
                                    car_opt.append(arr_car_opt)
                                    car_img.append(arr_car_img)
                                    chk_col.append(current_chk)

                                    success_count += 1
                                    print(f"수집 완료: {id_no} - {detail_name}")

                                except Exception as e:
                                    log_msg(f" 차량 개별 에러 (idx={idx}): {e}")
                                    fail_count += 1

                                    # 탭 정리
                                    try:
                                        while len(driver.window_handles) > 1:
                                            driver.switch_to.window(driver.window_handles[-1])
                                            driver.close()
                                        driver.switch_to.window(driver.window_handles[0])
                                        time.sleep(2)
                                    except:
                                        log_msg("세션 사망 추정 → 탭 정리 불가, 배치 재생성으로 넘김")
                                        raise
                                    continue

                            log_msg(f" 페이지 크롤링 완료: 성공 {success_count}건, 실패 {fail_count}건")

                            # --- 한 페이지 끝날 때마다 저장 ---
                            if car_info:
                                # 달러로 변경
                                ##rate = get_exchange_rate()
                                log_msg(f"페이지 {page} 저장 중... ({len(car_info)}건)")
                                db_insert(conn, car_info, car_opt, car_img, chk_col)
                                #excel_insert_data(car_info, car_opt, car_img, chk_col)

                            # --- 자정 넘김 체크: 00:02 이후에 어제 일자로 중간 CSV 출력 ---
                            now = datetime.datetime.now()
                            now_date = now.strftime('%Y%m%d')
                            if now_date != last_check_date:
                                if now.strftime('%H:%M:%S') >= '00:02:00':
                                    yesterday = (now - datetime.timedelta(days=1)).strftime('%Y%m%d')
                                    log_msg(f" 자정 도달! ({last_check_date} → {now_date}) → {yesterday} 일자로 중간 CSV 출력")
                                    save_csv_safely(conn, CROWRING_SEQ, reason="자정 중간출력",
                                                    date_str=yesterday, force=True)
                                    last_check_date = now_date
                        except MaintenanceDetected:
                            # 점검 예외는 상위로 전파 (사이클 본문까지)
                            raise
                        except Exception as e:
                            log_msg(f"페이지 {page} 전체 에러: {traceback.format_exc()}")
                            # 브라우저 상태 초기화
                            while len(driver.window_handles) > 1:
                                driver.switch_to.window(driver.window_handles[-1])
                                driver.close()
                            driver.switch_to.window(driver.window_handles[0])
                except MaintenanceDetected:
                    # 점검은 60초 대기 없이 즉시 전파
                    raise
                except Exception as e:
                    log_msg(f"배치({start_chunk}~{end_chunk - 1}) 드라이버 에러 → 이 배치만 건너뛰고 다음 배치로: {e}")
                    time.sleep(30)
                    # raise 안 함 → finally에서 드라이버 정리 후 다음 배치 계속
                finally:
                    # 배치 종료 후 드라이버 강제 종료
                    if driver:
                        force_close_driver(driver)
                        time.sleep(3)
                        log_msg("배치 종료: 드라이버 메모리 정리 완료")
                    time.sleep(random.uniform(10, 20))

            save_csv_safely(conn, CROWRING_SEQ, reason="정상 종료")
            cycle_success = True
            log_msg("전체 수집 정상 완료")

        except MaintenanceDetected as e:
            # 점검 감지: 정상 종료처럼 처리
            log_msg("=" * 60)
            log_msg(f" SBT 점검 페이지 감지: {e}")
            log_msg(" 수집된 데이터까지만 저장하고 다음 재시작 시각까지 대기합니다.")
            log_msg("=" * 60)
            # CSV 저장 (지금까지 DB에 들어간 것만이라도)
            #save_csv_safely(conn, CROWRING_SEQ, reason="점검 감지")
            # raise 안 함 → finally로 자연스럽게 이어짐 → wait_until_restart_time 호출됨
        except Exception as e:
            log_msg(f"사이클 중 치명적 에러 발생: {e}")
            log_msg(traceback.format_exc())
            #save_csv_safely(conn, CROWRING_SEQ, reason="에러 발생")
            #raise
        finally:
            # 사이클 finally - CSV 저장 안전망 + SEQ 증가만
            save_csv_safely(conn, CROWRING_SEQ, reason="finally 안전망")
            LAST_RUN_DATE = datetime.datetime.today().strftime("%Y%m%d")
            CROWRING_SEQ += 1
            if cycle_success:
                log_msg(f"오늘 수집 정상 완료: {LAST_RUN_DATE}, 다음 SEQ = {CROWRING_SEQ}")
            else:
                log_msg(f"오늘 수집 중단됨(에러/점검) → 다음날 00:02 재시작 예정, 다음 SEQ = {CROWRING_SEQ}")

        # 다음 사이클까지 대기
        wait_until_midnight()


# ==========================================
# 4. 메인 실행부
# ==========================================
if __name__ == "__main__":
    multiprocessing.freeze_support()
    disable_quickedit()
    cleanup_temp_folders()

    MAX_RETRIES = 3
    ERROR_COUNT = 0

    while ERROR_COUNT < MAX_RETRIES:
        conn = None
        try:
            conn = dbconncet()
            if not conn:
                ERROR_COUNT += 1
                wait_min = random.uniform(20, 30)
                log_msg(f"DB 연결 실패. {wait_min:.1f}분 후 재시도... ({ERROR_COUNT}/{MAX_RETRIES}회)")
                time.sleep(wait_min * 60)
                continue

            ERROR_COUNT = 0
            log_msg("DB 연결 성공. SBT 크롤링 시작합니다.")
            scrape_sbt_selenium(conn, items_per_page=20)

        except MaintenanceDetected as e:
            # 메인까지 올라오는 경우는 거의 없지만 안전망
            log_msg(f"점검 감지 — 다음 재시작 시각까지 대기")
            time.sleep(60 * 30)  # 30분 후 재시도 (점검 짧을 경우 대비)
            continue

        except KeyboardInterrupt:
            log_msg("사용자 중단 — CSV 저장 시도")
            break

        except Exception as e:
            ERROR_COUNT += 1
            log_msg("=" * 60)
            log_msg(f"치명적 에러 발생! ({ERROR_COUNT}/{MAX_RETRIES}회)")
            log_msg(f"에러 내용: {e}")
            log_msg(traceback.format_exc())

            if ERROR_COUNT < MAX_RETRIES:
                wait_min = random.uniform(20, 30)
                log_msg(f"{wait_min:.1f}분 후 재시작 시도...")
                log_msg("=" * 60)
                time.sleep(wait_min * 60)
            else:
                log_msg("최대 재시도 횟수(3회) 초과. 프로그램을 종료합니다.")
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
