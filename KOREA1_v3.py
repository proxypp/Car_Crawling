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
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from urllib.parse import urlparse, quote
import argostranslate.package
import argostranslate.translate
import pandas as pd
import psutil
import re
from selenium.common.exceptions import NoSuchElementException, TimeoutException
import sys
import ctypes
sys.stdout.reconfigure(line_buffering=True)
# class CaptchaBlocked(Exception):
#     pass

# 1. 전역 변수 설정 (처음에는 None으로 설정)
BATCH_SIZE = 3
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "korea1_encar"
IS_TRANSLATE_READY = False
CROWRING_SEQ = 1
CYCLE_COUNT = 0                 # 이번 사이클(SEQ)에 INSERT/UPDATE된 차량 누적 수
MAX_COUNT = 30000               # 사이클당 최대 차량 수
#CSV_SAVED_DATES = set()         # 이번 사이클 안에서 이미 CSV 출력한 일자(YYYYMMDD) 집합
CSV_ALL_SAVED_DATES = set()
PRICE_ADJUST_RULES = []
PRICE_ADJUST_RULES2 = []
PRICE_RULES_LOADED = False
PRICE_RULES2_LOADED = False
CHROME_MAIN_VERSION = 150
#CAPTCHA_COOLDOWNS = [5, 15, 30]
CAPTCHA_STREAK = 0
CAPTCHA_SKIP_LIMIT = 5

def _pick_price(src, keep):
    drop = 'Price_DM' if keep == 'Price_RU' else 'Price_RU'
    return src.drop(columns=[drop]).rename(columns={keep: 'Price'})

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

        new_mode = (mode.value & ~ENABLE_QUICK_EDIT_MODE & ~ENABLE_MOUSE_INPUT) | ENABLE_EXTENDED_FLAGS
        kernel32.SetConsoleMode(handle, new_mode)
        log_msg("빠른 편집 모드 비활성화 완료 (클릭 멈춤 방지)")
    except Exception as e:
        log_msg(f"빠른 편집 모드 비활성화 실패(무시): {e}")

def get_crowring_seq_from_base(conn):
    """TB_BASE_CODE에서 현재 SEQ(REF_NUM1) 조회"""
    try:
        conn = check_db_connection(conn)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT REF_NUM1 FROM TB_BASE_CODE "
                "WHERE MAIN_CODE = 'CROWRING_SEQ' AND CODE_NAME = 'ENCAR' LIMIT 1"
            )
            row = cur.fetchone()
            if row and row[0] is not None:
                return int(row[0])
    except Exception as e:
        log_msg(f"[SEQ] TB_BASE_CODE 조회 실패: {e}")
    return None


def update_crowring_seq_to_base(conn, seq_value):
    """TB_BASE_CODE REF_NUM1에 새 SEQ 기록"""
    try:
        conn = check_db_connection(conn)
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE TB_BASE_CODE SET REF_NUM1 = %s "
                "WHERE MAIN_CODE = 'CROWRING_SEQ' AND CODE_NAME = 'ENCAR'",
                [seq_value]
            )
            conn.commit()
        log_msg(f"[SEQ] TB_BASE_CODE REF_NUM1 = {seq_value} 업데이트 완료")
        return True
    except Exception as e:
        log_msg(f"[SEQ] TB_BASE_CODE 업데이트 실패: {e}")
    return False

def recreate_driver(old_driver):
    """현재 드라이버 폐기 후 새로 생성. 실패 시 None."""
    if old_driver:
        force_close_driver(old_driver)
    time.sleep(random.uniform(30, 60))
    for attempt in range(3):
        try:
            return setup_driver(headless=False)
        except Exception as e:
            log_msg(f"드라이버 재생성 실패 ({attempt + 1}/3): {e}")
            time.sleep(5)
    return None

def try_click_recaptcha(driver):
    """체크박스 클릭 → 이미지 그리드 안 뜨면 Submit까지. 그리드 뜨면 실패."""
    try:
        frame = driver.find_element(By.CSS_SELECTOR, "iframe[src*='recaptcha/api2/anchor']")
        driver.switch_to.frame(frame)
        try:
            box = driver.find_element(By.CSS_SELECTOR, "#recaptcha-anchor")
        except NoSuchElementException:
            box = driver.find_element(By.CSS_SELECTOR, ".recaptcha-checkbox")
        driver.execute_script("arguments[0].click();", box)
        driver.switch_to.default_content()
        time.sleep(random.uniform(2.0, 3.0))

        challenge = driver.find_elements(By.CSS_SELECTOR, "iframe[src*='recaptcha/api2/bframe']")
        if challenge:
            try:
                driver.switch_to.frame(challenge[0])
                grid = driver.find_elements(By.CSS_SELECTOR, ".rc-imageselect, .rc-imageselect-instructions")
                driver.switch_to.default_content()
                if grid:
                    log_msg("[CAPTCHA] 이미지 그리드 감지됨")
                    return False
            except Exception:
                driver.switch_to.default_content()

        try:
            driver.switch_to.frame(
                driver.find_element(By.CSS_SELECTOR, "iframe[src*='recaptcha/api2/anchor']"))
            anchor = driver.find_element(By.CSS_SELECTOR, "#recaptcha-anchor")
            checked = anchor.get_attribute("aria-checked")
            driver.switch_to.default_content()
            if checked != "true":
                log_msg(f"[CAPTCHA] 체크 안 됨 (aria-checked={checked}) → 실패")
                return False
        except Exception:
            driver.switch_to.default_content()

        try:
            submit_btn = driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Submit']")
            driver.execute_script("arguments[0].click();", submit_btn)
            log_msg("[CAPTCHA] Submit 클릭 완료")
        except NoSuchElementException:
            try:
                submit_btn = driver.find_element(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']")
                driver.execute_script("arguments[0].click();", submit_btn)
                log_msg("[CAPTCHA] Submit(폴백) 클릭 완료")
            except NoSuchElementException:
                log_msg("[CAPTCHA] Submit 버튼 못 찾음")
                return False

        time.sleep(random.uniform(2.0, 3.0))
        if is_captcha_present(driver):
            log_msg("[CAPTCHA] Submit 후에도 캡차 남아있음 → 실패 처리")
            return False
        return True

    except Exception as e:
        log_msg(f"[CAPTCHA] try_click 예외: {e}")
        try:
            driver.switch_to.default_content()
        except Exception:
            pass
        return False

def is_captcha_present(driver):
    try:
        if driver.find_elements(By.CSS_SELECTOR, "iframe[src*='recaptcha']"):
            return True
        html = driver.page_source or ""
        for sig in ("로봇이 아닙니다", "rc-anchor", "g-recaptcha", "가 포함된 이미지를 모두"):
            if sig in html:
                return True
    except Exception:
        pass
    return False

def human_delay(base_min=2.0, base_max=4.0, long_chance=0.15):
    if random.random() < long_chance:
        t = random.uniform(base_max + 3, base_max + 10)
    else:
        t = random.uniform(base_min, base_max)
    time.sleep(t)
    return t

def human_scroll(driver, times=None):
    if times is None:
        times = random.randint(1, 3)
    try:
        for _ in range(times):
            dy = random.randint(200, 600)
            driver.execute_script(f"window.scrollBy(0, {dy});")
            time.sleep(random.uniform(0.4, 1.1))
        if random.random() < 0.3:
            driver.execute_script(f"window.scrollBy(0, {-random.randint(100, 300)});")
            time.sleep(random.uniform(0.3, 0.7))
    except Exception:
        pass

def split_model_grade(d_name, make):
    name = str(d_name or "").strip()
    make = str(make or "").strip()

    if make and name.startswith(make):
        name = name[len(make):].strip()

    # DB 모델 사전 매칭 (긴 REF_STR1부터)
    for ref in sorted(MODEL_DICT2.keys(), key=len, reverse=True):
        ref_str = str(ref)
        idx = name.find(ref_str)
        if idx == -1:
            continue

        info = MODEL_DICT2[ref]
        ref_str4 = str(info.get("REF_STR4") or "").strip()

        # REF_STR4에 make가 포함되지 않으면 이 후보는 건너뛰고 다음 ref로
        if ref_str4 and make and make not in ref_str4:
            continue

        model = info["SUB_CODE"]
        grade = name[idx + len(ref_str):].strip()
        return model, grade, info

    return name, "", None

def log_msg(msg):
    # 오류 발생시 저장
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"[{timestamp}] {msg}")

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
        log_msg(f"RU 가격 조정 규칙 로드: {rules}")
    except Exception as e:
        log_msg(f"RU 가격 조정 규칙 로드 실패: {e}")
    return rules

def load_price_adjust_rules2(conn):
    """TB_BASE_CODE PRICE_ENCAR 구간별 조정값 로드. [(상한, 조정값)] 오름차순"""
    rules = []
    try:
        conn = check_db_connection(conn)
        with conn.cursor() as cur:
            cur.execute(
                "SELECT SUB_CODE, REF_NUM1 FROM TB_BASE_CODE "
                "WHERE MAIN_CODE = 'PRICE_ENCAR2' ORDER BY CAST(SUB_CODE AS UNSIGNED) ASC"
            )
            for sub_code, ref in cur.fetchall():
                upper = float(sub_code)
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
    for upper, adjust in rules:
        if price_value <= upper:
            return adjust
    return rules[-1][1]
# RU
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

#DM
def calc_price_usd2(price_man, rate):
    """price_man: '만원' 제거된 문자열/숫자, rate: 환율(USD→KRW). 조정값 적용된 USD 반환"""
    if not rate:
        return "Ask"
    try:
        krw_amount = int(price_man) * 10000          # 만원 → 원
        usd_amount = round(krw_amount / rate)         # 원 → USD
        adjust = get_price_adjust(usd_amount, PRICE_ADJUST_RULES2)  # USD 기준 구간 판정
        usd_amount += int(adjust)                     # 조정값 가산 (예: +500/+300/+200/0)
        return usd_amount
    except:
        return "Ask"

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
    'ci.encar.com': 'korea1',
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
        sql = "SELECT SUB_CODE, CODE_NAME, REF_STR1 AS ENG_CODE FROM tb_base_code WHERE MAIN_CODE IN ('CAR_OPT', 'COLOR', 'CITY', 'FUEL_TYPE', 'MAKE', 'MODEL', 'TRANSMISSION', 'VEHICLE_TYPE', 'MAKE') AND SUB_CODE <> 'MAIN' AND IFNULL(SUB_CODE, '') <> '' AND IFNULL(REF_STR1, '') <> ''"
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

