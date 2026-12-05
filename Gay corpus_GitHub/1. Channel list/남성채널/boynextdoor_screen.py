import os                   # 라이브러리: 폴더·파일 경로를 다루는 도구
import csv                  # 라이브러리: 표 형식 파일을 안전하게 쓰는 도구
import time                 # 라이브러리: 요청 사이에 잠깐 쉬게 하는 도구
from datetime import date   # 라이브러리: 오늘 날짜(수집일)를 기록하는 도구
import yt_dlp               # 라이브러리: 유튜브 정보 수집 도구

# ※ BTS.py 와 같은 방식의 SEVENTEEN 코드 (두 남성 채널의 수집 절차를 맞추기 위함)
#    달라진 점
#    ① 채널 주소·파일 이름 변경, 최신 1000개까지 처리
#    ② 뮤직비디오·음원 관련 영상(제목으로 판단)은 목록에서 빼서 따로 저장 → bts_videos_excluded.csv
#    ③ 개별 조회(조회수·업로드 날짜)는 길이 5 ~ 15분 영상에만 함 (기준 밖 영상은 어차피 3단계에서 제외됨 → 시간 절약)

# 1️⃣ 수집 설정
url = "https://www.youtube.com/@boynextdoor_official/videos"    # SEVENTEEN '동영상' 탭 (쇼츠·라이브 제외, 최신순)
#   ※ 브라우저 주소의 ?view=0&sort=dd&shelf_id=2 는 "최신순 정렬" 표시일 뿐이라 빼도 같은 목록이 나옴
output_file = os.path.join(os.path.dirname(os.path.abspath(__file__)),   # 이 코드 파일이 있는 폴더
                           "boynextdoor_videos_v2.csv")                    # 저장할 파일 이름
excluded_file = output_file.replace(".csv", "_excluded.csv")             # 뮤비 등으로 뺀 영상 목록
collected_on = date.today().isoformat()             # 수집일 (예: 2026-10-12)

# True로 바꾸면 모든 영상의 조회수·업로드 날짜를 영상별로 정확히 조회합니다 (느림: 수십 분).
# False면 목록에서 조회수를 먼저 읽고, 조회수가 비어 있는 영상만 개별 조회합니다 (빠름).
FETCH_DETAILS = False

# 최대 몇 개 영상까지 처리할지. 0 = 전부.  예) 500 → 앞에서부터 500개만 처리하고 저장
#   ※ 영상 탭은 최신 영상부터 나오므로, 500으로 두면 "최근 500개"만 모인다
MAX_VIDEOS = 1000

# 길이 5 ~ 15분 영상만 개별 조회 (그 밖의 영상은 목록 정보만 기록)
DETAIL_MIN_SEC, DETAIL_MAX_SEC = 5 * 60, 15 * 60

# 제목에 이 말이 들어 있으면 뮤직비디오·음원 관련 영상으로 보고 뺀다 (대소문자 구분 없음)
#   '동영상' 탭에는 뮤직비디오도 함께 올라오므로 (홈 화면의 'Music Collection'은 그중 일부를 모아 보여 줄 뿐)
EXCLUDE_TITLE_WORDS = [
    "official mv", "m/v", "music video", "lyric video", "visualizer", "official teaser",
    "teaser", "trailer", "dance practice", "choreography", "performance video",
    "official audio", "live clip", "music collection",
    # ※ "stage", "audio"는 넣지 않음: '백스테이지(backstage)', '오디션(audition)' 같은 영상까지 빠지기 때문
]
# 단, 제목에 이 말이 있으면 위 단어가 있어도 빼지 않는다 (뮤비·안무 촬영 '비하인드'는 멤버들의 대화 영상이므로)
#   예) "MV 촬영 비하인드", "Live Clip BEHIND", "Trailer BEHIND THE SCENES"
KEEP_TITLE_WORDS = ["behind", "비하인드", "vlog", "브이로그"]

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

# 뮤직비디오·음원 관련 영상 빼기 (제목 기준)
excluded = []
kept_entries = []
for v in entries:
    t = (v.get("title") or "").lower()
    hit = next((w for w in EXCLUDE_TITLE_WORDS if w in t), None)
    if hit and any(k in t for k in KEEP_TITLE_WORDS):   # 비하인드·브이로그는 살림
        hit = None
    if hit:
        excluded.append([v["id"], f"https://www.youtube.com/watch?v={v['id']}",
                         (v.get("title") or "").replace("\n", " "), v.get("duration") or "", hit])
    else:
        kept_entries.append(v)
entries = kept_entries
print("제목으로 뺀 뮤비·음원 관련 영상:", len(excluded), "개 →", excluded_file)

if MAX_VIDEOS:
    entries = entries[:MAX_VIDEOS]                     # 앞에서부터 MAX_VIDEOS 개만 남김
    print("이 중 앞의", len(entries), "개만 처리합니다 (MAX_VIDEOS)")

# 3️⃣ 영상별 정보 정리 (필요하면 개별 조회)
rows = []
detail_count = 0

# Ctrl + C 로 중간에 멈춰도, 그때까지 모은 영상은 아래 4️⃣ 에서 저장된다
try:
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

            in_range = bool(duration) and DETAIL_MIN_SEC <= duration <= DETAIL_MAX_SEC   # 5 ~ 15분인지
            if in_range and (FETCH_DETAILS or view_count is None):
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
except KeyboardInterrupt:
    print(f"\n중간에 멈춤: 지금까지 {len(rows)}개 영상을 저장합니다")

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
    with open(excluded_file, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "url", "title", "duration_sec", "matched_word"])
        writer.writerows(excluded)
    print("개별 조회한 영상 수:", detail_count)

except PermissionError:
    print("저장 실패: 파일이 엑셀 등에서 열려 있습니다. 파일을 닫고 다시 실행해 주세요.")

