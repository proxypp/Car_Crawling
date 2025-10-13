import os
import requests
from selenium import webdriver
from selenium.common import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
import time, random
from urllib.parse import quote_plus
import csv
import pymysql
import datetime

# DB CONNECT 함수
def dbconncet():
    conn = pymysql.connect(host='192.168.100.67', user='root', password='!@#$swit5678', port=3306, db='HUB_ONE',
                           charset='utf8')
    return conn

# DB SELECT 함수
def select_info_data(conn, id_no):
    cur = conn.cursor()
    sql = "SELECT COUNT(*) FROM CAR_INFO WHERE ID_NO=%s"
    cur.execute(sql, (id_no,))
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

# DB INFO INSERT 함수
def insert_info_data(conn, data, chk_cols):
    cur = conn.cursor()
    id_no = ""
    make = ""
    model = ""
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

    for ind, row in enumerate(data):
        ### 차량 정보 저장.
        site = row[0]
        id_no = row[1]
        now = datetime.datetime.now()
        if chk_cols[ind][1] in 'O':
            #car_info update
            sql = "UPDATE CAR_INFO SET UPD_DT = %s WHERE id = %s"
            cur.execute(sql, [now, id_no])
            conn.commit()
        elif chk_cols[ind][1] in 'X':
            make = row[2]
            model = row[3]
            price = row[4]
            car_no = row[8]
            model_year = row[9]
            status = row[6]
            vehicle_type = row[14]
            fuel_type = row[12]
            drive_type = row[5]
            engine_power = row[11]
            transmission = row[13]
            steering = row[7]
            color = row[15]
            mileage = row[10]
            location = row[19]
            city = row[16]
            seats = row[17]
            doors = row[20]
            lien = row[18]

            #car_info insert
            sql = "INSERT INTO CAR_INFO(SITE, ID_NO, MAKE, MODEL, PRICE, CAR_NO, MODEL_YEAR, STATUS, VEHICLE_TYPE, FUEL_TYPE, DRIVE_TYPE, ENGINE_POWER, TRANSMISSION, STEERING, COLOR, MILEAGE, LOCATION, CITY, SEATS, DOORS, LIEN, CRE_DT) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
            cur.execute(sql, [site, id_no, make, model, price, car_no, model_year, status, vehicle_type, fuel_type, drive_type, engine_power, transmission, steering, color, mileage, location, city, seats, doors, lien, now])
            conn.commit()

