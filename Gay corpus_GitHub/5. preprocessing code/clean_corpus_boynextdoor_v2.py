# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════════
 유튜브 자막 코퍼스 정제 코드 — 채널: boynextdoor (BOYNEXTDOOR / 공식 채널)
═══════════════════════════════════════════════════════════════════════

■ 이 코드가 하는 일
  유튜브에서 내려받아 txt로 바꾼 한국어 자막(4단계 결과)을 한 줄씩 읽어서,
  "공개 화자(채널 주인공)가 실제로 한 말"만 남기고 나머지를 지운다.
  지운 줄은 모두 사유와 함께 검토표(csv)에 기록해서 사람이 다시 확인할 수 있게 한다.

■ 입력과 출력
  입력 : 4. texts files/boynextdoor/날짜_영상ID_제목.txt          (영상 1개 = 파일 1개)
  출력 : 5.1. texts_clean/boynextdoor/날짜_영상ID_제목_정제.txt    (정제된 발화만, 한 줄 = 한 자막 줄)
         5.1. texts_clean/boynextdoor_review.csv                 (줄 단위 검토표: 원문·정제문·삭제 사유)
         5.1. texts_clean/boynextdoor_summary.csv                (영상별 요약: 원래 줄 수, 남은 줄 수, 사유별 삭제 수)
         5.1. texts_clean/boynextdoor_non_korean.csv             (한국어 자막이 아니라 제외한 파일이 있을 때만)

■ 실행 방법
  1) 이 파일을 "5. preprocessing code" 폴더 안에 둔다. (폴더 위치를 이 파일 기준으로 찾기 때문)
  2) 터미널에서:  python clean_corpus_boynextdoor_v2.py
  3) 외부 라이브러리는 쓰지 않는다. 파이썬 3.8 이상의 기본 기능(os, re, csv, collections)만 사용.

■ 정제 규칙 요약 (적용 순서)
  [파일 단위]
   0. 한글이 들어간 줄이 전체의 50% 미만인 파일 → 파일 전체 제외 (영어 번역 자막이 한국어 트랙으로 올라온 경우)
  [줄 단위]
   1. 빈 줄 → 삭제
   2. 한글이 하나도 없는 줄 → 삭제 (영어 후원 문구, 기호만 있는 줄)
   3. 광고·PPL 구간 → 삭제 (영상별 줄 번호를 사람이 직접 지정)
   4. 줄 앞 화자 라벨 ("킴 : 안녕")
        - 공개 화자 라벨이면 라벨만 지우고 발화는 남김
        - 그 외 인물(엄마, 점원 등)의 라벨이면 줄 전체 삭제 (연구 대상이 아닌 화자)
   5. 줄 끝 화자 라벨 ("... - 팩엄마") → 4번과 같은 기준
   6. 줄 중간의 공개 화자 라벨 ("팩- 맛있겠네~") → 라벨만 삭제
   7. ( ) 와 [ ] 안의 글자 → 삭제 (편집자 코멘트, 상황 설명, 화면 자막)
   7-1. ♪ ♪ 사이의 노래 가사 → 삭제 (남성 채널에서 추가한 규칙: 아이돌 채널은 노래 부르는 장면이 많음)
   8. 비속어 가림 기호(@#$%^&*), X2·XX 같은 가림 표시 → 삭제
   9. 따옴표, 남은 괄호, 이모티콘( :-)  ^^ ) → 삭제
  10. 위 처리 후 한글이 남지 않은 줄 → 삭제
  [검토용 표시 — 지우지 않음]
   - 내레이션으로 보이는 줄(해라체 과거 '-었다', '-음' 종결, 3인칭 서술 등)에 표시만 남김
   - 검토표의 decision 칸을 drop 으로 바꾸고 다시 실행하면 그 줄이 삭제됨
  [처리하지 않는 것]
   - < > 안의 글자, 괄호 없이 섞인 내레이션은 그대로 둔다.

