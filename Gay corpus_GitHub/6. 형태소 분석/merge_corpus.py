# ═══════════════════════════════════════════════════════════════════════
#  집단별 코퍼스 합치기 — 게이·남성·여성 각각 채널 3개를 하나의 빈도표로
# ═══════════════════════════════════════════════════════════════════════
#
# ■ 이 코드가 하는 일
#   merge_gay_corpus.py 와 같은 방식을 세 집단에 똑같이 적용한다.
#   채널별 형태소 분석 결과(6. 형태소 분석/<채널>/*_형태소.txt)를 읽어
#   집단마다 하나의 빈도표로 합친다.
#   형태소 분석을 다시 하지 않고, 이미 만든 영상별 결과 파일을 그대로 읽는다.
#   → 채널별 빈도표와 숫자가 정확히 일치한다 (Kiwi 버전 차이가 생기지 않음).
#
# ■ 입력과 출력
#   입력 : 6. 형태소 분석/<채널>/*_형태소.txt          (채널 9개)
#   출력 : 6. 형태소 분석/게이 freq/gay_merged_freq.csv
#          6. 형태소 분석/남자 freq/male_merged_freq.csv
#          6. 형태소 분석/여자 freq/female_merged_freq.csv
#          6. 형태소 분석/merged_summary.csv           (집단·채널별 영상 수, 토큰 수, TTR, STTR)
#
# ■ 합칠 때의 기준 (세 집단 모두 같음)
#   - 집단 안 세 채널의 영상을 업로드 날짜순으로 한 줄로 세운 뒤 8구획으로 나눈다 (채널별 코드와 같은 방식)
#   - Range, Juilland's D, DP 는 합친 코퍼스 전체를 기준으로 다시 계산한다
#   - 채널별 빈도(freq_채널), 1만 토큰당 빈도(per10k_채널), 몇 개 채널에 나왔는지(channels)도 함께 적는다
#
# ■ 주의
#   채널 크기가 달라서 합친 빈도는 큰 채널의 영향을 많이 받는다
#   (게이: 석시원 55%, 남성: BOYNEXTDOOR 42%, 여성: IVE 46%).
#   channels 칸(1 ~ 3)과 채널별 per10k 를 함께 보고, 한 채널에서만 많이 나온 형태소인지 확인할 것.
#
# ■ 실행:  python merge_corpus.py   (이 파일은 "6. 형태소 분석" 폴더 안에 둘 것)
#          특정 집단만 합치려면:  python merge_corpus.py gay   (gay / male / female)
# ═══════════════════════════════════════════════════════════════════════

import os
import re
import sys
import csv
import math
from collections import Counter

# ═════════════════════════════════════════════
# 1️⃣ 설정
# ═════════════════════════════════════════════
MORPH_ROOT = os.path.dirname(os.path.abspath(__file__))        # 이 코드가 있는 폴더 = "6. 형태소 분석"

# 집단 → (채널 폴더 이름들, 결과를 저장할 폴더, 결과 파일 이름)
GROUPS = {
    "gay":    (["mangwondaek", "hyugayso", "seoksiwon"], "게이 freq", "gay_merged_freq.csv"),
    "male":   (["bts", "seventeen", "boynextdoor"],      "남자 freq", "male_merged_freq.csv"),
    "female": (["ive", "illit", "lesserafim"],           "여자 freq", "female_merged_freq.csv"),
}
SUMMARY_FILE = os.path.join(MORPH_ROOT, "merged_summary.csv")
N_SECTIONS = 8                                                  # 채널별 코드와 같은 8구획
CHUNK = 1000                                                    # STTR: 1,000토큰마다 TTR 평균

# 전지은(2014) <표 2> 품사 분류 — 채널별 코드와 같은 표
POS_GROUP = {
    "NNG": "일반명사", "NP": "대명사", "NNB": "의존명사",
    "VV": "동사", "VA": "형용사", "VX": "보조용언",
    "MAG": "일반부사", "MAJ": "접속부사", "IC": "감탄사",
    "EF": "종결어미", "EC": "연결어미",
    "JKS": "조사", "JKC": "조사", "JKG": "조사", "JKO": "조사", "JKB": "조사",
    "JKV": "조사", "JKQ": "조사", "JX": "조사", "JC": "조사",
}

# 토큰 끝의 "/품사" 모양 (예: /NNG, /VA, /W_URL)
TAG_END = re.compile(r"/[A-Z][A-Z_]*$")


# ═════════════════════════════════════════════
# 2️⃣ 도구 함수
# ═════════════════════════════════════════════
def read_tokens(path):
    """형태소 파일 하나 → 토큰 목록.
    Kiwi는 '케로로 중사/NNP' 처럼 띄어쓰기가 들어간 고유명사를 한 토큰으로 내놓으므로,
    띄어쓰기로 자른 조각 중 '/품사'로 끝나지 않는 조각은 다음 조각과 다시 이어 붙인다."""
    tokens = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            buf = []
            for piece in line.split():
                buf.append(piece)
                if TAG_END.search(piece):          # '/품사'로 끝나면 토큰 하나 완성
                    tokens.append(" ".join(buf))
                    buf = []
    return tokens


def juilland_d(counts):
    """Juilland's D = 1 − V ÷ √(n − 1)   (1에 가까울수록 고르게 분포)"""
    n = len(counts)
    mean = sum(counts) / n
    if mean == 0:
        return 0.0
    sd = math.sqrt(sum((c - mean) ** 2 for c in counts) / n)
    return 1 - (sd / mean) / math.sqrt(n - 1)


