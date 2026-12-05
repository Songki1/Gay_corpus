# ═══════════════════════════════════════════════════════════════════════
#  2단계: 자막(VTT) 받기 — 채널: LE SSERAFIM (@LESSERAFIM_official)
# ═══════════════════════════════════════════════════════════════════════
# ※ download_subs_boynextdoor.py 와 같은 절차. 달라진 점은 아래뿐
#    ① 영상 목록 csv를 찾는 위치: 이 코드가 있는 폴더("2. Channel crawling Code")에 있으면 그것을,
#       없으면 "1. Channel list/여성채널" 에 있는 파일을 그대로 읽음 (따로 복사할 필요 없음)
#    ② 자막은 "3. subtitles VTT/subtitles/lesserafim" 에 바로 저장 (다음 단계 read_vtt_lesserafim.py 가 읽는 곳)
#       ※ 남성·게이 채널은 이 폴더 안 subtitles 에 받은 뒤 옮겼지만, 여성 채널은 처음부터 3. 폴더에 받음
#
#    그대로인 점 (다른 채널과 같은 기준)
#    - 조회수 1만 이상, 길이 5 ~ 15분 영상만
#    - 사람이 단 한국어 자막('ko')을 받음. 자동 자막은 '.auto.ko.vtt' 로 따로 받아 두고 3단계에서 제외
#    - 이미 받은 자막은 건너뜀 → 중간에 끊겨도 다시 실행하면 이어서 받음
#
# 실행:  python download_subs_lesserafim.py   (터미널 위치와 상관없이 실행 가능)

import csv
import os
import time
import yt_dlp
from yt_dlp.utils import DownloadError

# ─────────────────────────────────────────────
# 1️⃣ 설정
# ─────────────────────────────────────────────
HERE = os.path.dirname(os.path.abspath(__file__))        # 이 코드 파일이 있는 폴더
BASE = os.path.dirname(HERE)                             # 코퍼스 최상위 폴더 ("Gay corpus")

LIST_NAME = "lesserafim_videos.csv"                            # 1단계에서 만든 영상 목록
input_file = os.path.join(HERE, LIST_NAME)               # ① 먼저 이 폴더에서 찾고
if not os.path.exists(input_file):                       #    없으면 1. 폴더의 여성채널에서 찾음
    input_file = os.path.join(BASE, "1. Channel list", "여성채널", LIST_NAME)

sub_folder = os.path.join(BASE, "3. subtitles VTT", "subtitles", "lesserafim")   # ② 자막 저장 폴더
log_file = os.path.join(HERE, "lesserafim_subs_log.csv")       # 어떤 자막을 받았는지 기록하는 파일

MIN_VIEWS = 10000      # 조회수 기준 (선정 기준 1). 0으로 바꾸면 조회수 상관없이 전부 받음
SLEEP_SEC = 2          # 영상 사이에 쉬는 시간(초). 유튜브 차단을 피하기 위함
ONLY_5_15 = True       # True: 길이 5 ~ 15분 영상만 자막을 받음

os.makedirs(sub_folder, exist_ok=True)                   # 폴더가 없으면 만들기

common = {
    "quiet": True,
    "no_warnings": True,
    "skip_download": True,                               # 영상은 받지 않고 자막만
    "subtitleslangs": ["ko"],                            # 한국어 자막만
    "subtitlesformat": "vtt",
    "outtmpl": os.path.join(sub_folder, "%(id)s.%(ext)s"),   # 파일 이름: 영상ID.ko.vtt
    "extractor_args": {"youtube": {"lang": ["ko"]}},
}

probe_ydl = yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True})       # 자막 종류 확인용
manual_ydl = yt_dlp.YoutubeDL({**common, "writesubtitles": True})                                 # 수동 자막 다운로드용
auto_ydl = yt_dlp.YoutubeDL({**common, "writeautomaticsub": True,
                             "outtmpl": os.path.join(sub_folder, "%(id)s.auto.%(ext)s")})          # 자동 자막 다운로드용


# ─────────────────────────────────────────────
# 2️⃣ 대상 영상 고르기: 조회수가 확인된(=접근 가능한) 영상
# ─────────────────────────────────────────────
# [10/24 보완] 엑셀로 열었다 저장하면 '-'로 시작하는 영상 ID가 '#NAME?'으로 깨진다.
#   → id 칸 대신, 엑셀이 건드리지 않는 url 칸("...watch?v=영상ID")에서 ID를 꺼내 쓴다
def id_from_url(row):
    url = row.get("url") or ""
    return url.split("v=")[-1][:11] if "v=" in url else row["id"]

