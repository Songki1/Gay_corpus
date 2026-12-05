import os
import re
import csv
import html

# ═══════════════════════════════════════════════════════════════════════
#  3단계: 자막(VTT) → 텍스트(txt) — 채널: LE SSERAFIM (@LESSERAFIM_official)
# ═══════════════════════════════════════════════════════════════════════
# ※ read_vtt_boynextdoor.py 와 같은 절차. 달라진 점은 폴더 위치뿐
#    - 이 코드 파일이 있는 폴더("3. subtitles VTT")를 기준으로 파일을 찾음
#    - 자막(VTT)은 "3. subtitles VTT/subtitles/lesserafim" 에서 읽음 (download_subs_lesserafim.py 가 받아 둔 곳)
#    - 영상 목록(제목·날짜·길이)은 "2. Channel crawling Code/lesserafim_videos.csv" 에서 읽고,
#      거기 없으면 "1. Channel list/여성채널/lesserafim_videos.csv" 에서 읽음
#    - 결과 txt는 정제 코드가 바로 읽을 수 있게 "4. texts files/lesserafim" 에 저장
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)                                   # "Gay corpus"
sub_folder = os.path.join(HERE, "subtitles", "lesserafim")
text_folder = os.path.join(BASE, "4. texts files", "lesserafim")
os.makedirs(text_folder, exist_ok=True)

# 제목·날짜를 가져올 목록 파일
info_file = os.path.join(BASE, "2. Channel crawling Code", "lesserafim_videos.csv")
if not os.path.exists(info_file):
    info_file = os.path.join(BASE, "1. Channel list", "여성채널", "lesserafim_videos.csv")

INCLUDE_AUTO = False   # False: 자동 자막은 txt로 만들지 않고 건너뜀 / True: 자동 자막도 포함

MIN_MINUTES = 5        # 영상 길이 하한 (분, 이 값 포함)
MAX_MINUTES = 15       # 영상 길이 상한 (분, 이 값 포함)

TIME_LINE = re.compile(r"\d{2}:\d{2}:\d{2}\.\d{3}\s+-->")
TAG = re.compile(r"<[^>]+>")


def safe_name(text, max_len=50):
    """제목을 파일 이름으로 쓸 수 있게 다듬는 함수"""
    text = re.sub(r'[\\/:*?"<>|]', "", text)      # 윈도우 금지 문자 제거
    text = re.sub(r"[^\u0000-\uFFFF]", "", text)   # 확장 영역 이모지 제거
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_len].strip(" .")               # 50자까지만, 끝의 점·공백 제거


def read_vtt(path):
    with open(path, encoding="utf-8") as f:
        raw = f.read()

    is_auto = "<c>" in raw

    lines = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE", "STYLE")):
            continue
        if TIME_LINE.match(line):
            continue
        line = TAG.sub("", line)
        line = html.unescape(line).replace("\xa0", " ")
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        if is_auto and lines and lines[-1] == line:
            continue
        lines.append(line)

    return lines, is_auto


# [10/24 보완] 엑셀로 열었다 저장하면 '-'로 시작하는 영상 ID가 '#NAME?'으로 깨진다.
#   → id 칸 대신, 엑셀이 건드리지 않는 url 칸("...watch?v=영상ID")에서 ID를 꺼내 쓴다
def id_from_url(row):
    url = row.get("url") or ""
    return url.split("v=")[-1][:11] if "v=" in url else row["id"]

# 영상 ID → 제목·날짜 정보를 담은 딕셔너리 만들기
video_info = {}
with open(info_file, encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        row["id"] = id_from_url(row)              # [10/24 보완] 깨진 ID를 url에서 다시 꺼냄
        video_info[row["id"]] = row

count = 0
skipped_auto = 0
skipped_length = 0
skipped_no_info = 0
for file_name in sorted(os.listdir(sub_folder)):
    if not file_name.endswith(".vtt"):
        continue

    video_id = file_name.split(".")[0]
    row = video_info.get(video_id, {})

    # 영상 길이 확인 (목록 CSV의 duration_sec 사용)
    duration_sec = row.get("duration_sec", "")
    if not duration_sec:                          # 길이 정보가 없으면 판단할 수 없으므로 제외
        skipped_no_info += 1
        print(f"{video_id}: 길이 정보 없음 → 제외")
        continue
    minutes = float(duration_sec) / 60
    if not (MIN_MINUTES <= minutes <= MAX_MINUTES):
        skipped_length += 1
        print(f"{video_id}: {int(float(duration_sec))}초({minutes:.1f}분) → 길이 기준 밖이라 제외")
        continue

    lines, is_auto = read_vtt(os.path.join(sub_folder, file_name))

    if is_auto and not INCLUDE_AUTO:          # 자동 자막이면 건너뜀
        skipped_auto += 1
        print(f"{video_id}: 자동 자막 → 제외")
        continue

    date = row.get("upload_date") or "날짜없음"
    title = safe_name(row.get("title", ""))
    new_name = f"{date}_{video_id}_{title}.txt" if title else f"{date}_{video_id}.txt"

    with open(os.path.join(text_folder, new_name), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    count += 1
    print(f"{new_name}: {'자동' if is_auto else '수동'} 자막, {len(lines)}줄")

print("완료:", count, "개 파일 →", text_folder)
print("제외한 자동 자막:", skipped_auto, "개")
print(f"길이 기준({MIN_MINUTES} ~ {MAX_MINUTES}분) 밖이라 제외:", skipped_length, "개")
print("길이 정보가 없어 제외:", skipped_no_info, "개")