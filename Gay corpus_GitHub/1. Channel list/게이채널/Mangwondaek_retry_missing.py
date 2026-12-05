import csv
import time
import yt_dlp
from yt_dlp.utils import DownloadError

# 1️⃣ 설정: 다시 조회할 파일 이름
input_file = "mangwondaek_videos.csv"            # 원래 결과 파일
output_file = "mangwondaek_videos_retry.csv"     # 재조회 결과를 저장할 새 파일

options = {
    "quiet": True,
    "no_warnings": True,
    "skip_download": True,
    "extractor_args": {"youtube": {"lang": ["ko"]}},
}


def classify_error(message):
    """오류 메시지를 보고 실패 이유를 짧게 분류하는 함수"""
    m = message.lower()
    if "members-only" in m or "join this channel" in m:
        return "members_only"      # 멤버십 전용 영상
    if "not a bot" in m or "sign in to confirm" in m:
        return "bot_check"         # 유튜브의 봇 확인 (요청이 너무 많음)
    if "private" in m:
        return "private"           # 비공개 영상
    if "age" in m:
        return "age_restricted"    # 연령 제한 영상
    return "other"


# 2️⃣ 원래 파일 읽기
with open(input_file, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fieldnames = reader.fieldnames + ["status"]   # 실패 이유를 기록할 열 추가

targets = [r for r in rows if not r["view_count"]]
print("조회수가 비어 있는 영상:", len(targets), "개 → 다시 조회합니다")

# 3️⃣ 비어 있는 영상만 다시 조회
with yt_dlp.YoutubeDL(options) as ydl:
    for i, row in enumerate(rows, start=1):
        if row["view_count"]:
            row["status"] = "ok"
            continue
        try:
            info = ydl.extract_info(row["url"], download=False)
            views = info.get("view_count")
            row["view_count"] = views if views is not None else ""
            row["views_10k"] = ("Y" if views >= 10000 else "N") if views is not None else ""
            d = info.get("upload_date") or ""
            row["upload_date"] = f"{d[:4]}-{d[4:6]}-{d[6:]}" if d else ""
            row["status"] = "ok_retry"
        except DownloadError as e:
            row["status"] = classify_error(str(e))
        print(f"  {i}/{len(rows)} {row['id']}: {row['status']}")
        time.sleep(1)   # 봇 확인을 피하려고 1초씩 쉼

# 4️⃣ 새 파일로 저장 (원래 파일은 그대로 둠)
try:
    with open(output_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print("완료 →", output_file)

    # 실패 이유별 개수 요약
    summary = {}
    for r in rows:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    print("상태 요약:", summary)

except PermissionError:
    print("저장 실패: 파일이 엑셀 등에서 열려 있습니다. 파일을 닫고 다시 실행해 주세요.")
