r"""
════════════════════════════════════════════════════════════════════════
 채널 9개의 덴드로그램 — 같은 거리로 그린 MDS 지도와 나란히           (2026-11-11)
════════════════════════════════════════════════════════════════════════

■ 이 코드가 하는 일
  ① frequency_position_P.py 가 저장한 채널 9개 사이의 거리표를 읽는다
       (채널마다 토큰 수를 맞춘 Jensen–Shannon 거리, 200회 평균)
  ② 계층적 군집 분석: 가장 가까운 두 무리를 차례로 묶는다
       본 그림 = 평균 연결법(UPGMA): 두 무리 사이의 거리 = 두 무리에 속한 채널 쌍들의 평균 거리
       비교용 = 완전 연결법(가장 먼 쌍), 단일 연결법(가장 가까운 쌍)
  ③ 코페네틱 상관: 덴드로그램에서 두 채널이 묶이는 높이와 원래 거리의 상관.
       1 에 가까울수록 나무가 원래 거리를 잘 보존한다
  ④ 그림 2개
       그림_덴드로그램.png            : 덴드로그램만
       그림_채널지도_덴드로그램.png   : (a) MDS 지도 + (b) 덴드로그램 (원고 그림 3)

■ 덴드로그램 읽는 법
  - 가로축 = 두 무리가 묶이는 높이(거리). 왼쪽(낮은 곳)에서 묶일수록 서로 비슷하다
  - 점선 = 남성 무리와 여성 무리가 합쳐지는 높이. 이보다 오른쪽에서 묶이는 것은
    남녀가 서로 다른 정도보다 더 다르다는 뜻

■ 실행 방법 (.venv313 을 켠 상태로 "8. 계산 코드" 폴더에서)
     python dendrogram_channels.py
  필요한 라이브러리: numpy, pandas, scipy, matplotlib, openpyxl
  먼저 frequency_position_P.py 를 실행해 두어야 한다 (거리표가 그 결과 엑셀에 있음)

■ 입력 : 9. 결과/통합/목록_p05/빈도_P/빈도_P_결과.xlsx  (시트 '채널 거리')
■ 출력 : 9. 결과/통합/목록_p05/빈도_P/
           덴드로그램_결과.xlsx (시트: 묶이는 순서 / 연결법 비교 / 기호 설명)
           그림_덴드로그램.png, 그림_채널지도_덴드로그램.png
════════════════════════════════════════════════════════════════════════
"""

# ════════════════════════════════════════════════════════════════════════
# 0️⃣ 라이브러리
# ════════════════════════════════════════════════════════════════════════
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from scipy.cluster.hierarchy import linkage, cophenet, dendrogram
from scipy.spatial.distance import squareform


# ════════════════════════════════════════════════════════════════════════
# 1️⃣ 설정값
# ════════════════════════════════════════════════════════════════════════
LIST_DIR = "목록_p05"
METHOD = "average"                                   # 본 그림의 연결법 (평균 연결법 = UPGMA)
COMPARE = {"average": "평균 연결법(UPGMA)", "complete": "완전 연결법", "single": "단일 연결법"}
GROUP_OF = {"망원댁": "gay", "휴게이소": "gay", "석시원": "gay",
            "BTS": "male", "SEVENTEEN": "male", "BOYNEXTDOOR": "male",
            "IVE": "female", "ILLIT": "female", "LE SSERAFIM": "female"}
G_KOR = {"gay": "게이", "male": "남성", "female": "여성"}
# 기존 그림 3(그림_채널지도.png)과 같은 기호: 모양 + 채움색
MARKER = {"gay": ("o", "black"), "male": ("s", "dimgray"), "female": ("^", "white")}
FONT_CANDIDATES = ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans KR", "Noto Sans CJK JP"]


# ════════════════════════════════════════════════════════════════════════
# 2️⃣ 함수
# ════════════════════════════════════════════════════════════════════════

