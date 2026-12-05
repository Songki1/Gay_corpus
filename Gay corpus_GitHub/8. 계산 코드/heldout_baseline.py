r"""
════════════════════════════════════════════════════════════════════════
 빼 둔 채널 기준선 — "남녀 바깥에 있다"는 결과가 측정 방법 때문인지 확인   (2026-11-14)
════════════════════════════════════════════════════════════════════════

■ 왜 하는가 (장르 교란 점검의 첫 단계)
  본 분석은 남녀 채널 6개를 모두 써서 핵심어를 고른 뒤, 게이 화자의 위치를 쟀다.
  그런데 핵심어를 고르는 데 "참여하지 않은" 자료는 누구든 기준점에서 벗어나 보이기 쉽다.
  (비유: 시험 문제를 낸 학생들은 자기 문제를 잘 맞히지만, 문제를 처음 보는 학생은 누구든 덜 맞힌다)
  그래서 게이 채널을 "P ≈ 1(남성과 같음)"과 비교하지 않고,
  똑같이 핵심어 선정에 참여하지 않은 "빼 둔 남성 채널·여성 채널"과 비교한다.

■ 이 코드가 하는 일
  ① 남성 채널 1개와 여성 채널 1개를 빼 둔다 → 3 × 3 = 9가지 조합 (접기 9개)
  ② 남은 남성 2채널 vs 여성 2채널로 핵심어를 다시 고른다
       unified_keywords.py 와 같은 규칙: 5품사, LL ≥ 3.84 (p < .05), 산포도 4조건, 같은 불용어
       ("채널 2개 이상" 조건은 남은 채널이 2개이므로 두 채널 모두에 나와야 통과)
  ③ 같은 핵심어 목록으로 다섯 대상을 잰다
       빼 둔 남성 채널 1개, 빼 둔 여성 채널 1개, 게이 채널 3개 (채널마다 따로)
  ④ 모든 대상과 기준(남은 남성·여성)을 같은 토큰 수로 맞춘다
       가장 작은 채널(휴게이소)의 토큰 수만큼 무작위로 남겨 거리를 재고, 여러 번(기본 200번) 평균
       (frequency_position_P.py 의 희박화와 같은 방식 — 크기가 작을수록 거리가 부풀려지는 것을 막음)
  ⑤ 대상 X 마다 두 지표
       P = d_XF ÷ (d_XF + d_XM)      0 = 여성과 같음, 1 = 남성과 같음, .5 = 양쪽에서 같은 거리
       O = (d_XF + d_XM) ÷ d_MF       1 = 남녀를 잇는 선 위(사이), 클수록 선에서 멀리 떨어짐(바깥)
       (Jensen–Shannon 거리는 삼각부등식을 만족하므로 O 는 항상 1 이상)
  ⑥ 재현 확인: 아무 채널도 빼지 않으면 본 분석과 같은 핵심어 수(남성 480, 여성 562)와
       같은 거리(d_GF .350, d_GM .321, d_MF .304, P .52)가 나오는지 확인한다
       → 이 코드가 본 분석과 같은 규칙으로 계산한다는 증거

■ 결과를 읽는 법
  - 빼 둔 남성 채널은 P > .5, 빼 둔 여성 채널은 P < .5 가 나와야 자(핵심어)가 제대로 작동하는 것
  - O 는 "1과 비교"하지 말고 "빼 둔 아이돌 채널의 O 와 비교"한다 (토큰 수를 줄이면 누구든 O 가 1보다 커짐)
  - 게이 채널의 O 가 빼 둔 아이돌 채널들의 O 보다 뚜렷이 크면
      → "남녀 바깥에 있다"는 결과는 측정 방법 때문에 생긴 것이 아니다
  - 비슷하면
      → "바깥 위치"는 핵심어 선정에 참여하지 않아서 생긴 것일 수 있다 (해석을 고쳐야 함)
  - 주의: 이 분석은 "측정 방법 때문인가"를 가린다. "커플 브이로그 대 아이돌"이라는 장르 차이 자체는
    이것만으로 없어지지 않는다 (빼 둔 채널도 아이돌 채널이기 때문).

■ 실행 방법 (.venv313 을 켠 상태로 "8. 계산 코드" 폴더에서)
     python heldout_baseline.py                ← 기본: p < .05, 희박화 200번
     python heldout_baseline.py --rare 20      ← 빨리 시험해 볼 때
     python heldout_baseline.py --p 001        ← p < .001 기준으로
  필요한 라이브러리: numpy, pandas, matplotlib, openpyxl (이미 설치되어 있음)
  같은 폴더의 unified_keywords.py(불용어·기준값)와 frequency_position_P.py(거리 계산)를 불러 쓴다.
  → 두 파일과 반드시 같은 폴더에 둘 것. 불용어를 고치면 이 분석에도 그대로 반영된다.
  실행 시간: 영상 파일 읽기 수십 초 + 계산 몇 분

■ 입력: 6. 형태소 분석/<채널 9개>/*_형태소.txt   (영상별 형태소 파일, 이미 있음)
■ 출력 (새 폴더 — 기존 파일은 건드리지 않음)
  9. 결과/통합/목록_p05/빼둔채널_기준선/
     빼둔채널_결과.xlsx  (시트: 요약_유형별 / 요약_채널별 / 접기별 / 핵심어 수 / 재현 확인 / 기호 설명)
     그림_빼둔채널.png   (가로 P, 세로 O)

■ 이 코드를 읽는 법
  - 대문자 이름 = 설정값.  맨 아래 ▶ 실행 부분에서만 쓴다.
  - 함수는 괄호로 받은 값(인자)만 쓴다. 각 함수 위에 [받는 값]이 어디서 왔는지 적었다.
════════════════════════════════════════════════════════════════════════
"""

