r"""
════════════════════════════════════════════════════════════════════════
 빈도로 잰 상대 위치 P — 게이 화자는 남녀 사이 어디에 있는가   (2026-11-09)
════════════════════════════════════════════════════════════════════════

■ 이 코드가 하는 일
  unified_keywords.py 가 만든 남성·여성 핵심어(내용어 5품사, 불용어 제외)를 합친 목록으로
  "어떤 핵심어를 얼마나 고르는가"라는 분포를 만들고, 분포 사이 거리로 위치를 잰다.

  [집단 수준]
  ① 집단 분포 : 집단마다 핵심어 K개 각각의 사용 횟수 → 합이 1이 되게 나눔
  ② 거리 d    : Jensen–Shannon 거리 (밑 2, 0 ~ 1. 0 = 분포가 똑같음)
                d_GF = 게이–여성, d_GM = 게이–남성, d_MF = 남성–여성
  ③ 위치 P    : P = d_GF ÷ (d_GF + d_GM)    항상 0 ~ 1
                0 = 여성과 같음, 1 = 남성과 같음, .5 = 양쪽에서 같은 거리
  ④ 신뢰구간  : 채널 안에서 영상을 다시 뽑는 부트스트랩 (기본 1만 번) → P 의 95% 구간

  [채널 수준] — "P = .5"가 '가운데'인지 '흩어져 있는 것'인지 구별하기 위해
  ⑤ 채널 9개끼리의 거리표 (9 × 9)
       채널마다 토큰 수가 달라서(휴게이소 약 2.7만 ~ IVE 약 25만) 작은 채널일수록 거리가 커 보인다.
       → 모든 채널을 가장 작은 채널의 토큰 수만큼 무작위로 덜어 낸 뒤 거리를 재고,
         이것을 여러 번(기본 200번) 되풀이해 평균한다 (희박화, rarefaction).
  ⑥ 집단 안 / 집단 사이 평균 거리, 채널 수준 P
  ⑦ 뭉침 검정 : "이 집단의 채널 3개가, 아무 채널 3개를 묶었을 때보다 더 뭉쳐 있는가?"
       통계량 = (그 집단과 다른 채널 사이 평균 거리) − (그 집단 안 평균 거리)
       9개 중 3개를 고르는 84가지 경우를 모두 계산해 비교 (정확 순열 검정, 가장 작은 p = 1/84 ≈ .012)
  ⑧ 품사별   : ① ~ ⑦ 을 품사(명사·동사·형용사·부사·감탄사)마다 따로 — 해석용 열
  ⑨ 그림 2개 : 채널 지도(거리표를 2차원에 펼친 그림, 고전 다차원척도법 MDS)
               품사별 P 점-구간 그림 (APA 형식: 흑백, 제목은 캡션으로)

■ 실행 방법 (.venv313 을 켠 상태로 "8. 계산 코드" 폴더에서)
     python frequency_position_P.py                        ← 기본: 목록_p05, 부트스트랩 1만 번, 희박화 200번
     python frequency_position_P.py --reps 1000 --rare 50  ← 빨리 시험해 볼 때
     python frequency_position_P.py --list-dir 목록_p001    ← 다른 목록 폴더
  필요한 라이브러리: numpy, pandas, matplotlib, openpyxl
     (없으면  python -m pip install numpy pandas matplotlib openpyxl)
  실행 시간: 영상 파일 읽기 수십 초 + 계산 1 ~ 3분 (컴퓨터에 따라 다름)

■ 입력
  9. 결과/통합/목록_p05/남성_핵심어.csv, 여성_핵심어.csv     ← unified_keywords.py 결과
  6. 형태소 분석/<채널 9개>/*_형태소.txt                      ← 영상별 형태소 파일

■ 출력 (9. 결과/통합/목록_p05/빈도_P/)
  빈도_P_결과.xlsx  (시트: 요약 / 채널 거리 / 채널 거리_품사별 / 영상 수 / 기호 설명)
  그림_채널지도.png, 그림_P_품사별.png

■ 이 코드를 읽는 법
  - 대문자 이름 = 설정값.  맨 아래 ▶ 실행 부분에서만 쓴다.
  - 함수는 괄호로 받은 값(인자)만 쓴다. 각 함수 위에 [받는 값]이 어디서 왔는지 적었다.
════════════════════════════════════════════════════════════════════════
"""

