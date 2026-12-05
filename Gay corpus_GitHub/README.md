# 남성 동성애자 화자의 언어 수행성 연구: 재현용 코드와 자료

「남성 동성애자 화자의 언어 수행성 연구: 남성·여성 코퍼스와의 비교를 중심으로」의 분석 코드와 집계 자료입니다.

유튜브 채널 9개(남성 동성애자, 남성, 여성 각 3개)의 수동 한국어 자막으로 코퍼스(영상 1,118개, 약 136만 토큰)를 만들었습니다. 남녀 비교에서만 뽑은 핵심어 1,042개를 기준점으로 삼아, 남성 동성애자 화자의 위치를 상대 위치 P(여성 0 ~ 남성 1)로 측정합니다.

## 저작권 때문에 넣지 않은 자료

유튜브 자막은 각 채널에 저작권이 있으므로 아래 자료는 공개하지 않습니다.

- 자막 원본(VTT), 영상별 텍스트, 정제한 텍스트
- 영상별 형태소 분석 파일(`6. 형태소 분석/<채널>/*_형태소.txt`). 형태소가 자막 순서대로 들어 있어 자막을 거의 그대로 복원할 수 있기 때문입니다.

대신 아래 자료를 넣었습니다.

- 모든 단계의 코드
- 채널별·집단별 형태소 빈도표(집계값)
- 분석에 쓴 영상 1,118개의 목록(`0. 영상 목록/최종_영상_목록.csv`: 집단, 채널, 업로드 날짜, 영상 ID, URL, 제목)
- 논문의 표와 그림을 만든 결과 파일(엑셀, 그림)

## 바로 재현할 수 있는 것과 자막을 다시 받아야 하는 것

| 분석 | 코드 | 이 저장소만으로 재현 |
|---|---|---|
| 남녀 핵심어 추출 (480개 + 562개) | `8. 계산 코드/unified_keywords.py` | 가능 (빈도표를 읽음) |
| 채널 덴드로그램 | `8. 계산 코드/dendrogram_channels.py` | 가능 (`빈도_P_결과.xlsx`를 읽음) |
| 빈도 분석 상대 위치 P, 채널 거리, 뭉침 검정 | `8. 계산 코드/frequency_position_P.py` | 자막을 다시 받아야 함 |
| 영상 t-SNE | `8. 계산 코드/tsne_videos.py` | 자막을 다시 받아야 함 |
| 단어 임베딩 상대 위치 P | `8. 계산 코드/embedding_position_P.py` | 자막을 다시 받아야 함 |
| 강건성 검증 (빼 둔 채널 기준선) | `8. 계산 코드/heldout_baseline.py` | 자막을 다시 받아야 함 |

"자막을 다시 받아야 함"이라고 적은 분석은 영상별 형태소 파일이 필요합니다. 1 ~ 6단계를 다시 실행해 만들 수 있습니다. 다만 영상이 지워지거나, 자막이 바뀌거나, 조회수가 달라지면 같은 코퍼스가 만들어지지 않을 수 있습니다. 그럴 때는 `최종_영상_목록.csv`와 비교해 확인하십시오.

## 폴더 구조

코드는 폴더 이름을 기준으로 자료를 찾으므로 폴더 이름을 바꾸지 마십시오.

```
0. 영상 목록/                 분석에 쓴 영상 1,118개 목록
1. Channel list/              1단계: 채널별 영상 목록 만들기 (yt-dlp)
2. Channel crawling Code/     2단계: 수동 한국어 자막(VTT) 받기
3. subtitles VTT/             3단계: VTT → 영상별 텍스트
5. preprocessing code/        4단계: 자막 정제 (편집 코멘트, 다른 인물 발화, 광고, 가사 등 삭제)
6. 형태소 분석/               5단계: Kiwi 형태소 분석, 산포도, 빈도표
   게이 freq/ 남자 freq/ 여자 freq/   채널별·집단별 빈도표 (공개)
8. 계산 코드/                 6단계: 핵심어 추출과 거리 분석
9. 결과/통합/                 논문의 표와 그림을 만든 결과
   목록_p05/                  핵심어 목록 (p < .05)
      빈도_P/                 표 3, 표 4, 그림 2, 그림 3
      tSNE_영상/              그림 4
      임베딩_P/               표 5, 표 6, 그림 5
      빼둔채널_기준선/         강건성 검증
   분석_흐름도/               분석 흐름도 (투고본에서 뺀 토픽 모델링(LDA) 상자가 남아 있는 판)
```