def load_model_dict2_from_db(conn):
    """TB_BASE_CODE MAKE_INFO 행을 {REF_STR1: {필드들}}로 로드."""
    global MODEL_DICT2
    conn = check_db_connection(conn)
    cur = None
    try:
        cur = conn.cursor(pymysql.cursors.DictCursor)
        sql = ("SELECT SUB_CODE, REF_STR1, "
               "IFNULL(REF_NUM1, 0) AS REF_NUM1, "
               "IFNULL(REF_NUM2, 0) AS REF_NUM2, "
               "IFNULL(REF_NUM3, 0) AS REF_NUM3, "
               "REF_STR4 "
               "FROM tb_base_code "
               "WHERE MAIN_CODE = 'MAKE_INFO' "
               "AND IFNULL(SUB_CODE, '') <> '' "
               "AND IFNULL(REF_STR1, '') <> ''")
        cur.execute(sql)
        for row in cur.fetchall():
            ref = (row['REF_STR1'] or "").strip()
            sub = (row['SUB_CODE'] or "").strip()
            if ref and sub:
                MODEL_DICT2[ref] = {
                    "SUB_CODE":  sub,
                    "REF_NUM1":  row['REF_NUM1'],
                    "REF_NUM2":  row['REF_NUM2'],
                    "REF_NUM3":  row['REF_NUM3'],
                    "REF_STR4":  (row['REF_STR4'] or "").strip(),
                }
        log_msg(f"MODEL_DICT2 로드 완료: {len(MODEL_DICT2)}개")
    except Exception as e:
        log_msg(f"MODEL_DICT2 로드 중 오류: {e}")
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
### mdoel, grade 분리용
MODEL_DICT2 = {}

# [추가] 실제 번역 수행 함수
_SORTED_DICT_KEYS = None   # 긴 키부터 치환하기 위한 캐시 (do_translate 위에 전역으로 둬도 됨)

def do_translate(text):
    global _SORTED_DICT_KEYS
    if not text:
        return ""
    text = text.strip()

    # 1) 전체 문자열이 사전 키와 정확히 일치 → 바로 변환
    #    (VEHICLE_TYPE / COLOR / FUEL_TYPE / TRANSMISSION 등 단일값은 여기서 끝남)
    if text in CUSTOM_DICT:
        return CUSTOM_DICT[text]

    # 2) 부분 치환은 반드시 '긴 키 → 짧은 키' 순서로
    #    (중형 vs 준중형, 소형 vs 소형차 같은 포함관계 오염 방지)
    if _SORTED_DICT_KEYS is None or len(_SORTED_DICT_KEYS) != len(CUSTOM_DICT):
        _SORTED_DICT_KEYS = sorted(CUSTOM_DICT.keys(), key=len, reverse=True)
    for ko_word in _SORTED_DICT_KEYS:
        if ko_word in text:
            text = text.replace(ko_word, CUSTOM_DICT[ko_word])

    has_korean = any(ord('가') <= ord(c) <= ord('힣') for c in text)
    if not has_korean:
        return text

    if not IS_TRANSLATE_READY:
        return text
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
            host='192.168.219.101',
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
        except Exception as e2:
            log_msg(f"DB 재연결도 실패: {e2}")
        return conn


def init_crowring_seq(conn):
    """프로그램 시작 시 DB의 MAX SEQ + 1로 초기화 (재시작 안전)"""
    try:
        conn = check_db_connection(conn)
        cur = conn.cursor()
        cur.execute("SELECT COALESCE(MAX(CROWRING_SEQ), 0) + 1 FROM CAR_INFO WHERE SITE = 'Encar'")
        row = cur.fetchone()
        cur.close()
        next_seq = int(row[0]) if row and row[0] else 1
        log_msg(f"CROWRING_SEQ 초기화: {next_seq}")
        return next_seq
    except Exception as e:
        log_msg(f"SEQ 초기화 실패, 1로 시작: {e}")
        return 1

def kb_crowring_seq(conn):
    """프로그램 시작 시 DB의 MAX SEQ + 1로 초기화 (재시작 안전)"""
    try:
        conn = check_db_connection(conn)
        cur = conn.cursor()
        cur.execute("SELECT COALESCE(MAX(CROWRING_SEQ), 0) FROM CAR_INFO WHERE SITE = 'KB'")
        row = cur.fetchone()
        cur.close()
        next_seq = int(row[0]) if row and row[0] else 1
        log_msg(f"KB CROWRING_SEQ : {next_seq}")
        return next_seq
    except Exception as e:
        log_msg(f"KB SEQ 받아오기 실패")
        return 1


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
    except Exception:
        return "X"
    finally:
        if cur:
            try:
                cur.close()
            except:
                pass

def select_info_data_bulk(conn, id_list, site):
    """여러 ID를 한 번에 조회해서 {id_no: 'O' or 'X'} dict 반환"""
    conn = check_db_connection(conn)

    # 빈 리스트면 빈 dict 반환
    if not id_list:
        return {}

    # ID 정제 (문자열로 통일, 공백 제거, 빈 값 제외)
    cleaned_ids = []
    for i in id_list:
        s = str(i).strip() if i else ""
        if s:
            cleaned_ids.append(s)

    if not cleaned_ids:
        return {}

    # 결과 dict 초기화 (조회 안 된 ID는 기본 'X')
    result = {id_no: 'X' for id_no in cleaned_ids}

    try:
        with conn.cursor() as cur:
            # IN 절용 placeholder 동적 생성: (%s, %s, %s, ...)
            placeholders = ", ".join(["%s"] * len(cleaned_ids))
            sql = f"SELECT ID_NO FROM CAR_INFO WHERE SITE = %s AND ID_NO IN ({placeholders})"
            params = [site] + cleaned_ids
            cur.execute(sql, params)
            rows = cur.fetchall()

            # 조회된 ID는 'O'로 표시
            for row in rows:
                existing_id = str(row[0]).strip()
                if existing_id in result:
                    result[existing_id] = 'O'
    except Exception as e:
        log_msg(f"select_info_data_bulk 오류: {e}")
        # 에러 시 안전하게 전부 'X' 처리 (어차피 INSERT 시 PK 충돌하면 except로 빠짐)

    return result

def select_MAKE(conn):
    try:
        cur = conn.cursor(pymysql.cursors.DictCursor)
        sql = "SELECT MAKE FROM CAR_SAVE_CON ORDER BY `INDEX` DESC LIMIT 1;"
        cur.execute(sql)
        row = cur.fetchone()
        make = row.get('MAKE') if row else None  # None도 안전하게 처리
        return str(make).strip() if make else ""  # None/빈값 → ""
    except Exception as e:
        log_msg(f"MAKE 조회 오류: {e}")
        return ""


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

# DB INSERT CALL 함수
def db_insert(conn, car_info, car_opt, car_img, chk_col, rate):
    """차량 정보/옵션/이미지를 DB에 저장하고, 신규 INSERT + 기존 UPDATE 처리 건수를 반환"""
    conn = check_db_connection(conn)

    processed_count = 0
    try:
        processed_count = insert_info_data(conn, car_info, chk_col, rate)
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

    return processed_count