# ════════════════════════════════════════════════════════════════════════
# 0️⃣ 라이브러리
# ════════════════════════════════════════════════════════════════════════
import os                                  # 경로 (기본)
import sys                                 # 실행 옵션 (기본)
import glob                                # 영상 파일 찾기 (기본)
import itertools                           # 채널 3개 고르는 경우 만들기 (기본)
import numpy as np                         # 계산 (설치 필요)
import pandas as pd                        # 표 (설치 필요)
import matplotlib                          # 그림 (설치 필요)
matplotlib.use("Agg")                      # 창을 띄우지 않고 파일로만 저장
import matplotlib.pyplot as plt
from matplotlib import font_manager


# ════════════════════════════════════════════════════════════════════════
# 1️⃣ 설정값
# ════════════════════════════════════════════════════════════════════════
DEFAULT_LIST_DIR = "목록_p05"
DEFAULT_REPS = 10000                        # 부트스트랩 반복 수
DEFAULT_RARE = 200                          # 희박화 반복 수
SEED = 20261109                             # 난수 씨앗 (같은 결과를 다시 얻기 위해)
CHUNK = 500                                 # 부트스트랩을 한 번에 계산할 묶음 크기 (메모리 절약)
GROUPS = ["gay", "male", "female"]
G_KOR = {"gay": "게이", "male": "남성", "female": "여성"}
CHANNELS = {"gay": ["mangwondaek", "hyugayso", "seoksiwon"],
            "male": ["bts", "seventeen", "boynextdoor"],
            "female": ["ive", "illit", "lesserafim"]}
CH_NAME = {"bts": "BTS", "seventeen": "SEVENTEEN", "boynextdoor": "BOYNEXTDOOR",
           "ive": "IVE", "illit": "ILLIT", "lesserafim": "LE SSERAFIM",
           "mangwondaek": "망원댁", "hyugayso": "휴게이소", "seoksiwon": "석시원"}
POS_ORDER = ["전체", "명사", "동사", "형용사", "부사", "감탄사"]
MARKER = {"gay": ("o", "black"), "male": ("s", "dimgray"), "female": ("^", "white")}   # 그림 기호·색
FONT_CANDIDATES = ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans KR"]


# ════════════════════════════════════════════════════════════════════════
# 2️⃣ 함수
# ════════════════════════════════════════════════════════════════════════

# ======================================================================
# read_options: 실행 옵션 읽기
#   [받는 값] argv ← sys.argv[1:]
#   [돌려주는 값] (목록 폴더 이름, 부트스트랩 수, 희박화 수, 저장 여부)
# ======================================================================
def read_options(argv):
    def val(name, default, cast):
        return cast(argv[argv.index(name) + 1]) if name in argv else default
    return (val("--list-dir", DEFAULT_LIST_DIR, str), val("--reps", DEFAULT_REPS, int),
            val("--rare", DEFAULT_RARE, int), "--no-save" not in argv)


# ======================================================================
# find_base_folder: 'Gay corpus' 폴더 찾기 ("6. 형태소 분석" 이 있는 곳)
#   [받는 값] script_path ← __file__
# ======================================================================
def find_base_folder(script_path):
    here = os.path.dirname(os.path.abspath(script_path))
    for cand in [os.path.dirname(here), here, os.getcwd()]:
        if os.path.isdir(os.path.join(cand, "6. 형태소 분석")):
            return cand
    raise FileNotFoundError("'6. 형태소 분석' 폴더가 있는 'Gay corpus' 폴더를 찾지 못했습니다.")