# ════════════════════════════════════════════════════════════════════════
# 0️⃣ 라이브러리
# ════════════════════════════════════════════════════════════════════════
import os                                   # 경로 (기본)
import re                                   # 토큰 끝 "/품사" 찾기 (기본)
import sys                                  # 실행 옵션 (기본)
import math                                 # 로그, 올림 (기본)
from collections import Counter             # 단어 세기 (기본)
import numpy as np                          # 계산 (설치 필요)
import pandas as pd                         # 표 (설치 필요)
import matplotlib                           # 그림 (설치 필요)
matplotlib.use("Agg")                       # 창을 띄우지 않고 파일로만 저장
import matplotlib.pyplot as plt

# 같은 폴더의 기존 코드에서 "기준"을 그대로 가져온다 (따로 적으면 나중에 두 곳이 달라질 수 있으므로)
from unified_keywords import (TAGS,                 # 대상 품사 5개 {"NNG": "명사", ...}
                              LL_CUTS,              # {"05": (3.84, "p < .05"), ...}
                              STOPWORDS,            # 불용어 {범주: ["앨범/NNG", ...]}
                              MIN_RANGE, MAX_SECTION_SHARE, MIN_D, MIN_CHANNELS,   # 산포도 4조건
                              CHANNELS,             # {"male": [...], "female": [...], "gay": [...]}
                              CH_NAME,              # 채널 폴더 이름 → 표에 쓸 이름
                              find_base_folder)     # 'Gay corpus' 폴더 찾기
from frequency_position_P import (js_distance,      # Jensen–Shannon 거리 (밑 2, 0 ~ 1)
                                  set_korean_font)  # 그림의 한글 글꼴


# ════════════════════════════════════════════════════════════════════════
# 1️⃣ 설정값
# ════════════════════════════════════════════════════════════════════════
DEFAULT_P = "05"                             # 핵심어 유의수준 (본 분석과 같음)
DEFAULT_RARE = 200                           # 희박화 반복 수 (본 분석의 채널 거리와 같음)
SEED = 20261114                              # 난수 씨앗 (같은 결과를 다시 얻기 위해)
N_SECTIONS = 8                               # 산포도 구획 수 (merge_corpus.py 와 같음)
TAG_END = re.compile(r"/[A-Z][A-Z_]*$")      # 토큰 끝의 "/품사" 모양 (merge_corpus.py 와 같음)
OUT_SUBDIR = "빼둔채널_기준선"

