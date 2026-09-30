import argostranslate.package
import argostranslate.translate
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



IS_TRANSLATE_READY = True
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


def run_eng_update():
    site = 'KB'
    seq  = '6'

    conn = dbconncet()
    setup_argos_translate()         # 번역 엔진 준비
    load_custom_dict_from_db(conn)  # 사용자 사전 로드 (do_translate가 참조)

    conn = check_db_connection(conn)
    cur  = conn.cursor(pymysql.cursors.DictCursor)

    # 분리 없이 현재 MODEL, GRADE 그대로 조회
    select_sql = """
        SELECT ID_NO, MODEL, GRADE
        FROM CAR_INFO
        WHERE SITE = %s AND CROWRING_SEQ = %s
    """
    cur.execute(select_sql, [site, seq])
    rows = cur.fetchall()
    log_msg(f"대상 {len(rows)}건 조회됨")

    # 영문 컬럼만 UPDATE (MODEL, GRADE는 건드리지 않음)
    update_sql = ("UPDATE CAR_INFO "
                  "SET MODEL_ENG = %s, GRADE_ENG = %s "
                  "WHERE ID_NO = %s AND SITE = %s")

    processed = 0
    total = len(rows)
    for row in rows:
        id_no = row['ID_NO']
        model = row['MODEL']
        grade = row['GRADE']
        try:
            model_eng = do_translate(model)
            grade_eng = do_translate(grade)
            # log_msg(f"{model} -> {model_eng} | {grade} -> {grade_eng}")  # 확인용
            cur.execute(update_sql, [model_eng, grade_eng, id_no, site])
            processed += 1
            if processed % 50 == 0:  # 50건마다 진행 상황 출력
                log_msg(f"진행 중... {processed}/{total}건 완료")
        except Exception as e:
            log_msg(f"Update Row Error (ID_NO={id_no}): {e}")
            continue

    log_msg(f"완료: {processed}건 업데이트")
    cur.close()
    conn.close()


if __name__ == '__main__':
    run_eng_update()