with open(input_file, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
for r in rows:
    r["id"] = id_from_url(r)                             # [10/24 보완] 깨진 ID를 url에서 다시 꺼냄

targets = []
for r in rows:
    if not r["view_count"]:                              # 조회수가 없으면 접근 불가 영상으로 보고 제외
        continue
    if float(r["view_count"]) < MIN_VIEWS:
        continue
    if ONLY_5_15:                                        # 길이 5 ~ 15분만
        if not r["duration_sec"] or not (5 * 60 <= float(r["duration_sec"]) <= 15 * 60):
            continue
    targets.append(r)

print("입력 파일:", input_file)
print("자막 수집 대상:", len(targets), "개 영상")
print("자막 저장 폴더:", sub_folder)


# ─────────────────────────────────────────────
# 3️⃣ 영상별로 자막 종류 확인 → 다운로드
# ─────────────────────────────────────────────
log_rows = []

try:                                                     # Ctrl + C 로 멈춰도 아래 4️⃣ 에서 기록은 저장됨
    for i, r in enumerate(targets, start=1):
        video_id = r["id"]
        sub_path = os.path.join(sub_folder, f"{video_id}.ko.vtt")
        record = {
            "id": video_id, "title": r["title"], "upload_date": r["upload_date"],
            "view_count": r["view_count"], "duration_min": r["duration_min"],
            "sub_type": "", "video_language": "", "uploader": "", "status": "", "file": "",
        }

        # 이미 받은 자막이 있으면 건너뜀 (중간에 끊겨도 이어서 실행 가능)
        if os.path.exists(sub_path):
            record.update(status="already_exists", file=sub_path)
            log_rows.append(record)
            print(f"  {i}/{len(targets)} {video_id}: 이미 있음")
            continue

        try:
            info = probe_ydl.extract_info(r["url"], download=False)
            record["video_language"] = info.get("language") or ""          # 유튜브가 판단한 영상 원어
            record["uploader"] = info.get("uploader_id") or info.get("channel") or ""   # 이 영상을 올린 채널

            if "ko" in (info.get("subtitles") or {}):                       # 사람이 단 한국어 자막
                manual_ydl.download([r["url"]])
                record["sub_type"] = "manual"
            elif "ko" in (info.get("automatic_captions") or {}):           # 자동 생성 한국어 자막
                auto_ydl.download([r["url"]])
                record["sub_type"] = "auto"
            elif any(k.startswith("ko-") for k in (info.get("subtitles") or {})):   # 'ko-KR' 같은 다른 이름의 한국어 자막
                record["sub_type"] = "manual_ko_variant"
                record["status"] = "check"                    # 받지 않고 표시만 (확인 후 결정)
            else:
                record["sub_type"] = "none"

            if os.path.exists(sub_path):
                record.update(status="ok", file=sub_path)
            elif not record["status"]:
                record["status"] = "no_korean_sub"

        except DownloadError as e:
            msg = str(e).lower()
            if "not a bot" in msg or "429" in msg:
                record["status"] = "blocked"          # 요청이 많아 막힘 → 나중에 다시 실행
            elif "members-only" in msg or "join this channel" in msg:
                record["status"] = "members_only"
            else:
                record["status"] = "error"

        log_rows.append(record)
        print(f"  {i}/{len(targets)} {video_id}: {record['sub_type'] or '-'} / {record['status']}")
        time.sleep(SLEEP_SEC)
except KeyboardInterrupt:
    print(f"\n중간에 멈춤: 지금까지 {len(log_rows)}개 영상 기록을 저장합니다 (다시 실행하면 이어서 받음)")


# ─────────────────────────────────────────────
# 4️⃣ 기록 파일 저장
# ─────────────────────────────────────────────
try:
    with open(log_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(log_rows[0].keys()) if log_rows else ["id"])
        writer.writeheader()
        writer.writerows(log_rows)

    summary = {}
    for rec in log_rows:
        key = f"{rec['sub_type'] or '-'}/{rec['status']}"
        summary[key] = summary.get(key, 0) + 1
    print("완료 →", log_file)
    print("요약:", summary)

except PermissionError:
    print("저장 실패: 기록 파일이 엑셀 등에서 열려 있습니다. 파일을 닫고 다시 실행해 주세요.")