# ======================================================================
# load_keywords: 남성·여성 핵심어를 합친 목록
#   [받는 값] list_path ← base/9. 결과/통합/<목록 폴더>
#   [돌려주는 값] 표 (token, word, pos, side) — 행 순서가 곧 분포 벡터의 칸 순서
# ======================================================================
def load_keywords(list_path):
    parts = []
    for fname, side in [("남성_핵심어.csv", "남성"), ("여성_핵심어.csv", "여성")]:
        p = os.path.join(list_path, fname)
        if not os.path.exists(p):
            raise SystemExit(f"목록 파일이 없습니다: {p}\n먼저 unified_keywords.py 를 실행하세요.")
        t = pd.read_csv(p, encoding="utf-8-sig")[["token", "word", "pos"]] 
        """CSV 파일을 pandas 데이터프레임으로 불러옵니다.
        파일에 다른 열이 있더라도 "token", "word", "pos" 세 열만 선택"""
        t["side"] = side #t["side"] = side를 실행하여 남성 핵심어인지 여성 핵심어인지 표시하는 열을 추가
        parts.append(t) 
    return pd.concat(parts, ignore_index=True) #리스트에 들어 있는 두 데이터프레임을 세로로 이어 붙입니다.


# ======================================================================
# count_videos: 영상마다 핵심어 K개의 사용 횟수 세기
#   [받는 값] base ← find_base_folder,  keywords ← load_keywords
#   [돌려주는 값] data[g] = {"X": 영상 × K 횟수 행렬, "ch": 영상마다 채널 이름, "tokens": 영상마다 전체 토큰 수}
# ======================================================================
def count_videos(base, keywords):
    col = {tok: j for j, tok in enumerate(keywords["token"])}          # token → 칸 번호
    data = {}
    for g in GROUPS:
        rows, chs, toks = [], [], []
        for ch in CHANNELS[g]:
            files = sorted(glob.glob(os.path.join(base, "6. 형태소 분석", ch, "*_형태소.txt")))
            if not files:
                raise SystemExit(f"영상 형태소 파일이 없습니다: 6. 형태소 분석/{ch}")
            for fn in files:
                v = np.zeros(len(col), dtype=np.int64)
                n = 0
                with open(fn, encoding="utf-8") as f:
                    for tok in f.read().split():
                        if "/" not in tok:
                            continue
                        n += 1
                        j = col.get(tok)
                        if j is not None:
                            v[j] += 1
                rows.append(v)
                chs.append(ch)
                toks.append(n)
        data[g] = {"X": np.vstack(rows), "ch": np.array(chs), "tokens": np.array(toks)}
    return data


# ======================================================================
# js_distance: Jensen–Shannon 거리 (밑 2 → 0 ~ 1)
#   [받는 값] A, B ← 횟수 벡터(1차원) 또는 행렬(반복 × K). 합이 1이 되게 여기서 나눈다.
#   [계산] p = A ÷ 합,  q = B ÷ 합,  m = (p + q) ÷ 2
#          JS = √( ½·Σ p·log2(p/m) + ½·Σ q·log2(q/m) )      (0·log 0 = 0)
# ======================================================================
def js_distance(A, B):
    A = np.atleast_2d(A).astype(float)
    B = np.atleast_2d(B).astype(float)
    p = A / A.sum(axis=1, keepdims=True)
    q = B / B.sum(axis=1, keepdims=True)
    m = (p + q) / 2
    with np.errstate(divide="ignore", invalid="ignore"):
        kp = np.where(p > 0, p * np.log2(p / m), 0.0).sum(axis=1)
        kq = np.where(q > 0, q * np.log2(q / m), 0.0).sum(axis=1)
    d = np.sqrt(np.clip(0.5 * kp + 0.5 * kq, 0, None))
    return d if d.size > 1 else float(d[0])