## 실행 환경

연구자의 컴퓨터(Windows)에서 쓴 두 파이썬 환경입니다.

| 단계 | 파이썬 | 라이브러리 | 설치 파일 |
|---|---|---|---|
| 1 ~ 5단계 (수집, 변환, 정제, 형태소 분석) | 3.14.4 | yt-dlp, kiwipiepy | `requirements_py314.txt` |
| 6단계 (핵심어, 거리, 임베딩, t-SNE) | 3.13.9 | numpy, scipy, pandas, matplotlib, openpyxl, scikit-learn | `requirements_py313.txt` |

```bash
# 1 ~ 5단계
py -3.14 -m venv .venv
.venv\Scripts\activate
pip install -r requirements_py314.txt

# 6단계
py -3.13 -m venv .venv313
.venv313\Scripts\activate
pip install -r requirements_py313.txt
```

그림에는 한글 글꼴이 필요합니다. 코드는 Malgun Gothic, AppleGothic, NanumGothic, Noto Sans 계열 순서로 설치된 글꼴을 찾습니다.

## 실행 순서

1. **영상 목록**: `1. Channel list`의 채널별 코드를 `2. Channel crawling Code` 폴더에서 실행합니다. 결과 파일 `<채널>_videos.csv`가 그 폴더에 생깁니다. 2단계와 3단계 코드가 이 파일을 그 폴더에서 읽습니다.
2. **자막 받기**: `2. Channel crawling Code` 폴더에서 `download_subs_<채널>.py`를 실행합니다. 자막은 `subtitles/<채널>/`에 저장됩니다.
3. **텍스트 변환**: 2단계의 `subtitles` 폴더를 `3. subtitles VTT/subtitles`로 옮긴 뒤 `read_vtt_<채널>.py`를 실행합니다. 영상 길이(5 ~ 15분) 기준이 여기서 적용되고, 결과는 `4. texts files/<채널>/`에 저장됩니다.
4. **정제**: `5. preprocessing code/clean_corpus_<채널>_v2.py` → `5.1. texts_clean/<채널>/`
5. **형태소 분석**: `6. 형태소 분석/morph_freq_<채널>.py`를 채널마다 실행한 뒤 `merge_corpus.py`를 실행합니다. 영상별 형태소 파일과 채널별·집단별 빈도표가 만들어집니다.
6. **분석** (`8. 계산 코드` 폴더에서, 3.13 환경으로):
   ```bash
   python unified_keywords.py        # 남녀 핵심어 → 9. 결과/통합/목록_p05
   python frequency_position_P.py    # 빈도 분석 P, 채널 거리
   python dendrogram_channels.py     # 덴드로그램 (frequency_position_P.py 다음에)
   python tsne_videos.py             # 영상 t-SNE
   python embedding_position_P.py    # 단어 임베딩 P
   python heldout_baseline.py        # 강건성 검증
   ```
   각 코드의 맨 위에 입력, 출력, 실행 옵션이 적혀 있습니다.

## 확인한 재현 결과

이 저장소의 빈도표만으로 `unified_keywords.py`를 다시 실행했을 때 `남성_핵심어.csv`(480개), `여성_핵심어.csv`(562개), `게이_빈도.csv`, `list_info.txt`가 저장된 파일과 같게 나왔습니다. 줄바꿈 문자(Windows의 CRLF, Linux의 LF)만 달랐습니다.

## 참고

- 결과 파일에 쓰인 '게이'는 코드 안에서 쓴 집단 이름이며, 논문의 '남성 동성애자'와 같습니다.
- `9. 결과/통합/목록_p05/임베딩_P/model_pooled_svd.npz`(학습한 임베딩 공간)는 용량 때문에 넣지 않았습니다. `embedding_position_P.py`를 처음 실행할 때 다시 만들어집니다.
