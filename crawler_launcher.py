"""
crawler_launcher.py
3개 크롤러(Korea1, Korea2, Thailand)를 자동으로 순차 실행하는 런처
- 바탕화면/crowling 폴더에서 실행
- 20~30초 간격으로 순차 실행
- 로그 자동 저장

폴더 구조:
바탕화면/crowling/korea1/korea1/korea1.exe
바탕화면/crowling/korea2/korea2/korea2.exe
바탕화면/crowling/thailand/thailand/thailand.exe
"""
import subprocess
import time
import random
import datetime
import os
import sys

def log_msg(msg):
    """로그 출력 및 파일 저장"""
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_text = f"[{timestamp}] {msg}"
    print(log_text)

    # 로그 파일에도 저장 (바탕화면/crowling 폴더)
    # try:
    #     desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    #     log_path = os.path.join(desktop, "crowling", "launcher_log.txt")
    #     with open(log_path, "a", encoding="utf-8") as f:
    #         f.write(log_text + "\n")
    # except:
    #     pass

def is_process_running(process_name):
    """프로세스가 실행 중인지 확인 (Windows)"""
    try:
        result = subprocess.run(
            f'tasklist /FI "IMAGENAME eq {process_name}" /NH',
            capture_output=True,
            text=True,
            shell=True,
            timeout=5
        )
        return process_name.lower() in result.stdout.lower()
    except:
        return False

def check_file_exists(file_path, program_name):
    """파일 존재 여부 확인"""
    if not os.path.exists(file_path):
        log_msg(f" 오류: {program_name} 파일을 찾을 수 없습니다!")
        log_msg(f" 경로: {file_path}")
        return False
    return True

def launch_program(exe_path, program_name):
    """프로그램 실행"""
    exe_name = os.path.basename(exe_path)

    # 1. 파일 존재 확인
    if not check_file_exists(exe_path, program_name):
        return False

    # 2. 이미 실행 중인지 확인
    if is_process_running(exe_name):
        log_msg(f" {program_name}이(가) 이미 실행 중입니다.")
        log_msg(f" 기존 프로세스를 계속 사용합니다.")
        return True

    # 3. 프로그램 실행
    try:
        log_msg(f" {program_name} 실행 중...")

        # 새 콘솔 창에서 실행
        subprocess.Popen(
            exe_path,
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            cwd=os.path.dirname(exe_path)  # 실행 파일 폴더를 작업 디렉토리로
        )

        # 실행 확인 대기 (최대 10초)
        log_msg(f" 프로세스 시작 확인 중...")
        for i in range(10):
            time.sleep(1)
            if is_process_running(exe_name):
                log_msg(f" {program_name} 실행 성공!")
                return True
            if i < 9:
                print(".", end="", flush=True)

        print()  # 줄바꿈
        log_msg(f" {program_name} 프로세스 확인 실패 (백그라운드 실행 중일 수 있음)")
        return True

    except Exception as e:
        log_msg(f" {program_name} 실행 오류: {e}")
        return False

def countdown(seconds, prefix=""):
    """카운트다운 표시"""
    for remaining in range(seconds, 0, -1):
        print(f"\r{prefix} 남은 시간: {remaining:2d}초   ", end="", flush=True)
        time.sleep(1)
    print("\r" + " " * 50 + "\r", end="")  # 줄 지우기

def check_folder_structure(base_path):
    """폴더 구조 확인 및 안내"""
    log_msg(" 폴더 구조 확인 중...")

    required_files = [
        (os.path.join(base_path, "korea1", "korea1", "korea1.exe"), "Korea1 (Encar)"),
        (os.path.join(base_path, "korea2", "korea2", "korea2.exe"), "Korea2 (KB)"),
        (os.path.join(base_path, "thailand", "thailand.exe"), "Thailand (SBT)"),
        (os.path.join(base_path, "auction", "auction.exe"), "auction"),
        (os.path.join(base_path, "korea1_for", "korea1_for", "korea1_for.exe"), "Korea1_for (Encar 수입)")
    ]

    all_ok = True
    for file_path, name in required_files:
        if os.path.exists(file_path):
            log_msg(f" {name} 발견")
        else:
            log_msg(f" {name} 없음")
            log_msg(f" 경로: {file_path}")
            all_ok = False

    print()
    return all_ok

def show_process_status(programs):
    """현재 실행 중인 프로세스 상태 표시"""
    log_msg("현재 프로세스 상태:")
    for program in programs:
        exe_name = os.path.basename(program['path'])
        if is_process_running(exe_name):
            log_msg(f" {program['name']}: 실행 중")
        else:
            log_msg(f" {program['name']}: 미실행")

def print_header():
    """시작 헤더 출력"""
    print("\n" + "=" * 70)
    print(" " * 15 + "차량 크롤러 자동 런처 v1.0")
    print("=" * 70)
    print()

