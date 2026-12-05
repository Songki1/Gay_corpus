import os
import csv
import math
from collections import Counter
from kiwipiepy import Kiwi

# ═════════════════════════════════════════════
# 1️⃣ 설정
# ═════════════════════════════════════════════
CHANNEL = "hyugayso"

# 폴더 위치 (절대경로: 코드 파일을 어디에 두든 같은 폴더를 찾음)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 이 코드가 있는 폴더(6. 형태소 분석)의 한 단계 위 = Gay corpus(2)
CLEAN_ROOT = os.path.join(BASE_DIR, "5.1. texts_clean")     # 정제본이 채널별 폴더로 들어 있는 곳
MORPH_ROOT = os.path.join(BASE_DIR, "6. 형태소 분석")         # 형태소 분석 결과를 저장할 곳

IN_DIR = os.path.join(CLEAN_ROOT, CHANNEL)                  # 정제본 (_정제.txt)
OUT_DIR = os.path.join(MORPH_ROOT, CHANNEL)                 # 형태소 분석 결과 (영상별)
FREQ_FILE = os.path.join(MORPH_ROOT, f"{CHANNEL}_freq.csv")  # 빈도표

if not os.path.isdir(IN_DIR):
    raise SystemExit(f"입력 폴더를 찾을 수 없습니다: {IN_DIR}")
os.makedirs(OUT_DIR, exist_ok=True)

N_SECTIONS = 8          # 전지은(2011)과 같은 8구획

# 사용자 사전: 분석기가 잘못 쪼개거나 품사를 틀리는 말 (형태, 품사, 점수)
# ① 모든 채널 공통
COMMON_USER_WORDS = [
    ("허", "IC", 5),       # 감탄사 "허~"를 고유명사로 오분석하던 것 수정
    ("오와", "IC", 5),     # 감탄사 "오와!"를 고유명사로 오분석하던 것 수정
    ("흫", "IC", 5),       # 웃음소리를 고유명사로 오분석하던 것 수정 (휴게이소에서 발견)
    ("핳", "IC", 5),
    ("아핳", "IC", 5),
]
# ② 채널별 (화자 이름·반려동물·채널 고유 호칭)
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
}
if CHANNEL not in CHANNEL_USER_WORDS:
    raise SystemExit(f"'{CHANNEL}' 채널의 사용자 사전이 없습니다. CHANNEL_USER_WORDS에 먼저 추가하세요.")
USER_WORDS = COMMON_USER_WORDS + CHANNEL_USER_WORDS[CHANNEL]

# 전지은(2014) <표 2> 품사 분류: Kiwi 태그 → 분석 범주 (여기 없는 태그는 핵심어 해석에서 제외)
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

# 빈도에서 뺄 품사: 문장부호·기호·숫자·받침 표기·웹 요소
EXCLUDE_TAGS = {"SF", "SP", "SS", "SSO", "SSC", "SE", "SO", "SW", "SN", "SB", "Z_CODA"}
EXCLUDE_PREFIX = ("W_",)   # W_URL, W_EMOJI, W_HASHTAG 등


# ═════════════════════════════════════════════
# 2️⃣ 형태소 분석
# ═════════════════════════════════════════════
kiwi = Kiwi()
for form, tag, score in USER_WORDS:
    kiwi.add_user_word(form, tag, score)


def analyze(line):
    """한 줄 → ['어머/IC', '언니/NNG', ...]"""
    tokens = []
    for t in kiwi.tokenize(line):
        tag = t.tag.split("-")[0]                    # 불규칙 표시 제거: 그렇/VA-I → 그렇/VA
        if tag in EXCLUDE_TAGS or tag.startswith(EXCLUDE_PREFIX):
            continue
        tokens.append(f"{t.form}/{tag}")
    return tokens


files = sorted(f for f in os.listdir(IN_DIR) if f.endswith(".txt"))   # 날짜순
video_tokens = []                                                       # [(영상ID, [토큰...]), ...]

for i, file_name in enumerate(files, start=1):
    video_id = file_name.split("_", 1)[1][:11]
    with open(os.path.join(IN_DIR, file_name), encoding="utf-8") as f:
        lines = f.read().splitlines()

    analyzed = [analyze(line) for line in lines]
    flat = [tok for line in analyzed for tok in line]
    video_tokens.append((video_id, flat))

    out_name = file_name.replace("_정제.txt", "_형태소.txt")
    with open(os.path.join(OUT_DIR, out_name), "w", encoding="utf-8") as f:   # 한 줄 = 한 자막 줄
        f.write("\n".join(" ".join(line) for line in analyzed))
    print(f"  {i}/{len(files)} {video_id}: {len(flat)} 토큰")


# ═════════════════════════════════════════════
# 3️⃣ 기본 통계: 토큰·타입·TTR·STTR
# ═════════════════════════════════════════════
all_tokens = [tok for _, toks in video_tokens for tok in toks]
freq = Counter(all_tokens)
n_tokens, n_types = len(all_tokens), len(freq)

chunk = 1000          # STTR: 1,000토큰마다 TTR을 구해 평균 (WordSmith 방식)
ttrs = [len(set(all_tokens[i:i + chunk])) / chunk * 100
        for i in range(0, n_tokens - chunk + 1, chunk)]
sttr = sum(ttrs) / len(ttrs) if ttrs else float("nan")


# ═════════════════════════════════════════════
# 4️⃣ 8구획 산포도: Range, Juilland's D  (+ 영상 단위 DP)
# ═════════════════════════════════════════════
sec_size = math.ceil(n_tokens / N_SECTIONS)
sections = [Counter(all_tokens[i * sec_size:(i + 1) * sec_size]) for i in range(N_SECTIONS)]


def juilland_d(counts):
    n = len(counts)
    mean = sum(counts) / n
    if mean == 0:
        return 0.0
    sd = math.sqrt(sum((c - mean) ** 2 for c in counts) / n)      # 모표준편차 (구획 빈도 0 포함)
    return 1 - (sd / mean) / math.sqrt(n - 1)


video_counters = [Counter(toks) for _, toks in video_tokens]
video_sizes = [len(toks) for _, toks in video_tokens]


def gries_dp(token, total):
    """영상 크기 차이를 반영한 산포도 (0 = 고르게, 1 = 한곳에 몰림)"""
    return 0.5 * sum(abs(vc[token] / total - size / n_tokens)
                     for vc, size in zip(video_counters, video_sizes))


# ═════════════════════════════════════════════
# 5️⃣ 빈도표 저장
# ═════════════════════════════════════════════
with open(FREQ_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["rank", "token", "form", "tag", "pos_group", "analyze", "freq", "per_10k",
                     "sections", "range8", "juilland_D", "videos", "DP"])
    for rank, (tok, c) in enumerate(freq.most_common(), start=1):
        form, tag = tok.rsplit("/", 1)
        sec_counts = [s[tok] for s in sections]
        writer.writerow([
            rank, tok, form, tag, POS_GROUP.get(tag, "제외"), "Y" if tag in POS_GROUP else "N",
            c, round(c / n_tokens * 10000, 2),
            ";".join(str(x) for x in sec_counts), sum(1 for x in sec_counts if x),
            round(juilland_d(sec_counts), 3),
            sum(1 for vc in video_counters if vc[tok]), round(gries_dp(tok, c), 3),
        ])

print(f"\n영상 {len(files)}개 / 토큰 {n_tokens:,} / 타입 {n_types:,}")
print(f"TTR {n_types / n_tokens * 100:.2f}% / STTR(1,000토큰) {sttr:.2f}%")
print("빈도표 →", FREQ_FILE)
