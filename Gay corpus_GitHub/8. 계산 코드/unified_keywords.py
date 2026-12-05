r"""
════════════════════════════════════════════════════════════════════════
 통합 핵심어 목록 — 내용어 5품사를 나누지 않고 한 번에 고르기   (2026-11-09)
════════════════════════════════════════════════════════════════════════

■ 이 코드가 하는 일
  품사(명사·부사·감탄사)를 따로 분석하지 않고, 불용어만 뺀 "내용어 전체"로
  남성 핵심어 · 여성 핵심어 · 게이 고빈도어 목록을 만든다.
  (한국콘텐츠학회 원고용 새 방향: 분석은 하나로, 품사는 표의 열로만 남긴다)

  ① 대상 품사 : 일반명사 NNG, 동사 VV, 형용사 VA, 일반부사 MAG, 감탄사 IC
  ② 남성 vs 여성 LL (Rayson & Garside, 2000)을 빈도표에서 직접 계산
       (keyness_LL.py 결과는 명사만 들어 있어서 다시 계산한다. 공식은 똑같다)
  ③ 산포도 4조건 (keyness_LL.py 와 같은 기준) — 더 많이 쓴 쪽 집단 안에서 판정
       Range ≥ 3 (8구획 중),  한 구획 비중 < 0.5,  Juilland D ≥ 0.4,  채널 2개 이상
  ④ 불용어(STOPWORDS) 제외 → LL 큰 순 정렬
  ⑤ 게이 목록 : LL 을 쓰지 않고, 게이 코퍼스 안 산포도 4조건 통과 + 불용어 제외 → 빈도 큰 순
       (측정하려는 결과로 대상을 미리 거르지 않기 위해 — 명사 분석 때와 같은 원칙)
  ⑥ 목록은 "조건을 통과한 단어 전부"를 순위와 함께 저장한다.
     몇 개를 쓸지는 다음 단계 코드(빈도 위치, 임베딩)에서 정한다.

■ 실행 방법 (.venv313 을 켠 상태로 "8. 계산 코드" 폴더에서)
     python unified_keywords.py            ← 기본: p < .05 (LL ≥ 3.84)
     python unified_keywords.py --p 001    ← p < .001 (LL ≥ 10.83)
       --p : 05 / 01 / 001
  필요한 라이브러리: pandas, openpyxl (이미 설치되어 있음)
  실행 시간: 몇 초

■ 입력 ("6. 형태소 분석" 안, 이미 있는 파일)
  게이 freq/gay_merged_freq.csv, 남자 freq/male_merged_freq.csv, 여자 freq/female_merged_freq.csv

■ 출력 (새 폴더 — 기존 파일은 건드리지 않음)
  9. 결과/통합/목록_p05/
     남성_핵심어.csv, 여성_핵심어.csv, 게이_빈도.csv   ← 다음 단계 코드가 읽는 파일
     통합_핵심어.xlsx  (시트: 요약 / 남성 / 여성 / 게이 / 제외 단어 / 검토 / 기호 설명)
     list_info.txt

■ 불용어를 고치는 법
  1) 통합_핵심어.xlsx 의 "검토" 시트(남녀 상위 150개 + 검토 힌트)를 본다.
  2) 빼야 할 단어가 있으면 아래 STOPWORDS 에 "형태/품사" 모양으로 넣는다 (예: "앨범/NNG").
     같은 글자라도 품사가 다르면 다른 단어다 (오늘/NNG 와 오늘/MAG).
  3) 다시 실행하면 목록이 새로 만들어진다.

■ 이 코드를 읽는 법
  - 대문자 이름 = 설정값.  맨 아래 ▶ 실행 부분에서만 쓴다.
  - 함수는 괄호로 받은 값(인자)만 쓴다. 각 함수 위에 [받는 값]이 어디서 왔는지 적었다.
════════════════════════════════════════════════════════════════════════
"""