# ======================================================================
# find_base_folder: 'Gay corpus' 폴더 찾기 ("9. 결과" 가 있는 곳)
#   [받는 값] script_path ← __file__
# ======================================================================
def find_base_folder(script_path):
    here = os.path.dirname(os.path.abspath(script_path))
    for cand in [os.path.dirname(here), here, os.getcwd()]:
        if os.path.isdir(os.path.join(cand, "9. 결과")):
            return cand
    raise FileNotFoundError("'9. 결과' 폴더가 있는 'Gay corpus' 폴더를 찾지 못했습니다.")


# ======================================================================
# load_distance: 채널 거리표 읽기
#   [받는 값] xlsx ← 빈도_P_결과.xlsx 경로
#   [돌려주는 값] 9 × 9 거리표 (행·열 이름 = 채널)
# ======================================================================
def load_distance(xlsx):
    if not os.path.exists(xlsx):
        raise SystemExit(f"거리표가 없습니다: {xlsx}\n먼저 frequency_position_P.py 를 실행하세요.")
    D = pd.read_excel(xlsx, sheet_name="채널 거리", index_col=0)
    assert list(D.index) == list(D.columns), "거리표의 행과 열 순서가 다릅니다."
    return D


# ======================================================================
# cluster: 계층적 군집 + 코페네틱 상관
#   [받는 값] D ← load_distance,  method ← "average" 등
#   [돌려주는 값] Z = 묶이는 순서표(scipy linkage),  r = 코페네틱 상관
# ======================================================================
def cluster(D, method):
    y = squareform(D.values, checks=False)           # 9 × 9 표 → 36개 쌍의 거리 목록
    Z = linkage(y, method)
    r, _ = cophenet(Z, y)
    return Z, float(r)


# ======================================================================
# merge_table: 묶이는 순서를 사람이 읽을 수 있는 표로
#   [받는 값] Z ← cluster,  names ← 채널 이름 목록
#   [돌려주는 값] 표 (단계, 묶인 두 무리, 높이, 무리 크기)
# ======================================================================
def merge_table(Z, names):
    members = {i: [n] for i, n in enumerate(names)}
    rows = []
    for k, (a, b, h, size) in enumerate(Z, start=1):
        A, B = members[int(a)], members[int(b)]
        members[len(names) + k - 1] = A + B
        rows.append({"단계": k, "무리 1": ", ".join(A), "무리 2": ", ".join(B),
                     "묶이는 높이": round(float(h), 3), "채널 수": int(size)})
    return pd.DataFrame(rows)


# ======================================================================
# mf_height: 남성 무리와 여성 무리가 처음 한 무리가 되는 높이 (그림의 점선)
#   [받는 값] table ← merge_table
# ======================================================================
def mf_height(table):
    for _, r in table.iterrows():
        both = (r["무리 1"] + ", " + r["무리 2"]).split(", ")
        g = {GROUP_OF[c] for c in both}
        if {"male", "female"} <= g:
            return float(r["묶이는 높이"])
    return None


# ======================================================================
# classical_mds: 거리표 → 2차원 좌표 (frequency_position_P.py 와 같은 계산)
#   [하는 일] 고유벡터의 부호는 임의이므로, 기존 그림과 같은 방향이 되도록
#            게이 채널 평균이 차원 1의 왼쪽(−), 남성 채널 평균이 차원 2의 위쪽(+)에 오게 맞춘다
# ======================================================================
def classical_mds(D, names):
    M = D.values
    n = len(M)
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * J @ (M ** 2) @ J
    vals, vecs = np.linalg.eigh(B)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    xy = vecs[:, :2] * np.sqrt(np.clip(vals[:2], 0, None))
    gay = [i for i, c in enumerate(names) if GROUP_OF[c] == "gay"]
    male = [i for i, c in enumerate(names) if GROUP_OF[c] == "male"]
    if xy[gay, 0].mean() > 0:
        xy[:, 0] *= -1
    if xy[male, 1].mean() < 0:
        xy[:, 1] *= -1
    explained = vals[:2].clip(0).sum() / vals.clip(0).sum()
    return xy, float(explained)