# 본 분석(논문 표 3) 값 — 재현 확인에 쓴다
PAPER = {"K_male": 480, "K_female": 562, "d_GF": 0.350, "d_GM": 0.321, "d_MF": 0.304, "P": 0.52}

TYPE_HM, TYPE_HF, TYPE_G = "빼 둔 남성", "빼 둔 여성", "게이"
MARK = {TYPE_HM: ("s", "dimgray"), TYPE_HF: ("^", "white")}                    # 그림 기호·색
FONT_FALLBACK = ["Noto Sans CJK KR", "Noto Sans CJK JP"]               # Windows 글꼴이 없을 때 (한글 글자 포함)
MARK_GAY = {"mangwondaek": ("o", "black"), "hyugayso": ("D", "black"), "seoksiwon": ("P", "black")}


# ════════════════════════════════════════════════════════════════════════
# 2️⃣ 함수
# ════════════════════════════════════════════════════════════════════════

# ======================================================================
# read_options: 실행 옵션 읽기
#   [받는 값] argv ← sys.argv[1:] (터미널에 친 옵션)
#   [돌려주는 값] (p 기준 "05"/"01"/"001", 희박화 반복 수, 저장 여부)
# ======================================================================
def read_options(argv):
    def val(name, default, cast):
        return cast(argv[argv.index(name) + 1]) if name in argv else default
    p = val("--p", DEFAULT_P, str)
    if p not in LL_CUTS:
        raise SystemExit(f"--p 는 {list(LL_CUTS)} 가운데 하나여야 합니다.")
    return p, val("--rare", DEFAULT_RARE, int), "--no-save" not in argv


# ======================================================================
# read_tokens: 형태소 파일 하나 → 토큰 목록   (merge_corpus.py 의 read_tokens 와 똑같음)
#   [받는 값] path ← load_videos 가 찾은 파일 경로
#   [계산] 띄어쓰기로 자른 조각이 "/품사"로 끝나지 않으면 다음 조각과 이어 붙인다
#          (Kiwi 가 '케로로 중사/NNP' 처럼 띄어쓰기가 든 고유명사를 한 토큰으로 내놓기 때문)
# ======================================================================
def read_tokens(path):
    tokens = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            buf = []
            for piece in line.split():
                buf.append(piece)
                if TAG_END.search(piece):
                    tokens.append(" ".join(buf))
                    buf = []
    return tokens


# ======================================================================
# load_videos: 채널 9개의 영상별 토큰 읽기
#   [받는 값] base ← find_base_folder
#   [돌려주는 값] videos[채널] = [(업로드 날짜, 채널, 영상 ID, 토큰 목록), ...]
#                 (파일 이름 '날짜_영상ID_제목_형태소.txt' 에서 날짜와 ID 를 떼어 냄 — merge_corpus.py 와 같음)
# ======================================================================
def load_videos(base):
    videos = {}
    for g in ["male", "female", "gay"]:
        for ch in CHANNELS[g]:
            folder = os.path.join(base, "6. 형태소 분석", ch)
            names = sorted(n for n in os.listdir(folder) if n.endswith("_형태소.txt"))
            if not names:
                raise SystemExit(f"영상 형태소 파일이 없습니다: 6. 형태소 분석/{ch}")
            videos[ch] = []
            for name in names:
                date, rest = name.split("_", 1)
                videos[ch].append((date, ch, rest[:11], read_tokens(os.path.join(folder, name))))
    return videos


# ======================================================================
# juilland_d: Juilland's D = 1 − V ÷ √(n − 1)   (merge_corpus.py 와 똑같음)
#   [받는 값] counts ← 8구획 각각의 빈도 목록 (group_stats 가 만든 sections 에서)
# ======================================================================
def juilland_d(counts):
    n = len(counts)
    mean = sum(counts) / n
    if mean == 0:
        return 0.0
    sd = math.sqrt(sum((c - mean) ** 2 for c in counts) / n)
    return 1 - (sd / mean) / math.sqrt(n - 1)


