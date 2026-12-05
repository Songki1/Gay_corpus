# ═══════════════════════════════════════════════════════════════════════
#  형태소 분석 + 빈도표 만들기 — 채널: lesserafim (LE SSERAFIM, 여성 코퍼스)
# ═══════════════════════════════════════════════════════════════════════
#
# ■ 이 코드가 하는 일 (한 줄 요약)
#   정제된 자막(5.1단계 결과)을 형태소 분석기 Kiwi로 잘게 쪼갠 뒤,
#   "어떤 형태소가 몇 번, 얼마나 고르게 나왔는지"를 하나의 빈도표(csv)로 정리한다.
#
# ■ 입력과 출력
#   입력 : 5.1. texts_clean/lesserafim/날짜_영상ID_제목_정제.txt     (영상 1개 = 파일 1개)
#   출력 : 6. 형태소 분석/lesserafim/날짜_영상ID_제목_형태소.txt     (영상별 형태소 분석 결과)
#          6. 형태소 분석/lesserafim_freq.csv                       (채널 전체 빈도표)
#
# ■ 실행 방법
#   터미널에서:  python morph_freq_lesserafim.py
#   필요한 외부 라이브러리: kiwipiepy  (설치: pip install kiwipiepy)
#
# ■ 처리 순서
#   1️⃣ 설정        : 폴더 위치, 구획 수, 사용자 사전, 품사 분류표
#   2️⃣ 형태소 분석  : 영상마다 한 줄씩 Kiwi로 분석 → 영상별 결과 파일 저장
#   3️⃣ 기본 통계    : 전체 토큰 수, 타입 수, TTR, STTR
#   4️⃣ 산포도       : 형태소가 코퍼스 전체에 고르게 퍼져 있는지 (Range, Juilland's D, DP)
#   5️⃣ 빈도표 저장  : 위 결과를 형태소 하나당 한 줄로 csv에 기록
#
# ■ 용어 정리 (처음 보는 사람용)
#   - 형태소 : 뜻을 가진 가장 작은 말 단위.   예) "먹었어" → 먹/VV + 었/EP + 어/EF
#   - 토큰   : 나온 형태소를 "나올 때마다" 하나씩 센 것. "먹/VV"가 3번 나오면 토큰 3개
#   - 타입   : 서로 다른 형태소의 종류 수. "먹/VV"가 3번 나와도 타입은 1개
#   - 품사 태그 : 형태소 뒤에 붙는 품사 표시 (세종 품사 태그 체계). 예) NNG 일반명사, VV 동사, EF 종결어미
#
# ═══════════════════════════════════════════════════════════════════════

import os                        # 폴더·파일 경로 다루기
import csv                       # csv 파일 쓰기
import math                      # 제곱근(sqrt), 올림(ceil) 같은 수학 함수
from collections import Counter  # 개수 세기용 사전: Counter(["a","b","a"]) → {"a": 2, "b": 1}
from kiwipiepy import Kiwi       # 한국어 형태소 분석기 Kiwi (외부 라이브러리)

# ═════════════════════════════════════════════
# 1️⃣ 설정
# ═════════════════════════════════════════════
CHANNEL = "lesserafim"            # 분석할 채널 이름 (입력·출력 폴더 이름과 파일 이름에 쓰임)

# 폴더 위치 (절대경로: 코드 파일을 어디에 두든 같은 폴더를 찾음)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 이 코드가 있는 폴더(6. 형태소 분석)의 한 단계 위 = Gay corpus(2)
if not os.path.isdir(BASE_DIR):   # 다른 컴퓨터·경로에서 실행할 때: 이 코드 파일이 든 폴더의 상위 폴더를 기준으로
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_ROOT = os.path.join(BASE_DIR, "5.1. texts_clean")     # 정제본이 채널별 폴더로 들어 있는 곳
MORPH_ROOT = os.path.join(BASE_DIR, "6. 형태소 분석")         # 형태소 분석 결과를 저장할 곳

