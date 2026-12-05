import csv                  # 라이브러리: 표 형식 파일을 안전하게 쓰는 도구
import time                 # 라이브러리: 요청 사이에 잠깐 쉬게 하는 도구
from datetime import date   # 라이브러리: 오늘 날짜(수집일)를 기록하는 도구
import yt_dlp               # 라이브러리: 유튜브 정보 수집 도구

# 1️⃣ 수집 설정
url = "https://www.youtube.com/channel/UC5KhGGSWzZ19va3dt43co4g/videos"   # 석시원 Seok&Wonnie 일반 영상 탭 (쇼츠·라이브 제외)
output_file = "seoksiwon_videos.csv"                                     # 저장할 파일 이름
collected_on = date.today().isoformat()                                  # 수집일 (예: 2026-10-04)

# True로 바꾸면 모든 영상의 조회수·업로드 날짜를 영상별로 정확히 조회합니다 (느림: 수십 분).
# False면 목록에서 조회수를 먼저 읽고, 조회수가 비어 있는 영상만 개별 조회합니다 (빠름).
FETCH_DETAILS = False

list_options = {
    "extract_flat": True,                              # 영상은 받지 않고 목록만
    "quiet": True,                                     # 진행 메시지 숨김
    "extractor_args": {"youtube": {"lang": ["ko"]}},   # 한국어 제목 요청
}

detail_options = {
    "quiet": True,
    "skip_download": True,                             # 영상 파일은 받지 않음
    "ignoreerrors": True,                              # 멤버십 전용·비공개 영상은 건너뜀
    "extractor_args": {"youtube": {"lang": ["ko"]}},
}


def get_details(ydl, video_url):
    """영상 하나의 조회수와 업로드 날짜를 개별 조회하는 함수"""
    info = ydl.extract_info(video_url, download=False)
    if not info:                                       # 조회 실패 (멤버십 전용 등)
        return None, ""
    upload_date = info.get("upload_date") or ""        # 형식: 20240811
    if upload_date:
        upload_date = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:]}"   # 2024-08-11로 변환
    return info.get("view_count"), upload_date


# 2️⃣ 유튜브에서 영상 목록 가져오기
with yt_dlp.YoutubeDL(list_options) as ydl:
    info = ydl.extract_info(url, download=False)

entries = info["entries"]
print("목록 수집 완료:", len(entries), "개 영상")

# 3️⃣ 영상별 정보 정리 (필요하면 개별 조회)
rows = []
detail_count = 0

with yt_dlp.YoutubeDL(detail_options) as detail_ydl:
    for i, video in enumerate(entries, start=1):
        video_id = video["id"]
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        title = (video.get("title") or "").replace("\n", " ").replace("\r", " ")   # 제목 속 줄바꿈 제거

        duration = video.get("duration")
        duration_sec = int(duration) if duration else ""
        duration_min = round(duration / 60, 1) if duration else ""

        view_count = video.get("view_count")   # 목록에서 바로 읽은 조회수 (없을 수도 있음)
        upload_date = ""

        if FETCH_DETAILS or view_count is None:
            view_count, upload_date = get_details(detail_ydl, video_url)
            detail_count += 1
            time.sleep(0.5)                     # 유튜브에 요청을 너무 빨리 보내지 않도록 잠깐 쉼
            print(f"  개별 조회 {i}/{len(entries)}: {video_id}")

        views_10k = ""
        if view_count is not None:
            views_10k = "Y" if view_count >= 10000 else "N"   # 조회수 1만 기준 충족 여부

        rows.append([
            video_id, video_url, title, duration_sec, duration_min,
            view_count if view_count is not None else "", views_10k,
            upload_date, collected_on,
        ])

# 4️⃣ CSV 파일로 저장하기
try:
    with open(output_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)   # 쉼표 구분 → 엑셀에서 바로 칸이 나뉨
        writer.writerow([
            "id", "url", "title", "duration_sec", "duration_min",
            "view_count", "views_10k", "upload_date", "collected_on",
        ])
        writer.writerows(rows)

    print("완료:", len(rows), "개 영상 →", output_file)
    print("개별 조회한 영상 수:", detail_count)

except PermissionError:
    print("저장 실패: 파일이 엑셀 등에서 열려 있습니다. 파일을 닫고 다시 실행해 주세요.")