def print_footer():
    """종료 푸터 출력"""
    print()
    print("=" * 70)
    print(" " * 20 + "모든 크롤러 실행 완료!")
    print("=" * 70)
    print()

def main():
    """메인 실행 함수"""
    # 헤더 출력
    print_header()

    # ========================================
    # 1. 경로 설정 (바탕화면/crowling)
    # ========================================
    try:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        base_path = os.path.join(desktop, "crowling")

        log_msg(f" 기본 경로: {base_path}")

        if not os.path.exists(base_path):
            log_msg(f" 오류: crowling 폴더가 존재하지 않습니다!")
            log_msg(f" 바탕화면에 'crowling' 폴더를 만들어주세요.")
            print()
            input("아무 키나 눌러 종료...")
            return

        print()

    except Exception as e:
        log_msg(f" 경로 설정 오류: {e}")
        input("아무 키나 눌러 종료...")
        return

    # ========================================
    # 2. 프로그램 설정 (수정된 경로)
    # ========================================
    programs = [
        {
            "name": "Korea1 (Encar 크롤러)",
            "path": os.path.join(base_path, "korea1", "korea1", "korea1.exe"),  # ← 수정
            "delay_min": 20,
            "delay_max": 30
        },
        {
            "name": "Korea2 (KB 크롤러)",
            "path": os.path.join(base_path, "korea2", "korea2", "korea2.exe"),  # ← 수정
            "delay_min": 20,
            "delay_max": 30
        },
        {
            "name": "Thailand (SBT 크롤러)",
            "path": os.path.join(base_path, "thailand", "thailand.exe"),  # ← 수정
            "delay_min": 20,
            "delay_max": 30
        },
        {
            "name": "auction (auction 크롤러)",
            "path": os.path.join(base_path, "auction", "auction.exe"),  # ← 수정
            "delay_min": 20,
            "delay_max": 30
        },
        {
            "name": "Korea1_for (Encar 수입 크롤러)",
            "path": os.path.join(base_path, "korea1_for", "korea1_for", "korea1_for.exe"),
            "delay_min": 0,
            "delay_max": 0  # 마지막
        }
    ]

    # ========================================
    # 3. 폴더 구조 확인
    # ========================================
    if not check_folder_structure(base_path):
        log_msg("")
        log_msg(" 일부 파일이 없습니다.")
        print()

    # ========================================
    # 4. 순차 실행 시작
    # ========================================
    log_msg(" 크롤러 순차 실행을 시작합니다...")
    print()

    success_count = 0
    fail_count = 0
    total = len(programs)
    for idx, program in enumerate(programs):
        program_num = idx + 1

        # 구분선
        print("-" * 70)
        log_msg(f" [{program_num}/{total}] {program['name']}")
        print()

        # 실행
        result = launch_program(program['path'], program['name'])

        if result:
            success_count += 1
        else:
            fail_count += 1
            log_msg(f"️ {program['name']} 실행 실패. 다음으로 진행합니다.")

        print()

        # 다음 프로그램까지 대기 (마지막 프로그램은 대기 안 함)
        if idx < len(programs) - 1:
            delay_min = program['delay_min']
            delay_max = program['delay_max']

            if delay_max > 0:
                wait_time = random.randint(delay_min, delay_max)
                log_msg(f" 다음 크롤러 실행까지 대기 중...")
                log_msg(f" (대기 시간: {wait_time}초)")
                print()

                countdown(wait_time, "   ")

                print()

    # ========================================
    # 5. 결과 요약
    # ========================================
    print_footer()

    log_msg(" 실행 결과 요약:")
    log_msg(f" 성공: {success_count}개")
    log_msg(f" 실패: {fail_count}개")
    log_msg(f" 총: {total}개")
    print()

    # 프로세스 상태 확인
    show_process_status(programs)
    print()

    # ========================================
    # 6. 안내 메시지
    # ========================================
    log_msg(" 도움말:")
    log_msg(" 각 크롤러는 독립적으로 실행됩니다")
    log_msg(" 작업 관리자에서 프로세스를 확인할 수 있습니다")
    #log_msg(" 로그 파일: 바탕화면/crowling/launcher_log.txt")
    print()

    # 종료 대기
    print("-" * 70)
    input("아무 키나 눌러 종료...")

# ==========================================
# 프로그램 시작점
# ==========================================
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n")
        print("=" * 70)
        print(" " * 20 + " 사용자에 의해 중단됨")
        print("=" * 70)
        print()
    except Exception as e:
        print("\n\n")
        print("=" * 70)
        print(f" 예상치 못한 오류 발생: {e}")
        print("=" * 70)
        print()
        import traceback
        traceback.print_exc()
        print()
        input("아무 키나 눌러 종료...")