# ════════════════════════════════════════════════════════════════════════
# 0️⃣ 라이브러리
# ════════════════════════════════════════════════════════════════════════
import os                 # 폴더·파일 경로 (기본)
import sys                # 실행 옵션(--p) 읽기 (기본)
import math               # 로그 계산 (기본)
import pandas as pd       # 표 다루기 (설치 필요)


# ════════════════════════════════════════════════════════════════════════
# 1️⃣ 설정값
# ════════════════════════════════════════════════════════════════════════
TAGS = {"NNG": "명사", "VV": "동사", "VA": "형용사", "MAG": "부사", "IC": "감탄사"}   # 대상 품사 → 표에 쓸 이름
LL_CUTS = {"05": (3.84, "p < .05"), "01": (6.63, "p < .01"), "001": (10.83, "p < .001")}   # 자유도 1 임계값
DEFAULT_P = "05"
MIN_RANGE, MAX_SECTION_SHARE, MIN_D, MIN_CHANNELS = 3, 0.5, 0.4, 2                  # 산포도 4조건

FREQ_FILES = {"gay": os.path.join("게이 freq", "gay_merged_freq.csv"),
              "male": os.path.join("남자 freq", "male_merged_freq.csv"),
              "female": os.path.join("여자 freq", "female_merged_freq.csv")}
CHANNELS = {"male": ["bts", "seventeen", "boynextdoor"], "female": ["ive", "illit", "lesserafim"],
            "gay": ["mangwondaek", "hyugayso", "seoksiwon"]}
CH_NAME = {"bts": "BTS", "seventeen": "SEVENTEEN", "boynextdoor": "BOYNEXTDOOR",
           "ive": "IVE", "illit": "ILLIT", "lesserafim": "LE SSERAFIM",
           "mangwondaek": "망원댁", "hyugayso": "휴게이소", "seoksiwon": "석시원"}
SIDE_KOR = {"male": "남성", "female": "여성", "gay": "게이"}


# ── 불용어: 범주 → "형태/품사" 목록.  범주 이름은 논문 방법 절에 그대로 쓸 수 있게 적었다 ──
def _w(words, tag):                                   # "앨범 곡" + "NNG" → ["앨범/NNG", "곡/NNG"]
    return [f"{w}/{tag}" for w in words.split()]

STOPWORDS = {
    # (명사) 기존 명사 분석에서 쓰던 것 그대로
    "음악 제작 어휘(직업·채널 장르 특이)": _w("앨범 곡 뮤직비디오 음악 녹음 후렴 가수 가사 코드 기타", "NNG"),
    "멤버 이름(고유명사가 일반명사로 분석됨)": _w("준 진", "NNG"),
    # (명사) 11/09 민감도 분석의 제작어 — 새 원고에서는 기본으로 뺀다 (뺄지 말지는 사용자님 판단)
    "아이돌 활동·제작 어휘": _w("컷 테이크 앵글 마킹 슛 화보 데뷔 팬 스탠바이 "
                                "쇼케이스 썸네일 대기실 컴백 가요대전 팬싸 위버스콘 신곡 포카", "NNG"),
    # (감탄사) 감정 감탄사 분석(expressive_composition.py)의 EXCLUDE_IC 6개 범주 그대로
    "감탄사: 호칭·부르는 말": _w("여보 야 야야 야아 얘 어이 이봐 인마 임마 저기요", "IC"),
    "감탄사: 응답어": _w("네 예 응 아니 아니야 아니요 아니오 아뇨 아냐 그래 그래애 그치 그쵸 그죠 그지 끄치 "
                       "그렇지 그러게 그럼 그럼요 그러엄 네에 네네 녜 예에 예예 예예예 엉 으응 으으응 응응 "
                       "응응응 어엉 잉 아무렴 천만에 글쎄 글쎄요 아니아니 아니다 옳지 오냐오냐 거봐", "IC"),
    "감탄사: 머뭇거림·담화표지": _w("아 어 음 으음 그 저 저기 뭐 이제 이 에 어어 어어어 어어어어 어어어어어 거 머 모 "
                                  "한 마 제 고 게 그거 왜 어디 뭘 음음 음음음음 으흠 흠 흐음 으으음 원 정말 참 "
                                  "아아 아아아 아아아아 아아아아아 에에 에에에 가만", "IC"),
    "감탄사: 방송·의례 상투어": _w("안녕 여보세요 파이팅 화이팅 오케이 오케 자 자아 자자 짜잔 헤이 하이 쉿 쉬잇 "
                                 "차렷 아자 으쌰 야호 아멘 미안 강추 좋아", "IC"),
    "감탄사: 웃음·의성 소리": _w("헤 흫 핳 아핳 하하 하하하 하하하하 흐흐 헤헷 헤헤헤 히히 히히히히 호호호 후훗 훗 "
                               "크크크 허허허 허허허허 아하하 흐흥 냠냠 냠냠냠 얌냠냠 룰루랄라 흐 으으 으으으 흐으 "
                               "쓰읍 스읍 씁 히 히이 흐흑 으흐 크흠 헤에", "IC"),
    "감탄사: 채널 사용자 사전 영향": _w("허 오와", "IC"),
    # (용언) 뜻이 거의 없이 문법적으로 쓰이는 기능성 동사·형용사 (새로 추가, 검토 필요)
    "기능성 용언": _w("하 되 있 없", "VV") + _w("있 없 같 그렇 이렇 저렇 어떻", "VA"),
    # (부사) 부정 부사 — 문법 요소에 가까움 (새로 추가, 검토 필요)
    "부정 부사": _w("안 못", "MAG"),
}