def sttr_of(tokens):
    """1,000토큰마다 TTR을 구해 평균 (마지막 자투리는 제외)"""
    ttrs = [len(set(tokens[i:i + CHUNK])) / CHUNK * 100 for i in range(0, len(tokens) - CHUNK + 1, CHUNK)]
    return sum(ttrs) / len(ttrs) if ttrs else float("nan")


# ═════════════════════════════════════════════
# 3️⃣ 집단 하나 합치기
# ═════════════════════════════════════════════
def merge_group(group, channels, out_folder, out_name, summary):
    videos = []                                     # [(날짜, 채널, 영상ID, [토큰...]), ...]
    for ch in channels:
        folder = os.path.join(MORPH_ROOT, ch)
        for name in os.listdir(folder):
            if not name.endswith("_형태소.txt"):     # _정제.txt 등 다른 파일은 무시
                continue
            date, rest = name.split("_", 1)        # '날짜_영상ID_제목_형태소.txt'
            videos.append((date, ch, rest[:11], read_tokens(os.path.join(folder, name))))

    videos.sort(key=lambda v: (v[0], v[1], v[2]))  # 업로드 날짜순 (같은 날이면 채널·ID 순)

    # ── 빈도·기본 통계 ──
    all_tokens = [t for v in videos for t in v[3]]
    freq = Counter(all_tokens)
    n_tokens, n_types = len(all_tokens), len(freq)
    ch_freq = {ch: Counter(t for v in videos if v[1] == ch for t in v[3]) for ch in channels}
    ch_size = {ch: sum(ch_freq[ch].values()) for ch in channels}

    # ── 산포도 ──
    sec_size = math.ceil(n_tokens / N_SECTIONS)
    sections = [Counter(all_tokens[i * sec_size:(i + 1) * sec_size]) for i in range(N_SECTIONS)]
    video_counters = [Counter(v[3]) for v in videos]
    video_sizes = [len(v[3]) for v in videos]

    def gries_dp(token, total):
        return 0.5 * sum(abs(vc[token] / total - size / n_tokens) for vc, size in zip(video_counters, video_sizes))

    # ── 빈도표 저장: 앞 13칸은 채널별 빈도표와 같은 형식, 뒤에 채널 정보 칸 ──
    os.makedirs(os.path.join(MORPH_ROOT, out_folder), exist_ok=True)
    out_file = os.path.join(MORPH_ROOT, out_folder, out_name)
    with open(out_file, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "token", "form", "tag", "pos_group", "analyze", "freq", "per_10k",
                    "sections", "range8", "juilland_D", "videos", "DP", "channels"]
                   + [f"freq_{ch}" for ch in channels] + [f"per10k_{ch}" for ch in channels])
        for rank, (tok, c) in enumerate(freq.most_common(), start=1):
            form, tag = tok.rsplit("/", 1)
            sec_counts = [s[tok] for s in sections]
            w.writerow([
                rank, tok, form, tag, POS_GROUP.get(tag, "제외"), "Y" if tag in POS_GROUP else "N",
                c, round(c / n_tokens * 10000, 2),
                ";".join(str(x) for x in sec_counts), sum(1 for x in sec_counts if x),
                round(juilland_d(sec_counts), 3),
                sum(1 for vc in video_counters if vc[tok]), round(gries_dp(tok, c), 3),
                sum(1 for ch in channels if ch_freq[ch][tok]),
            ] + [ch_freq[ch][tok] for ch in channels]
              + [round(ch_freq[ch][tok] / ch_size[ch] * 10000, 2) for ch in channels])

    # ── 요약 기록 (집단 전체 + 채널별) ──
    sttr = sttr_of(all_tokens)
    summary.append([group, "(합계)", len(videos), n_tokens, n_types,
                    round(n_types / n_tokens * 100, 2), round(sttr, 2), 100.0])
    for ch in channels:
        ch_tokens = [t for v in videos if v[1] == ch for t in v[3]]
        summary.append([group, ch, sum(1 for v in videos if v[1] == ch), ch_size[ch], len(ch_freq[ch]),
                        round(len(ch_freq[ch]) / ch_size[ch] * 100, 2), round(sttr_of(ch_tokens), 2),
                        round(ch_size[ch] / n_tokens * 100, 1)])

    print(f"[{group}] 영상 {len(videos)}개 / 토큰 {n_tokens:,} / 타입 {n_types:,} / "
          f"TTR {n_types / n_tokens * 100:.2f}% / STTR {sttr:.2f}%")
    print(f"        채널별 토큰: {ch_size}")
    print(f"        → {out_file}")


# ═════════════════════════════════════════════
# 4️⃣ 실행
# ═════════════════════════════════════════════
targets = sys.argv[1:] or list(GROUPS)              # 아무것도 안 적으면 세 집단 모두
summary = []
for g in targets:
    if g not in GROUPS:
        raise SystemExit(f"알 수 없는 집단: {g}  (gay / male / female 중 하나)")
    merge_group(g, *GROUPS[g], summary)

with open(SUMMARY_FILE, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["group", "channel", "videos", "tokens", "types", "TTR", "STTR_1000", "token_share_%"])
    w.writerows(summary)
print("요약 →", SUMMARY_FILE)