# ======================================================================
# group_stats: 채널 몇 개를 합친 "집단 코퍼스"의 빈도와 산포도 재료
#   [받는 값] videos ← load_videos,  chans ← 합칠 채널 이름 목록 (예: ["bts", "seventeen"])
#   [계산] merge_corpus.py 와 같은 방식:
#          영상을 업로드 날짜순(같은 날이면 채널·ID 순)으로 한 줄로 세우고 → 같은 크기의 8구획으로 나눔
#   [돌려주는 값] {"freq": 단어별 빈도, "total": 전체 토큰 수, "sections": 구획 8개의 빈도,
#                  "ch_freq": 채널별 빈도, "chans": 채널 목록}
# ======================================================================
def group_stats(videos, chans):
    vids = sorted((v for ch in chans for v in videos[ch]), key=lambda v: (v[0], v[1], v[2]))
    all_tokens = [t for v in vids for t in v[3]]
    n = len(all_tokens)
    sec_size = math.ceil(n / N_SECTIONS)
    sections = [Counter(all_tokens[i * sec_size:(i + 1) * sec_size]) for i in range(N_SECTIONS)]
    ch_freq = {ch: Counter(t for v in videos[ch] for t in v[3]) for ch in chans}
    return {"freq": Counter(all_tokens), "total": n, "sections": sections, "ch_freq": ch_freq, "chans": chans}


# ======================================================================
# disp_ok: 한 단어가 집단 코퍼스 안에서 산포도 4조건을 모두 통과하는지
#   [받는 값] gs ← group_stats 결과,  tok ← "형태/품사"
#   [계산] Range ≥ MIN_RANGE (8구획 중 나온 구획 수),  한 구획 비중 < MAX_SECTION_SHARE,
#          Juilland D ≥ MIN_D (소수 셋째 자리로 반올림한 뒤 비교 — 빈도표 csv 에 저장된 값과 같게),
#          나온 채널 수 ≥ MIN_CHANNELS          (기준값 4개는 unified_keywords.py 에서 가져옴)
# ======================================================================
def disp_ok(gs, tok):
    secs = [s[tok] for s in gs["sections"]]
    share = max(secs) / sum(secs) if sum(secs) else 1.0
    n_range = sum(1 for x in secs if x)
    d = round(juilland_d(secs), 3)
    n_ch = sum(1 for ch in gs["chans"] if gs["ch_freq"][ch][tok])
    return n_range >= MIN_RANGE and share < MAX_SECTION_SHARE and d >= MIN_D and n_ch >= MIN_CHANNELS


# ======================================================================
# select_keywords: 남성 vs 여성 핵심어 고르기   (unified_keywords.py 의 compute_keyness + make_side_list 와 같은 규칙)
#   [받는 값] gsM, gsF ← group_stats (남성 쪽, 여성 쪽),  ll_cut ← LL_CUTS[p][0],
#             stop ← 불용어 집합 (▶ 실행에서 STOPWORDS 로 만듦)
#   [계산] a = 남성 빈도, b = 여성 빈도, c = 남성 전체 토큰, d = 여성 전체 토큰
#          E1 = c × (a + b) ÷ (c + d),  E2 = d × (a + b) ÷ (c + d)
#          LL = 2 × ( a × ln(a ÷ E1) + b × ln(b ÷ E2) )      (빈도 0 인 쪽의 항은 0)
#          1만 토큰당 빈도가 더 큰 쪽의 핵심어 후보 → LL ≥ ll_cut, 그쪽 집단 안 산포도 4조건, 불용어 아님
#   [돌려주는 값] (남성 핵심어 목록, 여성 핵심어 목록)   각각 LL 큰 순
# ======================================================================
def select_keywords(gsM, gsF, ll_cut, stop):
    c, d = gsM["total"], gsF["total"]
    picked = {"male": [], "female": []}
    for tok in set(gsM["freq"]) | set(gsF["freq"]):
        if tok.rsplit("/", 1)[-1] not in TAGS or tok in stop:
            continue
        a, b = gsM["freq"][tok], gsF["freq"][tok]
        e1, e2 = c * (a + b) / (c + d), d * (a + b) / (c + d)
        ll = 2 * ((a * math.log(a / e1) if a else 0) + (b * math.log(b / e2) if b else 0))
        if ll < ll_cut:
            continue
        side = "male" if a / c > b / d else "female"
        if disp_ok(gsM if side == "male" else gsF, tok):
            picked[side].append((-ll, tok))
    return [t for _, t in sorted(picked["male"])], [t for _, t in sorted(picked["female"])]