# 검토 힌트(목록에서 빼지는 않고 "검토" 시트에만 표시)
HOCHING = {"형", "언니", "오빠", "누나", "동생", "막내", "엄마", "아버지", "할머니", "할아버지", "딸", "아들",
           "자매", "부모", "선배", "쌤", "매니저", "팀장", "애기", "아기"}
N_REVIEW = 150                                        # 검토 시트에 보일 남녀 상위 개수


# ════════════════════════════════════════════════════════════════════════
# 2️⃣ 함수
# ════════════════════════════════════════════════════════════════════════

# ======================================================================
# read_p: 실행 옵션 --p 읽기
#   [받는 값] argv ← sys.argv[1:] (터미널에 친 옵션)
#   [돌려주는 값] "05" / "01" / "001"
# ======================================================================
def read_p(argv):
    p = argv[argv.index("--p") + 1] if "--p" in argv else DEFAULT_P
    if p not in LL_CUTS:
        raise SystemExit(f"--p 는 {list(LL_CUTS)} 가운데 하나여야 합니다.")
    return p


# ======================================================================
# find_base_folder: 'Gay corpus' 폴더 찾기 ("6. 형태소 분석" 이 있는 곳)
#   [받는 값] script_path ← 이 파일의 위치(__file__)
# ======================================================================
def find_base_folder(script_path):
    here = os.path.dirname(os.path.abspath(script_path))
    for cand in [os.path.dirname(here), here, os.getcwd()]:
        if os.path.isdir(os.path.join(cand, "6. 형태소 분석")):
            return cand
    raise FileNotFoundError("'6. 형태소 분석' 폴더가 있는 'Gay corpus' 폴더를 찾지 못했습니다.")


# ======================================================================
# load_freq: 집단별 합본 빈도표 읽기
#   [받는 값] base ← find_base_folder
#   [돌려주는 값] freq[g] = 표 (g = gay / male / female), token("형태/품사")을 색인으로
#                 total[g] = 그 집단 전체 토큰 수 (모든 품사 — LL 의 c, d)
# ======================================================================
def load_freq(base):
    freq, total = {}, {}
    for g, rel in FREQ_FILES.items():
        t = pd.read_csv(os.path.join(base, "6. 형태소 분석", rel), encoding="utf-8-sig")
        total[g] = int(t["freq"].sum())                    # 모든 품사의 합 (명사만의 합이 아님)
        freq[g] = t.set_index("token")
    return freq, total


