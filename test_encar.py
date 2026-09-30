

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

BATCH_SIZE = 5
CURRENT_EXCHANGE_RATE = None
LAST_EXCHANGE_UPDATE = 0
PROGRAM_ID = "korea1_encar"
IS_TRANSLATE_READY = False
CYCLE_COUNT = 0                 # 이번 사이클(SEQ)에 INSERT/UPDATE된 차량 누적 수
MAX_COUNT = 30000               # 사이클당 최대 차량 수
CSV_SAVED_DATES = set()
setup_argos_translate()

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

    folder_path = r"D:\car_data_ko_all"
    os.makedirs(folder_path, exist_ok=True)
    file_path = os.path.join(folder_path, f"{date_str}_KOREA_ALL.csv")

    opt_args = ", ".join([f"NULLIF(o.OPT{str(i).zfill(2)}, '')" for i in range(1, 61)])
    img_args = ", ".join([f"NULLIF(g.IMG{str(i).zfill(2)}, '')" for i in range(1, 21)])
    sql = f"""
        SELECT 
            i.ID_NO AS `Stock Id`,
            COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
            COALESCE(i.MAKE, '') AS Maker,
            COALESCE(NULLIF(i.MODEL_ENG, ''), i.MODEL, '') AS Model,
            COALESCE(NULLIF(i.GRADE_ENG, ''), i.MODEL, '') AS Grade,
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
            COALESCE(i.PRICE_JPY, '') AS Price,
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
            NULLIF(TRIM(REGEXP_REPLACE(
            REGEXP_REPLACE(
                COALESCE(NULLIF(i.GRADE_ENG, ''), i.MODEL, ''),
                '[(][^)]*[)]', ''
                ),
                '[ㄱ-ㅎㅏ-ㅣ가-힣]+', ''
            )), '') AS Grade,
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
        WHERE i.SITE = 'KB'
          AND i.CUR_USE_YN = 'Y'
          AND IFNULL(i.MODEL_YEAR, '') <> ''
          AND i.MODEL IN (
            SELECT SUB_CODE FROM TB_BASE_CODE
             WHERE MAIN_CODE IN ('MAKE_INFO', 'MAKE_INFO_F')
               AND IFNULL(SUB_CODE, '') <> ''
               AND IFNULL(REF_STR1, '') <> ''
          )
    """

    conn = check_db_connection(conn)
    try:
        start_time = time.time()
        df = pd.read_sql_query(sql, conn)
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
load_custom_dict_from_db(conn)
save_csv_for_date(conn, 27,'20260714')