# ======================================================================
# set_korean_font
# ======================================================================
def set_korean_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in FONT_CANDIDATES:
        if name in have:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


# ======================================================================
# draw_dendrogram: 덴드로그램 한 칸 그리기
#   [받는 값] ax ← 그림 칸,  Z ← cluster,  names,  r ← 코페네틱 상관,  h_mf ← mf_height
# ======================================================================
def draw_dendrogram(ax, Z, names, r, h_mf):
    dn = dendrogram(Z, labels=names, orientation="right", color_threshold=0,
                    above_threshold_color="black", ax=ax, leaf_font_size=9)
    for coll in ax.collections:
        coll.set_linewidth(1.0)
    hmax = Z[:, 2].max()
    lo = np.floor(Z[:, 2].min() * 20) / 20 - 0.02                    # 가로축 시작 (가장 낮은 묶음보다 조금 왼쪽)
    ax.set_xlim(lo, hmax + 0.01)
    # 잎 옆에 기존 그림과 같은 기호
    for lab, yy in zip(ax.get_yticklabels(), ax.get_yticks()):
        mk, col = MARKER[GROUP_OF[lab.get_text()]]
        ax.scatter([lo + 0.004], [yy], marker=mk, s=40, color=col, edgecolor="black",
                   linewidth=0.8, zorder=5, clip_on=False)
    ax.yaxis.tick_left()                                            # 이름표를 잎 바로 옆(왼쪽)에
    ax.tick_params(axis="y", length=0, pad=10, labelright=False, labelleft=True)
    if h_mf is not None:
        ax.axvline(h_mf, color="gray", lw=0.8, ls="--", zorder=0)
        ax.text(h_mf, ax.get_ylim()[1], f"남성·여성 합류 {h_mf:.3f}".replace("0.", "."),
                fontsize=7.5, color="dimgray", ha="center", va="bottom")
    ax.set_xlabel("묶이는 높이 (Jensen–Shannon 거리)")
    for s in ["top", "left", "right"]:
        ax.spines[s].set_visible(False)
    ax.text(0.0, -0.2, f"평균 연결법. 코페네틱 상관 r = {r:.2f}".replace("0.", ".", 1),
            transform=ax.transAxes, fontsize=8, color="dimgray")


# ======================================================================
# draw_map: MDS 지도 한 칸 (frequency_position_P.py 의 draw_map 과 같은 모양)
# ======================================================================
def draw_map(ax, xy, explained, names):
    for g in ["gay", "male", "female"]:
        idx = [i for i, c in enumerate(names) if GROUP_OF[c] == g]
        mk, col = MARKER[g]
        ax.scatter(xy[idx, 0], xy[idx, 1], s=80, marker=mk, color=col, edgecolor="black", label=G_KOR[g], zorder=3)
        if g != "gay":
            loop = idx + [idx[0]]
            ax.plot(xy[loop, 0], xy[loop, 1], color="gray", lw=0.8, ls="--", zorder=1)
    span = np.ptp(xy, axis=0)
    placed = []
    for i, c in enumerate(names):
        near = any(abs(xy[i, 0] - xy[k, 0]) < 0.25 * span[0] and abs(xy[i, 1] - xy[k, 1]) < 0.08 * span[1]
                   for k in placed)
        ax.annotate(c, xy[i], xytext=(5, -13) if near else (5, 5), textcoords="offset points", fontsize=8)
        placed.append(i)
    ax.axhline(0, color="lightgray", lw=0.6, zorder=0)
    ax.axvline(0, color="lightgray", lw=0.6, zorder=0)
    ax.set_xlim(xy[:, 0].min() - 0.06 * span[0], xy[:, 0].max() + 0.40 * span[0])   # 오른쪽 이름표가 칸 안에 들어오게
    ax.set_xlabel("차원 1")
    ax.set_ylabel("차원 2")
    ax.legend(frameon=False, loc="upper right", fontsize=8, handletextpad=0.2, markerscale=0.8)
    ax.text(0.0, -0.2, f"두 차원이 설명하는 비율 {explained:.0%}",
            transform=ax.transAxes, fontsize=8, color="dimgray")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)


