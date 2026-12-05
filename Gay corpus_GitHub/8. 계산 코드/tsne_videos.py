r"""
════════════════════════════════════════════════════════════════════════
 영상별 t-SNE 그림 — 영상 1개를 점 1개로 찍어 채널별로 보기      (2026-11-10)
════════════════════════════════════════════════════════════════════════

■ 이 코드가 하는 일
  ① 영상마다 핵심어 K개(남성 480 + 여성 562 = 1,042개)를 몇 번 썼는지 센다
       → 합이 1이 되게 나눈 것이 그 영상의 "핵심어 사용 분포"
  ② 영상과 영상 사이의 거리 = Jensen–Shannon 거리 (빈도 P 와 같은 거리, 밑 2, 0 ~ 1)
  ③ t-SNE 로 영상들을 2차원에 펼친다 (원래 가까웠던 영상끼리 그림에서도 가깝게)
  ④ 이웃 구성표 : 영상마다 가장 가까운 영상 10개가 어느 채널의 것인지 센 표
       t-SNE 그림은 거리를 숫자로 읽을 수 없어서, 숫자로 말할 근거를 따로 만든다.
       (이 표는 t-SNE 좌표가 아니라 ②의 원래 거리로 계산한다)
  ⑤ 그림 3개
       그림_tSNE_집단.png      : 한 장에 모든 영상, 색·모양 = 집단(게이/남성/여성)
       그림_tSNE_채널별.png    : 3 × 3 칸, 칸마다 채널 1개만 색칠 (나머지는 회색)
       그림_tSNE_설정비교.png  : perplexity 를 10 / 30 / 50 으로 바꿔 그린 것 (그림이 설정에 얼마나 흔들리는지 확인용)

■ t-SNE 그림을 읽을 때 주의
  - 믿어도 되는 것  : 어떤 점들이 서로 붙어 있는가 (가까운 이웃)
  - 믿으면 안 되는 것: 무리와 무리 사이의 거리, 무리의 넓이, 가로축·세로축의 뜻
  - 그래서 P 나 거리의 근거로 쓰지 않고, 보조 그림으로만 쓴다.

■ 실행 방법 (.venv313 을 켠 상태로 "8. 계산 코드" 폴더에서)
     python tsne_videos.py                 ← 기본: 목록_p05, perplexity 30, 핵심어 50개 미만 영상 제외
     python tsne_videos.py --perp 50       ← perplexity 를 바꿔서
     python tsne_videos.py --min-kw 100    ← 짧은 영상을 더 많이 빼고
  필요한 라이브러리: numpy, pandas, matplotlib, openpyxl, scikit-learn
     (없으면  uv pip install numpy pandas matplotlib openpyxl scikit-learn)
  실행 시간: 영상 파일 읽기 수십 초 + 거리 계산 약 30초 + t-SNE 3번 약 30초

■ 입력
  9. 결과/통합/목록_p05/남성_핵심어.csv, 여성_핵심어.csv      ← unified_keywords.py 결과
  6. 형태소 분석/<채널 9개>/*_형태소.txt                    ← 영상별 형태소 파일

■ 출력 (9. 결과/통합/목록_p05/tSNE_영상/)
  tSNE_결과.xlsx  (시트: 좌표 / 이웃 구성_채널 / 이웃 구성_집단 / 영상 수 / 설정 / 기호 설명)
  그림_tSNE_집단.png, 그림_tSNE_채널별.png, 그림_tSNE_설정비교.png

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
import numpy as np                         # 계산 (설치 필요)
import pandas as pd                        # 표 (설치 필요)
import matplotlib                          # 그림 (설치 필요)
matplotlib.use("Agg")                      # 창을 띄우지 않고 파일로만 저장
import matplotlib.pyplot as plt
from matplotlib import font_manager
from sklearn.manifold import TSNE          # t-SNE (설치 필요: scikit-learn)


# ════════════════════════════════════════════════════════════════════════
# 1️⃣ 설정값
# ════════════════════════════════════════════════════════════════════════
DEFAULT_LIST_DIR = "목록_p05"
DEFAULT_PERP = 30                           # perplexity: 점 하나가 "이웃"으로 보는 점의 수 (대략)
DEFAULT_MIN_KW = 50                         # 핵심어를 이만큼도 안 쓴 짧은 영상은 뺀다 (분포가 불안정해서)
PERP_COMPARE = [10, 30, 50]                 # 설정비교 그림에 쓸 perplexity 값들
K_NEIGHBOR = 10                             # 이웃 구성표에서 볼 가까운 영상 수
SEED = 20261110                             # 난수 씨앗 (같은 그림을 다시 얻기 위해)
GROUPS = ["gay", "male", "female"]
G_KOR = {"gay": "게이", "male": "남성", "female": "여성"}
CHANNELS = {"gay": ["mangwondaek", "hyugayso", "seoksiwon"],
            "male": ["bts", "seventeen", "boynextdoor"],
            "female": ["ive", "illit", "lesserafim"]}
CH_NAME = {"bts": "BTS", "seventeen": "SEVENTEEN", "boynextdoor": "BOYNEXTDOOR",
           "ive": "IVE", "illit": "ILLIT", "lesserafim": "LE SSERAFIM",
           "mangwondaek": "망원댁", "hyugayso": "휴게이소", "seoksiwon": "석시원"}
# 그림 기호·색: 모양도 집단마다 달라서 흑백으로 인쇄해도 구별된다 (색각 이상 검증을 통과한 세 색)
MARKER = {"gay": ("o", "#eb6834"), "male": ("s", "#2a78d6"), "female": ("^", "#1baf7a")}
GRAY = "#d5d4cf"                            # 채널별 그림에서 "다른 채널" 점의 색
FONT_CANDIDATES = ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans KR"]


# ════════════════════════════════════════════════════════════════════════
# 2️⃣ 함수
# ════════════════════════════════════════════════════════════════════════

# ======================================================================
# read_options: 실행 옵션 읽기
#   [받는 값] argv ← sys.argv[1:]
#   [돌려주는 값] (목록 폴더 이름, perplexity, 최소 핵심어 수)
# ======================================================================
def read_options(argv):
    def val(name, default, cast):
        return cast(argv[argv.index(name) + 1]) if name in argv else default
    return (val("--list-dir", DEFAULT_LIST_DIR, str), val("--perp", DEFAULT_PERP, float),
            val("--min-kw", DEFAULT_MIN_KW, int))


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
#   [돌려주는 값] 핵심어 목록 (예: "형/NNG") — 순서가 곧 분포 벡터의 칸 순서
# ======================================================================
def load_keywords(list_path):
    tokens = []
    for fname in ["남성_핵심어.csv", "여성_핵심어.csv"]:
        p = os.path.join(list_path, fname)
        if not os.path.exists(p):
            raise SystemExit(f"목록 파일이 없습니다: {p}\n먼저 unified_keywords.py 를 실행하세요.")
        tokens += list(pd.read_csv(p, encoding="utf-8-sig")["token"])
    return tokens


# ======================================================================
# count_videos: 영상마다 핵심어 K개의 사용 횟수 세기
#   [받는 값] base ← find_base_folder,  keywords ← load_keywords
#   [돌려주는 값] X    = 영상 × K 횟수 행렬
#                info = 영상마다 (집단, 채널, 파일 이름) 을 적은 표
# ======================================================================
def count_videos(base, keywords):
    col = {tok: j for j, tok in enumerate(keywords)}                   # 핵심어 → 칸 번호
    rows, info = [], []
    for g in GROUPS:
        for ch in CHANNELS[g]:
            files = sorted(glob.glob(os.path.join(base, "6. 형태소 분석", ch, "*_형태소.txt")))
            if not files:
                raise SystemExit(f"영상 형태소 파일이 없습니다: 6. 형태소 분석/{ch}")
            for fn in files:
                v = np.zeros(len(col), dtype=np.int64)
                with open(fn, encoding="utf-8") as f:
                    for tok in f.read().split():                       # tok 예: "형/NNG"
                        j = col.get(tok)
                        if j is not None:
                            v[j] += 1
                rows.append(v)
                info.append((g, ch, os.path.basename(fn)))
    info = pd.DataFrame(info, columns=["group", "channel", "file"])
    return np.vstack(rows), info


# ======================================================================
# js_matrix: 영상끼리의 Jensen–Shannon 거리표 (밑 2 → 0 ~ 1)
#   [받는 값] P ← 영상 × K 분포 행렬 (행마다 합이 1)
#   [계산] 엔트로피 H(p) = −Σ p·log2(p)   (0·log 0 = 0)
#          m = (p + q) ÷ 2,   JS 거리 = √( H(m) − (H(p) + H(q)) ÷ 2 )
#          ※ 빈도 P 코드의 식 √(½·Σp·log2(p/m) + ½·Σq·log2(q/m)) 과 같은 값 (계산이 빠른 모양)
#   [돌려주는 값] 영상 × 영상 거리표
# ======================================================================
def js_matrix(P):
    def entropy(A):
        logA = np.zeros_like(A)
        np.log2(A, out=logA, where=A > 0)
        return -(A * logA).sum(axis=1)
    n = len(P)
    H = entropy(P)                                                     # 영상마다 엔트로피
    D = np.zeros((n, n))
    for i in range(n):                                                 # i번 영상과 나머지 모든 영상
        M = (P[i] + P) / 2
        D[i] = np.sqrt(np.clip(entropy(M) - (H[i] + H) / 2, 0, None))
    np.fill_diagonal(D, 0)
    return (D + D.T) / 2                                               # 아주 작은 계산 오차를 없애 대칭으로


# ======================================================================
# start_layout: t-SNE 가 출발할 자리 (고전 다차원척도법 MDS 의 앞 2개 축)
#   [받는 값] D ← js_matrix
#   [이유] 무작위 자리에서 출발하면 실행할 때마다 무리의 배치가 달라진다.
#          거리표를 2차원에 펼친 자리에서 출발하면 큰 배치가 덜 흔들린다.
#   [계산] B = −½ · J · D² · J (J = 가운데 맞춤 행렬) → 고유값 큰 2개의 고유벡터 × √고유값
#          → t-SNE 관례대로 아주 작게 줄임 (첫 축의 표준편차 = 0.0001)
# ======================================================================
def start_layout(D):
    n = len(D)
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * J @ (D ** 2) @ J
    vals, vecs = np.linalg.eigh(B)
    order = np.argsort(vals)[::-1][:2]
    xy = vecs[:, order] * np.sqrt(np.clip(vals[order], 0, None))
    return xy / xy[:, 0].std() * 1e-4


# ======================================================================
# run_tsne: 거리표 → 2차원 좌표
#   [받는 값] D ← js_matrix,  start ← start_layout,  perp ← 설정값
#   [돌려주는 값] 영상 × 2 좌표
# ======================================================================
def run_tsne(D, start, perp):
    model = TSNE(n_components=2, metric="precomputed", init=start.copy(),
                 perplexity=perp, random_state=SEED)
    return model.fit_transform(D)


# ======================================================================
# neighbor_table: 이웃 구성표 — 가장 가까운 k개 영상이 어느 쪽의 것인가
#   [받는 값] D ← js_matrix,  labels ← 영상마다 채널(또는 집단) 이름,  order ← 표에 쓸 이름 순서,  k
#   [돌려주는 값] 표 (행 = 이 영상이 속한 곳, 열 = 이웃이 속한 곳, 값 = 비율. 행마다 합 = 1)
#               마지막 행 "우연" = 아무렇게나 뽑았을 때 기대되는 비율(= 영상 수의 비율)
# ======================================================================
def neighbor_table(D, labels, order, k):
    D = D.copy()
    np.fill_diagonal(D, np.inf)                                        # 자기 자신은 이웃에서 뺀다
    near = np.argsort(D, axis=1)[:, :k]                                # 영상마다 가까운 k개의 번호
    table = pd.DataFrame(0.0, index=order, columns=order)
    for a in order:
        mine = near[labels == a]                                       # a 에 속한 영상들의 이웃
        for b in order:
            table.loc[a, b] = np.mean(labels[mine] == b)
    table.loc["우연"] = [np.mean(labels == b) for b in order]
    return table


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
# clean_axis: t-SNE 의 축은 뜻이 없으므로 눈금을 지우고 얇은 테두리만 남긴다
#   [받는 값] ax ← 그림 한 칸,  Y ← 좌표 (모든 칸의 범위를 같게 맞추려고)
#   [하는 일] 가로·세로를 같은 길이 범위로 잡아 정사각형 칸으로 만든다 (한쪽으로 늘어나 보이지 않게)
# ======================================================================
def clean_axis(ax, Y):
    center = (Y.max(axis=0) + Y.min(axis=0)) / 2
    half = (Y.max(axis=0) - Y.min(axis=0)).max() / 2 * 1.06            # 더 긴 쪽에 맞추고 여백 6%
    ax.set_xlim(center[0] - half, center[0] + half)
    ax.set_ylim(center[1] - half, center[1] + half)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#b5b4ae"); s.set_linewidth(0.6)


# ======================================================================
# draw_groups: 그림 1 — 모든 영상을 한 장에, 색·모양 = 집단
#   [받는 값] Y ← run_tsne,  info ← count_videos(뺀 영상 제외),  note ← 그림 아래 설명,  path
# ======================================================================
def draw_groups(Y, info, note, path):
    fig, ax = plt.subplots(figsize=(6.5, 6.0), dpi=300)
    for g in GROUPS:
        m, c = MARKER[g]
        sel = (info["group"] == g).values
        ax.scatter(Y[sel, 0], Y[sel, 1], marker=m, s=16, color=c, alpha=0.85,
                   edgecolors="white", linewidths=0.3, label=f"{G_KOR[g]} (영상 {sel.sum()}개)")
    clean_axis(ax, Y)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, 1.07),
              ncol=3, handletextpad=0.2, columnspacing=1.4, markerscale=1.6)
    fig.text(0.5, 0.045, note, ha="center", fontsize=7.5, color="#52514e")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ======================================================================
# draw_channels: 그림 2 — 3 × 3 칸, 칸마다 채널 1개만 색칠 (같은 좌표, 나머지 채널은 회색)
#   [받는 값] Y, info, note, path  (draw_groups 와 같음)
#   [읽는 법] 가로줄 = 집단(게이 / 남성 / 여성). 색칠된 점이 한곳에 모이면 그 채널의 영상들이 서로 비슷한 것
# ======================================================================
def draw_channels(Y, info, note, path):
    fig, axes = plt.subplots(3, 3, figsize=(7.5, 7.9), dpi=300)
    for r, g in enumerate(GROUPS):
        m, c = MARKER[g]
        for k, ch in enumerate(CHANNELS[g]):
            ax = axes[r, k]
            sel = (info["channel"] == ch).values
            ax.scatter(Y[~sel, 0], Y[~sel, 1], marker="o", s=5, color=GRAY, linewidths=0)
            ax.scatter(Y[sel, 0], Y[sel, 1], marker=m, s=13, color=c, alpha=0.9,
                       edgecolors="white", linewidths=0.3)
            clean_axis(ax, Y)
            ax.set_title(f"{CH_NAME[ch]} ({sel.sum()}개)", fontsize=9, pad=4)
            if k == 0:
                ax.set_ylabel(G_KOR[g], fontsize=10, labelpad=6)
    fig.subplots_adjust(wspace=0.06, hspace=0.16)
    fig.text(0.5, 0.06, note, ha="center", fontsize=7.5, color="#52514e")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ======================================================================
# draw_compare: 그림 3 — perplexity 를 바꿔 그린 것을 나란히 (설정에 따라 그림이 얼마나 달라지는지)
#   [받는 값] Ys ← {perplexity: 좌표},  info,  path
# ======================================================================
def draw_compare(Ys, info, path):
    fig, axes = plt.subplots(1, len(Ys), figsize=(3.3 * len(Ys), 3.6), dpi=300)
    for ax, (perp, Y) in zip(np.atleast_1d(axes), Ys.items()):
        for g in GROUPS:
            m, c = MARKER[g]
            sel = (info["group"] == g).values
            ax.scatter(Y[sel, 0], Y[sel, 1], marker=m, s=6, color=c, alpha=0.85, linewidths=0, label=G_KOR[g])
        clean_axis(ax, Y)
        ax.set_title(f"perplexity = {perp:g}", fontsize=9, pad=4)
    handles, labels = np.atleast_1d(axes)[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, 1.0),
               ncol=3, handletextpad=0.1, columnspacing=1.2, markerscale=2)
    fig.subplots_adjust(wspace=0.06)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ════════════════════════════════════════════════════════════════════════
# ▶ 실행
# ════════════════════════════════════════════════════════════════════════
def main():
    list_dir, perp, min_kw = read_options(sys.argv[1:])
    base = find_base_folder(__file__)
    list_path = os.path.join(base, "9. 결과", "통합", list_dir)
    out_dir = os.path.join(list_path, "tSNE_영상")
    os.makedirs(out_dir, exist_ok=True)
    rng_note = f"난수 씨앗 {SEED}"

    # ── ① 영상마다 핵심어 세기 ──────────────────────────────────────
    keywords = load_keywords(list_path)
    print(f"핵심어 {len(keywords)}개. 영상 파일을 읽는 중 …")
    X, info = count_videos(base, keywords)
    info["n_kw"] = X.sum(axis=1)                                       # 그 영상에서 핵심어가 쓰인 총 횟수

    # ── 짧은 영상 빼기 ──────────────────────────────────────────────
    keep = (info["n_kw"] >= min_kw).values
    counts = pd.DataFrame({"전체": info.groupby("channel", sort=False).size(),
                           "사용": info[keep].groupby("channel", sort=False).size()})
    counts["제외"] = counts["전체"] - counts["사용"]
    counts.index = [CH_NAME[c] for c in counts.index]
    X, info = X[keep], info[keep].reset_index(drop=True)
    P = X / X.sum(axis=1, keepdims=True)                               # 영상마다 합이 1인 분포

    # ── ② 거리표 → ③ t-SNE ──────────────────────────────────────────
    print(f"영상 {len(P)}개의 거리표를 계산하는 중 (약 30초) …")
    D = js_matrix(P)
    start = start_layout(D)
    perps = sorted(set(PERP_COMPARE + [perp]))
    Ys = {}
    for pp in perps:
        print(f"t-SNE (perplexity {pp:g}) …")
        Ys[pp] = run_tsne(D, start, pp)
    Y = Ys[perp]                                                       # 본 그림에 쓸 좌표

    # ── ④ 이웃 구성표 ───────────────────────────────────────────────
    ch_order = [c for g in GROUPS for c in CHANNELS[g]]
    nb_ch = neighbor_table(D, info["channel"].values, ch_order, K_NEIGHBOR)
    nb_ch.index = [CH_NAME.get(c, c) for c in nb_ch.index]; nb_ch.columns = [CH_NAME[c] for c in nb_ch.columns]
    nb_g = neighbor_table(D, info["group"].values, GROUPS, K_NEIGHBOR)
    nb_g.index = [G_KOR.get(g, g) for g in nb_g.index]; nb_g.columns = [G_KOR[g] for g in nb_g.columns]

    # ── ⑤ 그림 ─────────────────────────────────────────────────────
    set_korean_font()
    note = (f"점 1개 = 영상 1개(핵심어 {len(keywords):,}개의 사용 분포). 거리 = Jensen–Shannon 거리, perplexity = {perp:g}.\n"
            "가까이 붙은 점끼리만 해석하고, 무리 사이의 거리와 무리의 넓이는 해석하지 않는다.")
    draw_groups(Y, info, note, os.path.join(out_dir, "그림_tSNE_집단.png"))
    draw_channels(Y, info, note, os.path.join(out_dir, "그림_tSNE_채널별.png"))
    draw_compare({pp: Ys[pp] for pp in PERP_COMPARE}, info, os.path.join(out_dir, "그림_tSNE_설정비교.png"))

    # ── 엑셀 저장 ───────────────────────────────────────────────────
    coords = info.assign(집단=info["group"].map(G_KOR), 채널=info["channel"].map(CH_NAME),
                         x=Y[:, 0].round(3), y=Y[:, 1].round(3))[["집단", "채널", "file", "n_kw", "x", "y"]]
    settings = pd.DataFrame([
        ("목록 폴더", list_dir), ("핵심어 수 K", len(keywords)), ("영상 수 (사용)", len(P)),
        ("최소 핵심어 수 (이보다 적은 영상 제외)", min_kw), ("거리", "Jensen–Shannon 거리 (밑 2)"),
        ("t-SNE perplexity (본 그림)", perp), ("t-SNE 출발 자리", "고전 다차원척도법(MDS) 앞 2개 축"),
        ("난수 씨앗", SEED), ("이웃 수 k", K_NEIGHBOR), ("scikit-learn 버전", __import__("sklearn").__version__),
    ], columns=["항목", "값"])
    legend = pd.DataFrame([
        ("n_kw", "그 영상에서 핵심어가 쓰인 총 횟수"),
        ("x, y", "t-SNE 좌표. 축과 숫자 자체에는 뜻이 없고, 어떤 점끼리 가까운지만 본다"),
        ("이웃 구성", f"영상마다 원래 거리(JS)로 가장 가까운 영상 {K_NEIGHBOR}개가 어디에 속하는지의 비율. 행 = 영상이 속한 곳, 열 = 이웃이 속한 곳"),
        ("우연", "아무 영상이나 뽑았을 때 기대되는 비율 (= 영상 수의 비율). 이 값보다 크면 그쪽 영상과 더 비슷하다는 뜻"),
        ("perplexity", "점 하나가 이웃으로 보는 점의 수(대략). 작으면 잘게 쪼개지고 크면 크게 뭉친다"),
    ], columns=["기호", "뜻"])
    xlsx = os.path.join(out_dir, "tSNE_결과.xlsx")
    with pd.ExcelWriter(xlsx) as w:
        coords.to_excel(w, sheet_name="좌표", index=False)
        nb_ch.round(3).to_excel(w, sheet_name="이웃 구성_채널")
        nb_g.round(3).to_excel(w, sheet_name="이웃 구성_집단")
        counts.to_excel(w, sheet_name="영상 수")
        settings.to_excel(w, sheet_name="설정", index=False)
        legend.to_excel(w, sheet_name="기호 설명", index=False)

    # ── Print ──────────────────────────────────────────────────────
    print("=" * 76)
    print(f"목록: {list_dir} | 핵심어 K = {len(keywords)} | perplexity = {perp:g} | {rng_note}")
    print(f"영상: 전체 {len(keep)}개 중 {keep.sum()}개 사용 (핵심어 {min_kw}개 미만 {len(keep) - keep.sum()}개 제외)")
    print(counts.T.to_string())
    print("-" * 76)
    print(f"이웃 구성 — 가장 가까운 영상 {K_NEIGHBOR}개가 속한 집단의 비율 (행 = 영상, 열 = 이웃)")
    print(nb_g.round(3).to_string())
    print("-" * 76)
    print("이웃 구성 — 채널별 (대각선 = 같은 채널의 영상이 이웃인 비율)")
    print(nb_ch.round(2).to_string())
    print("=" * 76)
    print("저장:", out_dir)


if __name__ == "__main__":
    main()