IN_DIR = os.path.join(CLEAN_ROOT, CHANNEL)                  # 정제본 (_정제.txt)
OUT_DIR = os.path.join(MORPH_ROOT, CHANNEL)                 # 형태소 분석 결과 (영상별)
FREQ_FILE = os.path.join(MORPH_ROOT, f"{CHANNEL}_freq.csv")  # 빈도표

if not os.path.isdir(IN_DIR):                               # 입력 폴더가 없으면 여기서 바로 멈춤
    raise SystemExit(f"입력 폴더를 찾을 수 없습니다: {IN_DIR}")
os.makedirs(OUT_DIR, exist_ok=True)                         # 출력 폴더가 없으면 새로 만듦 (있으면 그대로 씀)

# 산포도 계산용 구획 수: 채널 전체 토큰을 순서대로 이어 붙여 8등분한다 (4️⃣ 참고)
N_SECTIONS = 8          # 전지은(2011)과 같은 8구획

# ── 사용자 사전 ──
# 사용자 사전: 분석기가 잘못 쪼개거나 품사를 틀리는 말 (형태, 품사, 점수)
#   → Kiwi가 모르는 이름·호칭을 미리 알려 주는 목록
#   - 점수 : 분석기가 이 단어를 얼마나 우선해서 고를지 정하는 가중치.
#            높을수록 이 단어로 잘라 낼 가능성이 커지지만, 너무 높으면 엉뚱한 곳까지 이 단어로 자름
#            (아래 seoksiwon 설명의 "100원이래" 예시가 그런 경우)
# ① 모든 채널 공통
COMMON_USER_WORDS = [
    ("허", "IC", 5),       # 감탄사 "허~"를 고유명사로 오분석하던 것 수정
    ("오와", "IC", 5),     # 감탄사 "오와!"를 고유명사로 오분석하던 것 수정
    ("흫", "IC", 5),       # 웃음소리를 고유명사로 오분석하던 것 수정 (휴게이소에서 발견)
    ("핳", "IC", 5),       # 웃음소리 (IC = 감탄사)
    ("아핳", "IC", 5),     # 웃음소리
]
# ② 채널별 (화자 이름·반려동물·채널 고유 호칭)
#    채널마다 같은 코드를 쓰기 위해 세 채널 목록이 모두 들어 있지만, 실제로 쓰이는 것은 위 CHANNEL 의 목록뿐
CHANNEL_USER_WORDS = {
    "mangwondaek": [
        ("백팩", "NNP", 10),   # 등록하지 않으면 백/NR + 팩/NNG 으로 쪼개짐
        ("킴", "NNP", 10),
        ("찌미", "NNP", 10),
        ("초아", "NNP", 10),   # 반려견 이름
        ("망고", "NNP", 5),    # 이 채널의 구독자 호칭 (과일 '망고'와 구분 불가 → 해석 시 주의)
    ],
    "hyugayso": [
        ("디아", "NNP", 10),
        ("디너구리", "NNP", 10),   # 등록하지 않으면 일반명사(NNG)로 분석되는 경우가 많음
        ("디디", "NNP", 10),       # 두 사람을 묶어 부르는 커플 호칭
    ],
    "seoksiwon": [
        # 점수를 0으로 둠: 10이면 "100원이래" → 원이/NNP, "시루떡" → 시루/NNP + 떡 으로 오분석됨 (0 ~ 5에서는 정상)
        ("석이", "NNP", 0),
        ("원이", "NNP", 0),        # 등록하지 않으면 "원이는" → 원/NR + 이/JKS 로 쪼개짐
        ("시루", "NNP", 0),        # 반려동물 이름 (등록하지 않으면 일반명사 NNG)
    ],
    "bts": [
        # 멤버 본명·활동명 + 팬덤명. 점수 0 (BOYNEXTDOOR와 같은 기준)
        # 등록하지 않으면: "남준" → 남/NNG + 준/NNG, "석진" → 석/MM + 진/NNG, "태형" → 태/NNG + 형/NNG, "정국" → 정국/NNG(일반명사)
        # 한 글자 이름(진, 뷔)은 다른 말까지 이름으로 자를 위험이 커서 등록하지 않음
        ("남준", "NNP", 0),
        ("석진", "NNP", 0),
        ("윤기", "NNP", -3),       # -3: 0이면 "윤기 나는 밥"의 '윤기(광택)'까지 이름으로 잡힘. -3에서 이름·광택 모두 정상
        ("호석", "NNP", 0),
        ("지민", "NNP", 0),
        ("태형", "NNP", 0),
        ("정국", "NNP", 0),
        ("제이홉", "NNP", 0),
        ("슈가", "NNP", 0),
        ("아미", "NNP", 0),        # 팬덤 이름 ARMY
        ("방탄", "NNP", 0),
    ],
    "seventeen": [
        # 멤버 본명·활동명 + 팬덤명·유닛명. 점수 0 (BOYNEXTDOOR와 같은 기준)
        # 등록하지 않으면: "원우" → 원/NNG + 우/NNG, "디에잇" → 디에/NNG + 잇, "순영" → 순/MM + 영/NR 등으로 오분석
        # 한 글자 이름(준, 찬)은 다른 말까지 이름으로 자를 위험이 커서 등록하지 않음
        ("에스쿱스", "NNP", 0),
        ("정한", "NNP", -3),       # -3: 0이면 "내가 정한 메뉴"의 '정하다'까지 이름으로 잡힘. -3에서 이름·동사 모두 정상
        ("조슈아", "NNP", 0),
        ("문준휘", "NNP", 0),
        ("호시", "NNP", 0),
        ("순영", "NNP", 0),
        ("원우", "NNP", 0),
        ("우지", "NNP", 0),
        ("지훈", "NNP", 0),
        ("디에잇", "NNP", 0),
        ("명호", "NNP", 0),
        ("민규", "NNP", 0),
        ("도겸", "NNP", 0),
        ("석민", "NNP", 0),
        ("승관", "NNP", 0),
        ("버논", "NNP", 0),
        ("한솔", "NNP", 0),
        ("디노", "NNP", 0),
        ("캐럿", "NNP", 0),        # 팬덤 이름 CARAT (보석 단위 '캐럿'과 구분 불가 → 해석 시 주의)
        ("세븐틴", "NNP", 0),      # 등록하지 않으면 세븐/NNP + 틴/NNG
        ("부석순", "NNP", 0),      # 유닛 이름 (부승관·이석민·권순영)
    ],
    "ive": [
        # 멤버 이름 6명 + 팬덤명·그룹명. 점수 0 (BOYNEXTDOOR와 같은 기준)
        # 등록하지 않으면: "이서" → 이/MM + 서/NNG, "원영" → 원/IC + 영/NR, "가을" → 가을/NNG(계절)로 오분석
        # 점수 0에서는 문맥을 봄: "가을 언니" → 가을/NNP,  "가을 하늘", "올해 가을에는" → 가을/NNG (계절) 그대로
        ("유진", "NNP", 0),
        ("안유진", "NNP", 0),
        ("가을", "NNP", 0),
        ("레이", "NNP", 0),        # 확인: "레이저", "플레이리스트" 는 정상 (레이/NNP로 잘리지 않음)
        ("원영", "NNP", 0),
        ("장원영", "NNP", 0),
        ("리즈", "NNP", 0),
        ("이서", "NNP", 0),        # 확인: "같이 서 있어" 는 정상 (같이/MAG 서/VV)
        ("다이브", "NNP", 0),      # 팬덤 이름 DIVE
        ("아이브", "NNP", 0),      # 등록하지 않으면 NNP와 NNG가 반반으로 갈림
    ],
    "illit": [
        # 멤버 이름 5명 + 팬덤명·그룹명. 점수 0 (BOYNEXTDOOR와 같은 기준)
        # 등록하지 않으면: "이로하" → 이/MM + 로/JKB + 하/VV, "원희" → 원/NNG + 희/NNG, "노윤아" → 노윤아/NNG 로 오분석
        ("윤아", "NNP", 0),
        ("노윤아", "NNP", 0),
        ("민주", "NNP", 0),        # 주의: '민주(주의)'와 구분 불가 (자막에서는 드묾)
        ("박민주", "NNP", 0),
        ("모카", "NNP", 0),        # 주의: 커피 '모카'와 구분 불가
        ("원희", "NNP", 0),
        ("이원희", "NNP", 0),
        ("이로하", "NNP", 0),
        ("로하", "NNP", 0),
        ("글릿", "NNP", 0),        # 팬덤 이름 GLLIT (등록하지 않으면 NNG/NNP로 갈림)
        ("아일릿", "NNP", 0),
    ],
    "lesserafim": [
        # 멤버 이름·애칭 + 팬덤명·그룹명. 점수 0 (BOYNEXTDOOR와 같은 기준)
        # 등록하지 않으면: "은채" → 은/NNG + 채/NNB, "카즈하"·"사쿠라" → 일반명사 NNG, "피어나" → 피어나/VV(동사)로 오분석
        ("채원", "NNP", 0),
        ("김채원", "NNP", 0),
        ("사쿠라", "NNP", 0),
        ("꾸라", "NNP", 0),        # 사쿠라 애칭
        ("쿠라", "NNP", 0),        # 사쿠라 애칭
        ("윤진", "NNP", 0),
        ("허윤진", "NNP", 0),
        ("카즈하", "NNP", 0),
        ("즈하", "NNP", 0),        # 카즈하 애칭
        ("은채", "NNP", 0),
        ("홍은채", "NNP", 0),
        ("피어나", "NNP", 0),      # 팬덤 이름 FEARNOT. 점수 0에서 "꽃이 피어나는" → 피어나/VV (동사) 그대로 유지됨을 확인
        ("르세라핌", "NNP", 0),    # 등록하지 않으면 NNG/NNP로 갈림
    ],
    "boynextdoor": [
        # 멤버 이름 6명 + 팬덤명·그룹 줄임말. 점수 0 (석시원과 같은 이유: 점수를 높이면 엉뚱한 곳까지 이름으로 자를 위험)
        # 등록하지 않으면: "이한" → 이/MM + 한/MM, "운학" → 운/NNG + 학/NNG, "태산" → 태산/NNG(일반명사)으로 오분석
        # 확인한 예: "특이한" → 특이/NNG 하/XSA (정상), "팽이한테" → 팽이/NNG 한테/JKB (정상)
        ("성호", "NNP", 0),
        ("리우", "NNP", 0),
        ("명재현", "NNP", 0),
        ("재현", "NNP", 0),        # 주의: 동사 "재현하다"의 '재현'도 NNP로 잡힘 (자막에서는 드묾)
        ("태산", "NNP", 0),
        ("이한", "NNP", 0),
        ("운학", "NNP", 0),
        ("원도어", "NNP", 0),      # 팬덤 이름 ONEDOOR
        ("보넥도", "NNP", 0),      # 그룹 이름 줄임말 (등록하지 않으면 보넥/NNP + 도/JX)
    ],
}
if CHANNEL not in CHANNEL_USER_WORDS:                       # 채널 이름을 잘못 적었거나 목록이 없으면 멈춤
    raise SystemExit(f"'{CHANNEL}' 채널의 사용자 사전이 없습니다. CHANNEL_USER_WORDS에 먼저 추가하세요.")
