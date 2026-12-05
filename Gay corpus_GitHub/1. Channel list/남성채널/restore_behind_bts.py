# ═══════════════════════════════════════════════════════════════════════
#  BTS 목록에 '비하인드·브이로그' 영상 되살리기
# ═══════════════════════════════════════════════════════════════════════
# 왜 필요한가
#   BTS.py 를 실행할 때 '비하인드·브이로그는 살린다'는 규칙(KEEP_TITLE_WORDS)이 빠진 버전으로 돌아가서,
#   제목에 'MV', 'Teaser' 등이 들어간 비하인드·브이로그 영상까지 bts_videos_excluded.csv 로 빠졌다.
#   Seventeen_v2.py 와 기준을 맞추기 위해, 그 영상들을 bts_videos.csv 에 다시 넣는다.
#
# 하는 일
#   1) bts_videos_excluded.csv 에서 제목에 behind/비하인드/vlog/브이로그 가 있는 영상만 고른다
#   2) 이미 bts_videos.csv 에 있는 영상은 건너뛴다
#   3) 5 ~ 15분 영상만 조회수·업로드 날짜를 개별 조회한다 (BTS.py 와 같은 방식)
#   4) bts_videos.csv 끝에 덧붙이고, 되살린 목록을 bts_videos_restored.csv 로 따로 남긴다
#
# 실행:  python restore_behind_bts.py   (BTS.py 와 같은 폴더에서)
# ═══════════════════════════════════════════════════════════════════════
import os
import csv
import time
from datetime import date
import yt_dlp

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN_FILE = os.path.join(HERE, "bts_videos.csv")
EXCLUDED_FILE = os.path.join(HERE, "bts_videos_excluded.csv")
RESTORED_FILE = os.path.join(HERE, "bts_videos_restored.csv")

KEEP_TITLE_WORDS = ["behind", "비하인드", "vlog", "브이로그"]       # Seventeen_v2.py 와 같은 단어
DETAIL_MIN_SEC, DETAIL_MAX_SEC = 5 * 60, 15 * 60
collected_on = date.today().isoformat()

detail_options = {
    "quiet": True,
    "skip_download": True,
    "ignoreerrors": True,
    "extractor_args": {"youtube": {"lang": ["ko"]}},
}

with open(MAIN_FILE, encoding="utf-8-sig") as f:
    main_rows = list(csv.DictReader(f))
have = {r["id"] for r in main_rows}

with open(EXCLUDED_FILE, encoding="utf-8-sig") as f:
    targets = [r for r in csv.DictReader(f)
               if any(k in r["title"].lower() for k in KEEP_TITLE_WORDS) and r["id"] not in have]
print("되살릴 비하인드·브이로그 영상:", len(targets), "개")

new_rows = []
with yt_dlp.YoutubeDL(detail_options) as ydl:
    for i, r in enumerate(targets, start=1):
        dur = float(r["duration_sec"]) if r["duration_sec"] else None
        view_count, upload_date = "", ""
        if dur and DETAIL_MIN_SEC <= dur <= DETAIL_MAX_SEC:          # 5 ~ 15분만 개별 조회
            info = ydl.extract_info(r["url"], download=False)
            if info:
                view_count = info.get("view_count") or ""
                d = info.get("upload_date") or ""
                upload_date = f"{d[:4]}-{d[4:6]}-{d[6:]}" if d else ""
            time.sleep(0.5)
            print(f"  개별 조회 {i}/{len(targets)}: {r['id']}")
        views_10k = ("Y" if view_count >= 10000 else "N") if view_count != "" else ""
        new_rows.append({
            "id": r["id"], "url": r["url"], "title": r["title"],
            "duration_sec": int(dur) if dur else "", "duration_min": round(dur / 60, 1) if dur else "",
            "view_count": view_count, "views_10k": views_10k,
            "upload_date": upload_date, "collected_on": collected_on,
        })

fields = list(main_rows[0].keys())
with open(MAIN_FILE, "w", encoding="utf-8-sig", newline="") as f:      # 원래 목록 + 되살린 영상
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(main_rows + new_rows)
with open(RESTORED_FILE, "w", encoding="utf-8-sig", newline="") as f:  # 되살린 영상만 따로 기록
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(new_rows)

print(f"완료: {len(new_rows)}개를 {MAIN_FILE} 에 덧붙였습니다 (목록: {RESTORED_FILE})")