def insert_info_data(conn, car_info, chk_cols, rate):
    """차량 정보 저장. 신규 INSERT와 기존 UPDATE 모두 CROWRING_SEQ + CUR_USE_YN='Y'로 박는다.
    실제 처리된 행 수(INSERT + UPDATE)를 반환."""
    now = datetime.datetime.now()
    processed = 0
    global PRICE_ADJUST_RULES, PRICE_ADJUST_RULES2
    global PRICE_RULES_LOADED, PRICE_RULES2_LOADED

    if not PRICE_RULES_LOADED:
        PRICE_ADJUST_RULES = load_price_adjust_rules(conn)
        PRICE_RULES_LOADED = True
    if not PRICE_RULES2_LOADED:
        PRICE_ADJUST_RULES2 = load_price_adjust_rules2(conn)
        PRICE_RULES2_LOADED = True

    with conn.cursor() as cur:
        for ind, row in enumerate(car_info):
            try:
                site = row[0]
                id_no = row[1]
                model = row[3]
                Grade = row[25] if len(row) > 25 else ""

                DATE = ""
                try:
                    CAR_YEAR = "20" + str(row[9].split("년")[0]).strip()
                    CAR_MONTH = row[9].split("년")[1].split("월")[0]
                    DATE = (CAR_YEAR + CAR_MONTH).replace(" ", "")
                except:
                    DATE = ""

                # 이미 존재하는 데이터 → UPDATE
                if chk_cols[ind][1] == 'O':
                    try:
                        Price = row[4].replace("만원", "").replace(",", "")
                        #RU
                        PRICE_RU = "Ask"
                        if rate:
                            try:
                                PRICE_RU = calc_price_usd(Price, rate)
                            except:
                                PRICE_RU = "Ask"

                        #DM
                        PRICE_DM = "Ask"
                        if rate:
                            try:
                                PRICE_DM = calc_price_usd2(Price, rate)
                            except:
                                PRICE_DM = "Ask"

                        # REF_NUM1/2 (크롤링 시 arr_car_info[22], [23]에 담김)
                        ref_num1 = row[22] if len(row) > 22 else "0"
                        ref_num2 = row[23] if len(row) > 23 else "0"
                        ref_num3 = row[24] if len(row) > 24 else "0"

                        # UPDATE 시 CROWRING_SEQ + CUR_USE_YN='Y'도 갱신 (이번 사이클 살아있는 매물 표시)
                        sql = ("UPDATE CAR_INFO SET UPD_DT = %s, PRICE = %s, PRICE_RU = %s, PRICE_DM = %s, "
                               "MODEL = %s, MODEL_ENG = %s, "
                               "CROWRING_SEQ = %s, CUR_USE_YN = %s, GRADE = %s, GRADE_ENG = %s, "
                               "LENGTH = %s, WIDTH = %s, HEIGHT = %s, "
                               "CROWRING_SEQ_FOR = %s, "
                               "MODEL_YEAR = COALESCE(NULLIF(MODEL_YEAR, ''), %s) "
                               "WHERE ID_NO = %s AND SITE = %s")
                        cur.execute(sql, [now, Price, PRICE_RU, PRICE_DM,
                                          model, do_translate(model), CROWRING_SEQ, 'Y',
                                          Grade, do_translate(Grade),
                                          ref_num1, ref_num2, ref_num3, -1, DATE, id_no, site])
                        processed += 1
                    except Exception as e:
                        log_msg(f"Update Row Error: {e}")
                    continue

                # 신규 INSERT
                elif chk_cols[ind][1] == 'X':
                    try:
                        MILEAGE = row[10].replace(",", "").replace("km", "")
                        CC = row[11].replace(",", "").replace("cc", "")
                        Seats = row[17].replace("인승", "")
                        Price = row[4].replace("만원", "").replace(",", "")
                        PRICE_RU = "Ask"
                        if rate:
                            try:
                                PRICE_RU = calc_price_usd(Price, rate)
                            except:
                                PRICE_RU = "Ask"
                        PRICE_DM = "Ask"
                        if rate:
                            try:
                                PRICE_DM = calc_price_usd2(Price, rate)
                            except:
                                PRICE_DM = "Ask"

                        make = row[2]
                        model_eng = do_translate(row[3])
                        grade_eng = do_translate(Grade)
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

                        sql = ("INSERT INTO CAR_INFO("
                               "SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, "
                               "DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, "
                               "LIEN, CRE_DT, CHASSIS_NO, LENGTH, WIDTH, HEIGHT, MODEL_ENG, PRICE_RU, PRICE_DM, CROWRING_SEQ, CUR_USE_YN, GRADE, GRADE_ENG, CROWRING_SEQ_FOR) "
                               "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                               "%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                               "%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
                        cur.execute(sql, [
                            site, id_no, make, model, price, car_no, model_year, status, vehicle_type, fuel_type,
                            drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors,
                            lien, now, Chassis_No_info, Length_info, Width_info, Height_info, model_eng, PRICE_RU, PRICE_DM,
                            CROWRING_SEQ, 'Y', Grade, grade_eng, -1
                        ])
                        conn.commit()
                        processed += 1
                    except Exception as e:
                        log_msg(f"Info Insert Row Error: {e}")
            except Exception as e:
                log_msg(f"Info Loop Error: {e}")

    return processed


def insert_opt_data(conn, car_opt, chk_cols):
    with conn.cursor() as cur:
        for ind, row in enumerate(car_opt):
            id_no = str(row[0]).strip() if row else ""
            try:
                if not id_no:
                    log_msg("옵션 row에 ID_NO 없음 → 스킵")
                    continue
                opt_vals = [str(v).strip() for v in row[1:61]]
                non_empty = [v for v in opt_vals if v]
                if not non_empty:
                    log_msg(f"옵션 전부 빈 값 → UPSERT 스킵 (ID: {id_no}, len={len(row)})")
                    continue

                log_msg(f"[OPT-DB] 저장 시도 (ID: {id_no}, 옵션 {len(non_empty)}개)")
                _insert_opt_row(cur, row)
                conn.commit()
                log_msg(f"[OPT-DB] 저장 성공 (ID: {id_no})")
            except Exception as e:
                # 진짜 원인을 ID와 함께 풀 트레이스로 출력
                log_msg(f"Opt Loop Error (ID: {id_no}): {repr(e)}")
                log_msg(traceback.format_exc())


def _insert_opt_row(cur, row):
    row = list(row)
    while len(row) < 61:
        row.append("")
    cols = "ID_NO, " + ", ".join([f"OPT{str(i).zfill(2)}" for i in range(1, 61)])
    placeholders = ", ".join(["%s"] * 61)
    updates = ", ".join([f"OPT{str(i).zfill(2)} = VALUES(OPT{str(i).zfill(2)})" for i in range(1, 61)])
    sql = (f"INSERT INTO CAR_OPT({cols}) VALUES({placeholders}) "
           f"ON DUPLICATE KEY UPDATE {updates}")
    params = [row[i] for i in range(0, 61)]
    try:
        cur.execute(sql, params)
    except Exception:
        log_msg(f"[OPT-DB] execute 실패 ID={row[0]} / params_len={len(params)}")
        raise   # 상위에서 traceback 찍도록 다시 던짐


def insert_img_data(conn, car_img, chk_cols):
    with conn.cursor() as cur:
        for ind, row in enumerate(car_img):
            try:
                img_arr = list(row)
                while len(img_arr) < 21:
                    img_arr.append("")

                # ID_NO 없으면 스킵
                if not str(img_arr[0]).strip():
                    log_msg("이미지 row에 ID_NO 없음 → 스킵")
                    continue

                # id_no(img_arr[0]) 제외하고 실제 이미지값이 하나라도 있는지 확인
                has_img = any(str(v).strip() for v in img_arr[1:21])
                if not has_img:
                    log_msg(f"이미지 전부 빈 값 → UPSERT 스킵 (ID: {img_arr[0]})")
                    continue

                _insert_img_row(cur, img_arr)   # 실제 값 있을 때만 upsert
                conn.commit()
            except Exception as e:
                log_msg(f"Img Loop Error: {e}")


def _insert_img_row(cur, img_arr):
    img_arr = list(img_arr)
    while len(img_arr) < 21:        # 길이 보정 (IndexError 방지)
        img_arr.append("")
    cols = "ID_NO, " + ", ".join([f"IMG{str(i).zfill(2)}" for i in range(1, 21)])
    placeholders = ", ".join(["%s"] * 21)
    updates = ", ".join([f"IMG{str(i).zfill(2)} = VALUES(IMG{str(i).zfill(2)})" for i in range(1, 21)])
    sql = (f"INSERT INTO CAR_IMG({cols}) VALUES({placeholders}) "
           f"ON DUPLICATE KEY UPDATE {updates}")
    cur.execute(sql, [img_arr[i] for i in range(0, 21)])

# ============================================================
# CSV 출력 함수 (DB 기반 / 누적 출력)
# ============================================================
def save_cycle_for_date(conn, current_seq, date_str, reason="정상"):
    """이번 사이클(current_seq) 외의 Encar 매물을 CUR_USE_YN='N'으로 정리.
           정상 종료(자정 도달 / 30000건 도달) 시에만 sweep 실행."""
    # global CSV_SAVED_DATES
    #
    # if date_str in CSV_SAVED_DATES:
    #     log_msg(f"[{reason}] {date_str} 일자는 이미 CSV 저장됨 → 스킵")
    #     return

    log_msg("=" * 60)
    log_msg(f"[{reason}] CSV 저장 시작 (SEQ={current_seq}, 파일일자={date_str})")

    # 현재 CROWRING_SEQ 외의 행은 CUR_USE_YN을 'N'으로 만들어 누적 사이클 정리
    # 정상 종료(자정 도달 / 30000건 도달) 시에만 실행.
    # 에러·중단 시점에는 현재 SEQ가 전체 매물을 다 수집하지 못했을 수 있어,
    # 여기서 sweep하면 살아있는 재고까지 CUR_USE_YN='N'으로 꺼져 재고가 붕괴될 수 있음.
    if reason in ("자정 도달", "30000건 도달"):
        try:
            conn = check_db_connection(conn)
            cur = conn.cursor()
            sql = "UPDATE CAR_INFO SET CUR_USE_YN = 'N' WHERE SITE = 'Encar' AND CROWRING_SEQ <> %s "
            cur.execute(sql, [current_seq])
            conn.commit()
        except Exception as e:
            log_msg(f"CUR_USE_YN 업데이트 중 에러 발생: {e}")
    else:
        log_msg(f"[{reason}] 비정상 종료 → CUR_USE_YN sweep 스킵 (재고 보호)")

    # folder_path = r"D:\ru\car_data_ko1"
    # folder_path2 = r"D:\car_data"
    # os.makedirs(folder_path, exist_ok=True)
    # os.makedirs(folder_path2, exist_ok=True)
    # file_path = os.path.join(folder_path, f"{date_str}_KOREA1.csv")
    # file_path2 = os.path.join(folder_path2, f"{date_str}_KOREA1.csv")
    #
    # opt_args = ", ".join([f"NULLIF(o.OPT{str(i).zfill(2)}, '')" for i in range(1, 61)])
    # img_args = ", ".join([f"NULLIF(g.IMG{str(i).zfill(2)}, '')" for i in range(1, 21)])
    #
    # # 검색 조건(MAKE) 읽기 — 값 있으면 MAKE 필터 추가, 없으면 전체
    # sel_make = select_MAKE(conn)
    #
    # make_filter = ""
    # #params = [current_seq]
    # params = []
    #
    # if sel_make and '전체' not in sel_make:  # 빈 값이거나 '전체'가 포함되면 이 블록을 건너뜀
    #     make_filter = "AND i.MAKE LIKE %s"
    #     params.append(f"%{sel_make}%")
    #
    # sql = f"""
    #     SELECT
    #         i.ID_NO AS `Stock Id`,
    #         COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
    #         COALESCE(i.MAKE, '') AS Maker,
    #         COALESCE(NULLIF(i.MODEL_ENG, ''), i.MODEL, '') AS Model,
    #         COALESCE(NULLIF(i.GRADE_ENG, ''), i.GRADE, '') AS Grade,
    #         COALESCE(SUBSTRING(i.MODEL_YEAR, 1, 4), '') AS Year,
    #         COALESCE(i.MODEL_YEAR, '') AS Registration,
    #         COALESCE(i.VEHICLE_TYPE, '') AS `Products Type`,
    #         COALESCE(i.MILEAGE, '') AS Mileage,
    #         COALESCE(i.ENGINE_POWER, '') AS `Engine Capacity (cc)`,
    #         COALESCE(i.FUEL_TYPE, '') AS Fuel,
    #         COALESCE(i.TRANSMISSION, '') AS Transmission,
    #         COALESCE(i.COLOR, '') AS Color,
    #         COALESCE(i.STEERING, '') AS Steering,
    #         COALESCE(i.SEATS, '') AS Seats,
    #         COALESCE(i.DOORS, '') AS `Number of doors`,
    #         COALESCE(i.DRIVE_TYPE, '') AS `Drive Type`,
    #         COALESCE(i.PRICE_RU, '') AS Price,
    #         COALESCE(CONCAT_WS('|', {opt_args}), '') AS Accessories,
    #         COALESCE(CONCAT_WS('|', {img_args}), '') AS Image,
    #         COALESCE(i.`LENGTH`, '') AS Length,
    #         COALESCE(i.`WIDTH`, '')  AS Width,
    #         COALESCE(i.`HEIGHT`, '') AS Height
    #     FROM CAR_INFO i
    #     LEFT JOIN CAR_OPT o ON i.ID_NO = o.ID_NO
    #     LEFT JOIN CAR_IMG g ON i.ID_NO = g.ID_NO
    #     WHERE i.SITE = 'Encar'
    #       AND i.CUR_USE_YN = 'Y'
    #       AND IFNULL(i.MODEL_YEAR, '') <> ''
    #       {make_filter}
    #       AND i.MODEL IN (
    #           SELECT SUB_CODE FROM TB_BASE_CODE
    #           WHERE MAIN_CODE IN ('MAKE_INFO', 'MAKE_INFO_F')
    #             AND IFNULL(SUB_CODE, '') <> ''
    #             AND IFNULL(REF_STR1, '') <> ''
    #       )
    # """
    # # 현재 조회시 CUR_USE_YN = 'Y'인 부분들 다 가져오도록 변환.
    # # AND i.CROWRING_SEQ = %s
    # conn = check_db_connection(conn)
    #
    # try:
    #     start_time = time.time()
    #     df = pd.read_sql_query(sql, conn, params=params)
    #     load_sec = time.time() - start_time
    #     log_msg(f"DB 조회 완료: {len(df)}건 ({load_sec:.1f}초)")
    #
    #     if len(df) == 0:
    #         log_msg("CUR_USE_YN='Y' 데이터가 없습니다. CSV 생성 안 함.")
    #         return
    #
    #     # === 번역 처리 (unique → map 방식으로 호출 최소화) ===
    #     trans_start = time.time()
    #
    #     # Color는 괄호 앞만 살리고 번역
    #     if 'Color' in df.columns:
    #         unique_colors = df['Color'].dropna().astype(str).unique()
    #         color_map = {v: do_translate(v.split('(')[0].strip()) for v in unique_colors}
    #         df['Color'] = df['Color'].astype(str).map(color_map).fillna(df['Color'])
    #
    #     # 그 외 번역 대상 컬럼 (Model은 MODEL_ENG로 이미 영문이지만, 빈값일 때 한글일 수도 있어 함께 처리)
    #     for col in ['Maker', 'Model', 'Fuel', 'Transmission', 'Products Type']:
    #         if col in df.columns:
    #             unique_vals = df[col].dropna().astype(str).unique()
    #             trans_map = {v: do_translate(v) for v in unique_vals}
    #             df[col] = df[col].astype(str).map(trans_map).fillna(df[col])
    #
    #     trans_sec = time.time() - trans_start
    #     log_msg(f"번역 적용 완료 ({trans_sec:.1f}초)")
    #
    #     # === CSV 저장 ===
    #     write_start = time.time()
    #     # 누적 출력이므로 같은 일자 파일이 이미 있어도 overwrite (덮어쓰기)
    #     df.to_csv(
    #         file_path,
    #         mode='w',
    #         index=False,
    #         header=True,
    #         encoding='utf-8-sig'
    #     )
    #
    #     # 2) D:\car_data 에 저장 (여긴 그냥 저장만, 삭제 없음)
    #     df.to_csv(
    #         file_path2,
    #         mode='w',
    #         index=False,
    #         header=True,
    #         encoding='utf-8-sig'
    #     )
    #
    #     write_sec = time.time() - write_start
    #     log_msg(f"CSV 저장 완료: {file_path} ({len(df)}건, SEQ={current_seq}, 쓰기 {write_sec:.1f}초)")
    #
    #     # 폴더 안에서 방금 저장한 파일 1건만 남기고 나머지 삭제
    #     try:
    #         keep = os.path.abspath(file_path)  # 방금 저장한 파일 (보존 대상)
    #         for f in glob.glob(os.path.join(folder_path, "*.csv")):
    #             if os.path.abspath(f) != keep:
    #                 os.remove(f)
    #                 log_msg(f"이전 파일 삭제: {f}")
    #     except Exception as e:
    #         log_msg(f"이전 파일 정리 실패: {e}")
    #
    #     # 이번 사이클 안에서 출력한 일자 기록
    #     CSV_SAVED_DATES.add(date_str)
    #
    # except Exception as e:
    #     log_msg(f"CSV 저장 실패: {e}")
    #     log_msg(traceback.format_exc())

    log_msg("=" * 60)

# ============================================================
# CSV 출력 함수 (DB 기반 / 누적 출력)
# ============================================================
def save_csv_for_all_date(conn, current_seq, date_str, reason="정상"):
    """ ENCAR, KB 전체 데이터 저장. """
    global CSV_ALL_SAVED_DATES

    if date_str in CSV_ALL_SAVED_DATES:
        log_msg(f"[{reason}] {date_str} 통합 CSV 이미 저장됨 → 스킵")
        return

    log_msg("=" * 60)
    log_msg(f"[{reason}] CSV 저장 시작 (SEQ={current_seq}, 파일일자={date_str})")

    # KB CROWRING_SEQ 부분 추가.
    #kb_seq = kb_crowring_seq(conn)

    folder_path = r"D:\dm\car_data_ko_all"
    folder_path2 = r"D:\ru\car_data_ko1"
    os.makedirs(folder_path, exist_ok=True)
    os.makedirs(folder_path2, exist_ok=True)
    file_path = os.path.join(folder_path, f"{date_str}_KOREA_ALL.csv")
    file_path2 = os.path.join(folder_path2, f"{date_str}_KOREA_ALL.csv")

    opt_args = ", ".join([f"NULLIF(o.OPT{str(i).zfill(2)}, '')" for i in range(1, 61)])
    img_args = ", ".join([f"NULLIF(g.IMG{str(i).zfill(2)}, '')" for i in range(1, 21)])

    # 검색 조건(MAKE) 읽기 — 값 있으면 MAKE 필터 추가, 없으면 전체
    sel_make = select_MAKE(conn)

    make_filter = ""
    #params = [current_seq]
    params = []

    if sel_make and '전체' not in sel_make:
        make_filter = "AND i.MAKE LIKE %s"
        params.append(f"%{sel_make}%")   # 첫 번째 블록(Encar)용 MAKE

    # KB seq는 두 번째 블록의 CROWRING_SEQ = %s 자리
    #params.append(kb_seq)

    # 두 번째 블록(KB)에도 같은 make_filter가 삽입되므로 MAKE를 한 번 더 추가
    if make_filter:
        params.append(f"%{sel_make}%")

    sql = f"""
        SELECT 
            i.ID_NO AS `Stock Id`,
            COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
            COALESCE(i.MAKE, '') AS Maker,
            COALESCE(NULLIF(i.MODEL_ENG, ''), i.MODEL, '') AS Model,
            COALESCE(NULLIF(i.GRADE_ENG, ''), i.GRADE, '') AS Grade,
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
            COALESCE(i.PRICE_RU, '') AS Price_RU,
            COALESCE(i.PRICE_DM, '') AS Price_DM,
            COALESCE(CONCAT_WS('|', {opt_args}), '') AS Accessories,
            COALESCE(CONCAT_WS('|', {img_args}), '') AS Image,
            COALESCE(i.`LENGTH`, '') AS Length,
            COALESCE(i.`WIDTH`, '')  AS Width,
            COALESCE(i.`HEIGHT`, '') AS Height
        FROM CAR_INFO i
        LEFT JOIN CAR_OPT o ON i.ID_NO = o.ID_NO
        LEFT JOIN CAR_IMG g ON i.ID_NO = g.ID_NO
        WHERE i.SITE = 'Encar'
          AND i.CUR_USE_YN = 'Y'
          AND IFNULL(i.MODEL_YEAR, '') <> ''
          {make_filter}
          AND i.MODEL IN (
              SELECT SUB_CODE FROM TB_BASE_CODE
              WHERE MAIN_CODE IN ('MAKE_INFO', 'MAKE_INFO_F')
                AND IFNULL(SUB_CODE, '') <> ''
                AND IFNULL(REF_STR1, '') <> ''
          )
        UNION ALL
        SELECT 
            i.ID_NO AS `Stock Id`,
            COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
            COALESCE(i.MAKE, '') AS Maker,
            COALESCE(NULLIF(i.MODEL_ENG, ''), i.MODEL, '') AS Model,
            COALESCE(NULLIF(i.GRADE_ENG, ''), i.GRADE, '') AS Grade,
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
            COALESCE(i.PRICE_RU, '') AS Price_RU,
            COALESCE(i.PRICE_DM, '') AS Price_DM,
            COALESCE(CONCAT_WS('|', {opt_args}), '') AS Accessories,
            COALESCE(CONCAT_WS('|', {img_args}), '') AS Image,
            COALESCE(i.`LENGTH`, '') AS Length,
            COALESCE(i.`WIDTH`, '')  AS Width,
            COALESCE(i.`HEIGHT`, '') AS Height
        FROM CAR_INFO i
        LEFT JOIN CAR_OPT o ON i.ID_NO = o.ID_NO
        LEFT JOIN CAR_IMG g ON i.ID_NO = g.ID_NO
        WHERE i.SITE = 'KB'
          AND i.CUR_USE_YN = 'Y'
          AND IFNULL(i.MODEL_YEAR, '') <> ''
          {make_filter}
          AND i.MODEL IN (
              SELECT SUB_CODE FROM TB_BASE_CODE
              WHERE MAIN_CODE IN ('MAKE_INFO', 'MAKE_INFO_F')
                AND IFNULL(SUB_CODE, '') <> ''
                AND IFNULL(REF_STR1, '') <> ''
          )        
    """
    # 현재 조회시 CUR_USE_YN = 'Y'인 부분들 다 가져오도록 변환.
    # AND i.CROWRING_SEQ = %s
    conn = check_db_connection(conn)

    try:
        start_time = time.time()

        # KB param 추가
        df = pd.read_sql_query(sql, conn, params=params)
        load_sec = time.time() - start_time
        log_msg(f"DB 조회 완료: {len(df)}건 ({load_sec:.1f}초)")

        if len(df) == 0:
            log_msg("CUR_USE_YN='Y' 데이터가 없습니다. CSV 생성 안 함.")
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

        # RU or DM 가격 제거.
        df_dm = _pick_price(df, 'Price_DM')
        df_ru = _pick_price(df, 'Price_RU')

        # === CSV 저장 ===
        write_start = time.time()
        # 누적 출력이므로 같은 일자 파일이 이미 있어도 overwrite (덮어쓰기)
        df_dm.to_csv(
            file_path,
            mode='w',
            index=False,
            header=True,
            encoding='utf-8-sig'
        )
        
        df_ru.to_csv(
            file_path2,
            mode='w',
            index=False,
            header=True,
            encoding='utf-8-sig'
        )

        write_sec = time.time() - write_start
        log_msg(f"dm 한국 CSV 저장 완료: {file_path} ({len(df)}건, SEQ={current_seq}, 쓰기 {write_sec:.1f}초)")
        log_msg(f"ru 한국 CSV 저장 완료: {file_path2} ({len(df)}건, SEQ={current_seq}, 쓰기 {write_sec:.1f}초)")

        # dm 폴더 안에서 방금 저장한 파일 1건만 남기고 나머지 삭제
        try:
            keep = os.path.abspath(file_path)  # 방금 저장한 파일 (보존 대상)
            for f in glob.glob(os.path.join(folder_path, "*.csv")):
                if os.path.abspath(f) != keep:
                    os.remove(f)
                    log_msg(f"이전 파일 삭제: {f}")
        except Exception as e:
            log_msg(f"이전 파일 정리 실패: {e}")

        # ru 폴더 안에서 방금 저장한 파일 1건만 남기고 나머지 삭제
        try:
            keep = os.path.abspath(file_path2)  # 방금 저장한 파일 (보존 대상)
            for f in glob.glob(os.path.join(folder_path2, "*.csv")):
                if os.path.abspath(f) != keep:
                    os.remove(f)
                    log_msg(f"이전 파일 삭제: {f}")
        except Exception as e:
            log_msg(f"이전 파일 정리 실패: {e}")

        CSV_ALL_SAVED_DATES.add(date_str)

    except Exception as e:
        log_msg(f"CSV 저장 실패: {e}")
        log_msg(traceback.format_exc())

    log_msg("=" * 60)

# ============================================================
# 자정 대기 함수 (3만건 도달 후 다음 자정까지)
# ============================================================
def wait_until_midnight():
    """다음 자정(00:00)까지 대기"""
    now = datetime.datetime.now()
    next_midnight = (now + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)

    log_msg("=" * 60)
    log_msg(f"30000건 도달 → 다음 자정({next_midnight.strftime('%Y-%m-%d %H:%M:%S')})까지 대기")
    log_msg("=" * 60)

    check_interval = 60  # 1분마다 체크
    log_interval = 60 * 60  # 60분마다 로그
    last_log_time = 0

    while True:
        now = datetime.datetime.now()
        if now >= next_midnight:
            log_msg("=" * 60)
            log_msg(f" 자정 도달! 65초 후 새 사이클 시작...")
            log_msg("=" * 60)
            time.sleep(65)
            return

        remaining = next_midnight - now
        total_seconds = int(remaining.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60

        current_time = time.time()
        if current_time - last_log_time >= log_interval:
            log_msg(f"[대기 중] 남은 시간: {hours}시간 {minutes}분 (자정까지)")
            last_log_time = current_time

        time.sleep(check_interval)


# ============================================================
# 드라이버 관련
# ============================================================
def setup_driver(headless=False):
    options = uc.ChromeOptions()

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
    # ↓ 백그라운드 창 렌더링 throttle 방지 (옵션 lazy-load 누락 핵심 대응)
    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")

    options.page_load_strategy = 'eager'

    try:
        detected_version = None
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
        driver.program_id = PROGRAM_ID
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
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except:
        pass

def kill_chrome_by_userdata(temp_dir):
    """user-data-dir 경로로 매칭되는 chrome/chromedriver 프로세스를 자식까지 종료.
    WMIC/taskkill보다 Windows 버전에 안정적이고, 고아 프로세스도 잡는다."""
    if not temp_dir:
        return
    killed = 0
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            name = (proc.info['name'] or "").lower()
            if 'chrome' not in name:          # chrome.exe, chromedriver.exe 모두 포함
                continue
            cmdline = " ".join(proc.info['cmdline'] or [])
            if temp_dir in cmdline:           # 유니크 경로 매칭 → 내 드라이버만 잡힘
                try:
                    for child in proc.children(recursive=True):  # 렌더러/GPU/crashpad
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

    # 1단계: 드라이버/브라우저 PID 수집 (수집 가능한 경우)
    pids_to_kill = []
    try:
        if driver.service and driver.service.process:
            pids_to_kill.append(driver.service.process.pid)
    except:
        pass
    try:
        if hasattr(driver, 'browser_pid') and driver.browser_pid:
            pids_to_kill.append(driver.browser_pid)
    except:
        pass

    # 2단계: 정상 종료 시도 (탭 닫고 quit)
    try:
        try:
            while len(driver.window_handles) > 1:
                driver.switch_to.window(driver.window_handles[-1])
                driver.close()
            driver.switch_to.window(driver.window_handles[0])
        except:
            pass

        try:
            driver.quit()
        except:
            pass
        time.sleep(2)
    except:
        pass

    # 3단계: 수집된 PID 강제 종료
    for pid in pids_to_kill:
        try:
            subprocess.run(
                f"taskkill /F /T /PID {pid}",
                shell=True,
                capture_output=True,
                timeout=10
            )
        except Exception as e:
            log_msg(f"PID {pid} 킬 중 에러: {e}")

    # [핵심] user-data-dir 경로로 매칭되는 모든 크롬 프로세스 강제 종료
    # 이게 가장 확실한 방법. 이 드라이버가 띄운 크롬만 정확히 죽임.
    if temp_dir:
        try:
            kill_chrome_by_userdata(temp_dir)
            time.sleep(1)
        except Exception as e:
            log_msg(f"psutil 기반 프로세스 정리 중 에러: {e}")

    # 5단계: 임시 폴더 삭제
    if temp_dir and os.path.exists(temp_dir):
        if program_id and program_id in os.path.basename(temp_dir):
            time.sleep(2)

            for i in range(10):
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

            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)

    try:
        gc.collect()
    except:
        pass


# ============================================================
# 메인 크롤링 함수
# ============================================================
def scrape_encar_selenium(keyword, conn, items_per_page=20):
    global CROWRING_SEQ, CYCLE_COUNT, CSV_ALL_SAVED_DATES, PRICE_ADJUST_RULES, PRICE_ADJUST_RULES2, CAPTCHA_STREAK, PRICE_RULES_LOADED, PRICE_RULES2_LOADED #, CSV_SAVED_DATES

    # CROWRING_SEQ 초기화 (재시작 안전)
    CROWRING_SEQ = init_crowring_seq(conn)
    update_crowring_seq_to_base(conn, CROWRING_SEQ)
    log_msg(f"[SEQ] MAX+1 기준 시작: {CROWRING_SEQ}")

    while True:  # 30000건 사이클 외부 루프
        log_msg("=" * 60)
        log_msg(f"========== 사이클 시작 (CROWRING_SEQ = {CROWRING_SEQ}) ==========")
        log_msg("=" * 60)

        CYCLE_COUNT = 0
        #CSV_SAVED_DATES = set()
        CSV_ALL_SAVED_DATES = set()
        PRICE_ADJUST_RULES = []
        PRICE_ADJUST_RULES2 = []
        PRICE_RULES_LOADED = False
        PRICE_RULES2_LOADED = False
        last_check_date = datetime.datetime.now().strftime('%Y%m%d')

        finished_30k = False

        try:
            # 페이지 라운드 루프 (전 페이지 한 바퀴를 여러 번 돌 수 있음)
            while not finished_30k:
                # 전체 페이지 수 계산
                log_msg("전체 페이지 수 계산 시작...")
                total_pages = 1
                try:
                    temp_driver = setup_driver(headless=True)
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

                # 배치 루프
                for start_chunk in range(1, total_pages + 1, BATCH_SIZE):
                    if finished_30k:
                        break

                    end_chunk = min(start_chunk + BATCH_SIZE, total_pages + 1)
                    log_msg(f"\n>>> 배치 시작: {start_chunk} ~ {end_chunk - 1} 페이지 (메모리 초기화)")

                    driver = None
                    try:
                        conn = check_db_connection(conn)

                        max_retries = 3
                        for attempt in range(max_retries):
                            try:
                                driver = setup_driver(headless=False)
                                break
                            except Exception as e:
                                log_msg(f"드라이버 시작 실패 ({attempt + 1}/{max_retries}): {e}")
                                time.sleep(5)
                                if driver:
                                    force_close_driver(driver)

                        if not driver:
                            log_msg("드라이버 실행 최종 실패. 다음 배치로 넘어갑니다.")
                            continue

                        consec_captcha = 0

                        # --- 페이지 루프 ---
                        for page in range(start_chunk, end_chunk):
                            if finished_30k:
                                break

                            #sel_make = select_MAKE(conn)
                            log_msg(f"--- Page {page} 처리 중 (누적 {CYCLE_COUNT}/{MAX_COUNT}) ---")
                            swap_driver = False
                            car_info = []
                            car_opt = []
                            car_img = []
                            chk_col = []

                            try:
                                base_url = f"https://www.encar.com/dc/dc_carsearchlist.do"
                                url = f'{base_url}#!{{"action": "(And.Hidden.N._.CarType.Y.)", "toggle": {{}}, "layer": "", "sort": "ModifiedDate", "page": {page}, "limit": {items_per_page}}}'
                                driver.get(url)
                                human_delay(2.5, 4.0)
                                #time.sleep(random.uniform(2.5, 4.0))

                                if is_captcha_present(driver):
                                    log_msg(f"[CAPTCHA] 리스트 감지 → 체크박스 클릭 시도 (page {page})")
                                    if try_click_recaptcha(driver):
                                        log_msg("[CAPTCHA] 체크박스 통과 성공 → 계속 진행")
                                        consec_captcha = 0
                                    else:
                                        consec_captcha += 1
                                        log_msg(
                                            f"[CAPTCHA] 리스트 챌린지 (연속 {consec_captcha}/{CAPTCHA_SKIP_LIMIT}) (page {page})")
                                        if consec_captcha >= CAPTCHA_SKIP_LIMIT:
                                            log_msg("[CAPTCHA] 리스트 한도 초과 → 드라이버 교체 후 다음 페이지")
                                            #CAPTCHA_STREAK += 1
                                            driver = recreate_driver(driver)
                                            consec_captcha = 0
                                            if not driver:
                                                log_msg("드라이버 재생성 최종 실패 → 배치 종료")
                                                break
                                            continue

                                if random.random() < 0.6:
                                    human_scroll(driver)

                                items = driver.find_elements(By.CSS_SELECTOR, "#sr_normal > tr")
                                if not items:
                                    log_msg("매물이 없습니다. (로딩 실패 또는 끝)")
                                    continue

                                # --- 페이지의 모든 ID를 먼저 수집 ---
                                page_id_list = []
                                for item in items:
                                    try:
                                        tmp_id = item.get_attribute("data-impression").split("|")[0]
                                        if tmp_id:
                                            page_id_list.append(tmp_id)
                                    except:
                                        continue

                                # --- 한 번에 bulk 조회 ---
                                exist_map = select_info_data_bulk(conn, page_id_list, "Encar")
                                #log_msg(f"페이지 {page} ID 수집: {len(page_id_list)}건, 기존 매물: {sum(1 for v in exist_map.values() if v == 'O')}건")

                                seen_ids = set()

                                # --- 아이템 루프 ---
                                for idx, item in enumerate(items):
                                    id_no = ""
                                    try:
                                        try:
                                            id_no = item.get_attribute("data-impression").split("|")[0]
                                            log_msg(f"ID: {id_no}")
                                        except:
                                            continue

                                        # ← 추가: 이 페이지에서 이미 처리한 ID면 건너뛰기
                                        if id_no in seen_ids:
                                            log_msg(f"중복 ID (이 페이지에서 이미 처리) → 스킵: {id_no}")
                                            continue
                                        seen_ids.add(id_no)

                                        #sel_result = select_info_data(conn, id_no, "Encar")
                                        #current_chk = [id_no, sel_result]
                                        sel_result = exist_map.get(id_no, 'X')
                                        current_chk = [id_no, sel_result]

                                        arr_car_info = ["Encar", id_no]
                                        arr_car_opt = [id_no]
                                        arr_car_img = [id_no]

                                        try:
                                            make = item.find_element(By.CSS_SELECTOR, ".cls > strong").text
                                            #log_msg(f"Make: {make}")
                                            # if sel_make and sel_make not in make:
                                            #     log_msg(f"검색 조건 불일치 (DB: {sel_make} / 현재: {make}) → 스킵")
                                            #     continue
                                        except:
                                            make = ""
                                        arr_car_info.append(make)

                                        # 상세 페이지 진입 (KB 방식: JS 클릭 + 새 탭 대기)
                                        try:
                                            link = item.find_element(By.CSS_SELECTOR, ".inf > a")
                                            href = link.get_attribute("href")
                                            target = link.get_attribute("target")
                                            before = list(driver.window_handles)
                                            log_msg(f"href={href} / target={target} / before={before}")

                                            if not href:
                                                log_msg(f"href 없음 (ID: {id_no}) → 스킵")
                                                continue

                                            #driver.execute_script("window.open(arguments[0], '_blank');", href)

                                            driver.execute_script(
                                                "arguments[0].scrollIntoView({block:'center', behavior:'smooth'});",
                                                link)
                                            time.sleep(random.uniform(0.5, 1.2))
                                            try:
                                                actions = ActionChains(driver)
                                                actions.move_to_element(link).pause(random.uniform(0.3, 0.8))
                                                actions.key_down(Keys.CONTROL).click(link).key_up(Keys.CONTROL)
                                                actions.perform()
                                            except Exception:
                                                driver.execute_script("arguments[0].click();", link)
                                            time.sleep(0.3)

                                            ## 요소를 화면 중앙으로 스크롤 (가림/화면밖 클릭 방지)
                                            #driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)

                                            time.sleep(0.3)

                                            # # 일반 클릭 → 실패 시 JS 클릭 폴백
                                            # try:
                                            #     link.click()
                                            # except:
                                            #     driver.execute_script("arguments[0].click();", link)
                                            #
                                            # # 새 탭이 실제로 뜰 때까지 최대 5초 대기
                                            # try:
                                            #     WebDriverWait(driver, 5).until(lambda d: len(d.window_handles) > before)
                                            # except:
                                            #     log_msg(f"새 탭 안 열림 (ID: {id_no}) → 스킵")
                                            #     continue

                                            try:
                                                WebDriverWait(driver, 7).until(
                                                    lambda d: len(d.window_handles) > len(before))

                                            except:
                                                log_msg(f"새 탭 안 열림 (ID: {id_no}) → 스킵")
                                                continue

                                            time.sleep(random.uniform(1.0, 2.0))
                                        except:
                                            log_msg(f"클릭 실패 (ID: {id_no})")
                                            continue

                                        # 새로 생긴 핸들로 전환 (개수 비교보다 안전)
                                        new_handle = [h for h in driver.window_handles if h not in before][-1]
                                        driver.switch_to.window(new_handle)

                                        if is_captcha_present(driver):
                                            log_msg(f"[CAPTCHA] 상세 진입 감지 → 체크박스 클릭 시도 (ID: {id_no})")
                                            if try_click_recaptcha(driver):
                                                log_msg("[CAPTCHA] 체크박스 통과 성공 → 계속 진행")
                                                consec_captcha = 0
                                            else:
                                                consec_captcha += 1
                                                log_msg(
                                                    f"[CAPTCHA] 이미지 챌린지 (연속 {consec_captcha}/{CAPTCHA_SKIP_LIMIT}) (ID: {id_no})")
                                                try:
                                                    driver.close()  # 상세 탭 닫기
                                                except Exception:
                                                    pass
                                                try:
                                                    driver.switch_to.window(before[0])  # 목록 탭 복귀
                                                except Exception:
                                                    try:
                                                        driver.switch_to.window(driver.window_handles[0])
                                                    except Exception:
                                                        pass
                                                if consec_captcha >= CAPTCHA_SKIP_LIMIT:
                                                    log_msg("[CAPTCHA] 상세 한도 초과 → 모은 데이터 저장 후 드라이버 교체")
                                                    swap_driver = True
                                                    break
                                                continue

                                        # if len(driver.window_handles) > 1:
                                        #     driver.switch_to.window(driver.window_handles[-1])

                                        # 차명
                                        d_name = ""
                                        try:
                                            d_name = driver.find_element(By.CSS_SELECTOR, ".oZ_MhJKzq4").text
                                        except:
                                            d_name = ""

                                        d_name = (d_name or "").strip()  # drive 판정에 계속 쓰므로 원본 유지

                                        # ===== 여기부터 추가 =====
                                        if not d_name:
                                            # log_msg(f"빈 차명 감지 (ID: {id_no}) → 페이지 상태 진단")
                                            # try:
                                            #     cur_url = driver.current_url
                                            #     title = driver.title
                                            #     html = driver.page_source or ""
                                            #
                                            #     block_signals = [
                                            #         "captcha", "recaptcha", "hcaptcha",
                                            #         "verify", "verification", "robot", "bot",
                                            #         "Access Denied", "blocked", "차단", "보안", "접근",
                                            #         "비정상", "자동", "확인이 필요", "cloudflare", "Just a moment"
                                            #     ]
                                            #     hit = [w for w in block_signals if w.lower() in html.lower()]
                                            #
                                            #     log_msg(f"  - URL: {cur_url}")
                                            #     log_msg(f"  - TITLE: {title}")
                                            #     log_msg(f"  - HTML 길이: {len(html)}")
                                            #     log_msg(f"  - 탐지 키워드: {hit if hit else '없음'}")
                                            #
                                            #     ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                                            #     try:
                                            #         driver.save_screenshot(f"C:\\temp\\block_{id_no}_{ts}.png")
                                            #     except:
                                            #         pass
                                            #     try:
                                            #         with open(f"C:\\temp\\block_{id_no}_{ts}.html", "w",
                                            #                   encoding="utf-8") as f:
                                            #             f.write(html)
                                            #     except:
                                            #         pass
                                            # except Exception as diag_e:
                                            #     log_msg(f"  - 진단 중 에러(세션 이미 사망 가능): {diag_e}")

                                            # 상세 탭 닫고 목록 복귀 후 스킵
                                            log_msg(f"빈 차명 → 스킵 (ID: {id_no})")
                                            try:
                                                if driver.current_window_handle != driver.window_handles[0]:
                                                    driver.close()
                                                driver.switch_to.window(driver.window_handles[0])
                                            except:
                                                pass
                                            continue

                                        # 분리 로직 사용
                                        car_model, car_grade, model_info = split_model_grade(d_name, make)

                                        arr_car_info.append(car_model)
                                        log_msg(f"1. 차명: {d_name} / 모델: {car_model} / 그레이드: {car_grade}")

                                        # 이미지 (최대 20개)
                                        try:
                                            img_items = driver.find_elements(By.CSS_SELECTOR, ".swiper-wrapper > div")
                                            for img_item in img_items[1:21]:
                                                try:
                                                    img_src = img_item.find_element(By.CSS_SELECTOR,
                                                                                    "button > img").get_attribute(
                                                        "data-src") or \
                                                              img_item.find_element(By.CSS_SELECTOR,
                                                                                    "button > img").get_attribute("src")
                                                    img_src = convert_to_short_url(img_src)
                                                    arr_car_img.append(img_src)
                                                except:
                                                    arr_car_img.append("")
                                        except:
                                            pass

                                        while len(arr_car_img) < 21:
                                            arr_car_img.append("")

                                        # 가격
                                        Price = 0
                                        d_price = "0만원"
                                        try:
                                            # 메인 가격 블록(p[data-intl-currency='true']) 안의 amount span을 특정
                                            price_p = WebDriverWait(driver, 10).until(
                                                EC.presence_of_element_located(
                                                    (By.CSS_SELECTOR, "p[data-intl-currency='true']"))
                                            )
                                            amount_elem = price_p.find_element(By.CSS_SELECTOR,
                                                                               "[data-intl-currency-amount]")

                                            amount_won = amount_elem.get_attribute(
                                                "data-intl-currency-amount")  # "10200000"
                                            if amount_won and amount_won.isdigit():
                                                Price = int(amount_won) // 10000  # 원 → 만원 (1020)
                                                d_price = f"{Price}만원"
                                            else:
                                                # 폴백: 보이는 텍스트 (예: "1,020만원")
                                                d_price = price_p.text
                                                Price = int(d_price.replace("만원", "").replace(",", "").strip())
                                        except:
                                            # 최후 폴백: 기존 해시 클래스
                                            try:
                                                d_price = driver.find_element(By.CSS_SELECTOR, ".is4Ms_K_3M").text
                                                Price = int(d_price.replace("만원", "").replace(",", "").strip())
                                            except:
                                                d_price = "0"
                                                Price = 0

                                        if '계약' in d_price or '9999' in d_price or Price == 0:
                                            driver.close()
                                            driver.switch_to.window(driver.window_handles[0])
                                            continue

                                        arr_car_info.append(d_price)
                                        #log_msg(f"2. 가격: {d_price}")

                                        # 구동 방식
                                        drive = "4WD" if "4WD" in d_name else "2WD"
                                        arr_car_info.extend([drive, "Sale", "Left"])

                                        # 상세 스펙 (항상 정확히 11개로 맞춰서 추가 → 인덱스 밀림 방지)
                                        spec_vals = []
                                        try:
                                            driver.find_element(By.CSS_SELECTOR, ".rwLLFeYcq5").click()
                                            specs = driver.find_elements(By.CSS_SELECTOR, ".DovpSUTlOX > ul > li")
                                            for spec in specs[:11]:
                                                try:
                                                    d_spec = spec.find_element(By.CSS_SELECTOR, "span").text
                                                except:
                                                    d_spec = ""  # 개별 스펙 실패해도 그 칸만 빈 값
                                                if "LPG" in d_spec:
                                                    d_spec = d_spec.split("(")[0]
                                                spec_vals.append(d_spec)

                                            # 닫기 버튼: 해시 접미사가 바뀌어도 견디도록 부분 매칭
                                            closed = False
                                            close_selectors = [
                                                "button[class*='BottomSheet-module_close_btn']",  # 클래스 앞부분 매칭
                                            ]
                                            for sel in close_selectors:
                                                try:
                                                    btn = driver.find_element(By.CSS_SELECTOR, sel)
                                                    driver.execute_script("arguments[0].click();", btn)  # JS 클릭이 더 안정적
                                                    closed = True
                                                    break
                                                except:
                                                    continue

                                            # CSS로 못 찾으면 "닫기" 텍스트로 폴백
                                            if not closed:
                                                try:
                                                    btn = driver.find_element(
                                                        By.XPATH,
                                                        "//button[.//span[contains(text(), '닫기')]]"
                                                    )
                                                    driver.execute_script("arguments[0].click();", btn)
                                                    closed = True
                                                except:
                                                    pass

                                            time.sleep(0.5)
                                        except:
                                            pass

                                        # 11개 미만이면 빈 값으로 채우고, 초과분은 잘라서 항상 정확히 11개
                                        while len(spec_vals) < 11:
                                            spec_vals.append("")
                                        arr_car_info.extend(spec_vals[:11])


                                        arr_car_info.extend(["korea", ""])

                                        # ============================================
                                        # 옵션 (최대 60개) — 부가 정보이므로 실패해도 차량 본체는 저장
                                        # ============================================
                                        list_handle = before[0]
                                        opt_collected = 0  # 이번 매물에서 실제 담은 옵션 개수

                                        try:
                                            target_xpath = "//button[contains(., '옵션 모두보기')]"

                                            # 1) 버튼 찾기
                                            btn = None
                                            for _ in range(5):
                                                try:
                                                    btn = driver.find_element(By.XPATH, target_xpath)
                                                    break
                                                except NoSuchElementException:
                                                    driver.execute_script("window.scrollBy(0, 500);")
                                                    time.sleep(0.5)

                                            if btn is None:
                                                log_msg(f"[OPT] 버튼 못 찾음 (ID: {id_no})")
                                            else:
                                                log_msg(f"[OPT] 버튼 찾음 → 클릭 (ID: {id_no})")
                                                driver.execute_script("arguments[0].click();", btn)
                                                time.sleep(1)

                                                # 2) 새 창 여부
                                                opt_window = None
                                                for h in driver.window_handles:
                                                    if h not in (list_handle, new_handle):
                                                        opt_window = h
                                                        break
                                                if opt_window:
                                                    log_msg(f"[OPT] 새 창 감지 → 전환 (ID: {id_no})")
                                                    driver.switch_to.window(opt_window)
                                                else:
                                                    log_msg(f"[OPT] 같은 탭 모달로 추정 (ID: {id_no})")

                                                # 현재 옵션 창/탭을 실제로 화면 앞으로 (throttle 해제)
                                                try:
                                                    driver.execute_cdp_cmd("Page.bringToFront", {})
                                                    time.sleep(0.3)
                                                except Exception as be:
                                                    log_msg(f"[OPT] bringToFront 실패(무시): {be}")

                                                # 3) '전체 옵션 보기' 펼치기
                                                try:
                                                    driver.find_element(By.CSS_SELECTOR, ".CZzs7VT1ci").click()
                                                    log_msg(f"[OPT] 전체 옵션 보기 클릭 성공 (ID: {id_no})")
                                                    time.sleep(0.5)
                                                except NoSuchElementException:
                                                    log_msg(f"[OPT] 전체 옵션 보기 버튼 없음(.CZzs7VT1ci) (ID: {id_no})")

                                                # 4) 항목 수집
                                                xpath = "//button[contains(., '전체 옵션 보기')]/..//li[descendant::a]"

                                                # (a) 옵션 영역을 화면 안으로 끌어와 lazy-load 렌더 트리거
                                                #     (백그라운드 창에서 li가 안 채워지는 문제 대응)
                                                try:
                                                    driver.execute_script(
                                                        "window.scrollTo(0, document.body.scrollHeight);")
                                                    time.sleep(0.3)
                                                    driver.execute_script("window.scrollTo(0, 0);")
                                                    time.sleep(0.3)
                                                except Exception:
                                                    pass

                                                # (b) li가 나타나고 + 첫 항목 텍스트가 실제로 채워질 때까지 대기
                                                #     (개수만 차고 텍스트가 빈 채로 읽히는 것 방지)
                                                def _opts_ready(d):
                                                    els = d.find_elements(By.XPATH, xpath)
                                                    if not els:
                                                        return False
                                                    # 하나라도 텍스트가 들어와 있으면 렌더 완료로 판단
                                                    return any((e.text or "").strip() for e in els[:5])

                                                try:
                                                    WebDriverWait(driver, 8).until(_opts_ready)
                                                except TimeoutException:
                                                    log_msg(f"[OPT] li 렌더 대기 타임아웃 (ID: {id_no})")

                                                opts = driver.find_elements(By.XPATH, xpath)
                                                #log_msg(f"[OPT] li 후보 {len(opts)}개 (ID: {id_no})")

                                                for oi, opt in enumerate(opts):
                                                    try:
                                                        # 개별 항목을 화면 안으로 (가림/미렌더 방지)
                                                        try:
                                                            driver.execute_script(
                                                                "arguments[0].scrollIntoView({block:'center'});",
                                                                opt)
                                                        except Exception:
                                                            pass

                                                        raw = (opt.text or "").strip()
                                                        if raw == "":
                                                            #log_msg(f"[OPT] #{oi} opt.text 빈 값 → 스킵")
                                                            continue
                                                        t1 = opt.find_element(
                                                            By.CSS_SELECTOR, "a > span:nth-child(2)").text
                                                        t2 = opt.find_element(
                                                            By.CSS_SELECTOR, "a > span:nth-child(3)").text
                                                        joined = (t1 + " " + t2).strip()

                                                        # span이 비면 raw 전체로 폴백 (구조 변경 대비)
                                                        if not joined:
                                                            joined = raw

                                                        opt_text = do_translate(joined)
                                                        #log_msg(
                                                        #    f"[OPT] #{oi} raw='{raw}' / t1='{t1}' / t2='{t2}' / 번역후='{opt_text}'")
                                                        if opt_text:
                                                            arr_car_opt.append(opt_text)
                                                            opt_collected += 1
                                                        else:
                                                            log_msg(f"[OPT] #{oi} 번역 결과 빈 값 → 스킵")
                                                    except Exception as oe:
                                                        log_msg(f"[OPT] #{oi} 항목 파싱 실패: {oe}")
                                                        continue

                                        except Exception as e:
                                            log_msg(f"[OPT] 수집 중 에러 (ID: {id_no}): {e}")

                                        finally:
                                            log_msg(f"[OPT] 최종 수집 개수: {opt_collected} (ID: {id_no})")
                                            try:
                                                for h in list(driver.window_handles):
                                                    if h not in (list_handle, new_handle):
                                                        driver.switch_to.window(h)
                                                        driver.close()
                                                if new_handle in driver.window_handles:
                                                    driver.switch_to.window(new_handle)
                                                else:
                                                    driver.switch_to.window(list_handle)
                                            except Exception as ce:
                                                log_msg(f"[OPT] 창 정리 실패 (ID: {id_no}): {ce}")
                                                try:
                                                    driver.switch_to.window(driver.window_handles[0])
                                                except Exception:
                                                    pass

                                        while len(arr_car_opt) < 61:
                                            arr_car_opt.append("")

                                        chassis = ""
                                        #arr_car_info.extend([chassis, "0", "0", "0"])
                                        ref_num1 = model_info["REF_NUM1"] if model_info else "0"
                                        ref_num2 = model_info["REF_NUM2"] if model_info else "0"
                                        ref_num3 = model_info["REF_NUM3"] if model_info else "0"
                                        arr_car_info.extend([chassis, str(ref_num1), str(ref_num2), str(ref_num3)])

                                        arr_car_info.append(car_grade)  # [25] Grade

                                        #time.sleep(random.uniform(1.5, 2.0))
                                        human_delay(1.5, 3.0)

                                        # 상세 탭 닫고 목록(list_handle)으로 복귀
                                        try:
                                            if driver.current_window_handle == new_handle:
                                                driver.close()
                                        except Exception:
                                            pass
                                        try:
                                            if list_handle in driver.window_handles:
                                                driver.switch_to.window(list_handle)
                                            else:
                                                driver.switch_to.window(driver.window_handles[0])
                                        except Exception:
                                            pass

                                        car_info.append(arr_car_info)
                                        car_opt.append(arr_car_opt)
                                        car_img.append(arr_car_img)
                                        chk_col.append(current_chk)
                                        consec_captcha = 0

                                    # except CaptchaBlocked:
                                    #     raise
                                    except Exception as e:
                                        log_msg(f"개별 차량 처리 중 에러 (ID: {id_no}): {e}")
                                        # 세션이 죽었을 수 있으니 탭 정리도 try로 보호
                                        try:
                                            while len(driver.window_handles) > 1:
                                                driver.switch_to.window(driver.window_handles[-1])
                                                driver.close()
                                            driver.switch_to.window(driver.window_handles[0])
                                        except Exception:
                                            log_msg("세션 사망 추정 → 탭 정리 불가, 배치 재생성으로 넘김")
                                            raise  # 배치 except로 올려서 드라이버 새로 띄우게
                                        continue

                                # --- 페이지 단위 DB 저장 ---
                                if car_info:
                                    rate = get_exchange_rate()
                                    log_msg(f"페이지 {page} 저장 시작 (데이터 {len(car_info)}건)")
                                    processed_count = db_insert(conn, car_info, car_opt, car_img, chk_col, rate)
                                    CAPTCHA_STREAK = 0

                                    # 메모리 카운터 누적
                                    CYCLE_COUNT += processed_count
                                    log_msg(f"누적 카운트: {CYCLE_COUNT}/{MAX_COUNT} (이번 페이지 +{processed_count})")

                                    # 30000건 도달 체크
                                    if CYCLE_COUNT >= MAX_COUNT:
                                        log_msg(f"{MAX_COUNT}건 도달! 사이클 종료 준비 ")
                                        finished_30k = True

                                # --- 한도 초과 체크
                                if swap_driver and not finished_30k:
                                    log_msg(f"[CAPTCHA] 드라이버 교체 (page {page} 이후 재개)")
                                    CAPTCHA_STREAK += 1
                                    driver = recreate_driver(driver)
                                    consec_captcha = 0
                                    if not driver:
                                        log_msg("드라이버 재생성 최종 실패 → 배치 종료")
                                        break
                                    continue

                                # --- 페이지 끝나고 자정 체크 ---
                                now_date = datetime.datetime.now().strftime('%Y%m%d')
                                if now_date != last_check_date:
                                    # 자정 지남
                                    yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime(
                                        '%Y%m%d')
                                    log_msg(f" 자정 도달! ({last_check_date} → {now_date}) → {yesterday} 일자로 CSV 출력")
                                    save_cycle_for_date(conn, CROWRING_SEQ, yesterday, reason="자정 도달")
                                    save_csv_for_all_date(conn, CROWRING_SEQ, yesterday, reason="자정 도달")
                                last_check_date = now_date
                            # except CaptchaBlocked:
                            #     raise
                            except Exception as e:
                                log_msg(f"페이지 {page} 전체 에러: {traceback.format_exc()}")
                                try:
                                    while len(driver.window_handles) > 1:
                                        driver.switch_to.window(driver.window_handles[-1])
                                        driver.close()
                                    driver.switch_to.window(driver.window_handles[0])
                                except Exception:
                                    # 세션이 이미 죽었으면 탭 정리 불가 → 무시하고 상위에서 드라이버 재생성
                                    pass
                    # except CaptchaBlocked:
                    #     wait_min = CAPTCHA_COOLDOWNS[min(CAPTCHA_STREAK, len(CAPTCHA_COOLDOWNS) - 1)]
                    #     CAPTCHA_STREAK += 1
                    #     log_msg("=" * 60)
                    #     log_msg(f"[CAPTCHA] {CAPTCHA_STREAK}회 연속 감지 → {wait_min}분 쿨다운")
                    #     log_msg("=" * 60)
                    #     if driver:
                    #         force_close_driver(driver)
                    #         driver = None
                    #     time.sleep(wait_min)

                    except Exception as e:
                        log_msg(f"배치({start_chunk}~{end_chunk - 1}) 드라이버 에러 → 이 배치만 건너뛰고 다음 배치로: {e}")
                        time.sleep(30)

                    finally:
                        if driver:
                            try:
                                force_close_driver(driver)
                                time.sleep(3)
                                log_msg("드라이버 정상 종료 (메모리 정리)")
                            except:
                                pass
                        time.sleep(10)

                # 한 라운드(전 페이지 한 바퀴) 완료 후 체크
                if not finished_30k:
                    log_msg(f"전 페이지 한 바퀴 완료. 누적 {CYCLE_COUNT}/{MAX_COUNT} → 1페이지부터 재시작")
                    time.sleep(30)

        except Exception as e:
            log_msg("=" * 60)
            log_msg(f"사이클 중 치명적 에러 발생: {e}")
            log_msg(traceback.format_exc())
            log_msg("=" * 60)
            # 안전망: 에러 발생 시 오늘 일자로 CSV 출력
            today = datetime.datetime.now().strftime('%Y%m%d')
            save_cycle_for_date(conn, CROWRING_SEQ, today, reason="에러 발생")
            save_csv_for_all_date(conn, CROWRING_SEQ, today, reason="에러 발생")
            raise

        # 30000건 도달 → 오늘 일자로 CSV 출력 후 SEQ+1, 자정까지 대기
        if finished_30k:
            today = datetime.datetime.now().strftime('%Y%m%d')
            log_msg("=" * 60)
            log_msg(f"30000건 도달 → {today} 일자로 CSV 출력")
            log_msg("=" * 60)
            save_cycle_for_date(conn, CROWRING_SEQ, today, reason="30000건 도달")
            save_csv_for_all_date(conn, CROWRING_SEQ, today, reason="30000건 도달")

            CROWRING_SEQ += 1
            update_crowring_seq_to_base(conn, CROWRING_SEQ)  # ← 추가
            log_msg(f"다음 사이클 CROWRING_SEQ = {CROWRING_SEQ}")

            # 다음 자정까지 대기
            wait_until_midnight()


# ==========================================
# 메인 실행부
# ==========================================
if __name__ == "__main__":
    multiprocessing.freeze_support()
    disable_quickedit()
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
            load_model_dict2_from_db(conn)
            scrape_encar_selenium("", conn, items_per_page=20)

        except KeyboardInterrupt:
            log_msg("사용자에 의해 중단됨")
            try:
                if conn:
                    today = datetime.datetime.now().strftime('%Y%m%d')
                    save_cycle_for_date(conn, CROWRING_SEQ, today, reason="사용자 중단")
                    save_csv_for_all_date(conn, CROWRING_SEQ, today, reason="사용자 중단")
            except:
                pass
            break

        except Exception as e:
            retry_count += 1
            log_msg("=" * 60)
            log_msg(f"치명적 에러 발생! ({retry_count}/{MAX_RETRIES}회)")
            log_msg(f"에러 내용: {e}")
            log_msg(traceback.format_exc())

            # 메인 레벨 안전망
            try:
                if conn:
                    today = datetime.datetime.now().strftime('%Y%m%d')
                    save_cycle_for_date(conn, CROWRING_SEQ, today, reason="메인 except 안전망")
                    save_csv_for_all_date(conn, CROWRING_SEQ, today, reason="메인 except 안전망")
            except Exception as save_err:
                log_msg(f"메인 안전망 CSV 저장 실패: {save_err}")

            # 여기서 conn 정리 (자정 대기 전에 미리 닫기)
            if conn:
                try:
                    conn.close()
                except:
                    pass
                conn = None
            cleanup_temp_folders()
            gc.collect()

            if retry_count < MAX_RETRIES:
                wait_min = random.uniform(20, 30)
                log_msg(f"{wait_min:.1f}분 후 재시작 시도...")
                time.sleep(wait_min * 60)
            else:
                # 변경 지점: 종료 대신 자정 대기
                log_msg("=" * 60)
                log_msg(f"최대 재시도 횟수({MAX_RETRIES}회) 초과. 다음 자정까지 대기 후 재시작합니다.")
                log_msg("=" * 60)
                try:
                    wait_until_midnight()
                    retry_count = 0  # 자정 도달 → 카운터 리셋하고 처음부터
                    log_msg("자정 도달 → 재시도 카운터 리셋하고 크롤링 재시작")
                except KeyboardInterrupt:
                    log_msg("자정 대기 중 사용자 중단")
                    break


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