USER_WORDS = COMMON_USER_WORDS + CHANNEL_USER_WORDS[CHANNEL]   # 공통 목록 + 이 채널 목록을 합친 최종 사전

# ── 품사 분류표 ──
# 전지은(2014) <표 2> 품사 분류: Kiwi 태그 → 분석 범주 (여기 없는 태그는 핵심어 해석에서 제외)
#   - 빈도표의 pos_group 칸에 이 범주 이름이 들어가고, analyze 칸은 이 표에 있으면 Y, 없으면 N
#   - 즉 "빈도는 세지만, 핵심어로 해석할지"를 가르는 표
POS_GROUP = {
    "NNG": "일반명사", "NP": "대명사", "NNB": "의존명사",
    "VV": "동사", "VA": "형용사", "VX": "보조용언",
    "MAG": "일반부사", "MAJ": "접속부사", "IC": "감탄사",
    "EF": "종결어미", "EC": "연결어미",
    "JKS": "조사", "JKC": "조사", "JKG": "조사", "JKO": "조사", "JKB": "조사",
    "JKV": "조사", "JKQ": "조사", "JX": "조사", "JC": "조사",
}
# 제외 범주 (전지은 2014 각주 8, 14): 고유명사 NNP, 수사 NR, 관형사 MM, 접두사 XPN, 접미사 XSN·XSV·XSA·XSM,
# 어근 XR, 선어말어미 EP, 전성어미 ETN·ETM, 지정사 VCP·VCN, 외국어 SL, 한자 SH
# ※ 제외 범주도 전체 토큰 수(분모)에는 그대로 포함됨