# ======================================================================
# to_vector: 빈도 사전 → 핵심어 순서대로 늘어놓은 횟수 벡터
#   [받는 값] counter ← 단어별 빈도 (Counter),  kw ← 핵심어 목록 (select_keywords 의 남성 + 여성)
# ======================================================================
def to_vector(counter, kw):
    return np.array([counter[t] for t in kw], dtype=np.int64)


# ======================================================================
# rarefy: 토큰 N 개 가운데 n 개만 무작위로(비복원) 남겼을 때의 핵심어 횟수
#   [받는 값] vec ← to_vector,  N ← 그 자료의 전체 토큰 수,  n ← 남길 토큰 수,  rng ← 난수 생성기
#   [계산] 핵심어 K개 + "핵심어가 아닌 토큰" 1칸으로 다변량 초기하분포에서 뽑음
#          (frequency_position_P.py 의 rarefied_matrices 와 같은 방식)
# ======================================================================
def rarefy(vec, N, n, rng):
    return rng.multivariate_hypergeometric(np.append(vec, N - vec.sum()), n)[:-1]


# ======================================================================
# run_fold: 접기 하나 — 남성 hm, 여성 hf 채널을 빼고 핵심어를 고른 뒤 다섯 대상을 잰다
#   [받는 값] hm, hf ← 빼 둘 채널 이름,  videos ← load_videos,
#             ch_count, ch_total ← 채널별 빈도와 토큰 수 (▶ 실행에서 만듦),
#             ll_cut, stop ← select_keywords 에 넘길 기준,  n ← 맞출 토큰 수,  rare ← 반복 수,  rng
#   [계산] 반복마다: 남은 남성(M)·남은 여성(F)·대상(X)을 모두 n 토큰으로 줄임
#          → d_XF, d_XM, d_MF → P = d_XF ÷ (d_XF + d_XM),  O = (d_XF + d_XM) ÷ d_MF
#   [돌려주는 값] (대상 5개의 결과 행 목록, 핵심어 수 정보 사전)
# ======================================================================
def run_fold(hm, hf, videos, ch_count, ch_total, ll_cut, stop, n, rare, rng):
    male_tr = [c for c in CHANNELS["male"] if c != hm]
    female_tr = [c for c in CHANNELS["female"] if c != hf]
    gsM, gsF = group_stats(videos, male_tr), group_stats(videos, female_tr)       # 함수 group_stats
    kw_m, kw_f = select_keywords(gsM, gsF, ll_cut, stop)                          # 함수 select_keywords
    kw = kw_m + kw_f
    refM, refF = to_vector(gsM["freq"], kw), to_vector(gsF["freq"], kw)          # 함수 to_vector
    targets = [(hm, TYPE_HM), (hf, TYPE_HF)] + [(g, TYPE_G) for g in CHANNELS["gay"]]
    tvec = {ch: to_vector(ch_count[ch], kw) for ch, _ in targets}

    rec = {ch: {"P": [], "O": [], "d_XF": [], "d_XM": [], "d_MF": []} for ch, _ in targets}
    for _ in range(rare):
        M = rarefy(refM, gsM["total"], n, rng)                                    # 함수 rarefy
        F = rarefy(refF, gsF["total"], n, rng)
        dMF = js_distance(M, F)                                                   # 함수 js_distance
        for ch, _ in targets:
            X = rarefy(tvec[ch], ch_total[ch], n, rng)
            dXF, dXM = js_distance(X, F), js_distance(X, M)
            for k, v in [("P", dXF / (dXF + dXM)), ("O", (dXF + dXM) / dMF),
                         ("d_XF", dXF), ("d_XM", dXM), ("d_MF", dMF)]:
                rec[ch][k].append(v)

    fold = f"{CH_NAME[hm]} + {CH_NAME[hf]}"
    rows = []
    for ch, typ in targets:
        r = {k: np.array(v) for k, v in rec[ch].items()}
        rows.append({"접기(빼 둔 채널)": fold, "대상 유형": typ, "대상 채널": CH_NAME[ch], "ch": ch,
                     "K": len(kw), "K_남성": len(kw_m), "K_여성": len(kw_f),
                     "P": r["P"].mean(), "P_low": np.percentile(r["P"], 2.5), "P_high": np.percentile(r["P"], 97.5),
                     "O": r["O"].mean(), "O_low": np.percentile(r["O"], 2.5), "O_high": np.percentile(r["O"], 97.5),
                     "d_XF": r["d_XF"].mean(), "d_XM": r["d_XM"].mean(), "d_MF": r["d_MF"].mean(),
                     "바깥(두 거리 모두 > d_MF)": "Y" if (r["d_XF"].mean() > r["d_MF"].mean()
                                                       and r["d_XM"].mean() > r["d_MF"].mean()) else "N"})
    info = {"접기(빼 둔 채널)": fold, "남은 남성 채널": ", ".join(CH_NAME[c] for c in male_tr),
            "남은 여성 채널": ", ".join(CH_NAME[c] for c in female_tr),
            "K_남성": len(kw_m), "K_여성": len(kw_f), "K": len(kw)}
    return rows, info


