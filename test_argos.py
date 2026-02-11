import argostranslate.package
import argostranslate.translate
import time
import sys

def log(msg):
    print(f"[System] {msg}")

def setup_translator():
    """
    한국어(ko) -> 영어(en) 번역 패키지 설치 확인 및 다운로드
    """
    log("번역 엔진 상태를 확인합니다...")

    try:
        # 1. 패키지 인덱스 업데이트 (사용 가능한 번역팩 목록 가져오기)
        argostranslate.package.update_package_index()
        available_packages = argostranslate.package.get_available_packages()

        # 2. 한국어 -> 영어 패키지 찾기
        package_to_install = next(
            filter(
                lambda x: x.from_code == "ko" and x.to_code == "en", available_packages
            ), None
        )

        if package_to_install:
            # 3. 이미 설치되어 있는지 확인
            if package_to_install in argostranslate.package.get_installed_packages():
                log("✔ 번역 데이터가 이미 설치되어 있습니다. (즉시 실행 가능)")
            else:
                log("⬇ 번역 데이터가 없습니다. 다운로드를 시작합니다... (약 100MB)")
                log("   (인터넷 속도에 따라 1~3분 소요될 수 있습니다)")

                # 다운로드 및 설치
                argostranslate.package.install_from_path(package_to_install.download())
                log("✔ 설치 완료!")
        else:
            log("❌ 한국어 번역 패키지를 찾을 수 없습니다.")
            sys.exit(1)

    except Exception as e:
        log(f"❌ 설정 중 오류 발생: {e}")
        sys.exit(1)


def translate_text(text):
    """
    실제 번역 수행 함수
    """
    try:
        start_time = time.time()
        result = argostranslate.translate.translate(text, "ko", "en")
        end_time = time.time()
        return result, end_time - start_time
    except Exception as e:
        return f"Error: {e}", 0


if __name__ == "__main__":
    # 1. 프로그램 시작 시 셋업 (딱 한 번 실행)
    setup_translator()

    print("\n" + "=" * 40)
    print("🚗 자동차 데이터 번역 테스트 시작")
    print("=" * 40)

    # 테스트할 문구들 (엔카 크롤링 예시)
    test_words = [
        "현대 쏘나타 하이브리드",
        "무사고/파노라마 썬루프/통풍시트",
        "디젤 2.0 4WD 프레스티지",
        "흰색",
        "자동 8단 변속기"
    ]

    for word in test_words:
        translated, taken_time = translate_text(word)
        print(f"원본: {word}")
        print(f"번역: {translated}")
        print(f"속도: {taken_time:.4f}초")
        print("-" * 30)

    input("\n테스트가 끝났습니다. 엔터키를 누르면 종료합니다...")