# ── 아예 세지 않을 품사 ──
# 아래 태그는 빈도표에도, 전체 토큰 수(분모)에도 들어가지 않는다 (위의 "제외 범주"와 다름에 주의)
# 빈도에서 뺄 품사: 문장부호·기호·숫자·받침 표기·웹 요소
#   SF 마침표·물음표·느낌표 / SP 쉼표 등 / SS·SSO·SSC 따옴표·괄호 / SE 줄임표 / SO 붙임표(-, ~)
#   SW 기타 기호 / SN 숫자 / SB 순서 있는 글머리 / Z_CODA 덧붙은 받침(글자 끝에 붙여 쓴 자음)
EXCLUDE_TAGS = {"SF", "SP", "SS", "SSO", "SSC", "SE", "SO", "SW", "SN", "SB", "Z_CODA"}
EXCLUDE_PREFIX = ("W_",)   # W_URL, W_EMOJI, W_HASHTAG 등   (W_ 로 시작하는 태그는 모두 뺌)


# ═════════════════════════════════════════════
# 2️⃣ 형태소 분석
# ═════════════════════════════════════════════
kiwi = Kiwi()                                # 형태소 분석기를 하나 만든다
for form, tag, score in USER_WORDS:          # 사용자 사전의 단어를 하나씩 분석기에 등록
    kiwi.add_user_word(form, tag, score)