# ======================================================================
# position: 세 집단 횟수 → d_GF, d_GM, d_MF, P
#   [받는 값] G, M, F ← 횟수 벡터 또는 (반복 × K) 행렬,  cols ← 쓸 칸(품사별 계산용)
# ======================================================================
def position(G, M, F, cols):
    G, M, F = G[..., cols], M[..., cols], F[..., cols]
    dGF, dGM, dMF = js_distance(G, F), js_distance(G, M), js_distance(M, F)
    return {"d_GF": dGF, "d_GM": dGM, "d_MF": dMF, "P": dGF / (dGF + dGM)}


# ======================================================================
# boot_weights: 채널 안에서 영상을 다시 뽑는 가중치 (반복 × 영상)
#   [받는 값] ch ← data[g]["ch"],  n_rep ← 이번 묶음 반복 수,  rng ← 난수 생성기
#   [계산] 채널마다 영상 n개 중에서 n개를 복원추출 → 영상이 몇 번 뽑혔는지가 가중치
# ======================================================================
def boot_weights(ch, n_rep, rng):
    W = np.zeros((n_rep, len(ch)))
    for c in np.unique(ch):
        idx = np.where(ch == c)[0]
        W[:, idx] = rng.multinomial(len(idx), np.full(len(idx), 1 / len(idx)), size=n_rep)
    return W


# ======================================================================
# bootstrap_P: 품사마다 P 의 부트스트랩 분포
#   [받는 값] data ← count_videos,  pos_cols ← {품사: 칸 번호},  reps, rng
#   [돌려주는 값] {품사: 길이 reps 의 P 배열}
# ======================================================================
def bootstrap_P(data, pos_cols, reps, rng):
    out = {p: [] for p in pos_cols}
    for start in range(0, reps, CHUNK):
        n = min(CHUNK, reps - start)
        S = {g: boot_weights(data[g]["ch"], n, rng) @ data[g]["X"] for g in GROUPS}   # 반복 × K
        for p, cols in pos_cols.items():
            out[p].append(np.atleast_1d(position(S["gay"], S["male"], S["female"], cols)["P"]))
    return {p: np.concatenate(v) for p, v in out.items()}


# ======================================================================
# channel_sums: 채널마다 핵심어 횟수 합과 전체 토큰 수
#   [받는 값] data ← count_videos
#   [돌려주는 값] (채널 이름 9개 순서, {채널: 횟수 벡터}, {채널: 전체 토큰 수}, {채널: 집단})
# ======================================================================
def channel_sums(data):
    names, S, N, grp = [], {}, {}, {}
    for g in GROUPS:
        for c in CHANNELS[g]:
            mask = data[g]["ch"] == c
            names.append(c)
            S[c] = data[g]["X"][mask].sum(0)
            N[c] = int(data[g]["tokens"][mask].sum())
            grp[c] = g
    return names, S, N, grp


# ======================================================================
# rarefied_matrices: 토큰 수를 맞춘 채널 거리표 (품사마다 9 × 9)
#   [받는 값] names, S, N ← channel_sums,  pos_cols,  rare ← 희박화 반복 수,  rng
#   [계산] 채널마다 토큰 N 개 가운데 n_min 개(가장 작은 채널 크기)를 비복원으로 뽑는다고 보고
#          핵심어 횟수를 다변량 초기하분포로 뽑음 → 거리 계산 → rare 번 평균
#   [돌려주는 값] ({품사: 9 × 9 배열}, n_min)
# ======================================================================
def rarefied_matrices(names, S, N, pos_cols, rare, rng):
    n_min = min(N.values())
    acc = {p: np.zeros((len(names), len(names))) for p in pos_cols}
    for _ in range(rare):
        sub = {c: rng.multivariate_hypergeometric(np.append(S[c], N[c] - S[c].sum()), n_min)[:-1]
               for c in names}                                     # 마지막 칸 = 핵심어가 아닌 토큰
        for p, cols in pos_cols.items():
            for i, j in itertools.combinations(range(len(names)), 2):
                d = js_distance(sub[names[i]][cols], sub[names[j]][cols])
                acc[p][i, j] += d
                acc[p][j, i] += d
    return {p: a / rare for p, a in acc.items()}, n_min


