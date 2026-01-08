import os
import requests
from selenium.common import ElementClickInterceptedException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
import time, random
from urllib.parse import quote_plus
import csv
import pymysql
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import datetime
from googletrans import Translator

# DB CONNECT 함수
def dbconncet():
    conn = pymysql.connect(host='192.168.100.67', user='root', password='!@#$swit5678', port=3306, db='HUB_ONE',
                           charset='utf8')
    return conn

# DB SELECT 함수
def select_info_data(conn, id_no, site):
    cur = conn.cursor()
    sql = "SELECT COUNT(*) FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s"
    cur.execute(sql, (id_no,site,))
    result = "X"

    # 결과 가져오기
    row = cur.fetchone()
    if row:
        if int(row[0]) == 0:
            print("데이터가 없습니다.")
        else:
            print("데이터가 존재합니다.")
            result = "O"
    return result

# MODEL_ENG 가져오기
def select_info_data_excelOutData(conn, id_no, site):
    cur = conn.cursor(pymysql.cursors.DictCursor)
    sql = "SELECT MODEL_ENG FROM CAR_INFO WHERE ID_NO=%s AND SITE=%s LIMIT 1"
    cur.execute(sql, (id_no,site,))

    # 결과 가져오기
    row = cur.fetchone()

    if row:
        # fetchone()은 튜플 형태 (value,)로 반환하므로 첫 번째 인덱스를 리턴합니다.
        return row["MODEL_ENG"]
    else:
        # 검색 결과가 없을 경우
        return ""

# 현재 환율 계산
def get_exchange_rate():
    # 무료 API 예시 (조금 지연될 수 있음)
    url = "https://open.er-api.com/v6/latest/JPY"
    response = requests.get(url).json()

    if response["result"] == "success":
        rate_to_krw = response["rates"]["KRW"]
        return rate_to_krw
    return None

# DB INSERT CALL 함수
def db_insert(conn, car_info, car_opt, car_img, chk_col):
    ### info 저장.
    try:
        insert_info_data(conn, car_info, chk_col)
    except Exception as e:
        pass

    ### opt 저장.
    try:
        insert_opt_data(conn, car_opt, chk_col)
    except Exception as e:
        pass

    ### img 저장.
    try:
        insert_img_data(conn, car_img, chk_col)
    except Exception as e:
        pass