def analyze(line):
    """한 줄 → ['어머/IC', '언니/NNG', ...]"""
    tokens = []
    for t in kiwi.tokenize(line):                    # t.form = 형태소 글자, t.tag = 품사 태그
        tag = t.tag.split("-")[0]                    # 불규칙 표시 제거: 그렇/VA-I → 그렇/VA
        if tag in EXCLUDE_TAGS or tag.startswith(EXCLUDE_PREFIX):
            continue                                 # 기호·숫자 등은 건너뜀 (세지 않음)
        tokens.append(f"{t.form}/{tag}")             # "형태/품사" 모양의 문자열로 저장
    return tokens


files = sorted(f for f in os.listdir(IN_DIR) if f.endswith(".txt"))   # 날짜순
#   └ 파일 이름이 날짜(YYYY-MM-DD)로 시작하므로 이름순 정렬 = 업로드 날짜순 정렬
video_tokens = []                                                       # [(영상ID, [토큰...]), ...]

for i, file_name in enumerate(files, start=1):              # i = 몇 번째 파일인지 (진행 상황 표시용)
    video_id = file_name.split("_", 1)[1][:11]              # '날짜_영상ID_제목' 에서 영상ID(11자)만 꺼냄
    with open(os.path.join(IN_DIR, file_name), encoding="utf-8") as f:
        lines = f.read().splitlines()                       # 파일 전체를 읽어 줄 단위 목록으로

    analyzed = [analyze(line) for line in lines]            # 줄마다 형태소 분석 → [[토큰, ...], [토큰, ...], ...]
    flat = [tok for line in analyzed for tok in line]       # 줄 구분을 없애고 한 줄로 이어 붙인 토큰 목록
    video_tokens.append((video_id, flat))                   # 영상ID와 그 영상의 토큰을 함께 보관

    out_name = file_name.replace("_정제.txt", "_형태소.txt")  # 결과 파일 이름: ..._정제.txt → ..._형태소.txt
    with open(os.path.join(OUT_DIR, out_name), "w", encoding="utf-8") as f:   # 한 줄 = 한 자막 줄
        f.write("\n".join(" ".join(line) for line in analyzed))               # 토큰은 띄어쓰기로, 줄은 줄바꿈으로 구분
    print(f"  {i}/{len(files)} {video_id}: {len(flat)} 토큰")