# ======================================================================
# group_means: 거리표 → 집단 안 / 집단 사이 평균 거리, 채널 수준 P
#   [받는 값] D ← 9 × 9 거리표,  names, grp ← channel_sums
# ======================================================================
def group_means(D, names, grp):
    pairs = {}
    for i, j in itertools.combinations(range(len(names)), 2):
        key = tuple(sorted([grp[names[i]], grp[names[j]]]))
        pairs.setdefault(key, []).append(D[i, j])
    m = {k: float(np.mean(v)) for k, v in pairs.items()}
    r = {"안_게이": m[("gay", "gay")], "안_남성": m[("male", "male")], "안_여성": m[("female", "female")],
         "사이_게이여성": m[("female", "gay")], "사이_게이남성": m[("gay", "male")], "사이_남성여성": m[("female", "male")]}
    r["P_채널"] = r["사이_게이여성"] / (r["사이_게이여성"] + r["사이_게이남성"])
    return r


# ======================================================================
# cohesion_test: 뭉침 검정 (정확 순열 검정)
#   [받는 값] D ← 9 × 9 거리표,  names, grp ← channel_sums,  g ← 검정할 집단
#   [계산] stat(묶음) = (묶음 채널과 나머지 채널 사이 평균 거리) − (묶음 안 평균 거리)
#          실제 집단의 stat 를, 9개 중 3개를 고르는 84가지 묶음의 stat 와 비교
#          p = (stat ≥ 실제 stat 인 묶음 수) ÷ 84      (실제 묶음 자신도 포함)
#   [돌려주는 값] (실제 stat, p)
# ======================================================================
def cohesion_test(D, names, grp, g):
    idx_all = range(len(names))

    def stat(group_idx):
        inside = [D[i, j] for i, j in itertools.combinations(group_idx, 2)]
        outside = [D[i, j] for i in group_idx for j in idx_all if j not in group_idx]
        return np.mean(outside) - np.mean(inside)

    real = tuple(i for i, c in enumerate(names) if grp[c] == g)
    obs = stat(real)
    null = [stat(comb) for comb in itertools.combinations(idx_all, 3)]
    return float(obs), sum(s >= obs - 1e-12 for s in null) / len(null)


# ======================================================================
# classical_mds: 거리표를 2차원 좌표로 펼치기 (고전 다차원척도법)
#   [받는 값] D ← 9 × 9 거리표
#   [계산] B = −½ · J · D² · J  (J = 가운데 맞춤 행렬) → 고유값 큰 2개의 고유벡터 × √고유값
#   [돌려주는 값] (9 × 2 좌표, 두 축이 설명하는 비율)
# ======================================================================
def classical_mds(D):
    n = len(D)
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * J @ (D ** 2) @ J
    vals, vecs = np.linalg.eigh(B)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    xy = vecs[:, :2] * np.sqrt(np.clip(vals[:2], 0, None))
    explained = vals[:2].clip(0).sum() / vals.clip(0).sum()
    return xy, float(explained)


# ======================================================================
# set_korean_font: 그림에 한글이 나오게 글꼴 고르기 (없으면 기본 글꼴)
# ======================================================================
def set_korean_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in FONT_CANDIDATES:
        if name in have:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