# DB INFO INSERT 함수
def insert_info_data(conn, car_info, chk_cols):
    cur = conn.cursor()
    id_no = ""
    make = ""
    model = ""
    model_eng = ""
    price = ""
    car_no = ""
    model_year = ""
    status = ""
    vehicle_type = ""
    fuel_type = ""
    drive_type = ""
    engine_power = ""
    transmission = ""
    steering = ""
    color = ""
    mileage = ""
    location = ""
    city = ""
    seats = ""
    doors = ""
    lien = ""
    site = ""
    Chassis_No_info = ""
    Length_info = ""
    Width_info = ""
    Height_info = ""

    # 번역기 객체 생성
    translator = Translator()

    for ind, row in enumerate(car_info):
        ### 차량 정보 저장.
        try:
            site = row[0]
            id_no = row[1]
            now = datetime.datetime.now()
            if chk_cols[ind][1] in 'O':
                #car_info update
                try:
                    sql = "UPDATE CAR_INFO SET UPD_DT = %s WHERE id = %s"
                    cur.execute(sql, [now, id_no])
                    conn.commit()
                except:
                    pass
            elif chk_cols[ind][1] in 'X':
                try:
                    make = row[2]
                    model = row[3]
                    model_eng = translator.translate(row[3], src='ko', dest='en')
                    model_eng = model_eng.text
                    price = row[4]
                    car_no = row[8]
                    model_year = row[9]
                    status = row[6]
                    vehicle_type = row[14]
                    fuel_type = row[11]
                    drive_type = row[5]
                    engine_power = row[15]
                    transmission = row[12]
                    steering = row[7]
                    color = row[16]
                    mileage = row[10]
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
                    sql = "INSERT INTO CAR_INFO(SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, LIEN, CRE_DT, CHASSIS_NO, LENGTH, WIDTH, HEIGHT, MODEL_ENG) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
                    cur.execute(sql, [site, id_no, make, model, price, car_no, model_year, status, vehicle_type, fuel_type, drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors, lien, now, Chassis_No_info, Length_info, Width_info, Height_info, model_eng])
                    conn.commit()
                except:
                    pass
        except:
            pass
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
def excel_insert_data(conns, car_info, car_opt, car_img, chk_col):
    ### csv 파일로 저장.
    folder_path = r"C:\car_data"
    os.makedirs(folder_path, exist_ok=True)
    today_yyyymmdd = datetime.datetime.today().strftime("%Y%m%d")
    base_name = "_KB"
    extension = ".csv"
    columns = ["Stock Id", "Chassis No", "Maker", "Model", "Year", "Registration", "Products Type", "Mileage", "Engine Capacity (cc)", "Fuel", "Transmission", "Color", "Steering", "Seats", "Number of doors", "Drive Type", "Price", "Accessories", "Image", "Length", "Width", "Height"]

    # # 번역기 객체 생성
    # translator = Translator()

    # 현재 환율 가져오기
    rate = get_exchange_rate()

    ### 엑셀에 넣을 데이터
    data = []
    for inde, row in enumerate(car_info):
        # 임시 배열 선언
        arr = []
        if chk_col[inde][1] in 'X':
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
            if row[9] != "":
                CAR_YEAR = row[9].split("년")[0]
                CAR_YEAR = "20" + str(CAR_YEAR)
                CAR_MONTH = row[9].split("년")[1].split("월")[0]
                DATE = CAR_YEAR + CAR_MONTH
                YEAR = row[9].split("(")[1].split("년")[0]
                YEAR = "20" + str(YEAR)
                Price = row[4].replace("만원", "").replace(",", "")

            MILEAGE = ""
            if row[10] != "":
                MILEAGE = row[10].replace(",", "").replace("km", "")
            CC = ''
            if row[15] != "":
                CC = row[15].replace(",", "").replace("cc", "")

            if rate:
                # 소수점 둘째자리까지 출력
                print(f"현재 엔화 환율: {rate:.2f}원")

                # 만원 당 엔화 계산 시에도 소수점 적용
                krw_amount = Price
                krw_amount = int(krw_amount)
                jpy_amount = round(float((krw_amount / rate) + 20), 2)
                print(jpy_amount)
                Price = jpy_amount
            else:
                print("환율 정보를 가져오지 못했습니다.")
                Price = "Ask"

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
                arr.append(row[2])
                #Maker = translator.translate(row[2], src='ko', dest='en')
                #arr.append(Maker.text)

                # Model
                arr.append(model_name)
                #Model = translator.translate(row[3], src='ko', dest='en')
                #arr.append(Model.text)

                # Year
                arr.append(YEAR)
                # Registration
                arr.append(DATE)
                # Products Type
                arr.append(row[14])
                #ProductsType = translator.translate(row[14], src='ko', dest='en')
                #arr.append(ProductsType.text)

                # Mileage
                arr.append(MILEAGE)
                # Engine Capacity (cc)
                arr.append(CC)

                # Fuel
                arr.append(row[11])
                #Fuel = translator.translate(row[11], src='ko', dest='en')
                #arr.append(Fuel.text)

                # Transmission
                arr.append(row[12])
                #Transmission = translator.translate(row[12], src='ko', dest='en')
                #arr.append(Transmission.text)

                # Color
                arr.append(row[16])
                #Color = translator.translate(row[16], src='ko', dest='en')
                #arr.append(Color.text)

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

    # 기존 kb 파일 리스트
    existing_files = [f for f in os.listdir(folder_path) if f.startswith(base_name) and f.endswith(extension)]
    file_path = os.path.join(folder_path, f"{today_yyyymmdd}{base_name}{extension}")

    # 파일이 존재하는지 확인
    file_exists = os.path.isfile(file_path)

    # CSV 파일 저장
    with open(file_path, "a", newline="",  encoding="utf-8-sig") as f:
             writer = csv.writer(f)
             if not file_exists:
                 writer.writerow(columns)
             writer.writerows(data)

    print(f"CSV 저장 완료: {file_path}")

# DRIVER 연결 함수
def setup_driver(headless=False):
    options = uc.ChromeOptions()

    #headless 모드 = 실행시 크롬 실행 안하고 동작
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")
    options.add_argument('--disable-popup-blocking')
    options.add_argument('--remote-debugging-port=9222')
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--start-maximized")

    # user_agent 정보
    options.add_argument(f'user-agent={UserAgent}')

    driver = uc.Chrome(options=options)
    return driver

