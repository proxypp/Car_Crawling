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

# def excel_insert_data(conn, current_seq):
#     folder_path = r"D:\car_data"
#     os.makedirs(folder_path, exist_ok=True)
#
#     today_yyyymmdd = datetime.datetime.today().strftime("%Y%m%d")
#     file_path = os.path.join(folder_path, f"{today_yyyymmdd}_thailand.csv")
#
#     # SQL 단에서 OPT01~60, IMG01~20을 '|'로 합쳐서 가져오기 (네트워크 전송량 절감)
#     opt_args = ", ".join([f"NULLIF(o.OPT{str(i).zfill(2)}, '')" for i in range(1, 61)])
#     img_args = ", ".join([f"NULLIF(g.IMG{str(i).zfill(2)}, '')" for i in range(1, 21)])
#
#     sql = f"""
#         SELECT
#             i.ID_NO AS `Stock Id`,
#             COALESCE(i.CHASSIS_NO, '') AS `Chassis No`,
#             COALESCE(i.MAKE, '') AS Maker,
#             COALESCE(i.MODEL, '') AS Model,
#             COALESCE(i.MODEL_YEAR, '') AS Year,
#             COALESCE(i.REGISTRATION, '') AS Registration,
#             COALESCE(i.VEHICLE_TYPE, '') AS `Products Type`,
#             COALESCE(i.MILEAGE, '') AS Mileage,
#             COALESCE(i.ENGINE_POWER, '') AS `Engine Capacity (cc)`,
#             COALESCE(i.FUEL_TYPE, '') AS Fuel,
#             COALESCE(i.TRANSMISSION, '') AS Transmission,
#             COALESCE(i.COLOR, '') AS Color,
#             COALESCE(i.STEERING, '') AS Steering,
#             COALESCE(i.SEATS, '') AS Seats,
#             COALESCE(i.DOORS, '') AS `Number of doors`,
#             COALESCE(i.DRIVE_TYPE, '') AS `Drive Type`,
#             COALESCE(i.PRICE_JPY - 500, '') AS Price,
#             COALESCE(CONCAT_WS('|', {opt_args}), '') AS Accessories,
#             COALESCE(CONCAT_WS('|', {img_args}), '') AS Image,
#             COALESCE(i.LENGTH, '') AS Length,
#             COALESCE(i.WIDTH, '') AS Width,
#             COALESCE(i.HEIGHT, '') AS Height
#         FROM CAR_INFO i
#         LEFT JOIN CAR_OPT o ON i.ID_NO = o.ID_NO
#         LEFT JOIN CAR_IMG g ON i.ID_NO = g.ID_NO
#         WHERE i.SITE = 'SBT'
#           AND i.CROWRING_SEQ IN ('19', '20')
#           AND IFNULL(i.MODEL_YEAR, '') <> ''
#     """
#
#     conn = check_db_connection(conn)
#     try:
#         start_time = time.time()
#         df = pd.read_sql_query(sql, conn)
#         load_sec = time.time() - start_time
#         log_msg(f"DB 조회 완료: {len(df)}건 ({load_sec:.1f}초)")
#
#         if len(df) == 0:
#             log_msg(f"SEQ={current_seq}에 해당하는 데이터가 없습니다.")
#             return
#
#         write_start = time.time()
#         file_exists = os.path.isfile(file_path)
#         df.to_csv(
#             file_path,
#             mode='a',
#             index=False,
#             header=not file_exists,
#             encoding='utf-8-sig'
#         )
#         write_sec = time.time() - write_start
#         log_msg(f"CSV 저장 완료: {file_path} ({len(df)}건, SEQ={current_seq}, 쓰기 {write_sec:.1f}초)")
#
#     except Exception as e:
#         log_msg(f"CSV 저장 실패: {e}")
#         log_msg(traceback.format_exc())
#
conn = dbconncet()

# excel_insert_data(conn, 20)

# PRICE_ADJUST_RULES = None
#
# def load_price_adjust_rules(conn):
#     """TB_BASE_CODE PRICE_SBT 구간별 조정값 로드. [(상한, 조정값)] 오름차순"""
#     rules = []
#     try:
#         conn = check_db_connection(conn)
#         with conn.cursor() as cur:
#             cur.execute(
#                 "SELECT SUB_CODE, REF_NUM1 FROM TB_BASE_CODE "
#                 "WHERE MAIN_CODE = 'PRICE_SBT' ORDER BY CAST(SUB_CODE AS UNSIGNED) ASC"
#             )
#             for sub_code, ref in cur.fetchall():
#                 upper = float(sub_code)        # 10000, 20000, 30000, 99999
#                 adjust = float(ref) if ref not in (None, "") else 0.0
#                 rules.append((upper, adjust))
#         log_msg(f"가격 조정 규칙 로드: {rules}")
#     except Exception as e:
#         log_msg(f"가격 조정 규칙 로드 실패: {e}")
#     return rules
#
# def get_price_adjust(price_value, rules):
#     """price_value(숫자)가 속한 구간의 조정값 반환"""
#     if not rules:
#         return 0.0
#     for upper, adjust in rules:   # 오름차순
#         if price_value <= upper:
#             return adjust
#     return rules[-1][1]
#
# def insert_info_data(conn):
#     global PRICE_ADJUST_RULES
#     if PRICE_ADJUST_RULES is None:  # ← 빠진 부분
#         PRICE_ADJUST_RULES = load_price_adjust_rules(conn)
#
#     PRICE_USD = ""
#     PRICE = 3750
#     if PRICE != "Ask":
#         try:
#             base = float(PRICE)                          # 문자열 숫자
#             adjust = get_price_adjust(base, PRICE_ADJUST_RULES)
#             print(adjust)
#             PRICE_USD = str(int(round(base + adjust)))   # 조정값 적용 후 문자열로
#         except (ValueError, TypeError):
#             # 숫자 변환 실패(빈 값 등) → 원본 유지
#             PRICE_USD = PRICE
#     else:
#         PRICE_USD = "Ask"
#
#     print(f"PRICE_USD: {PRICE_USD}")
#
# insert_info_data(conn)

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

load_custom_dict_from_db(conn)