# ======================================================================
# reproduce_check: 아무 채널도 빼지 않았을 때 본 분석과 같은 값이 나오는지
#   [받는 값] videos ← load_videos,  ch_count ← 채널별 빈도,  ll_cut, stop
#   [계산] 남성 3채널 vs 여성 3채널로 핵심어 선정 → 게이 3채널 합으로 d_GF, d_GM, d_MF, P (토큰 수 맞추지 않음 — 본 분석과 같게)
#   [돌려주는 값] 표 (항목, 이 코드, 본 분석, 일치)
# ======================================================================
def reproduce_check(videos, ch_count, ll_cut, stop):
    gsM, gsF = group_stats(videos, CHANNELS["male"]), group_stats(videos, CHANNELS["female"])
    kw_m, kw_f = select_keywords(gsM, gsF, ll_cut, stop)
    kw = kw_m + kw_f
    M, F = to_vector(gsM["freq"], kw), to_vector(gsF["freq"], kw)
    G = sum(to_vector(ch_count[c], kw) for c in CHANNELS["gay"])
    dGF, dGM, dMF = js_distance(G, F), js_distance(G, M), js_distance(M, F)
    mine = {"K_male": len(kw_m), "K_female": len(kw_f), "d_GF": round(dGF, 3), "d_GM": round(dGM, 3),
            "d_MF": round(dMF, 3), "P": round(dGF / (dGF + dGM), 2)}
    return pd.DataFrame([{"항목": k, "이 코드": mine[k], "본 분석": PAPER[k],
                          "일치": "Y" if abs(mine[k] - PAPER[k]) < 1e-9 else "N"} for k in PAPER])


# ======================================================================
# summarize: 접기별 결과 → 요약 (대상 유형별 / 대상 채널별)
#   [받는 값] df ← run_fold 결과 행을 모두 모은 표,  by ← 묶을 열 이름 목록
#   [계산] 묶음마다 P·O 의 평균, 최솟값, 최댓값, "바깥" 판정 비율
# ======================================================================
def summarize(df, by):
    out = df.groupby(by, sort=False).agg(
        n=("P", "size"),
        P_평균=("P", "mean"), P_최소=("P", "min"), P_최대=("P", "max"),
        O_평균=("O", "mean"), O_최소=("O", "min"), O_최대=("O", "max"),
        바깥_비율=("바깥(두 거리 모두 > d_MF)", lambda s: (s == "Y").mean()))
    out = out.reset_index()
    out["_순서"] = out["대상 유형"].map({TYPE_HM: 0, TYPE_HF: 1, TYPE_G: 2})     # 남 → 여 → 게이 순으로 보이게
    return out.sort_values("_순서", kind="mergesort").drop(columns="_순서").round(3)