■ 이 채널에만 해당하는 설정
  - 공개 화자: 방탄소년단 멤버 7명 (RM, 진, 슈가, 제이홉, 지민, 뷔, 정국 — 본명·영문 표기 포함).
    이 채널 자막에는 줄마다 붙는 화자 라벨이 거의 없고, 상황 설명은 대부분 [ ] 안에 있어 규칙 7로 지워진다.
  - 광고·PPL 구간: 아직 지정하지 않음 ('유료 광고 포함' 고지는 [ ] 안에 있어 규칙 7로 지워짐)
  - 멤버가 목소리로 읽는 다큐형 내레이션(예: [나레이션 : 제이홉] 뒤의 서술)은 지우지 않고 '내레이션 후보'로만 표시한다.
  - 내레이션 후보의 3인칭 주어: 멤버 이름
"""

import os                      # 폴더·파일 경로 다루기
import re                      # 정규표현식(글자 패턴 찾기)
import csv                     # csv 파일 읽기·쓰기
from collections import Counter   # 개수 세기용 사전(dict)


# ═════════════════════════════════════════════
# 1️⃣ 설정 — 채널마다 다른 부분은 모두 여기에 모여 있음
# ═════════════════════════════════════════════
CHANNEL = "boynextdoor"   # 채널 이름 (입력·출력 폴더 이름과 파일 이름에 그대로 쓰임)

# ── 폴더 위치 ──
# 이 코드 파일이 들어 있는 폴더("5. preprocessing code")의 한 단계 위 = 코퍼스 최상위 폴더("Gay corpus")
# → 컴퓨터나 사용자 이름이 달라도, 폴더 구조만 같으면 그대로 동작함
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT_ROOT = os.path.join(BASE_DIR, "4. texts files")          # 정제 전 txt가 채널별 폴더로 들어 있는 곳
CLEAN_ROOT = os.path.join(BASE_DIR, "5.1. texts_clean")       # 정제 결과를 저장할 곳

IN_DIR = os.path.join(TEXT_ROOT, CHANNEL)                          # 정제 전 txt (하위 폴더는 무시)
OUT_DIR = os.path.join(CLEAN_ROOT, CHANNEL)                        # 정제 후 txt
REVIEW_FILE = os.path.join(CLEAN_ROOT, f"{CHANNEL}_review.csv")    # 줄 단위 검토표
SUMMARY_FILE = os.path.join(CLEAN_ROOT, f"{CHANNEL}_summary.csv")  # 영상별 요약
NON_KOREAN_FILE = os.path.join(CLEAN_ROOT, f"{CHANNEL}_non_korean.csv")  # 한국어 자막이 아니라 뺀 파일 목록

if not os.path.isdir(IN_DIR):                                      # 입력 폴더가 없으면 바로 멈춤
    raise SystemExit(f"입력 폴더를 찾을 수 없습니다: {IN_DIR}")
os.makedirs(OUT_DIR, exist_ok=True)                                # 출력 폴더가 없으면 새로 만듦

CLEAN_TAG = "_정제"   # 정제본 파일 이름 끝에 붙일 표시 (예: ..._제목_정제.txt)

# ── 공개 화자 ──
# 자막 줄 앞에 붙는 이름표(라벨) 중에서 "연구 대상 화자"인 것.
# 이 목록에 있는 라벨은 라벨만 지우고 발화는 남긴다.
# 이 목록에 없는 라벨(엄마, 점원, 친구 등)이 붙은 줄은 "다른 화자"로 보고 줄 전체를 지운다.
#  ※ 자막에 나오는 오타·영문 표기 변이까지 모두 넣어야 함. 빠지면 그 화자의 발화가 통째로 삭제됨
KEEP_SPEAKERS = {
    "성호", "박성호", "SUNGHO", "Sungho",          # 성호
    "리우", "RIWOO", "Riwoo",                     # 리우
    "재현", "명재현", "JAEHYUN", "Jaehyun",        # 명재현
    "태산", "한태산", "TAESAN", "Taesan",          # 태산
    "이한", "김이한", "LEEHAN", "Leehan",          # 이한
    "운학", "김운학", "WOONHAK", "Woonhak",        # 운학
}

# ── 광고·PPL 구간 ──
# 형식: 영상ID → [(시작 줄, 끝 줄), ...]
#  - 줄 번호는 "정제 전" txt(4. texts files)의 줄 번호이며, 시작과 끝 줄을 모두 포함한다.
#  - 광고 낭독, 협찬 제품 소개, 협찬 고지 자막처럼 화자의 일상 발화가 아닌 부분.
#  - 사람이 원문을 읽고 직접 찾아서 적은 값.
AD_RANGES = {}   # 아직 지정한 광고 구간 없음 (원문 검토 후 추가)

# 한국어 자막 판정 기준: 한글이 들어간 줄의 비율이 이 값보다 작으면 그 파일은 통째로 뺀다
MIN_HANGUL_RATIO = 0.5


# ═════════════════════════════════════════════
# 2️⃣ 글자 패턴 (정규표현식)
#    re.compile(...) 은 "이런 모양의 글자를 찾아라"라는 패턴을 미리 만들어 두는 것
# ═════════════════════════════════════════════

# 줄 앞 라벨: 이름(한글·영문 1 ~ 6자, 띄어쓰기 한 번까지 허용) + 구분 기호 ) - _ :
#   예) "킴) 안녕"  "엄마 : 밥 먹어"  "팩엄마 - 왔니"  "[사장님]: 어서 오세요"
LABEL = re.compile(r"^\[?([가-힣A-Za-z]{1,6}(?: [가-힣]{1,4})?)\]?\s*(\)|-|_|:)\s*")

# 줄 끝 라벨: 문장 뒤에 " - 이름" 이 붙은 경우.   예) "\"맛있다\" - 팩엄마"
TAIL_LABEL = re.compile(r"\s+-\s*([가-힣]{1,5})\s*$")

# 두 공개 화자가 함께 말한 줄의 라벨.   예) "SEOK, WON : 끝~"
JOINT_LABEL = re.compile(r"^([가-힣A-Za-z]{1,6})\s*[,&]\s*([가-힣A-Za-z]{1,6})\s*(?:\)|:)\s*")

# 하이픈이 붙은 영어 단어로 시작하는 줄 → 화자 라벨이 아님
#   예) "E-MART에 갑시다", "P-log를 봐주셔서" 를 E, P 라는 화자로 오인하지 않도록
HYPHEN_WORD = re.compile(r"^\[?[A-Za-z]+-[A-Za-z]")

# [BOYNEXTDOOR 추가] 대화 줄표: 한 자막 칸에 두 사람의 말이 "- 말1 / - 말2" 처럼 들어 있는 경우
#   "-" 는 화자 이름이 아니라 "말하는 사람이 바뀜" 표시일 뿐이다.
#   이 표시를 지우지 않으면 줄 끝 라벨 규칙(규칙 5)이 "/ - 네" 의 "네"를 다른 화자 이름으로 오인해 줄 전체를 지운다.
DIALOG_DASH_START = re.compile(r"^-\s*")          # 줄 맨 앞 "- "
DIALOG_DASH_MID = re.compile(r"\s*/\s*-\s*")     # 줄 중간 " / - "

HANGUL = re.compile(r"[가-힣]")                  # 완성형 한글 한 글자

# 노래 가사: ♪ 로 시작해 ♪ 로 끝나는 구간 (닫는 ♪ 가 없으면 줄 끝까지).   예) "♪ Happy birthday to you ♪"
SONG = re.compile(r"[♪♬♩♫][^♪♬♩♫]*(?:[♪♬♩♫]|$)")
SPEECH_CHAR = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")     # 완성형 한글 + 자모(ㅋㅋ, ㅎㅎ 같은 웃음)

# 줄 중간에 끼어 있는 공개 화자 라벨.   예) "팩- 맛있겠네~ 킴- 오리고기"
#   (공개 화자 목록에서 한글 이름만 골라 패턴을 만든다. 긴 이름부터 맞춰야 "백팩"이 "팩"보다 먼저 잡힘)
_inner_names = sorted((n for n in KEEP_SPEAKERS if HANGUL.search(n) and n != "나"), key=len, reverse=True)
INNER_KEEP = re.compile(r"(^|\s)(" + "|".join(map(re.escape, _inner_names)) + r")\s*-\s*")

# 내레이션 후보 판정에 쓸 3인칭 주어 (이 채널에서 화자를 3인칭으로 부르는 말)
NARRATION_SUBJECTS = ["성호", "리우", "재현", "명재현", "태산", "이한", "운학"]


# ═════════════════════════════════════════════
# 3️⃣ 도구 함수
# ═════════════════════════════════════════════
def get_id(file_name):
    """파일 이름 '날짜_영상ID_제목.txt' 에서 영상ID(유튜브 ID는 항상 11자)를 꺼낸다"""
    return file_name.split("_", 1)[1][:11]


def in_ad_range(video_id, line_no):
    """이 영상의 이 줄 번호가 광고 구간 안에 있으면 True"""
    return any(a <= line_no <= b for a, b in AD_RANGES.get(video_id, []))


def strip_brackets(s, state):
    """( ) 와 [ ] 안의 글자를 지운다.

    state 는 줄과 줄 사이에 넘겨주는 '괄호가 열려 있는지' 기록:
      p = 열린 소괄호 수, b = 열린 대괄호 수, carry = 안 닫힌 괄호가 몇 줄째 이어지는지
    줄 맨 앞에서 열린 괄호가 그 줄에서 닫히지 않으면, 다음 한 줄까지 이어진 자막으로 보고 함께 지운다.
    """
    starts_with_open = s.lstrip()[:1] in ("(", "[") and state["p"] == 0 and state["b"] == 0
    out = []
    for ch in s:                                  # 글자를 하나씩 보면서
        if ch == "(":
            state["p"] += 1                       # 소괄호 열림
        elif ch == ")" and state["p"] > 0:
            state["p"] -= 1                       # 소괄호 닫힘
        elif ch == "[":
            state["b"] += 1                       # 대괄호 열림
        elif ch == "]" and state["b"] == 0 and state["p"] == 0:
            out = []                              # [BOYNEXTDOOR 추가] 짝 없는 ] → 앞 줄에서 시작된 화면 자막의 끝 줄
                                                  #   ] 앞의 글자는 화면 자막이므로 버림 (예: "첫 생방송 무대에 긴장했던 멤버들]")
        elif ch == "]" and state["b"] > 0:
            state["b"] -= 1                       # 대괄호 닫힘
            if state["b"] == 0:
                state["p"] = 0                    # [BOYNEXTDOOR 추가] 대괄호가 닫히면 그 안에서 안 닫힌 ( 도 함께 닫힌 것으로 봄
                                                  #   예) "[(덮머 만족 중 ♥]" 다음 줄을 지우지 않도록
        elif state["p"] == 0 and state["b"] == 0:
            out.append(ch)                        # 괄호 밖에 있는 글자만 남김
    # 닫히지 않은 괄호 처리
    #  - 줄 맨 앞에서 열린 괄호(여러 줄 자막)만 다음 한 줄까지 이어서 지움
    #  - 문장 중간에서 열리고 안 닫힌 괄호(오타)는 그 줄에서 끝냄 → 다음 줄 발화를 지우지 않음
    if state["p"] or state["b"]:
        state["carry"] += 1
        if not (starts_with_open or state["carry"] == 2) or state["carry"] > 2:
            state.update(p=0, b=0, carry=0)
    else:
        state["carry"] = 0
    return "".join(out)


def caption_middle(lines, idx, state, look=2):
    """[BOYNEXTDOOR 추가] 앞 줄에서 연 괄호가 아직 안 닫혔을 때, 지금 줄(idx)을 어떻게 볼지 정한다.
    돌려주는 값:
      "middle" → 지금 줄에는 닫는 괄호가 없지만 뒤 1 ~ 2줄 안에 닫는 괄호가 있다
                 = 3줄 이상 이어지는 화면 자막의 가운데 줄 → 줄 전체 삭제
      "typo"   → 지금 줄에도, 뒤 1 ~ 2줄에도 닫는 괄호가 없다
                 = 앞 줄 괄호는 닫는 기호를 빠뜨린 오타 → 괄호 상태를 풀고 지금 줄은 발화로 처리
      ""       → 해당 없음 (괄호가 안 열려 있거나, 지금 줄에서 닫힘) → 원래 규칙대로 처리
    예) "[Q. 평생 하나의 메뉴만 먹을 수 있다면?" 다음 줄 "전 집에 가면 항상 고기 굽는 거는..." → typo (멤버 발화 보존)
        "[얼마전부터 ~" / "동현이가 붕어빵 먹고 싶다고 해서" / "~ 사다줬더니만]" → 가운데 줄은 middle (화면 자막 삭제)
    """
    if not (state["p"] or state["b"]):
        return ""
    close = "]" if state["b"] else ")"
    if close in lines[idx]:
        return ""
    if any(close in l for l in lines[idx + 1: idx + 1 + look]):
        return "middle"
    return "typo"


def clean_line(raw, state):
    """자막 한 줄을 정제한다.
    돌려주는 값: (정제된 문장 또는 None, 사유)
      사유 = kept(남김) / empty / no_hangul / other_speaker:라벨 / comment_only
    """
    s = raw.strip()
    if not s:
        return None, "empty"                          # 규칙 1: 빈 줄
    if not HANGUL.search(s):
        return None, "no_hangul"                      # 규칙 2: 한글 없는 줄

    # 규칙 3-1 [BOYNEXTDOOR 추가]: 대화 줄표 "- 말1 / - 말2" → "말1 말2" (두 사람의 말을 모두 남김)
    s = DIALOG_DASH_MID.sub(" ", DIALOG_DASH_START.sub("", s)).strip()

    # 규칙 4: 줄 앞 라벨 (여러 줄 괄호 안에 있을 때는 라벨 판단을 하지 않음)
    if state["p"] == 0 and state["b"] == 0:
        j = JOINT_LABEL.match(s)                      # "SEOK, WON : 끝~" → 두 공개 화자가 함께 말한 줄
        if j and j.group(1) in KEEP_SPEAKERS and j.group(2) in KEEP_SPEAKERS:
            s = s[j.end():]                           # 라벨만 지우고 발화는 남김
        m = None if HYPHEN_WORD.match(s) else LABEL.match(s)
        # [BOYNEXTDOOR 추가] 이 채널 자막은 "이름-" 모양의 화자 라벨을 쓰지 않는다 (원문 확인: 해당 줄 8개 모두 발화·화면 자막).
        #   그래서 구분 기호가 "-" 일 때는 멤버 이름인 경우만 라벨로 본다.
        #   예) "피- 진짜 이건 아니야", "엄-마!!", "끼-익 하면서" 를 다른 화자 줄로 지우지 않도록
        if m and m.group(2) == "-" and m.group(1) not in KEEP_SPEAKERS:
            m = None
        if m:
            label, rest = m.group(1), s[m.end():].strip()
            # 라벨로 인정하는 경우: 공개 화자 이름이거나, 라벨 뒤가 비었거나, 뒤에 한글·자모가 있을 때
            # (인정하지 않는 예: "고마워 여보 :-)" → 뒤가 이모티콘뿐이라 라벨이 아님)
            if label in KEEP_SPEAKERS or not rest or SPEECH_CHAR.search(rest):
                if label in KEEP_SPEAKERS:
                    s = rest                          # 공개 화자 → 라벨만 지움
                    if not HANGUL.search(s):          # "킴 :" 또는 "킴 : ㅋㅋㅋ" 처럼 발화 내용이 없으면
                        return None, "comment_only"
                else:
                    return None, f"other_speaker:{label}"   # 다른 화자 → 줄 전체 삭제

    # 규칙 5: 줄 끝 라벨
    m = TAIL_LABEL.search(s)
    if m:
        if m.group(1) in KEEP_SPEAKERS:
            s = s[:m.start()]
        else:
            return None, f"other_speaker:{m.group(1)}"

    s = INNER_KEEP.sub(r"\1", s)                      # 규칙 6: 줄 중간의 공개 화자 라벨
    s = strip_brackets(s, state)                      # 규칙 7: ( ) [ ] 안의 편집 코멘트·화면 자막
    if SONG.search(s):                                # 규칙 7-1: ♪ ♪ 사이의 노래 가사
        s = SONG.sub(" ", s)
        if not HANGUL.search(s):
            return None, "song_lyrics"
    s = re.sub(r"[@#$%^&*]+", " ", s)                 # 규칙 8: 비속어 가림 기호
    s = re.sub(r"X\d+|XX", " ", s)                    #          X2, X9999, XX
    s = re.sub(r"[\"“”'‘’()\[\]]|:-\)|\^\^", " ", s)  # 규칙 9: 따옴표, 남은 괄호, 이모티콘
    s = re.sub(r"\s+", " ", s).strip()                #          여러 칸 띄어쓰기를 한 칸으로

    if not HANGUL.search(s):
        return None, "comment_only"                   # 규칙 10: 정리하고 나니 한글이 없음
    return s, "kept"


def ends_with_past_da(s):
    """문장이 '-ㅆ다'로 끝나는지 (했다, 갔다, 불렀다). 단 '겠다', '있다'는 제외.
    한글 음절 코드에서 받침 번호 20 = ㅆ 인 것을 이용함"""
    t = re.sub(r"[.…~\s]+$", "", s)
    if len(t) < 2 or t[-1] != "다":
        return False
    c = t[-2]
    if c in ("겠", "있"):
        return False
    return "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 == 20


def narration_flag(s):
    """내레이션(자막으로 쓴 서술)으로 보이는 줄에 표시를 붙인다. 지우지는 않음 — 검토용.
    돌려주는 값: 해라체_과거 / 음_종결 / 서술_연결 / 3인칭_서술 / "" (해당 없음)"""
    if re.search(r"[!?]\s*$", s):                     # 느낌표·물음표로 끝나면 대화로 봄
        return ""
    if ends_with_past_da(s):
        return "해라체_과거"                           # 예) "그래도 나름 맛있었다"
    if re.search(r"(았|었|였|했)음[.…~\s]*$", s):
        return "음_종결"                               # 예) "날씨는 제일 좋았음"
    if re.match(r"^(그렇게|그리고|그런데|그날|다음날|결국)\b", s) and re.search(r"(고|며|는데|다)[.…\s]*$", s):
        return "서술_연결"                             # 예) "그리고 유튜브를 시작했습니다"
    if NARRATION_SUBJECTS and re.search(r"(" + "|".join(NARRATION_SUBJECTS) + r")(은|는|이|가|과|와)\s", s) \
            and not re.search(r"(요|야|어|지|해)[.~\s]*$", s):
        return "3인칭_서술"                            # 예) "그는 오늘도 라면을 귀엽게 먹는다"
    return ""


# ═════════════════════════════════════════════
# 4️⃣ 검토 결정 불러오기
#    검토표가 이미 있으면, decision 칸이 drop 인 줄을 이번 실행에서 지운다.
#    (검토표는 처음 실행할 때 한 번만 만들어지고, 그 뒤로는 덮어쓰지 않음 → 사람이 적은 결정 보호)
# ═════════════════════════════════════════════
decisions = {}                                       # (영상ID, 줄 번호) → keep / check / drop
review_exists = os.path.exists(REVIEW_FILE)
if review_exists:
    with open(REVIEW_FILE, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            decisions[(row["video_id"], int(row["line_no"]))] = (row.get("decision") or "").strip().lower()
    n_drop = sum(1 for d in decisions.values() if d == "drop")
    print(f"검토표 발견: {REVIEW_FILE} → drop 표시 {n_drop}줄을 반영합니다")
else:
    print("검토표가 없어 새로 만듭니다")


# ═════════════════════════════════════════════
# 5️⃣ 정제 실행 — 영상 파일을 하나씩 열어 한 줄씩 처리
# ═════════════════════════════════════════════
review_rows, summary_rows, skipped_files = [], [], []
total = Counter()                                     # 전체 사유별 줄 수

for file_name in sorted(f for f in os.listdir(IN_DIR) if f.endswith(".txt")):   # 날짜순
    video_id = get_id(file_name)
    with open(os.path.join(IN_DIR, file_name), encoding="utf-8") as f:
        lines = f.read().splitlines()

    # 규칙 0: 한국어 자막인지 확인 (영어 번역 자막이 한국어 트랙으로 올라온 경우 파일째 제외)
    nonempty = [l for l in lines if l.strip()]
    ratio = sum(1 for l in nonempty if HANGUL.search(l)) / len(nonempty) if nonempty else 0
    if ratio < MIN_HANGUL_RATIO:
        skipped_files.append((video_id, file_name, round(ratio, 2)))
        print(f"  제외(한국어 자막 아님, 한글 줄 비율 {ratio:.0%}): {video_id}")
        continue

    state = {"p": 0, "b": 0, "carry": 0}             # 괄호 상태는 영상마다 새로 시작
    kept, reasons = [], Counter()

    for no, raw in enumerate(lines, start=1):         # no = 줄 번호 (1부터)
        if in_ad_range(video_id, no):
            cleaned, reason = None, "ad_segment"      # 규칙 3: 광고 구간
        else:
            kind = caption_middle(lines, no - 1, state)   # [BOYNEXTDOOR 추가] 여러 줄 화면 자막 판단
            if kind == "middle":
                cleaned, reason = None, "comment_only"    # 화면 자막의 가운데 줄 → 삭제
            else:
                if kind == "typo":
                    state.update(p=0, b=0, carry=0)       # 닫는 괄호를 빠뜨린 오타 → 괄호 상태를 풂
                cleaned, reason = clean_line(raw, state)
                if reason in ("no_hangul", "other_speaker") or reason.startswith("other_speaker"):
                    strip_brackets(raw.strip(), state)    # [BOYNEXTDOOR 추가] 지운 줄에서 열린 괄호도 기록해 둠
                                                          #   (예: 한글 없는 "[BOYNEXTDOOR in" 다음 줄의 화면 자막을 지우기 위해)

        flag = narration_flag(cleaned) if cleaned else ""
        decision = decisions.get((video_id, no), "")

        if cleaned and decision == "drop":            # 사람이 검토표에서 drop 으로 표시한 줄
            cleaned, reason = None, "review_drop"

        reasons[reason.split(":")[0]] += 1
        if cleaned:
            kept.append(cleaned)

        if reason != "empty":                         # 빈 줄은 검토표에 적지 않음
            review_rows.append({
                "video_id": video_id, "line_no": no, "original": raw.strip(),
                "cleaned": cleaned or "", "status": "kept" if cleaned else "removed",
                "reason": reason, "narration_flag": flag,
                "decision": decision or (("check" if flag else "keep") if cleaned else ""),
            })

    out_name = file_name[:-4] + CLEAN_TAG + ".txt"     # 원래이름.txt → 원래이름_정제.txt
    with open(os.path.join(OUT_DIR, out_name), "w", encoding="utf-8") as f:
        f.write("\n".join(kept))

    total.update(reasons)
    summary_rows.append([
        video_id, out_name, len(lines), len(kept),
        reasons["other_speaker"], reasons["comment_only"], reasons["no_hangul"],
        reasons["ad_segment"], reasons["review_drop"], reasons["song_lyrics"],
        sum(1 for r in review_rows if r["video_id"] == video_id and r["narration_flag"] and r["status"] == "kept"),
    ])


# ═════════════════════════════════════════════
# 6️⃣ 결과 저장
# ═════════════════════════════════════════════
try:
    if not review_exists:                             # 검토표는 처음 한 번만 만듦
        with open(REVIEW_FILE, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(review_rows[0].keys()))
            writer.writeheader()
            writer.writerows(review_rows)

    with open(SUMMARY_FILE, "w", encoding="utf-8-sig", newline="") as f:   # 요약은 매번 새로 씀
        writer = csv.writer(f)
        writer.writerow(["video_id", "clean_file", "lines_original", "lines_kept", "other_speaker",
                         "comment_only", "no_hangul", "ad_segment", "review_drop", "song_lyrics", "narration_candidates"])
        writer.writerows(summary_rows)
except PermissionError:
    print("저장 실패: 검토표나 요약 파일이 엑셀에 열려 있습니다. 닫고 다시 실행해 주세요.")

if skipped_files:
    with open(NON_KOREAN_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["video_id", "file", "hangul_line_ratio"])
        writer.writerows(skipped_files)
    print(f"\n한국어 자막이 아니라 제외: {len(skipped_files)}개 → {NON_KOREAN_FILE}")

print(f"\n처리한 영상: {len(summary_rows)}개 → {OUT_DIR}")
print(f"남은 줄: {total['kept']}")
print("삭제 사유:", {k: v for k, v in total.items() if k not in ("kept", "empty")})
print("내레이션 후보(검토 필요):", sum(1 for r in review_rows if r["narration_flag"] and r["status"] == "kept"), "줄")