# 3. 차 가격 함수
def encar_price(driver):
    try:
        detail_price = driver.find_element(By.CSS_SELECTOR, ".DetailLeadCase_price__tfeps").text
    except:
        detail_price = ""
    return detail_price

def scrape_encar_selenium(keyword, max_pages=1, items_per_page=40):
    driver = setup_driver(headless=False)
    wait = WebDriverWait(driver, 3)

    ### car_info 배열 선언
    car_info = []
    ### car_opt 배열 선언
    car_opt = []
    ### car_img 배열 선언
    car_img = []
    ### 중복 확인용 배열 선언
    chk_col = []

    try:
        # 검색어 입력
        kw = quote_plus(keyword)

        # 주소 값 입력
        try:
            base_url = f"https://www.kbchachacha.com/public/search/main.kbc"
            driver.get(base_url)
        except:
            print("오류로 인해 차량 조회 없이 종료")
            exit(1)

        time.sleep(2)
        print("시작 시간 : " + time.strftime('%Y.%m.%d - %H:%M:%S'))

        # 전체 차량 수 검색
        all_count = driver.find_element(By.CSS_SELECTOR, ".searchArea__content__info > .searchAreaTabContent > .initialize > div > span ")
        all_count = all_count.text
        all_count = all_count.replace(",", "")
        all_count = int(all_count) // items_per_page
        print(all_count)

        # 주소 값 조회(max_pages = 검색 페이지, items_per_page = 검색 페이지별 차량 수)
        for page in range(1, all_count + 1):
            url = f'{base_url}#!?page={page}&sort=-orderDate'
            driver.get(url)
            print("page : " + str(page))

            # 봇 예방용 세션
            session = requests.Session()
            response = session.get(url)

            time.sleep(3)

            # 일반 검색 매물 리스트
            items = driver.find_elements(By.CSS_SELECTOR, ".list-in.type-wd-list > .area ")

            ### 반복문 시작
            for idx, item in enumerate(items[:items_per_page]):
                ### csv 파일 저장용 배열 선언
                chk_arr = []
                ### car_info 배열 선언
                arr_car_info = []
                ### car_opt 배열 선언
                arr_car_opt = []
                arr_car_img = []
                Chassis_No = ""

                # 검색 페이지별 차량을 순차적으로 클릭
                try:
                    ### 1번 방법
                    # item.find_element(By.CSS_SELECTOR, ".owl-item.active > .item").click()
                    
                    ### 2번 방법
                    # target = WebDriverWait(driver, 10).until(
                    #     EC.element_to_be_clickable((By.CSS_SELECTOR, ".owl-item.active > .item"))
                    # )
                    # driver.execute_script("arguments[0].scrollIntoView(true);", target)
                    # time.sleep(0.3)  # transition 시간 고려
                    # target.click()
                    
                    ### 3번 방법
                    target = item.find_element(By.CSS_SELECTOR, ".owl-item.active > a.item")
                    driver.execute_script("arguments[0].click();", target)
                except Exception as e:
                    print("봇 조회로 인해 넘어감")
                    time.sleep(3)
                    continue

                ### 1. 사이트
                time.sleep(4)
                # 리스트 추가
                arr_car_info.append("KB")

                ### 2. 고유 번호 조회
                id_no = ""
                try:
                    id_no = item.get_attribute("data-car-seq")
                    print(id_no)
                except:
                    id_no  = ""
                    continue

                # 리스트 추가
                arr_car_info.append(id_no)
                arr_car_opt.append(id_no)
                arr_car_img.append(id_no)

                ##### DB id_no 체크용 배열
                chk_arr.append(id_no)

                ### 고유 번호가 저장 되어 있는지 확인
                try:
                    sel_result = select_info_data(conn, id_no, "KB")
                    chk_arr.append(sel_result)
                except Exception as e:
                    print(e)
                    continue

                ### 중복 배열에 저장.
                chk_col.append(chk_arr)

                ### 3. KB 제조사 조회
                make = ""
                detail_name = ""
                try:
                    make = item.find_element(By.CSS_SELECTOR, "div.con > div > a > strong").text.strip().split(" ")
                    make = make[0]
                    detail_name = item.find_element(By.CSS_SELECTOR, "div.con > div > a > strong").text
                    print("1. 제조사 : " + make)
                    print("2. 차명 : " + detail_name)
                except Exception as e:
                    make = ""
                    detail_name = ""

                # 리스트 추가
                arr_car_info.append(make)

                # 리스트 추가
                arr_car_info.append(detail_name)

                # 차량 상세 페이지로 driver 변경
                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                ### 이미지 데이터 출력
                src = ""
                try:
                    img_items = driver.find_elements(By.CSS_SELECTOR, "#bx-pager > .page01 > a")
                    for ind, img_item in enumerate(img_items[:19]):
                        img = img_item.find_element(By.CSS_SELECTOR, "img")
                        try:
                            src = img.get_attribute("src")
                        except:
                            src = ""

                        # 리스트 추가
                        print(src)
                        arr_car_img.append(src)
                except:
                    for i in range(0, 20):
                        # 리스트 추가
                        print(src)
                        arr_car_img.append(src)
                    pass

                ### 5. 가격 조회
                try:
                    detail_price = driver.find_element(By.CSS_SELECTOR, ".car-buy-info > .car-buy-price > div > dl > dd").text
                    print("2. 가격 : " + detail_price)
                    # 컬럼명 추가
                except Exception as e:
                    detail_price = ""
                    pass

                # 리스트 추가
                arr_car_info.append(detail_price)

                ### 6. 2륜/4륜 조회
                drive_type = "2WD"
                if "4WD" in detail_name:
                    drive_type = "4WD"
                print("2륜/4륜 구분 : " + drive_type)

                # 리스트 추가
                arr_car_info.append(drive_type)

                ### 7. 판매 이력
                # 리스트 추가
                arr_car_info.append("Sale")

                ### 8. STEERING Left
                # 리스트 추가
                arr_car_info.append("Left")

                ### 9. 차량 상세 정보 조회
                try:
                    # driver.find_element(By.CSS_SELECTOR, ".car-buy-check > .car-buy-state > .car-used-info > .used08 > a").click()
                    # time.sleep(1)
                    detail_items = driver.find_elements(By.CSS_SELECTOR, ".detail-info-table > tbody > tr > td")
                    for ind, detail_item in enumerate(detail_items[:10]):
                        # 차량 상세 정보
                        detail_info = detail_item.text
                        #### 상세 정보 출력 위치
                        print(detail_info)
                        # 리스트 추가
                        arr_car_info.append(detail_info)

                except:
                    # 옵션 수 10개로 만들기
                    for i in range(0, 11):
                        # 리스트 추가
                        arr_car_info.append("")

                ### 10. Location
                # 리스트 추가
                arr_car_info.append("korea")

                ### 11. Door
                # 리스트 추가
                arr_car_info.append("")

                ### 12. 차량 옵션 (옵션 수 60)
                try:
                    driver.find_element(By.CSS_SELECTOR, "#btnCarOptionMore").click()

                    # iframe 밑에 값 가져옴.
                    iframe = driver.find_element(By.CSS_SELECTOR, "#layerPop_layerCarOptionView")
                    driver.switch_to.frame(iframe)
                    option_items = driver.find_elements(By.CSS_SELECTOR, "#mCSB_1_container > .type-new-option-info > .subcont-area > .toggle-list > .on")
                    for ind, option_item in enumerate(option_items):
                        # 옵션 상세 정보
                        try:
                            option_value = option_item.text
                            if (option_value == ""):
                                option_value = option_item.find_element(By.CSS_SELECTOR, ".toggle-header-wrap > .toggle-header")
                                option_value = option_value.get_attribute("innerText")

                            if(option_value == ""):
                                option_value = option_item.find_element(By.CSS_SELECTOR, ".title > span")
                                option_value = option_value.get_attribute("innerText")
                            #### 옵션 정보 출력 위치
                            print("옵션 : " + option_value)

                            # 리스트 추가
                            arr_car_opt.append(option_value)
                        except:
                            pass

                    # 옵션 수 60개로 만들기
                    for i in range(len(arr_car_opt), 61):
                        # 리스트 추가
                        arr_car_opt.append("")
                    # 옵션 탭 닫기
                    try:
                        driver.find_element(By.CSS_SELECTOR,".pop-close").click()
                    except:
                        pass
                except:
                    # 옵션 수 60개로 만들기
                    for i in range(0, 60):
                        #리스트 추가
                        arr_car_opt.append("")
                    pass

                ## 끝난 후 driver 원래대로 변경
                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                ### 13. 차대 번호 조회
                try:
                    driver.find_element(By.CSS_SELECTOR, ".car-used-info > .used01 >  a").click()

                    # driver 변경
                    new_tab = driver.window_handles[-1]
                    driver.switch_to.window(new_tab)
                    ## 성능 점검이 이미지파일일 경우
                    try:
                        Chassis_No = driver.find_element(By.CSS_SELECTOR, "#mCSB_1_container > div:nth-child(1) > img")
                    except:
                        Chassis_No = ""
                        pass
                    ## 성능 점검 페이지일 경우
                    if Chassis_No == "":
                        # 페이지1
                        try:
                            Chassis_No = driver.find_element(By.CSS_SELECTOR, "#idPrint > div > div:nth-child(1) > div.page_col1 > div.page_line > table:nth-child(2) > tbody > tr:nth-child(4) > td > span")
                            Chassis_No = Chassis_No.text
                        except:
                            # 페이지2
                            try:
                                Chassis_No = driver.find_element(By.CSS_SELECTOR, "#page1 > div.border > table:nth-child(2) > tbody > tr:nth-child(4) > td.text-center > div > input")
                                Chassis_No = Chassis_No.get_attribute("value")
                            except:
                                #페이지 3
                                try:
                                    Chassis_No = driver.find_element(By.CSS_SELECTOR, "#app > div > main > div > div > div > section:nth-child(2) > div.table > div:nth-child(3) > div:nth-child(4)")
                                    Chassis_No = Chassis_No.text
                                except:
                                    Chassis_No = ""
                                    pass
                except:
                    Chassis_No = ""
                    pass

                print("차대 번호 :" + Chassis_No)

                # 끝난 후 driver 원래대로 변경
                driver.close()

                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                # 차대 번호 추가
                arr_car_info.append(Chassis_No)
                # Length 추가
                arr_car_info.append("0")
                # Width 추가
                arr_car_info.append("0")
                # Height 추가
                arr_car_info.append("0")

                # 봇 탐지 우회용
                time.sleep(random.uniform(1, 2.2))  # 랜덤 대기

                try:
                    # 상세 페이지 탭 닫기
                    if driver.current_window_handle == driver.window_handles[0]:
                        print("현재 탭은 첫 번째 탭입니다.")
                    else:
                        driver.close()

                    # 원래 탭으로 driver 변경
                    driver.switch_to.window(driver.window_handles[0])
                except:
                    pass

                #car_info 리스트 추가
                car_info.append(arr_car_info)
                car_opt.append(arr_car_opt)
                car_img.append(arr_car_img)

                #20건부터 excel 파일 생성 및 DB 저장.
                if len(car_info) >= 20:
                    try:
                        ### DB 저장.
                        db_insert(conn, car_info, car_opt, car_img, chk_col)

                        ## 엑셀 저장.
                        excel_insert_data(conn, car_info, car_opt, car_img, chk_col)

                        # car_info 초기화
                        car_info = []
                        # car_opt 초기화
                        car_opt = []
                        # car_img 초기화
                        car_img = []
                        chk_col = []
                    except:
                        pass

    except:
        print("종합 오류 확인")
        pass
    
    finally:
        print("종료 시간 : " + time.strftime('%Y.%m.%d - %H:%M:%S'))
        try:
            if len(car_info) > 0:
                ### DB 저장.
                db_insert(conn, car_info, car_opt, car_img, chk_col)

                ## 엑셀 저장.
                excel_insert_data(conn, car_info, car_opt, car_img, chk_col)
        except:
            pass
            
        if driver:
            try:
                driver.quit()
            except Exception as e:
                # 로그만 남기고 무시
                print("driver.quit() 중 예외:", repr(e))


if __name__ == "__main__":
    try:
        conn = dbconncet()
        print('DB 연결완료')

    except pymysql.Error as e:
        print(f"연결실패: {e}")

    try:
        scrape_encar_selenium("", max_pages=1, items_per_page=40)
    except:
        pass

    # DB 연결 종료
    # conn.close()