# ======================================================================
# draw_plot: 가로 P, 세로 O 그림 (점 하나 = 접기 하나의 대상 하나)
#   [받는 값] df ← 접기별 결과 표,  n ← 맞춘 토큰 수,  path ← 저장 경로
# ======================================================================
def draw_plot(df, n, path):
    fig, ax = plt.subplots(figsize=(6.5, 4.6), dpi=300)
    for typ in [TYPE_HM, TYPE_HF]:
        sub = df[df["대상 유형"] == typ]
        mk, col = MARK[typ]
        ax.scatter(sub["P"], sub["O"], marker=mk, s=55, color=col, edgecolor="black", label=f"{typ} 채널", zorder=3)
    for ch in CHANNELS["gay"]:
        sub = df[df["ch"] == ch]
        mk, col = MARK_GAY[ch]
        ax.scatter(sub["P"], sub["O"], marker=mk, s=45, color=col, edgecolor="black",
                   label=f"게이: {CH_NAME[ch]}", zorder=3)
    ax.axvline(0.5, color="gray", ls="--", lw=0.8)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0\n여성", ".25", ".50", ".75", "1\n남성"])
    ax.set_xlabel("상대 위치 P")
    ax.set_ylabel("바깥 정도 O = (d_XF + d_XM) ÷ d_MF")
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.text(0.0, -0.22, f"점 하나 = 접기 하나(남성·여성 채널 1개씩 뺌)의 대상 하나. 모든 자료를 {n:,} 토큰으로 맞춤.",
            transform=ax.transAxes, fontsize=8, color="dimgray")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ════════════════════════════════════════════════════════════════════════