# ═════════════════════════════════════════════
# 3️⃣ 기본 통계: 토큰·타입·TTR·STTR
# ═════════════════════════════════════════════
all_tokens = [tok for _, toks in video_tokens for tok in toks]   # 모든 영상의 토큰을 날짜순으로 이어 붙임
freq = Counter(all_tokens)                                       # 형태소별 빈도: {"었/EP": 5535, ...}
n_tokens, n_types = len(all_tokens), len(freq)                   # 전체 토큰 수, 타입 수

# TTR(Type-Token Ratio) = 타입 수 ÷ 토큰 수 × 100  → 어휘가 얼마나 다양한지
#   단, 코퍼스가 길수록 같은 말이 반복되어 TTR이 저절로 낮아지므로 크기가 다른 코퍼스끼리 비교하기 어렵다
# STTR(Standardised TTR) = 일정 길이(1,000토큰)마다 TTR을 따로 구해서 평균 → 코퍼스 크기 영향을 줄인 값
#   마지막에 1,000토큰이 안 되게 남는 자투리는 계산에서 빠진다
chunk = 1000          # STTR: 1,000토큰마다 TTR을 구해 평균 (WordSmith 방식)
ttrs = [len(set(all_tokens[i:i + chunk])) / chunk * 100
        for i in range(0, n_tokens - chunk + 1, chunk)]
sttr = sum(ttrs) / len(ttrs) if ttrs else float("nan")          # 토큰이 1,000개 미만이면 계산 불가(nan)


# ═════════════════════════════════════════════
# 4️⃣ 8구획 산포도: Range, Juilland's D  (+ 영상 단위 DP)
#    산포도 = 어떤 형태소가 코퍼스 전체에 "고르게" 나오는지, 특정 부분에 "몰려" 나오는지
#    (빈도가 높아도 영상 한두 개에만 몰려 있으면 채널 전체의 특징이라고 보기 어렵기 때문)
# ═════════════════════════════════════════════
# 날짜순으로 이어 붙인 전체 토큰을 같은 길이의 8조각으로 나눈다
#   ※ 영상 경계가 아니라 토큰 개수로 자르므로, 한 영상이 두 구획에 걸칠 수 있음
sec_size = math.ceil(n_tokens / N_SECTIONS)                      # 한 구획의 토큰 수 (나머지는 올림)
sections = [Counter(all_tokens[i * sec_size:(i + 1) * sec_size]) for i in range(N_SECTIONS)]   # 구획별 빈도


def juilland_d(counts):
    # Juilland's D = 1 − V ÷ √(n − 1)
    #   n = 구획 수(8),  V = 변동계수 = 구획별 빈도의 표준편차 ÷ 평균
    #   1에 가까울수록 8구획에 고르게 퍼져 있음, 0에 가까울수록 일부 구획에 몰려 있음
    n = len(counts)
    mean = sum(counts) / n
    if mean == 0:
        return 0.0
    sd = math.sqrt(sum((c - mean) ** 2 for c in counts) / n)      # 모표준편차 (구획 빈도 0 포함)
    return 1 - (sd / mean) / math.sqrt(n - 1)