# DB OPT INSERT 함수
def insert_opt_data(conn, data, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(data):
        if chk_cols[ind][1] in 'X':
            #car_opt insert
            sql = ("INSERT INTO CAR_OPT(ID_NO, OPT01, OPT02, OPT03, OPT04, OPT05, OPT06, OPT07, OPT08, OPT09, OPT10, OPT11, OPT12, OPT13, OPT14, OPT15, OPT16, OPT17, OPT18, OPT19, OPT20, OPT21, OPT22, OPT23, OPT24, OPT25, OPT26, OPT27, OPT28, OPT29, OPT30, OPT31, OPT32, OPT33, OPT34, OPT35, OPT36, OPT37, OPT38, OPT39, OPT40, OPT41, OPT42, OPT43, OPT44, OPT45, OPT46, OPT47, OPT48, OPT49, OPT50, OPT51, OPT52, OPT53, OPT54, OPT55, OPT56, OPT57, OPT58, OPT59, OPT60) "
                   "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
            cur.execute(sql, [row[1], row[21], row[22], row[23], row[24], row[25], row[26], row[27], row[28], row[29], row[30]
                                    , row[31], row[32], row[33], row[34], row[35], row[36], row[37], row[38], row[39], row[40]
                                    , row[41], row[42], row[43], row[44], row[45], row[46], row[47], row[48], row[49], row[50]
                                    , row[51], row[52], row[53], row[54], row[55], row[56], row[57], row[58], row[59], row[60]
                                    , row[61], row[62], row[63], row[64], row[65], row[66], row[67], row[68], row[69], row[70]
                                    , row[71], row[72], row[73], row[74], row[75], row[76], row[77], row[78], row[79], row[80]])
            conn.commit()

# DB IMG INSERT 함수
def insert_img_data(conn, data, chk_cols):
    cur = conn.cursor()
    for ind, row in enumerate(data):
        if chk_cols[ind][1] in 'X':
            img1 = row[94]
            img2 = row[95]
            img3 = row[96]
            img4 = row[97]
            img5 = row[98]
            img6 = row[99]
            img7 = row[100]
            img8 = row[101]
            img9 = row[102]
            img10 = row[103]
            img11 = row[104]
            img12 = row[105]
            img13 = row[106]
            img14 = row[107]
            img15 = row[108]
            img16 = row[109]
            img17 = row[110]
            img18 = row[111]
            img19 = row[112]
            img20 = row[113]

            #car_img insert
            sql = ("INSERT INTO CAR_IMG(ID_NO, IMG01, IMG02, IMG03, IMG04, IMG05, IMG06, IMG07, IMG08, IMG09, IMG10, IMG11, IMG12, IMG13, IMG14, IMG15, IMG16, IMG17, IMG18, IMG19, IMG20) "
                   "VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)")
            cur.execute(sql, [row[1], img1, img2, img3, img4, img5, img6, img7, img8, img9, img10
                                    , img11, img12, img13, img14, img15, img16, img17, img18, img19, img20])
        conn.commit()

# DRIVER 연결 함수
def setup_driver(headless=False):
    options = Options()
    if headless:
        options.add_argument("--headless=new")

    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("start-maximized")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")
    options.add_argument("--no-sandbox")

    # 일반 브라우저처럼 보이게
    options.add_argument(
    "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36")

    driver = webdriver.Chrome(options=options)
    #driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

# 2. 차명 함수
def encar_name(driver):
    try:
        detail_page = driver.find_element(By.CSS_SELECTOR, ".DetailSummary_tit_car__0OEVh").text
    except:
        detail_page = ""
    return detail_page
# 3. 차 가격 함수
def encar_price(driver):
    try:
        detail_price = driver.find_element(By.CSS_SELECTOR, ".DetailLeadCase_price__tfeps").text
    except:
        detail_price = ""
    return detail_price

def scrape_encar_selenium(keyword, max_pages=1, items_per_page=20):
    driver = setup_driver(headless=False)
    wait = WebDriverWait(driver, 3)
    results = []
    try:
        # 검색어 입력
        kw = quote_plus(keyword)

        # 주소 값 입력
        base_url = f"https://www.encar.com/dc/dc_carsearchlist.do?carType=kor"
        driver.get(base_url)

        # 전체 차량 수 검색
        all_count = driver.find_elements(By.CSS_SELECTOR, ".allcount > em")
        all_count = all_count[0].text
        all_count = all_count.replace(",", "")
        all_count = int(all_count) // items_per_page
        print(all_count)
        #max_pages = all_count

        # 주소 값 조회(max_pages = 검색 페이지, items_per_page = 검색 페이지별 차량 수)
        for page in range(1, 2 + 1):
            #url = f'{base_url}#!{"action":"(And.Hidden.N._.CarType.Y.)", "toggle": {{}},"layer":"","sort":"ModifiedDate","page":1,"limit":{item_number},"searchKey":"","loginCheck":false}'
            url = f'{base_url}#!{{"action": "(And.Hidden.N._.CarType.Y.)", "toggle": {{}}, "layer": "", "sort": "ModifiedDate", "page": 1, "limit": {items_per_page}}}'
            driver.get(url)
            
            # 일반 검색 매물 리스트
            items = driver.find_elements(By.CSS_SELECTOR, "#sr_normal > tr")

            ### 반복문 시작
            for idx, item in enumerate(items[:50]):
                ### csv 파일 저장용 배열 선언
                chk_arr = []
                arr = []

                # 봇 예방용 세션
                session = requests.Session()
                response = session.get(url)

                # 검색 페이지별 차량을 순차적으로 클릭
                try:
                    item.find_element(By.CSS_SELECTOR, ".inf > a").click()
                except Exception as e:
                    print("봇 조회로 인해 넘어감")
                    continue

                ### 엔카 사이트
                if idx == 0:
                    columns.append("SITE")
                arr.append("Encar")

                ### 엔카 고유 번호 조회
                id_no = item.get_attribute("data-impression")
                print(id_no)
                if idx == 0:
                    columns.append("ID_NO")
                arr.append(id_no)
                # DB 저장용일 때 필요한 옵션
                # chk_arr.append(id_no)
                #
                # ### 고유 번호가 저장 되어 있는지 확인
                # sel_result = select_info_data(conn, id_no)
                # chk_arr.append(sel_result)
                #
                # ### 중복 배열에 저장.
                # chk_col.append(chk_arr)

                ### 엔카 제조사 조회
                make = driver.find_element(By.CSS_SELECTOR, ".cls > strong").text
                print(make)
                if idx == 0:
                    columns.append("MAKE")
                arr.append(make)

                # driver 차량 상세 페이지로 변경
                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                ### 차명 출력 함수 선언
                detail_name = encar_name(driver)
                print("1. 차명 : " + detail_name)
                if idx == 0:
                    columns.append("MODEL")
                arr.append(detail_name)

                ### 가격 출력 함수 선언
                detail_price = driver.find_element(By.CSS_SELECTOR, ".DetailLeadCase_price__tfeps").text
                print("2. 가격 : " + detail_price)
                if idx == 0:
                    columns.append("PRICE")
                arr.append(detail_price)
                
                ### 2륜/4륜 구분
                drive_type = "2WD"
                if "4WD" in detail_name:
                    drive_type = "4WD"
                print("2륜/4륜 구분 : " + drive_type)
                if idx == 0:
                    columns.append("DRIVE_TYPE")
                arr.append(drive_type)

                ### 판매 확인
                if idx == 0:
                    columns.append("STATUS")
                arr.append("Sale")

                ### steering
                if idx == 0:
                    columns.append("STEERING")
                arr.append("LHD")

                ### 4. 상세 정보 출력
                driver.find_element(By.CSS_SELECTOR, ".DetailSummary_btn_detail__msm-h").click()
                detail_items = driver.find_elements(By.CSS_SELECTOR, ".DetailSummary_info_detail__IfKy1 > ul > li")
                for ind, detail_item in enumerate(detail_items[:11]):
                    # 차량 상세 목록
                    detail_strong = detail_item.find_element(By.CSS_SELECTOR, "strong").text
                    if ind == 0:
                        detail_strong = "CAR_NO"
                    elif ind == 1:
                        detail_strong = "MODEL_YEAR"
                    elif ind == 2:
                        detail_strong = "MILEAGE"
                    elif ind == 3:
                        detail_strong = "ENGINE_POWER"
                    elif ind == 4:
                        detail_strong = "FUEL_TYPE"
                    elif ind == 5:
                        detail_strong = "TRANSMISSION"
                    elif ind == 6:
                        detail_strong = "VEHICLE_TYPE"
                    elif ind == 7:
                        detail_strong = "COLOR"
                    elif ind == 8:
                        detail_strong = "CITY"
                    elif ind == 9:
                        detail_strong = "SEATS"
                    elif ind == 10:
                        detail_strong = "LIEN"

                    # 차량 상세 정보
                    detail_span = detail_item.find_element(By.CSS_SELECTOR, "span").text
                    #### 상세 정보 출력 위치
                    print(detail_strong + " : " + detail_span)
                    if idx == 0:
                        columns.append(detail_strong)
                    arr.append(detail_span)

                # 상세 정보 닫기
                driver.find_element(By.CSS_SELECTOR, ".BottomSheet-module_close_btn__FNC9C").click()
                print("")

                ### Location
                if idx == 0:
                    columns.append("LOCATION")
                arr.append("korea")

                ### Door
                if idx == 0:
                    columns.append("DOORS")
                arr.append("")

                ### 5. 차량 옵션
                driver.find_element(By.CSS_SELECTOR, ".Button-module_base__cjH4X.Button-module_size_44__QRpRb.Button-module_color_black_outlined__xK-I5").click()
                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)

                driver.find_element(By.CSS_SELECTOR, ".PeerIntoCarOptions_btn_option__R2G9W").click()
                option_items = driver.find_elements(By.CSS_SELECTOR, ".PeerIntoCarOptions_on__a8ZQy")
                for ind, option_item in enumerate(option_items):
                    # 옵션 상세 정보
                    try:
                        option_span2 = option_item.find_element(By.CSS_SELECTOR, "li > a > span:nth-child(2)").text
                        option_span3 = option_item.find_element(By.CSS_SELECTOR, "li > a > span:nth-child(3)").text
                        #### 옵션 정보 출력 위치
                        print("옵션 : " + option_span2 + " " + option_span3)
                        if idx == 0:
                            columns.append("OPT" + str(ind + 1))
                        arr.append(option_span2 + " " + option_span3)
                    except NoSuchElementException as e:
                        try:
                            option_span1 = option_item.find_element(By.CSS_SELECTOR, "li > div").get_attribute('textContent')
                        except:
                            option_span1 = ""
                        try:
                            option_span3 = option_item.find_element(By.CSS_SELECTOR, ".PeerIntoCarOptions_price_option__mhJt0").text
                        except:
                            option_span3 = ""
                        #### 옵션 정보 출력 위치
                        print("옵션 정보 : " + option_span1 + " " + option_span3)
                        if idx == 0:
                            columns.append("OPT" + str(ind + 1))
                        arr.append(option_span1 + " " + option_span3)

                #옵션 수 고정하기 #60
                option_len = len(option_items)
                if option_len < 60:
                    for i in range(option_len, 60):
                        if idx == 0:
                            columns.append("OPT" + str(i + 1))
                        arr.append("")

                # 옵션 탭 닫기
                try:
                    driver.find_element(By.CSS_SELECTOR,".Header-module_btn__O8vtr.Header-module_left__5GJVY.Header-module_ico_back__3L3ae").click()
                except:
                    pass

                # 상세 탭으로 driver 변경
                driver.switch_to.window(driver.window_handles[-1])

                ### 6. 성능기록부
                driver.find_element(By.CSS_SELECTOR, ".ResponsiveTemplete_list_wrap__ArXRz > .ResponsiveTemplete_button_type__pjT76 > button").click()
                new_tab = driver.window_handles[-1]
                driver.switch_to.window(new_tab)
                time.sleep(1)

                #자동차 종합상태
                total_status = driver.find_elements(By.CSS_SELECTOR, ".tbl_total > tbody > tr")
                for ind, total_state in enumerate(total_status):
                    try:
                        total_th_state = total_state.find_element(By.CSS_SELECTOR, "th").text
                    except:
                        total_th_state = ""
                    try:
                        total_td_state = total_state.find_element(By.CSS_SELECTOR, ".txt_state.on").text
                    except:
                        total_td_state = ""

                    try:
                        total_td_detail = total_state.find_element(By.CSS_SELECTOR, ".txt_detail").text
                    except:
                        total_td_detail = ""

                    print(total_th_state + " : " + total_td_state + " " + total_td_detail)
                    if idx == 0:
                        columns.append("state" + str(ind + 1))
                    arr.append(total_td_state + " " + total_td_detail)
                else:
                    print("")

                #사고 교환 수리 등 이력
                repair_status = driver.find_elements(By.CSS_SELECTOR, ".tbl_repair > tbody > tr")
                for ind, repair_state in enumerate(repair_status):
                    try:
                        th_state = repair_state.find_element(By.CSS_SELECTOR, "th").text
                    except:
                        th_state = ""
                    try:
                        td_state = repair_state.find_element(By.CSS_SELECTOR, ".txt_state.on").text
                    except:
                        td_state = ""

                    print(th_state + " : " + td_state)
                    if idx == 0:
                        columns.append("state" + str(ind + 1 + len(total_status)))
                    arr.append(td_state)
                
                #성능 기록부 탭 닫기
                driver.close()

                # 상세 탭으로 driver 변경
                driver.switch_to.window(driver.window_handles[-1])

                ### 이미지 데이터 출력
                img_items = driver.find_elements(By.CSS_SELECTOR, ".swiper-wrapper > div")
                for ind, img_item in enumerate(img_items[1:21]):
                    img = img_item.find_element(By.CSS_SELECTOR, "button > img")
                    src = img.get_attribute("src")
                    data_src = img.get_attribute("data-src")
                    if data_src is not None:
                        src = img.get_attribute("data-src")

                    #### 이미지 데이터 출력 위치
                    print(src)
                    if idx == 0:
                        columns.append("img" + str(ind + 1))
                    arr.append(src)

                # 봇 탐지 우회용
                time.sleep(random.uniform(1, 2.2))  # 랜덤 대기

                # 상세 페이지 탭 닫기
                driver.close()

                # 원래 탭으로 driver 변경
                driver.switch_to.window(driver.window_handles[0])

                ### 차량 정보 저장.
                results.append(arr)

            # 짧은 지연 주기
            time.sleep(1)

    finally:
        driver.quit()

    return results


if __name__ == "__main__":
    # ### DB 연결 후 저장.
    # try:
    #     conn = dbconncet()
    #     print('연결완료')
    #
    # except pymysql.Error as e:
    #     print(f"연결실패: {e}")

    ### csv 컬럼용 배열 선언
    columns = []
    ### 중복 아이디 확인용 배열
    chk_col = []
    data = scrape_encar_selenium("", max_pages=1, items_per_page=20)
    if not data:
        print("자료가 없습니다.")
    else:
        # 엔카 DB 저장.
        # ### 엔카 info 저장.
        # insert_info_data(conn, data, chk_col)
        #
        # ### 엔카 opt 저장.
        # insert_opt_data(conn, data, chk_col)
        #
        # ### 엔카 img 저장.
        # insert_img_data(conn, data, chk_col)
        #
        # conn.close()
        # print('연결해제')

        ### csv 파일로 저장.
        base_filename = "encar.csv"
        filename_base, filename_ext = os.path.splitext(base_filename)

        # 파일 이름에 붙일 순번을 1부터 시작합니다.
        file_num = 1
        full_filename = f"{filename_base}{filename_ext}"

        # 파일이 이미 존재하는지 확인합니다.
        while os.path.exists(full_filename):
            # 존재하면 파일 이름에 순번을 추가합니다.
            full_filename = f"{filename_base}_{file_num}{filename_ext}"
            file_num += 1

        ### csv 파일로 저장
        with open(full_filename, 'a', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(columns)
            for row in data:
                writer.writerow(row[1:])

        print(f"파일이 '{full_filename}'으로 저장되었습니다.")

