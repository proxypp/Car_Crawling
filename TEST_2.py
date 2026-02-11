import torch
from transformers import MarianMTModel, MarianTokenizer
import pandas as pd
import time

# 1. 장치 설정 (GPU가 있으면 GPU 사용, 없으면 CPU 사용)
# GPU(CUDA)를 사용하면 속도가 10배 이상 빨라집니다.
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"현재 사용 중인 장치: {device}")

# 2. 모델 및 토크나이저 로드 (최초 실행 시 약 300MB 다운로드)
model_name = 'Helsinki-NLP/opus-mt-ko-en'  # 한국어 -> 영어 모델
print("모델을 로드하는 중입니다...")
tokenizer = MarianTokenizer.from_pretrained(model_name)
model = MarianMTModel.from_pretrained(model_name).to(device)
print("모델 로드 완료!")


# 3. 고속 번역 함수 정의 (배치 처리)
def batch_translate(texts, batch_size=32):
    """
    texts: 번역할 문장들의 리스트 (List[str])
    batch_size: 한 번에 처리할 문장 수 (메모리에 따라 조절)
    """
    translated_results = []
    total = len(texts)

    # 진행 상황을 보기 위해 loop 분할
    for i in range(0, total, batch_size):
        # 배치만큼 자르기
        batch_texts = texts[i: i + batch_size]

        # 3-1. 토큰화 (텍스트 -> 숫자 변환)
        # padding=True: 문장 길이를 맞춤, truncation=True: 너무 긴 문장 자름
        inputs = tokenizer(batch_texts, return_tensors="pt", padding=True, truncation=True).to(device)

        # 3-2. 번역 생성 (AI 연산)
        # **inputs: 딕셔너리 언패킹
        translated = model.generate(**inputs)

        # 3-3. 디코딩 (숫자 -> 텍스트 변환)
        decoded = tokenizer.batch_decode(translated, skip_special_tokens=True)
        translated_results.extend(decoded)

        # 진행률 출력 (선택 사항)
        if (i + batch_size) % 100 == 0 or (i + batch_size) >= total:
            print(f"번역 진행 중: {min(i + batch_size, total)} / {total}")

    return translated_results


# --- [사용 예시] ---

# 예시 데이터 (사용하시는 df['컬럼명'].tolist()를 넣으시면 됩니다)
korean_texts = [
                   "안녕하세요, 오늘 날씨가 참 좋네요.",
                   "이 제품의 가격은 얼마입니까?",
                   "배송이 너무 늦어서 화가 납니다.",
                   "파이썬은 정말 강력한 언어입니다."
               ] * 10  # 테스트를 위해 데이터 뻥튀기

start_time = time.time()

# 번역 실행 (리스트 통째로 넘기기)
english_texts = batch_translate(korean_texts, batch_size=16)

end_time = time.time()

# 결과 확인
print(f"\n[번역 소요 시간: {end_time - start_time:.2f}초]")
for ko, en in zip(korean_texts[:60], english_texts[:60]):  # 앞 3개만 출력
    print(f"KR: {ko}")
    print(f"EN: {en}")
    print("-" * 20)