# ════════════════════════════════════════════════════════════════════════
# ▶ 실행
# ════════════════════════════════════════════════════════════════════════
def main():
    base = find_base_folder(__file__)
    out_dir = os.path.join(base, "9. 결과", "통합", LIST_DIR, "빈도_P")
    D = load_distance(os.path.join(out_dir, "빈도_P_결과.xlsx"))
    names = list(D.index)

    # ── 군집 ────────────────────────────────────────────────────────
    results = {m: cluster(D, m) for m in COMPARE}
    Z, r = results[METHOD]
    table = merge_table(Z, names)
    h_mf = mf_height(table)
    compare = pd.DataFrame([{"연결법": COMPARE[m], "코페네틱 상관": round(results[m][1], 3),
                             "남성·여성 합류 높이": mf_height(merge_table(results[m][0], names)),
                             "마지막 묶음 높이": round(float(results[m][0][-1, 2]), 3),
                             "마지막 갈림": " | ".join(merge_table(results[m][0], names).iloc[-1][["무리 1", "무리 2"]])}
                            for m in COMPARE])

    # ── 그림 ────────────────────────────────────────────────────────
    set_korean_font()
    fig, ax = plt.subplots(figsize=(4.2, 3.4), dpi=300)
    draw_dendrogram(ax, Z, names, r, h_mf)
    fig.savefig(os.path.join(out_dir, "그림_덴드로그램.png"), bbox_inches="tight")
    plt.close(fig)

    xy, explained = classical_mds(D, names)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.2, 3.7), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.0]})
    draw_map(a1, xy, explained, names)
    draw_dendrogram(a2, Z, names, r, h_mf)
    for ax, lab in [(a1, "(a)"), (a2, "(b)")]:
        ax.text(-0.02, 1.06, lab, transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom", ha="left")
    fig.subplots_adjust(wspace=0.55)
    fig.savefig(os.path.join(out_dir, "그림_채널지도_덴드로그램.png"), bbox_inches="tight")
    plt.close(fig)

    # ── 엑셀 ────────────────────────────────────────────────────────
    legend = pd.DataFrame([
        ("묶이는 높이", "두 무리가 하나로 묶일 때의 거리. 평균 연결법에서는 두 무리에 속한 채널 쌍들의 평균 Jensen–Shannon 거리"),
        ("코페네틱 상관", "덴드로그램에서 두 채널이 묶이는 높이와 원래 거리 사이의 상관(36쌍). 1에 가까울수록 원래 거리를 잘 보존"),
        ("남성·여성 합류 높이", "남성 채널과 여성 채널이 처음 같은 무리가 되는 높이 (그림의 점선)"),
        ("연결법", "평균 = 쌍들의 평균 거리, 완전 = 가장 먼 쌍의 거리, 단일 = 가장 가까운 쌍의 거리"),
    ], columns=["기호", "뜻"])
    with pd.ExcelWriter(os.path.join(out_dir, "덴드로그램_결과.xlsx")) as w:
        table.to_excel(w, sheet_name="묶이는 순서", index=False)
        compare.to_excel(w, sheet_name="연결법 비교", index=False)
        legend.to_excel(w, sheet_name="기호 설명", index=False)

    # ── Print ──────────────────────────────────────────────────────
    print("=" * 72)
    print(f"평균 연결법(UPGMA) | 코페네틱 상관 r = {r:.3f} | 남성·여성 합류 높이 = {h_mf:.3f}")
    print("-" * 72)
    print(table.to_string(index=False))
    print("-" * 72)
    print(compare.to_string(index=False))
    print("=" * 72)
    print("저장:", out_dir)


if __name__ == "__main__":
    main()