# ======================================================================
# draw_map: 채널 지도 (MDS 2차원) — 가까운 점 = 핵심어를 고르는 방식이 비슷한 채널
#   [받는 값] xy, explained ← classical_mds,  names, grp ← channel_sums,  path
# ======================================================================
def draw_map(xy, explained, names, grp, path):
    fig, ax = plt.subplots(figsize=(6.5, 5.2), dpi=300)
    for g in GROUPS:
        idx = [i for i, c in enumerate(names) if grp[c] == g]
        mk, col = MARKER[g]
        ax.scatter(xy[idx, 0], xy[idx, 1], s=110, marker=mk, color=col, edgecolor="black",
                   label=G_KOR[g], zorder=3)
        if g != "gay":                                             # 남·여는 채널을 선으로 이어 무리를 보여 줌
            loop = idx + [idx[0]]
            ax.plot(xy[loop, 0], xy[loop, 1], color="gray", lw=0.8, ls="--", zorder=1)
    span = np.ptp(xy, axis=0)                                      # 그림의 가로·세로 폭
    placed = []
    for i, c in enumerate(names):                                  # 이름표가 겹치면 아래쪽에 붙임
        near = any(abs(xy[i, 0] - xy[k, 0]) < 0.25 * span[0] and abs(xy[i, 1] - xy[k, 1]) < 0.08 * span[1]
                   for k in placed)
        ax.annotate(CH_NAME[c], xy[i], xytext=(6, -16) if near else (6, 6), textcoords="offset points", fontsize=9)
        placed.append(i)
    ax.axhline(0, color="lightgray", lw=0.6, zorder=0)
    ax.axvline(0, color="lightgray", lw=0.6, zorder=0)
    ax.set_xlabel("차원 1")
    ax.set_ylabel("차원 2")
    ax.set_aspect("equal", adjustable="datalim")
    ax.legend(frameon=False, loc="best")
    ax.text(0.0, -0.16, f"두 차원이 설명하는 비율 {explained:.0%}. 거리 = 토큰 수를 맞춘 Jensen–Shannon 거리",
            transform=ax.transAxes, fontsize=8, color="dimgray")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ======================================================================
# draw_pos: 품사별 P 점-구간 그림 (0 = 여성, 1 = 남성)
#   [받는 값] summ ← 요약 표 (품사, K, P, P_low, P_high 열),  path
# ======================================================================
def draw_pos(summ, path):
    fig, ax = plt.subplots(figsize=(6.5, 3.6), dpi=300)
    ys = np.arange(len(summ))[::-1]
    for y, (_, r) in zip(ys, summ.iterrows()):
        whole = r["품사"] == "전체"
        ax.plot([r["P_low"], r["P_high"]], [y, y], color="black", lw=1.4)
        ax.scatter(r["P"], y, s=80 if whole else 50, color="black", zorder=3, marker="D" if whole else "o")
        apa = lambda v: f"{v:.2f}".replace("0.", ".", 1)          # APA: 0 ~ 1 값은 앞의 0을 뺌 (.52)
        ax.text(1.02, y, f"{apa(r['P'])} [{apa(r['P_low'])}, {apa(r['P_high'])}]", va="center", fontsize=9,
                transform=ax.get_yaxis_transform())
    ax.axvline(0.5, color="gray", ls="--", lw=0.8)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{p} (K={k})" for p, k in zip(summ["품사"], summ["K"])])
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0\n여성", ".25", ".50", ".75", "1\n남성"])
    ax.set_xlabel("상대 위치 P (95% 부트스트랩 신뢰구간)")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ════════════════════════════════════════════════════════════════════════
