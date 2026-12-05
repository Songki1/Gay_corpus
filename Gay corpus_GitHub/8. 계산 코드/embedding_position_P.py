r"""
════════════════════════════════════════════════════════════════════════
 단어 임베딩으로 잰 상대 위치 P — 같은 핵심어를 세 집단이 "어떤 문맥에서" 쓰는가   (2026-11-10)
════════════════════════════════════════════════════════════════════════

■ 이 코드가 하는 일
  빈도 분석(frequency_position_P.py)은 핵심어를 "얼마나 자주" 고르는지를 비교했다.
  이 코드는 같은 핵심어를 세 집단이 "어떤 문맥에서" 쓰는지를 비교한다.
  예) '귀엽다'를 남성 동성애자 화자가 쓰는 문맥은 여성 화자의 문맥과 남성 화자의 문맥 중 어느 쪽에 가까운가?

  ① 공통 의미 공간 : 세 코퍼스를 합친 코퍼스로 Hamilton et al.(2016)의 SVD 임베딩을 학습
                     (PPMI 표 → SVD 300차원. 설정은 embedding_hamilton.py 와 같음)
  ② 집단별 용법 벡터: 핵심어 w 가 집단 X 에서 쓰인 자리들만 모아 문맥 단어 횟수를 세고(PPMI),
                     그것을 ①의 공간에 투영(fold-in)해 벡터 w@X 를 만든다.
                     → 같은 단어가 집단마다 벡터를 하나씩 가짐 (w@G, w@M, w@F)
                     (집단 표지를 붙여 한 공간에서 비교하는 방식: Dubossarsky et al., 2019의 temporal referencing)
  ③ 빈도 맞추기     : 쓰인 횟수가 많은 집단의 벡터일수록 안정적이라 거리가 작게 나오므로,
                     단어마다 세 집단에서 같은 횟수(세 집단 중 가장 적은 횟수)만큼만 무작위로 골라 벡터를 만든다.
  ④ 거리와 위치     : 단어마다 d_GF = 1 − cos(w@G, w@F),  d_GM = 1 − cos(w@G, w@M),  d_MF = 1 − cos(w@M, w@F)
                     → 핵심어 K개 평균 →  P = d_GF ÷ (d_GF + d_GM)     (빈도 분석과 같은 식, 0 = 여성, 1 = 남성)
  ⑤ 잡음 기준선      : 같은 집단의 자리를 반씩 나눠 만든 두 벡터 사이 거리(우연한 차이)와 비교해,
                     집단 사이 거리가 잡음보다 얼마나 큰지(초과 거리)를 함께 보고
  ⑥ 신뢰구간        : 채널 안에서 영상을 다시 뽑는 부트스트랩 (기본 1,000번) → P 의 95% 구간
  ⑦ 품사별 P, 단어별 P, 집단별 가까운 이웃 단어(해석용)
  ⑧ 그림 1개        : 품사별 P 점-구간 그림

■ 대상 핵심어
  unified_keywords.py 의 남성 480개 + 여성 562개 가운데, 세 집단 모두에서 MIN_TARGET(기본 20)번 이상 쓰인 단어.
  (세 집단 모두에 충분히 나와야 집단별 벡터를 만들 수 있음. 빈도 분석보다 K 가 작아지는 것은 이 때문)

■ 실행 방법 (.venv313 을 켠 상태로 "8. 계산 코드" 폴더에서)
     python embedding_position_P.py                      ← 기본: 목록_p05, 최소 빈도 20, 부트스트랩 1,000번
     python embedding_position_P.py --reps 100           ← 빨리 시험해 볼 때
     python embedding_position_P.py --min-target 50      ← 민감도 분석 (최소 빈도 50)
  필요한 라이브러리: numpy, scipy, pandas, matplotlib, openpyxl
     (없으면  uv pip install numpy scipy pandas matplotlib openpyxl)
  실행 시간: 처음에는 SVD 학습 몇 분 + 부트스트랩 몇 분. SVD 는 저장해 두었다가 다음 실행부터 불러옴.

■ 입력
  9. 결과/통합/목록_p05/남성_핵심어.csv, 여성_핵심어.csv     ← unified_keywords.py 결과
  6. 형태소 분석/<채널 9개>/*_형태소.txt                      ← 영상별 형태소 파일

■ 출력 (9. 결과/통합/목록_p05/임베딩_P/)
  임베딩_P_결과.xlsx  (시트: 요약 / 잡음 기준선 / 단어별 / 이웃 단어 / 설정 / 기호 설명)
  그림_임베딩_P_품사별.png
  model_pooled_svd.npz  (학습한 공간 — 지우면 다시 학습)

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
import time                                # 걸린 시간 표시 (기본)
from collections import Counter            # 토큰 세기 (기본)
import numpy as np                         # 계산 (설치 필요)
import pandas as pd                        # 표 (설치 필요)
from scipy import sparse                   # 희소 행렬 (설치 필요)
from scipy.sparse.linalg import svds       # SVD (설치 필요)
import matplotlib                          # 그림 (설치 필요)
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager


# ════════════════════════════════════════════════════════════════════════
# 1️⃣ 설정값
# ════════════════════════════════════════════════════════════════════════
DEFAULT_LIST_DIR = "목록_p05"
DEFAULT_REPS = 1000                         # 부트스트랩 반복 수
DEFAULT_MIN_TARGET = 20                     # 대상 핵심어: 세 집단 모두에서 이 횟수 이상
N_POINT = 50                                # 점추정: 빈도 맞추기(무작위 선택)를 몇 번 되풀이해 평균할지
N_NOISE = 20                                # 잡음 기준선: 반으로 나누기를 몇 번 되풀이해 평균할지
SEED = 20261110
# ── Hamilton et al.(2016) 설정 (embedding_hamilton.py 와 같음) ──
WINDOW = 4                                  # 문맥 창: 양쪽 4단어 (자막 한 줄 안에서만)
DIM = 300                                   # 차원
CDS = 0.75                                  # 문맥 분포 평활
EIG = 0.5                                   # SVD 고유값 가중치 γ
MIN_COUNT = 5                               # 이 빈도 미만 토큰은 어휘에서 제외
PUNCT_TAGS = {"SF", "SP", "SS", "SE", "SO", "SW"}
# ── 해석용 ──
NN_K = 5                                    # 단어별 가까운 이웃 수
NN_MIN = 20                                 # 이웃 후보: 합친 코퍼스에서 이 빈도 이상인 내용어
NN_TAGS = {"NNG", "VV", "VA", "MAG", "IC"}
GROUPS = ["gay", "male", "female"]
G_KOR = {"gay": "게이", "male": "남성", "female": "여성"}
CHANNELS = {"gay": ["mangwondaek", "hyugayso", "seoksiwon"],
            "male": ["bts", "seventeen", "boynextdoor"],
            "female": ["ive", "illit", "lesserafim"]}
POS_ORDER = ["전체", "명사", "동사", "형용사", "부사", "감탄사"]
FONT_CANDIDATES = ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans KR"]


# ════════════════════════════════════════════════════════════════════════
# 2️⃣ 함수
# ════════════════════════════════════════════════════════════════════════

# ======================================================================
# read_options: 실행 옵션 읽기
#   [받는 값] argv ← sys.argv[1:]
# ======================================================================
def read_options(argv):
    def val(name, default, cast):
        return cast(argv[argv.index(name) + 1]) if name in argv else default
    return (val("--list-dir", DEFAULT_LIST_DIR, str), val("--reps", DEFAULT_REPS, int),
            val("--min-target", DEFAULT_MIN_TARGET, int), "--no-save" not in argv)


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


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
# ======================================================================
def load_keywords(list_path):
    parts = []
    for fname, side in [("남성_핵심어.csv", "남성"), ("여성_핵심어.csv", "여성")]:
        p = os.path.join(list_path, fname)
        if not os.path.exists(p):
            raise SystemExit(f"목록 파일이 없습니다: {p}\n먼저 unified_keywords.py 를 실행하세요.")
        t = pd.read_csv(p, encoding="utf-8-sig")[["token", "word", "pos"]]
        t["side"] = side
        parts.append(t)
    return pd.concat(parts, ignore_index=True)


# ======================================================================
# read_corpus: 영상 형태소 파일 읽기
#   [받는 값] base ← find_base_folder
#   [돌려주는 값] lines = [(집단, 채널, 영상 번호, [토큰, ...]), ...]   한 줄 = 자막 한 줄
#                 videos = {집단: 영상마다 채널 이름 배열}
# ======================================================================
def read_corpus(base):
    lines, videos = [], {}
    for g in GROUPS:
        chs = []
        for ch in CHANNELS[g]:
            files = sorted(glob.glob(os.path.join(base, "6. 형태소 분석", ch, "*_형태소.txt")))
            if not files:
                raise SystemExit(f"영상 형태소 파일이 없습니다: 6. 형태소 분석/{ch}")
            for fn in files:
                vid = len(chs)
                chs.append(ch)
                with open(fn, encoding="utf-8") as f:
                    for line in f:
                        toks = [t for t in line.split() if "/" in t and t.rsplit("/", 1)[1] not in PUNCT_TAGS]
                        if toks:
                            lines.append((g, ch, vid, toks))
        videos[g] = np.array(chs)
    return lines, videos


# ======================================================================
# build_cooc: 합친 코퍼스의 함께 나온 횟수 표 + 핵심어 "자리마다" 문맥 횟수 표
#   [받는 값] lines ← read_corpus,  targets ← 대상 핵심어 token 목록
#   [계산] 어휘 = 합친 코퍼스에서 MIN_COUNT 이상 (어휘 밖 토큰은 먼저 빼고 창을 잡음)
#          C[i, j] = 단어 i 의 앞뒤 WINDOW 칸 안에 문맥 j 가 나온 횟수 (같은 자막 줄 안)
#          핵심어가 나온 자리마다, 그 자리의 문맥 횟수를 한 줄(행)로 따로 저장 → occ[집단]
#   [돌려주는 값] vocab, cnt, C(희소 V × V), occ[집단] = {"O": 자리 × V 희소 행렬, "word": 자리마다 핵심어 번호,
#                 "vid": 자리마다 영상 번호}
# ======================================================================
def build_cooc(lines, targets):
    cnt = Counter(t for _, _, _, toks in lines for t in toks)
    vocab = sorted((t for t, c in cnt.items() if c >= MIN_COUNT), key=lambda t: (-cnt[t], t))
    idx = {t: i for i, t in enumerate(vocab)}
    V = len(vocab)
    # 토큰을 한 줄로 이어 붙인 배열들 (어휘 밖 토큰은 먼저 뺌)
    arrs = [np.array([idx[t] for t in toks if t in idx], dtype=np.int64) for _, _, _, toks in lines]
    tok = np.concatenate(arrs)                                         # 토큰 번호
    sid = np.repeat(np.arange(len(arrs)), [len(a) for a in arrs])      # 자막 줄 번호
    grp = np.repeat([GROUPS.index(g) for g, _, _, _ in lines], [len(a) for a in arrs])   # 집단 번호
    vid = np.repeat([v for _, _, v, _ in lines], [len(a) for a in arrs])                  # 영상 번호
    # 핵심어 자리 표시: 자리마다 핵심어 번호(아니면 −1)
    tmap = np.full(V, -1, dtype=np.int64)
    for k, t in enumerate(targets):
        if t in idx:
            tmap[idx[t]] = k
    kword = tmap[tok]
    occ_id = np.full(len(tok), -1, dtype=np.int64)                     # 집단 안에서의 자리 번호
    for gi in range(len(GROUPS)):
        m = (kword >= 0) & (grp == gi)
        occ_id[m] = np.arange(m.sum())
    # 같은 줄 안에서 거리 1 ~ WINDOW 인 쌍 (양쪽 방향)
    rows, cols = [], []
    for d in range(1, WINDOW + 1):
        same = sid[:-d] == sid[d:]
        a = np.arange(len(tok) - d)[same]
        b = a + d
        rows += [a, b]                                                 # 자리 번호로 모아 둠
        cols += [b, a]
    ra, rb = np.concatenate(rows), np.concatenate(cols)               # ra 자리의 문맥이 rb 자리 토큰
    C = sparse.coo_matrix((np.ones(len(ra)), (tok[ra], tok[rb])), shape=(V, V)).tocsr()
    occ = {}
    for gi, g in enumerate(GROUPS):
        m = (kword[ra] >= 0) & (grp[ra] == gi)
        n_occ = int(((kword >= 0) & (grp == gi)).sum())
        O = sparse.coo_matrix((np.ones(int(m.sum())), (occ_id[ra[m]], tok[rb[m]])), shape=(n_occ, V)).tocsr()
        pos = np.where((kword >= 0) & (grp == gi))[0]                  # 자리 번호 순서 = occ_id 순서
        occ[g] = {"O": O, "word": kword[pos], "vid": vid[pos]}
    return vocab, cnt, C, occ


# ======================================================================
# context_prob: 문맥 분포 (평활 0.75) — PPMI 의 분모
#   [받는 값] C ← build_cooc
# ======================================================================
def context_prob(C):
    c_sum = np.asarray(C.sum(axis=0)).ravel() ** CDS
    return c_sum / c_sum.sum()


# ======================================================================
# ppmi: 횟수 표 → PPMI 표
#   [받는 값] M ← 횟수 희소 행렬(행 = 단어 또는 용법),  p_c ← context_prob
#   [계산] PMI(w, c) = log( P(c | w) ÷ P_α(c) ),  음수는 0
# ======================================================================
def ppmi(M, p_c):
    M = sparse.csr_matrix(M, dtype=np.float64)
    rs = np.asarray(M.sum(axis=1)).ravel()
    M = M.tocoo()
    with np.errstate(divide="ignore"):
        val = np.log(M.data / (rs[M.row] * p_c[M.col]))
    keep = val > 0
    return sparse.csr_matrix((val[keep], (M.row[keep], M.col[keep])), shape=M.shape)


# ======================================================================
# train_space: 합친 코퍼스 PPMI → SVD (공통 의미 공간)
#   [받는 값] C ← build_cooc,  p_c ← context_prob,  cache ← 저장 파일 경로,  vocab_len ← 확인용
#   [돌려주는 값] (W = 단어 벡터 U·Σ^γ, P = 투영 행렬 Vᵀᵀ·Σ^(γ−1))
#       새 횟수 행 m 의 벡터 = PPMI(m) @ P   (M = UΣVᵀ 이므로 M·V·Σ^(γ−1) = U·Σ^γ)
# ======================================================================
def train_space(C, p_c, cache, vocab_len):
    if os.path.exists(cache):
        z = np.load(cache)
        if int(z["V"]) == vocab_len:
            log("저장해 둔 공간을 불러옴: " + os.path.basename(cache))
            return z["W"], z["P"]
    log(f"SVD 학습 중 (어휘 {vocab_len:,}개, {DIM}차원) …")
    M = ppmi(C, p_c)
    U, S, Vt = svds(M, k=DIM, random_state=0)
    order = np.argsort(-S)
    U, S, Vt = U[:, order], S[order], Vt[order]
    W = U * S ** EIG
    P = Vt.T * S ** (EIG - 1)
    np.savez_compressed(cache, W=W, P=P, V=vocab_len)
    return W, P


# ======================================================================
# usage_vectors: 집단별 용법 벡터 만들기 (한 번)
#   [받는 값] occ ← build_cooc,  K ← 대상 핵심어 수,  P, p_c ← 공간,  weights ← {집단: 영상별 가중치} (부트스트랩),
#             rng ← 난수
#   [계산] 단어마다 세 집단의 쓰인 자리(가중치만큼 복제) 중 가장 적은 집단의 수 n 을 정하고,
#          각 집단에서 n 자리를 무작위로 골라 문맥 횟수를 더함 → PPMI → 공간에 투영 → 길이 1로
#   [돌려주는 값] vec[집단] = K × DIM (쓸 수 없는 단어는 nan),  n_used = 단어마다 n
# ======================================================================
def usage_vectors(occ, K, P, p_c, weights, rng):
    pools = {}
    for g in GROUPS:
        w = weights[g][occ[g]["vid"]].astype(np.int64)            # 자리마다 그 영상이 뽑힌 횟수
        pool = np.repeat(np.arange(len(w)), w)                     # 뽑힌 횟수만큼 자리를 복제
        pools[g] = pool, occ[g]["word"][pool]
    n_by_g = np.vstack([np.bincount(pools[g][1], minlength=K) for g in GROUPS])
    n_used = n_by_g.min(axis=0)
    vec = {}
    for g in GROUPS:
        pool, wid = pools[g]
        order = np.argsort(wid, kind="stable")
        pool, wid = pool[order], wid[order]
        starts = np.searchsorted(wid, np.arange(K))
        rows_r, rows_c = [], []
        for k in range(K):
            n = n_used[k]
            if n == 0:
                continue
            cand = pool[starts[k]:starts[k] + n_by_g[GROUPS.index(g), k]]
            pick = rng.choice(cand, size=n, replace=False) if len(cand) > n else cand
            rows_r.append(np.full(len(pick), k))
            rows_c.append(pick)
        S = sparse.coo_matrix((np.ones(sum(map(len, rows_c))), (np.concatenate(rows_r), np.concatenate(rows_c))),
                              shape=(K, occ[g]["O"].shape[0])).tocsr()
        counts = S @ occ[g]["O"]                                    # K × V 문맥 횟수 (자리를 고른 만큼)
        X = np.asarray((ppmi(counts, p_c) @ P))
        norm = np.linalg.norm(X, axis=1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            X = X / norm
        X[(n_used == 0) | (norm.ravel() == 0)] = np.nan
        vec[g] = X
    return vec, n_used


# ======================================================================
# distances: 단어마다 세 거리 (1 − 코사인)
#   [받는 값] vec ← usage_vectors
# ======================================================================
def distances(vec):
    cos = lambda a, b: np.sum(vec[a] * vec[b], axis=1)
    return {"d_GF": 1 - cos("gay", "female"), "d_GM": 1 - cos("gay", "male"), "d_MF": 1 - cos("male", "female")}


# ======================================================================
# summarize: 단어별 거리 → 품사마다 평균 거리와 P
#   [받는 값] d ← distances,  pos_idx ← {품사: 단어 번호}
# ======================================================================
def summarize(d, pos_idx):
    out = {}
    for p, ix in pos_idx.items():
        m = {k: float(np.nanmean(v[ix])) for k, v in d.items()}
        m["P"] = m["d_GF"] / (m["d_GF"] + m["d_GM"])
        out[p] = m
    return out


# ======================================================================
# noise_baseline: 잡음 기준선 — 같은 집단 안에서도 벡터는 우연히 얼마나 다른가
#   [받는 값] occ ← build_cooc,  K ← 대상 수,  P, p_c ← 공간,  pos_idx ← 품사별 번호,  rng,  reps ← 반복 수
#   [계산] 단어마다 h = (세 집단 중 가장 적은 횟수) ÷ 2
#          집단마다 그 단어 자리를 섞어 서로 겹치지 않는 두 묶음(A, B, 각 h 자리)으로 나눔
#          집단 안 거리 = 1 − cos(X_A, X_B)          ← 같은 집단인데도 생기는 우연한 차이(잡음)
#          집단 사이 거리 = 1 − cos(X_A, Y_B)        ← 같은 크기(h)로 잰 두 집단의 차이
#          초과 거리 = 집단 사이 거리 − (두 집단의 집단 안 거리 평균)   ← 잡음을 넘는 진짜 차이
#   [돌려주는 값] 표 (품사 × 거리 종류)
# ======================================================================
def noise_baseline(occ, K, P, p_c, pos_idx, rng, reps):
    by_word = {g: [np.where(occ[g]["word"] == k)[0] for k in range(K)] for g in GROUPS}
    h = np.array([min(len(by_word[g][k]) for g in GROUPS) for k in range(K)]) // 2

    def vecs(g, picks):
        rr = np.concatenate([np.full(len(p), k) for k, p in enumerate(picks)])
        cc = np.concatenate(picks)
        S = sparse.coo_matrix((np.ones(len(cc)), (rr, cc)), shape=(K, occ[g]["O"].shape[0])).tocsr()
        X = np.asarray(ppmi(S @ occ[g]["O"], p_c) @ P)
        n = np.linalg.norm(X, axis=1, keepdims=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            return X / np.where(n == 0, np.nan, n)

    pairs = {"안_게이": ("gay", "gay"), "안_남성": ("male", "male"), "안_여성": ("female", "female"),
             "사이_게이여성": ("gay", "female"), "사이_게이남성": ("gay", "male"), "사이_남성여성": ("male", "female")}
    acc = {k: [] for k in pairs}
    for _ in range(reps):
        A, B = {}, {}
        for g in GROUPS:
            pa, pb = [], []
            for k in range(K):
                perm = rng.permutation(by_word[g][k])
                pa.append(perm[:h[k]])
                pb.append(perm[h[k]:2 * h[k]])
            A[g], B[g] = vecs(g, pa), vecs(g, pb)
        for name, (x, y) in pairs.items():
            acc[name].append(1 - np.sum(A[x] * B[y], axis=1))           # 단어별 거리
    d = {k: np.nanmean(v, axis=0) for k, v in acc.items()}
    rows = []
    for p, ix in pos_idx.items():
        m = {k: float(np.nanmean(v[ix])) for k, v in d.items()}
        m["초과_게이여성"] = m["사이_게이여성"] - (m["안_게이"] + m["안_여성"]) / 2
        m["초과_게이남성"] = m["사이_게이남성"] - (m["안_게이"] + m["안_남성"]) / 2
        m["초과_남성여성"] = m["사이_남성여성"] - (m["안_남성"] + m["안_여성"]) / 2
        rows.append({"품사": p, **{k: round(v, 3) for k, v in m.items()}})
    return pd.DataFrame(rows)


# ======================================================================
# boot_weights: 채널 안에서 영상을 다시 뽑는 가중치
#   [받는 값] ch ← videos[g] (영상마다 채널),  rng
# ======================================================================
def boot_weights(ch, rng):
    w = np.zeros(len(ch), dtype=np.int64)
    for c in np.unique(ch):
        idx = np.where(ch == c)[0]
        w[idx] = rng.multinomial(len(idx), np.full(len(idx), 1 / len(idx)))
    return w


# ======================================================================
# neighbors: 집단별 용법 벡터의 가까운 이웃 단어 (해석용)
#   [받는 값] vec ← usage_vectors (점추정 1회분),  W ← 공간,  vocab, cnt ← build_cooc,  targets, words ← 대상 목록
# ======================================================================
def neighbors(vec, W, vocab, cnt, targets, words):
    cand = [i for i, t in enumerate(vocab) if cnt[t] >= NN_MIN and t.rsplit("/", 1)[1] in NN_TAGS]
    Wc = W[cand] / np.linalg.norm(W[cand], axis=1, keepdims=True)
    show = lambda t: t.rsplit("/", 1)[0] + ("다" if t.rsplit("/", 1)[1] in ("VV", "VA") else "")
    rows = []
    for k, t in enumerate(targets):
        row = {"단어": words[k]}
        for g in GROUPS:
            v = vec[g][k]
            if np.isnan(v).any():
                row[G_KOR[g]] = ""
                continue
            sims = Wc @ v
            top = [vocab[cand[i]] for i in np.argsort(-sims) if vocab[cand[i]] != t][:NN_K]
            row[G_KOR[g]] = ", ".join(show(x) for x in top)
        rows.append(row)
    return pd.DataFrame(rows)


# ======================================================================
# set_korean_font, draw_pos: 그림 (frequency_position_P.py 와 같은 모양)
# ======================================================================
def set_korean_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in FONT_CANDIDATES:
        if name in have:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False


def draw_pos(summ, path):
    fig, ax = plt.subplots(figsize=(6.5, 3.6), dpi=300)
    ys = np.arange(len(summ))[::-1]
    apa = lambda v: f"{v:.2f}".replace("0.", ".", 1)
    for y, (_, r) in zip(ys, summ.iterrows()):
        whole = r["품사"] == "전체"
        ax.plot([r["P_low"], r["P_high"]], [y, y], color="black", lw=1.4)
        ax.scatter(r["P"], y, s=80 if whole else 50, color="black", zorder=3, marker="D" if whole else "o")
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
if __name__ == "__main__":
    list_dir, reps, min_target, save = read_options(sys.argv[1:])         # 함수 read_options
    base = find_base_folder(__file__)                                      # 함수 find_base_folder
    list_path = os.path.join(base, "9. 결과", "통합", list_dir)
    out = os.path.join(list_path, "임베딩_P")
    os.makedirs(out, exist_ok=True)
    keywords = load_keywords(list_path)                                    # 함수 load_keywords

    log("영상 형태소 파일 읽는 중 …")
    lines, videos = read_corpus(base)                                      # 함수 read_corpus
    freq = {g: Counter(t for gg, _, _, toks in lines if gg == g for t in toks) for g in GROUPS}

    # 대상: 세 집단 모두에서 min_target 이상
    keep = [min(freq[g][t] for g in GROUPS) >= min_target for t in keywords["token"]]
    kw = keywords[keep].reset_index(drop=True)
    targets, K = list(kw["token"]), len(kw)
    log(f"대상 핵심어 {K}개 (전체 {len(keywords)}개 중 세 집단 모두 {min_target}회 이상) — "
        + ", ".join(f"{p} {int((kw.pos == p).sum())}" for p in POS_ORDER[1:]))

    log("함께 나온 횟수 세는 중 …")
    vocab, cnt, C, occ = build_cooc(lines, targets)                        # 함수 build_cooc
    p_c = context_prob(C)                                                  # 함수 context_prob
    W, P = train_space(C, p_c, os.path.join(out, "model_pooled_svd.npz"), len(vocab))   # 함수 train_space
    pos_idx = {"전체": np.arange(K)}
    for p in POS_ORDER[1:]:
        pos_idx[p] = np.where(kw["pos"].values == p)[0]
    rng = np.random.default_rng(SEED)
    ones = {g: np.ones(len(videos[g]), dtype=np.int64) for g in GROUPS}

    # ① 점추정: 빈도 맞추기 무작위 선택을 N_POINT 번 되풀이해 단어별 거리를 평균
    log(f"점추정 ({N_POINT}번 평균) …")
    acc = []
    for i in range(N_POINT):
        vec, n_used = usage_vectors(occ, K, P, p_c, ones, rng)             # 함수 usage_vectors
        acc.append(distances(vec))                                         # 함수 distances
        if i == 0:
            nn = neighbors(vec, W, vocab, cnt, targets, list(kw["word"]))  # 함수 neighbors
    d_point = {k: np.nanmean([a[k] for a in acc], axis=0) for k in acc[0]}
    point = summarize(d_point, pos_idx)                                    # 함수 summarize

    # ①-2 잡음 기준선 (같은 집단을 반으로 나눈 거리와 비교)
    log(f"잡음 기준선 ({N_NOISE}번 평균) …")
    noise = noise_baseline(occ, K, P, p_c, pos_idx, rng, N_NOISE)          # 함수 noise_baseline

    # ② 부트스트랩
    log(f"부트스트랩 {reps:,}번 …")
    bootP = {p: [] for p in pos_idx}
    t0 = time.time()
    for r in range(reps):
        wts = {g: boot_weights(videos[g], rng) for g in GROUPS}            # 함수 boot_weights
        vec, _ = usage_vectors(occ, K, P, p_c, wts, rng)
        s = summarize(distances(vec), pos_idx)
        for p in pos_idx:
            bootP[p].append(s[p]["P"])
        if r == 0 or (r + 1) % 100 == 0:
            log(f"  {r + 1}/{reps}  (1번에 약 {(time.time() - t0) / (r + 1):.1f}초)")

    rows = []
    for p in pos_idx:
        lo, hi = np.percentile(bootP[p], [2.5, 97.5])
        rows.append({"품사": p, "K": len(pos_idx[p]), "P": round(point[p]["P"], 3), "P_low": round(lo, 3),
                     "P_high": round(hi, 3), "d_GF": round(point[p]["d_GF"], 3), "d_GM": round(point[p]["d_GM"], 3),
                     "d_MF": round(point[p]["d_MF"], 3)})
    summ = pd.DataFrame(rows)

    per = kw[["word", "token", "pos", "side"]].copy()
    per["freq_게이"] = [freq["gay"][t] for t in targets]
    per["freq_남성"] = [freq["male"][t] for t in targets]
    per["freq_여성"] = [freq["female"][t] for t in targets]
    per["n_used"] = n_used
    for k in ["d_GF", "d_GM", "d_MF"]:
        per[k] = np.round(d_point[k], 3)
    per["P_word"] = np.round(d_point["d_GF"] / (d_point["d_GF"] + d_point["d_GM"]), 3)
    per["가까운 쪽"] = np.where(per["d_GM"] < per["d_GF"], "남성", "여성")

    # ③ 화면 출력
    print("=" * 76)
    print(f"목록: {list_dir} | 대상 K = {K} (세 집단 모두 {min_target}회 이상) | 어휘 {len(vocab):,} | "
          f"부트스트랩 {reps:,}번 | 씨앗 {SEED}")
    print("-" * 76)
    for _, r in summ.iterrows():
        print(f"[{r['품사']}] K={r['K']:>4}  P = {r['P']:.3f} [{r['P_low']:.3f}, {r['P_high']:.3f}]   "
              f"(d_GF {r['d_GF']:.3f}, d_GM {r['d_GM']:.3f}, d_MF {r['d_MF']:.3f})")
    print("-" * 76)
    print(f"단어별: 남성 쪽에 가까운 단어 {int((per['가까운 쪽'] == '남성').sum())}개, "
          f"여성 쪽 {int((per['가까운 쪽'] == '여성').sum())}개")
    print("-" * 76)
    print("잡음 기준선 (단어마다 절반 크기로 잰 거리)")
    for _, r in noise.iterrows():
        print(f"[{r['품사']}] 집단 안: 게이 {r['안_게이']:.3f}, 남성 {r['안_남성']:.3f}, 여성 {r['안_여성']:.3f} | "
              f"집단 사이: 게이–여성 {r['사이_게이여성']:.3f}, 게이–남성 {r['사이_게이남성']:.3f}, "
              f"남성–여성 {r['사이_남성여성']:.3f} | 초과: G–F {r['초과_게이여성']:.3f}, "
              f"G–M {r['초과_게이남성']:.3f}, M–F {r['초과_남성여성']:.3f}")
    print("=" * 76)

    # ④ 저장
    if save:
        setting = pd.DataFrame([
            ("목록 폴더", list_dir), ("대상 최소 빈도(세 집단 모두)", min_target), ("대상 핵심어 K", K),
            ("공간", "세 코퍼스를 합친 코퍼스의 PPMI-SVD (Hamilton et al., 2016)"),
            ("문맥 창", f"양쪽 {WINDOW}단어, 자막 한 줄 안"), ("차원", DIM), ("문맥 분포 평활", CDS),
            ("고유값 가중치 γ", EIG), ("어휘 최소 빈도", MIN_COUNT), ("어휘 수", len(vocab)),
            ("점추정 반복(빈도 맞추기)", N_POINT), ("부트스트랩", f"채널 안 영상 복원추출 {reps}번"), ("씨앗", SEED),
        ], columns=["항목", "값"])
        sym = pd.DataFrame([
            ("w@X", "핵심어 w 가 집단 X 에서 쓰인 자리들의 문맥(PPMI)을 공통 공간에 투영한 벡터"),
            ("d_GF, d_GM, d_MF", "1 − cos(w@G, w@F) 등. 단어마다 구한 뒤 K개 평균"),
            ("P", "d_GF ÷ (d_GF + d_GM). 0 = 여성의 문맥과 같음, 1 = 남성의 문맥과 같음"),
            ("n_used", "빈도 맞추기: 세 집단에서 똑같이 고른 자리 수 (세 집단 중 가장 적은 횟수)"),
            ("P_word", "단어 하나의 P"),
            ("안_*", "잡음 기준선: 같은 집단의 자리를 겹치지 않게 반씩 나눠 만든 두 벡터 사이 거리 (우연한 차이)"),
            ("사이_*", "같은 절반 크기로 만든 두 집단 벡터 사이 거리"),
            ("초과_*", "사이 거리 − 두 집단의 안 거리 평균. 0보다 크면 잡음을 넘는 집단 차이"),
            ("이웃 단어", f"집단별 용법 벡터와 코사인이 가장 큰 단어 {NN_K}개 (합친 코퍼스 빈도 {NN_MIN} 이상 내용어)"),
        ], columns=["기호", "뜻"])
        with pd.ExcelWriter(os.path.join(out, "임베딩_P_결과.xlsx"), engine="openpyxl") as w:
            summ.to_excel(w, sheet_name="요약", index=False)
            noise.to_excel(w, sheet_name="잡음 기준선", index=False)
            per.sort_values("P_word").to_excel(w, sheet_name="단어별", index=False)
            nn.to_excel(w, sheet_name="이웃 단어", index=False)
            setting.to_excel(w, sheet_name="설정", index=False)
            sym.to_excel(w, sheet_name="기호 설명", index=False)
        set_korean_font()                                                  # 함수 set_korean_font
        draw_pos(summ, os.path.join(out, "그림_임베딩_P_품사별.png"))      # 함수 draw_pos
        print("저장:", out)