# ======================================================================
# disp_ok: 한 집단 빈도표의 한 행이 산포도 4조건을 모두 통과하는지
#   [받는 값] row ← freq[g] 의 한 행 (sections, range8, juilland_D, channels 열을 씀)
#   [돌려주는 값] (통과 여부 True/False, 한 구획 최대 비중)
# ======================================================================
def disp_ok(row):
    secs = [int(x) for x in str(row["sections"]).split(";")]
    share = max(secs) / sum(secs) if sum(secs) else 1.0
    ok = (row["range8"] >= MIN_RANGE and share < MAX_SECTION_SHARE
          and row["juilland_D"] >= MIN_D and row["channels"] >= MIN_CHANNELS)
    return bool(ok), round(share, 3)


# ======================================================================
# show_form: 표에 보일 모양 — 동사·형용사는 어간에 "다"를 붙임 (귀엽 → 귀엽다)
#   [받는 값] form ← 빈도표의 form 열,  tag ← 품사
# ======================================================================
def show_form(form, tag):
    return form + "다" if tag in ("VV", "VA") else form


# ======================================================================
# compute_keyness: 남성 vs 여성 LL 표 (대상 품사 전부, 한쪽에라도 나온 단어)
#   [받는 값] freq, total ← load_freq
#   [계산] a = 남성 빈도, b = 여성 빈도, c = 남성 전체 토큰, d = 여성 전체 토큰
#          E1 = c × (a + b) ÷ (c + d),  E2 = d × (a + b) ÷ (c + d)
#          LL = 2 × ( a × ln(a ÷ E1) + b × ln(b ÷ E2) )      (빈도 0 인 쪽의 항은 0)
#          log_ratio = log2( (a ÷ c) ÷ (b ÷ d) )              (빈도 0 은 0.5 로 바꿔 계산)
#          key_for = 1만 토큰당 빈도가 더 큰 쪽,  disp = 그쪽 집단 안의 산포도 4조건
#   [돌려주는 값] 표 (한 행 = 한 단어)
# ======================================================================
def compute_keyness(freq, total):
    c, d = total["male"], total["female"]
    tokens = [t for t in set(freq["male"].index) | set(freq["female"].index) if t.rsplit("/", 1)[-1] in TAGS]
    rows = []
    for tok in tokens:
        form, tag = tok.rsplit("/", 1)
        a = int(freq["male"].loc[tok, "freq"]) if tok in freq["male"].index else 0
        b = int(freq["female"].loc[tok, "freq"]) if tok in freq["female"].index else 0
        e1, e2 = c * (a + b) / (c + d), d * (a + b) / (c + d)
        ll = 2 * ((a * math.log(a / e1) if a else 0) + (b * math.log(b / e2) if b else 0))
        lr = math.log2(((a or 0.5) / c) / ((b or 0.5) / d))
        side = "male" if a / c > b / d else "female"
        ok, share = disp_ok(freq[side].loc[tok])            # 더 많이 쓴 쪽이라 그쪽 표에 반드시 있음
        g = int(freq["gay"].loc[tok, "freq"]) if tok in freq["gay"].index else 0
        rows.append({"token": tok, "form": form, "word": show_form(form, tag), "tag": tag, "pos": TAGS[tag],
                     "freq_male": a, "per10k_male": round(a / c * 1e4, 2),
                     "freq_female": b, "per10k_female": round(b / d * 1e4, 2),
                     "freq_gay": g, "per10k_gay": round(g / total["gay"] * 1e4, 2),
                     "LL": ll, "log_ratio": round(lr, 3), "key_for": side,   # LL 은 저장할 때 반올림 (기준 비교는 원래 값으로)
                     "disp_ok": "Y" if ok else "N", "max_share": share})
    return pd.DataFrame(rows)