# ▶ 실행 / Print
# ════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    p_key, rare, save = read_options(sys.argv[1:])                          # 함수 read_options
    ll_cut, p_label = LL_CUTS[p_key]
    base = find_base_folder(__file__)                                       # 함수 find_base_folder
    stop = {w for words in STOPWORDS.values() for w in words}               # 불용어 집합
    rng = np.random.default_rng(SEED)

    print("영상 파일 읽는 중 …")
    videos = load_videos(base)                                              # 함수 load_videos
    ch_count = {ch: Counter(t for v in vs for t in v[3]) for ch, vs in videos.items()}   # 채널별 빈도
    ch_total = {ch: sum(c.values()) for ch, c in ch_count.items()}                     # 채널별 토큰 수
    n = min(ch_total.values())                                              # 맞출 토큰 수 = 가장 작은 채널

    # ⑥ 재현 확인
    check = reproduce_check(videos, ch_count, ll_cut, stop)                 # 함수 reproduce_check

    # ① ~ ⑤ 접기 9개
    rows, infos = [], []
    for hm in CHANNELS["male"]:
        for hf in CHANNELS["female"]:
            print(f"  접기: {CH_NAME[hm]} + {CH_NAME[hf]} 빼고 계산 …")
            r, info = run_fold(hm, hf, videos, ch_count, ch_total, ll_cut, stop, n, rare, rng)   # 함수 run_fold
            rows += r
            infos.append(info)
    df = pd.DataFrame(rows)
    by_type = summarize(df, ["대상 유형"])                                   # 함수 summarize
    by_channel = summarize(df, ["대상 유형", "대상 채널"])
    kinfo = pd.DataFrame(infos)

    # 화면 출력
    print("=" * 78)
    print(f"기준: {p_label} | 접기 9개 | 희박화 {rare}번 (모든 자료 {n:,} 토큰) | 씨앗 {SEED}")
    print("-" * 78)
    print("[재현 확인] 아무 채널도 빼지 않았을 때 — 본 분석과 같아야 함")
    print(check.to_string(index=False))
    print("-" * 78)
    print("[접기별 핵심어 수]")
    print(kinfo[["접기(빼 둔 채널)", "K_남성", "K_여성", "K"]].to_string(index=False))
    print("-" * 78)
    print("[요약: 대상 유형별]  P: 0 = 여성, 1 = 남성 | O: 클수록 남녀를 잇는 선에서 멀리 떨어짐")
    print(by_type.to_string(index=False))
    print("-" * 78)
    print("[요약: 대상 채널별]")
    print(by_channel.to_string(index=False))
    idol_O_max = df.loc[df["대상 유형"] != TYPE_G, "O"].max()
    gay_O = df.loc[df["대상 유형"] == TYPE_G, "O"]
    print("-" * 78)
    print(f"빼 둔 아이돌 채널 O 의 최댓값: {idol_O_max:.3f}")
    print(f"게이 채널 O 가 그보다 큰 경우: {(gay_O > idol_O_max).sum()} / {len(gay_O)}")
    print("=" * 78)

    # 저장
    if save:
        out = os.path.join(base, "9. 결과", "통합", f"목록_p{p_key}", OUT_SUBDIR)
        os.makedirs(out, exist_ok=True)
        sym = pd.DataFrame([
            ("접기", "남성 채널 1개 + 여성 채널 1개를 빼 둔 조합 (3 × 3 = 9가지)"),
            ("핵심어", f"남은 남성 2채널 vs 여성 2채널, {p_label} (LL ≥ {ll_cut}) + 산포도 4조건 + 불용어 제외 "
                      f"(unified_keywords.py 와 같은 규칙; 채널 조건은 남은 2채널 모두에 출현)"),
            ("대상 X", "빼 둔 남성 채널, 빼 둔 여성 채널, 게이 채널 3개 (채널마다 따로)"),
            ("d_XF, d_XM, d_MF", "Jensen–Shannon 거리 (밑 2, 0 ~ 1). F, M = 남은 여성·남성 채널을 합친 것"),
            ("P", "d_XF ÷ (d_XF + d_XM). 0 = 여성과 같음, 1 = 남성과 같음, .5 = 양쪽에서 같은 거리"),
            ("O", "(d_XF + d_XM) ÷ d_MF. 1 = 남녀를 잇는 선 위, 클수록 바깥. 1과 비교하지 말고 빼 둔 아이돌 채널과 비교"),
            ("희박화", f"X, M, F 를 모두 {n:,} 토큰(가장 작은 채널)으로 무작위 축소, {rare}번 평균"),
            ("P_low, P_high, O_low, O_high", "희박화 반복의 2.5%, 97.5% 백분위수 (표본 축소에 따른 흔들림)"),
            ("바깥", "평균 d_XF 와 평균 d_XM 이 모두 평균 d_MF 보다 큰가 (논문의 판정 방식)"),
            ("씨앗", str(SEED)),
        ], columns=["기호", "뜻"])
        with pd.ExcelWriter(os.path.join(out, "빼둔채널_결과.xlsx"), engine="openpyxl") as w:
            by_type.to_excel(w, sheet_name="요약_유형별", index=False)
            by_channel.to_excel(w, sheet_name="요약_채널별", index=False)
            df.drop(columns=["ch"]).round(3).to_excel(w, sheet_name="접기별", index=False)
            kinfo.to_excel(w, sheet_name="핵심어 수", index=False)
            check.to_excel(w, sheet_name="재현 확인", index=False)
            sym.to_excel(w, sheet_name="기호 설명", index=False)
        set_korean_font()                                                   # 함수 set_korean_font
        if plt.rcParams["font.family"] == ["sans-serif"]:                  # 한글 글꼴을 못 찾았으면 (Linux 환경 등)
            from matplotlib import font_manager
            have = {f.name for f in font_manager.fontManager.ttflist}
            plt.rcParams["font.family"] = next((f for f in FONT_FALLBACK if f in have), "sans-serif")
        draw_plot(df, n, os.path.join(out, "그림_빼둔채널.png"))            # 함수 draw_plot
        print("저장:", out)