video_counters = [Counter(toks) for _, toks in video_tokens]     # 영상별 형태소 빈도
video_sizes = [len(toks) for _, toks in video_tokens]            # 영상별 토큰 수 (영상 길이)


def gries_dp(token, total):
    """영상 크기 차이를 반영한 산포도 (0 = 고르게, 1 = 한곳에 몰림)"""
    # Gries의 DP(Deviation of Proportions) = 0.5 × Σ | 실제 비율 − 기대 비율 |   (영상마다 계산해서 합함)
    #   실제 비율 = 이 영상에 나온 횟수 ÷ 이 형태소의 전체 횟수(total)
    #   기대 비율 = 이 영상의 토큰 수 ÷ 전체 토큰 수   (긴 영상일수록 많이 나오는 게 당연하므로 그만큼 기대)
    #   Juilland's D와 방향이 반대: DP는 0에 가까울수록 고르게 퍼져 있음
    return 0.5 * sum(abs(vc[token] / total - size / n_tokens)
                     for vc, size in zip(video_counters, video_sizes))


# ═════════════════════════════════════════════
# 5️⃣ 빈도표 저장 — 형태소 하나당 한 줄, 빈도가 높은 순서
#    칸 설명
#      rank        순위 (빈도 높은 순)
#      token       형태소/품사      예) 었/EP
#      form, tag   token을 형태와 품사로 나눈 것
#      pos_group   분석 범주 (POS_GROUP 표에 없으면 "제외")
#      analyze     핵심어 해석 대상인지 (Y / N)
#      freq        원빈도 (나온 횟수)
#      per_10k     1만 토큰당 빈도 = freq ÷ 전체 토큰 수 × 10,000  → 크기가 다른 코퍼스끼리 비교할 때 사용
#      sections    8구획 각각의 빈도 (세미콜론으로 구분)
#      range8      8구획 중 몇 구획에 한 번이라도 나왔는지 (0 ~ 8)
#      juilland_D  Juilland's D (1에 가까울수록 고르게 분포)
#      videos      몇 개의 영상에 한 번이라도 나왔는지
#      DP          Gries의 DP (0에 가까울수록 고르게 분포)
# ═════════════════════════════════════════════
with open(FREQ_FILE, "w", encoding="utf-8-sig", newline="") as f:   # utf-8-sig: 엑셀에서 열어도 한글이 깨지지 않음
    writer = csv.writer(f)
    writer.writerow(["rank", "token", "form", "tag", "pos_group", "analyze", "freq", "per_10k",
                     "sections", "range8", "juilland_D", "videos", "DP"])          # 첫 줄 = 칸 이름
    for rank, (tok, c) in enumerate(freq.most_common(), start=1):              # most_common() = 빈도 높은 순으로 정렬
        form, tag = tok.rsplit("/", 1)                                         # "었/EP" → "었", "EP"
        sec_counts = [s[tok] for s in sections]                                # 8구획 각각에서의 빈도
        writer.writerow([
            rank, tok, form, tag, POS_GROUP.get(tag, "제외"), "Y" if tag in POS_GROUP else "N",
            c, round(c / n_tokens * 10000, 2),
            ";".join(str(x) for x in sec_counts), sum(1 for x in sec_counts if x),
            round(juilland_d(sec_counts), 3),
            sum(1 for vc in video_counters if vc[tok]), round(gries_dp(tok, c), 3),
        ])

# 화면에 최종 요약 출력
print(f"\n영상 {len(files)}개 / 토큰 {n_tokens:,} / 타입 {n_types:,}")
print(f"TTR {n_types / n_tokens * 100:.2f}% / STTR(1,000토큰) {sttr:.2f}%")
print("빈도표 →", FREQ_FILE)