# ======================================================================
# make_side_list: 한 쪽(male / female) 핵심어 목록
#   [받는 값] key ← compute_keyness,  side ← "male"/"female",  ll_cut ← LL_CUTS[p][0],
#             stop ← 단어 → 범주 사전 (▶ 실행에서 STOPWORDS 를 뒤집어 만듦),  freq ← load_freq
#   [돌려주는 값] (목록 표, 불용어라서 뺀 표, 불용어 빼기 전 후보 수)
# ======================================================================
def make_side_list(key, side, ll_cut, stop, freq):
    cand = key[(key["key_for"] == side) & (key["LL"] >= ll_cut) & (key["disp_ok"] == "Y")]
    cand = cand.sort_values(["LL", "token"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
    cand["rank_before"] = cand.index + 1                       # 불용어를 빼기 전 순위
    is_stop = cand["token"].isin(stop.keys())
    removed = cand[is_stop].copy()
    removed["category"] = removed["token"].map(stop)
    removed.insert(0, "side", SIDE_KOR[side])
    kept = cand[~is_stop].reset_index(drop=True)
    kept.insert(0, "rank", kept.index + 1)                     # 불용어를 뺀 뒤 순위
    # 채널별 빈도와 한 채널 집중도 (검토용)
    for ch in CHANNELS[side]:
        kept[f"freq_{CH_NAME[ch]}"] = [int(freq[side].loc[t, f"freq_{ch}"]) for t in kept["token"]]
    chcols = [f"freq_{CH_NAME[ch]}" for ch in CHANNELS[side]]
    kept["top_channel_share"] = (kept[chcols].max(axis=1) / kept[chcols].sum(axis=1)).round(3)
    return kept, removed, len(cand)


# ======================================================================
# make_gay_list: 게이 고빈도어 목록 (LL 을 쓰지 않음)
#   [받는 값] freq, total ← load_freq,  stop ← 불용어 사전
#   [계산] 대상 품사 + 게이 코퍼스 안 산포도 4조건 통과 + 불용어 제외 → 빈도 큰 순
# ======================================================================
def make_gay_list(freq, total, stop):
    t = freq["gay"].reset_index()
    t = t[t["tag"].isin(TAGS.keys()) & ~t["token"].isin(stop.keys())].copy()
    res = t.apply(disp_ok, axis=1)
    t["disp_ok"] = [r[0] for r in res]
    t["max_share"] = [r[1] for r in res]
    t = t[t["disp_ok"]].sort_values("freq", ascending=False, kind="mergesort").reset_index(drop=True)
    out = pd.DataFrame({"rank": t.index + 1, "token": t["token"], "word": [show_form(f, g) for f, g in zip(t["form"], t["tag"])],
                        "tag": t["tag"], "pos": t["tag"].map(TAGS), "freq_gay": t["freq"],
                        "per10k_gay": t["per_10k"], "range8_gay": t["range8"], "max_share_gay": t["max_share"],
                        "juilland_D_gay": t["juilland_D"], "channels_gay": t["channels"]})
    for ch in CHANNELS["gay"]:
        out[f"freq_{CH_NAME[ch]}"] = t[f"freq_{ch}"].values
    return out


# ======================================================================
# make_review: 검토 시트 — 남녀 상위 N_REVIEW 개에 힌트를 붙임 (빼는 것은 사람이 결정)
#   [받는 값] lists ← {"male": 목록, "female": 목록} (make_side_list 결과)
# ======================================================================
def make_review(lists):
    rows = []
    for side, df in lists.items():
        for _, r in df.head(N_REVIEW).iterrows():
            hint = []
            if r["form"] in HOCHING:
                hint.append("호칭·친족어")
            if r["top_channel_share"] >= 0.8:
                hint.append(f"한 채널 집중({r['top_channel_share']:.0%})")
            if r["tag"] == "IC":
                hint.append("감탄사 — 감정 표현인지 확인")
            if r["freq_gay"] == 0:
                hint.append("게이 코퍼스에 0회")
            rows.append({"side": SIDE_KOR[side], "rank": r["rank"], "word": r["word"], "token": r["token"],
                         "pos": r["pos"], "LL": r["LL"], "freq_male": r["freq_male"], "freq_female": r["freq_female"],
                         "freq_gay": r["freq_gay"], "hint": "; ".join(hint)})
    return pd.DataFrame(rows)


# ======================================================================
# pos_summary: 품사별 개수 요약 (논문 표에 바로 쓸 수 있게)
#   [받는 값] lists ← {"male": 목록, "female": 목록, "gay": 목록}
# ======================================================================
def pos_summary(lists):
    rows = []
    for side, df in lists.items():
        cnt = df["pos"].value_counts()
        row = {"목록": SIDE_KOR[side], "전체": len(df)}
        row.update({p: int(cnt.get(p, 0)) for p in TAGS.values()})
        rows.append(row)
    return pd.DataFrame(rows)


# ======================================================================
# symbol_sheet: 기호 설명 시트
#   [받는 값] p_label, ll_cut ← LL_CUTS[p]
# ======================================================================
def symbol_sheet(p_label, ll_cut):
    items = [
        ("대상 품사", ", ".join(f"{k}({v})" for k, v in TAGS.items())),
        ("남녀 핵심어", f"LL ≥ {ll_cut} ({p_label}) + 산포도 4조건 + 불용어 제외, LL 큰 순 — 통과한 단어 전부"),
        ("게이 목록", "게이 코퍼스 안 산포도 4조건 + 불용어 제외, 빈도 큰 순 — LL 을 쓰지 않음"),
        ("word", "표시형 (동사·형용사는 어간 + 다)"),
        ("token", "형태/품사 — 불용어 목록에 넣을 때 이 모양을 씀"),
        ("rank / rank_before", "불용어를 뺀 뒤 / 빼기 전 순위"),
        ("LL", f"남성 vs 여성 로그우도 (Rayson & Garside, 2000). c, d = 모든 품사 전체 토큰 수. {ll_cut} 이상이면 {p_label}"),
        ("log_ratio", "log2(남성 1만 토큰당 빈도 ÷ 여성 1만 토큰당 빈도). 양수 = 남성 쪽 (Hardie, 2014)"),
        ("freq_*, per10k_*", "집단별 원빈도와 1만 토큰당 빈도 (남녀 목록의 gay 열은 참고용, 선정에 안 씀)"),
        ("disp_ok", f"산포도 4조건: Range ≥ {MIN_RANGE}, 한 구획 비중 < {MAX_SECTION_SHARE}, "
                    f"Juilland D ≥ {MIN_D}, 채널 {MIN_CHANNELS}개 이상"),
        ("max_share", "가장 많이 나온 구획의 빈도 비중"),
        ("top_channel_share", "가장 많이 쓴 채널의 빈도 비중 (0.8 이상이면 검토 힌트)"),
    ]
    rows = [{"기호": k, "뜻": v} for k, v in items] + [{"기호": "", "뜻": ""}]
    rows += [{"기호": "불용어: " + cat, "뜻": ", ".join(words)} for cat, words in STOPWORDS.items()]
    return pd.DataFrame(rows)


# ════════════════════════════════════════════════════════════════════════
# ▶ 실행 / Print
# ════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    p_key = read_p(sys.argv[1:])                                   # 함수 read_p
    ll_cut, p_label = LL_CUTS[p_key]
    base = find_base_folder(__file__)                              # 함수 find_base_folder
    freq, total = load_freq(base)                                  # 함수 load_freq
    stop = {w: cat for cat, words in STOPWORDS.items() for w in words}   # 단어 → 범주

    # ① 남녀 LL
    key = compute_keyness(freq, total)                             # 함수 compute_keyness

    # ② 남녀 목록, ③ 게이 목록
    lists, removed, n_cand = {}, [], {}
    for side in ["male", "female"]:
        lists[side], rem, n_cand[side] = make_side_list(key, side, ll_cut, stop, freq)   # 함수 make_side_list
        removed.append(rem)
    lists["gay"] = make_gay_list(freq, total, stop)                 # 함수 make_gay_list
    removed_df = pd.concat(removed, ignore_index=True)[
        ["side", "rank_before", "word", "token", "pos", "LL", "freq_male", "freq_female", "freq_gay", "category"]]
    for side in ["male", "female"]:                                # 기준 비교가 끝났으니 이제 반올림
        lists[side]["LL"] = lists[side]["LL"].round(2)
    removed_df["LL"] = removed_df["LL"].round(2)
    summary = pos_summary(lists)                                   # 함수 pos_summary
    review = make_review({s: lists[s] for s in ["male", "female"]})   # 함수 make_review

    # ④ 저장
    out_dir = os.path.join(base, "9. 결과", "통합", f"목록_p{p_key}")
    os.makedirs(out_dir, exist_ok=True)
    side_cols = ["rank", "rank_before", "word", "token", "tag", "pos", "LL", "log_ratio",
                 "freq_male", "per10k_male", "freq_female", "per10k_female", "freq_gay", "per10k_gay", "max_share"]
    for side, fname in [("male", "남성_핵심어.csv"), ("female", "여성_핵심어.csv")]:
        cols = side_cols + [c for c in lists[side].columns if c.startswith("freq_") and c not in side_cols] + ["top_channel_share"]
        lists[side] = lists[side][cols]
        lists[side].to_csv(os.path.join(out_dir, fname), index=False, encoding="utf-8-sig")
    lists["gay"].to_csv(os.path.join(out_dir, "게이_빈도.csv"), index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(os.path.join(out_dir, "통합_핵심어.xlsx"), engine="openpyxl") as w:
        summary.to_excel(w, sheet_name="요약", index=False)
        lists["male"].to_excel(w, sheet_name="남성", index=False)
        lists["female"].to_excel(w, sheet_name="여성", index=False)
        lists["gay"].to_excel(w, sheet_name="게이", index=False)
        removed_df.to_excel(w, sheet_name="제외 단어", index=False)
        review.to_excel(w, sheet_name="검토", index=False)
        symbol_sheet(p_label, ll_cut).to_excel(w, sheet_name="기호 설명", index=False)
    with open(os.path.join(out_dir, "list_info.txt"), "w", encoding="utf-8") as f:
        f.write(f"p={p_key} ({p_label}), LL_CUT={ll_cut}, 대상 품사={','.join(TAGS)}\n")
        f.write(f"전체 토큰: 게이 {total['gay']}, 남성 {total['male']}, 여성 {total['female']}\n")
        for s in ["male", "female"]:
            f.write(f"{SIDE_KOR[s]}: 조건 통과 {n_cand[s]} - 불용어 {n_cand[s] - len(lists[s])} = {len(lists[s])}\n")
        f.write(f"게이: {len(lists['gay'])}\n")

    # ⑤ 화면 출력
    print("=" * 64)
    print(f"기준: {p_label} (LL ≥ {ll_cut}) + 산포도 4조건 + 불용어 제외 | 대상 품사: {', '.join(TAGS.values())}")
    print(f"전체 토큰: 게이 {total['gay']:,} / 남성 {total['male']:,} / 여성 {total['female']:,}")
    print("-" * 64)
    for s in ["male", "female"]:
        df = lists[s]
        print(f"[{SIDE_KOR[s]}] 조건 통과 {n_cand[s]}개 - 불용어 {n_cand[s] - len(df)}개 = {len(df)}개")
        print("   상위 15:", ", ".join(f"{a}({b})" for a, b in zip(df["word"][:15], df["pos"][:15])))
    print(f"[게이] 산포도 통과 {len(lists['gay'])}개 (빈도순)")
    print("   상위 15:", ", ".join(f"{a}({b})" for a, b in zip(lists["gay"]["word"][:15], lists["gay"]["pos"][:15])))
    print("-" * 64)
    print("품사별 개수")
    print(summary.to_string(index=False))
    print("-" * 64)
    print(f"불용어로 뺀 단어 {len(removed_df)}개 (범주별):")
    for cat, n in removed_df["category"].value_counts().items():
        print(f"   {cat}: {n}")
    print("저장:", out_dir)
    print("=" * 64)