# ▶ 실행 / Print
# ════════════════════════════════════════════════════════════════════════
if __name__ == "__main__": #이 파이썬 파일을 직접 실행했을 때만 아래 코드를 실행하라는 뜻
    list_dir, reps, rare, save = read_options(sys.argv[1:])               # 함수 read_options
    base = find_base_folder(__file__)                                     # 함수 find_base_folder, __file__: 현재 실행 중인 파이썬 파일의 경로
    list_path = os.path.join(base, "9. 결과", "통합", list_dir) #os.path.join()은 경로들을 연결하는 함수
    """C:\Gay corpus
       └── 9. 결과
           └── 통합
              └── 목록_p05
                ├── 남성_핵심어.csv
                └── 여성_핵심어.csv 를 찾아준다"""
    keywords = load_keywords(list_path)                                    # 함수 load_keywords
    pos_cols = {"전체": np.arange(len(keywords))}                          # 품사 → 칸 번호
    for p in POS_ORDER[1:]:
        pos_cols[p] = np.where(keywords["pos"].values == p)[0]
    print(f"핵심어 {len(keywords)}개 (남성 {sum(keywords.side == '남성')}, 여성 {sum(keywords.side == '여성')}) "
          f"— 영상 파일 읽는 중…")

    data = count_videos(base, keywords)                                    # 함수 count_videos
    tot = {g: data[g]["X"].sum(0) for g in GROUPS}                         # 집단 전체 횟수 벡터
    rng = np.random.default_rng(SEED)

    # ① ~ ④ 집단 수준 P 와 부트스트랩
    print(f"부트스트랩 {reps:,}번 …")
    bootP = bootstrap_P(data, pos_cols, reps, rng)                         # 함수 bootstrap_P

    # ⑤ ~ ⑦ 채널 수준
    print(f"채널 거리표 (희박화 {rare}번) …")
    names, S, N, grp = channel_sums(data)                                  # 함수 channel_sums
    Dmats, n_min = rarefied_matrices(names, S, N, pos_cols, rare, rng)     # 함수 rarefied_matrices

    rows, long_rows = [], []
    for p, cols in pos_cols.items():
        obs = position(tot["gay"], tot["male"], tot["female"], cols)       # 함수 position
        lo, hi = np.percentile(bootP[p], [2.5, 97.5])
        gm = group_means(Dmats[p], names, grp)                             # 함수 group_means
        row = {"품사": p, "K": len(cols), "P": round(obs["P"], 3), "P_low": round(lo, 3), "P_high": round(hi, 3),
               "d_GF": round(obs["d_GF"], 3), "d_GM": round(obs["d_GM"], 3), "d_MF": round(obs["d_MF"], 3)}
        row.update({k: round(v, 3) for k, v in gm.items()})
        for g in GROUPS:
            st, pv = cohesion_test(Dmats[p], names, grp, g)                # 함수 cohesion_test
            row[f"뭉침_{G_KOR[g]}"] = round(st, 3)
            row[f"뭉침p_{G_KOR[g]}"] = round(pv, 3)
        rows.append(row)
        for i, j in itertools.combinations(range(len(names)), 2):
            long_rows.append({"품사": p, "채널1": CH_NAME[names[i]], "채널2": CH_NAME[names[j]],
                              "쌍 종류": f"{G_KOR[grp[names[i]]]}–{G_KOR[grp[names[j]]]}",
                              "d": round(Dmats[p][i, j], 3)})
    summ = pd.DataFrame(rows)
    D_all = pd.DataFrame(Dmats["전체"].round(3), index=[CH_NAME[c] for c in names],
                         columns=[CH_NAME[c] for c in names])
    vids = pd.DataFrame([{"집단": G_KOR[grp[c]], "채널": CH_NAME[c],
                          "영상 수": int((data[grp[c]]["ch"] == c).sum()), "토큰 수": N[c]} for c in names])

    # ⑧ 화면 출력
    print("=" * 76)
    print(f"목록: {list_dir} | 핵심어 K = {len(keywords)} | 부트스트랩 {reps:,}번 | 희박화 {rare}번 "
          f"(채널마다 {n_min:,} 토큰) | 씨앗 {SEED}")
    print("-" * 76)
    for _, r in summ.iterrows():
        print(f"[{r['품사']}] K={r['K']:>4}  P = {r['P']:.3f} [{r['P_low']:.3f}, {r['P_high']:.3f}]   "
              f"(d_GF {r['d_GF']:.3f}, d_GM {r['d_GM']:.3f}, d_MF {r['d_MF']:.3f})")
        print(f"      채널 거리 — 집단 안: 게이 {r['안_게이']:.3f}, 남성 {r['안_남성']:.3f}, 여성 {r['안_여성']:.3f} | "
              f"집단 사이: 게이–여성 {r['사이_게이여성']:.3f}, 게이–남성 {r['사이_게이남성']:.3f}, "
              f"남성–여성 {r['사이_남성여성']:.3f} | P_채널 {r['P_채널']:.3f}")
        print(f"      뭉침 검정 p — 게이 {r['뭉침p_게이']:.3f}, 남성 {r['뭉침p_남성']:.3f}, 여성 {r['뭉침p_여성']:.3f}")
    print("-" * 76)
    print("채널 거리표 (전체, 토큰 수를 맞춤)")
    print(D_all.to_string())
    print("=" * 76)

    # ⑨ 저장
    if save:
        out = os.path.join(list_path, "빈도_P")
        os.makedirs(out, exist_ok=True)
        sym = pd.DataFrame([
            ("K", "핵심어 수 (남성 핵심어 + 여성 핵심어, 그 품사만)"),
            ("분포", "핵심어 K개 사용 횟수를 합이 1이 되게 나눈 것 (어떤 핵심어를 얼마나 고르는가)"),
            ("d", "Jensen–Shannon 거리 (밑 2, 0 ~ 1). 0 = 분포가 똑같음"),
            ("d_GF, d_GM, d_MF", "집단 전체(채널 3개 합)끼리의 거리: 게이–여성, 게이–남성, 남성–여성"),
            ("P", "d_GF ÷ (d_GF + d_GM). 0 = 여성과 같음, 1 = 남성과 같음, .5 = 양쪽에서 같은 거리"),
            ("P_low, P_high", f"채널 안 영상 부트스트랩 {reps:,}번의 2.5%, 97.5% 백분위수"),
            ("채널 거리", f"채널마다 {n_min:,} 토큰(가장 작은 채널 크기)만 무작위로 남겨 잰 거리, {rare}번 평균"),
            ("안_*", "같은 집단 채널 3쌍의 평균 거리"),
            ("사이_*", "두 집단 채널 9쌍의 평균 거리"),
            ("P_채널", "사이_게이여성 ÷ (사이_게이여성 + 사이_게이남성)"),
            ("뭉침_*", "(그 집단 채널과 나머지 6채널 사이 평균 거리) − (그 집단 안 평균 거리). 클수록 잘 뭉침"),
            ("뭉침p_*", "9채널 중 3개를 고르는 84가지 묶음 가운데 뭉침이 실제 이상인 비율 (가장 작은 값 1/84 ≈ .012)"),
            ("씨앗", str(SEED)),
        ], columns=["기호", "뜻"])
        with pd.ExcelWriter(os.path.join(out, "빈도_P_결과.xlsx"), engine="openpyxl") as w:
            summ.to_excel(w, sheet_name="요약", index=False)
            D_all.to_excel(w, sheet_name="채널 거리")
            pd.DataFrame(long_rows).to_excel(w, sheet_name="채널 거리_품사별", index=False)
            vids.to_excel(w, sheet_name="영상 수", index=False)
            sym.to_excel(w, sheet_name="기호 설명", index=False)
        set_korean_font()                                                  # 함수 set_korean_font
        xy, explained = classical_mds(Dmats["전체"])                       # 함수 classical_mds
        draw_map(xy, explained, names, grp, os.path.join(out, "그림_채널지도.png"))   # 함수 draw_map
        draw_pos(summ, os.path.join(out, "그림_P_품사별.png"))              # 함수 draw_pos
        print("저장:", out)
