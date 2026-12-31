### 봇과 Mini App에서 함께 쓰는 말. 마크업 없는 일반 텍스트.

retry = 다시 시도
unknown = 알 수 없음
artist-albums = 보관함에 앨범 { $count }개
artist-similar = 비슷한 아티스트
album-count = 앨범 { $count }개
track-count = { $count }곡
artist-count = 아티스트 { $count }명
stats-lyrics = 가사: 번역 { $translated }, 싱크 { $synced }
stats-size = 디스크 사용량 { $size }
weekly-title = 이 주의 앨범
notify-lyrics = Mini App에서 한 요청
notify-scans = 보관함 스캔

## 문제: 거부되거나 실패한 이유. id의 끝은 backend 코드.

problem-auth_invalid = 접근 권한을 확인하지 못했어요. Telegram에서 Mini App을 다시 열어 주세요. 그래도 안 되면 서버 설정을 확인해 주세요.
problem-user_not_allowed = Ownify를 사용할 권한이 없어요
problem-not_owner = 다른 사용자의 항목이에요
problem-admin_only = 관리자만 할 수 있어요
problem-invitation_invalid = 이 초대는 더 이상 쓸 수 없어요. 새 초대를 요청하세요.
problem-nothing_shared = 이 링크로 열 수 있는 것이 없어요. 음악이 삭제됐을 수 있어요.
problem-user_not_found = 이 사람은 더 이상 접근할 수 없어요
problem-not_removable = 서버 설정 파일에 적힌 사람이에요
problem-request_not_found = 해당 요청이 없어요
problem-track_not_found = 이 요청에 해당 곡이 없어요
problem-lyrics_not_found = 이 곡에 저장된 가사가 없어요
problem-lyrics_changed = 그사이 가사가 바뀌었어요
problem-lyrics_busy = 이 곡의 가사를 처리하고 있어요
problem-invalid_line = 이 텍스트는 가사 한 줄로 쓸 수 없어요
problem-lyrics_edited = 직접 수정한 가사예요
problem-lyrics_not_written = 가사 파일을 쓸 수 없어요
problem-invalid_range = 트랙이 5초 이상 남아야 하고, 잘라낼 부분이 있어야 해요
problem-track_changed = 그사이 트랙이 바뀌었어요. 다시 확인해 주세요.
problem-trim_failed = 트랙을 자르지 못했어요. 파일은 그대로예요.
problem-invalid_term = 용어집에 넣을 수 없는 내용이에요
problem-glossary_full = 이 아티스트의 용어가 최대 개수에 도달했어요
problem-term_not_found = 이 용어는 더 이상 없어요
problem-library_item_not_found = 보관함에 없는 항목이에요
problem-artist_not_found = 그런 아티스트가 없어요
problem-invalid_request = 입력한 내용이 올바르지 않아요. 확인하고 다시 시도해 주세요
problem-invalid_setting = 사용할 수 없는 값이에요
problem-already_running =
    { $what ->
        [lyrics] 가사를 이미 처리하고 있어요. 끝날 때까지 기다려 주세요
        [audio] 음량 분석이 이미 진행 중이에요
        [request] 같은 요청이 이미 진행 중이에요
        [scan] 보관함 스캔이 이미 진행 중이에요. 곧 결과를 알려 드릴게요
       *[other] 이미 진행 중이에요
    }
problem-wrong_state = 요청이 아직 진행 중이에요. 끝날 때까지 기다려 주세요
problem-not_retryable = 실패한 요청만 다시 시도할 수 있어요
problem-album_busy = 아직 요청이 이 파일을 처리 중이에요. 끝날 때까지 기다려 주세요
problem-cleanup_running = 이미 정리하고 있어요
problem-not_registered = Ownify가 아직 이 파일을 몰라요. 보관함을 스캔한 뒤 다시 시도해 주세요
problem-no_tracks = 이 요청의 곡이 보관함에 없어요
problem-up_to_date = 가사가 이미 최신 상태예요
problem-translation_disabled = 이 서버에서는 번역이 꺼져 있어요
problem-weekly_album_disabled = 이 서버에서는 이 주의 앨범이 꺼져 있어요
problem-rate_limited = 요청이 너무 많아요. { $seconds }초 후에 다시 시도해 주세요
problem-daily_limit = 하루 요청 한도({ $limit })를 다 썼어요. 내일 다시 시도해 주세요.
problem-active_limit = 동시에 진행할 수 있는 요청은 { $limit }개예요. 하나가 끝날 때까지 기다려 주세요.
problem-translation_limit = 오늘의 번역 한도를 다 썼어요. 내일 다시 시도해 주세요.
problem-navidrome_unavailable = 음악 보관함(Navidrome)이 응답하지 않아요. 잠시 후 다시 시도해 주세요.
problem-not_ready = Ownify가 아직 준비 중이에요. 1분쯤 후에 다시 시도해 주세요.
problem-extension_unavailable = 모듈이 응답하지 않아요. 나중에 다시 시도하세요.
problem-extension_refused = 모듈이 지금은 이 작업을 할 수 없어요
problem-extension_timeout = 모듈이 너무 오래 걸려서 대기를 끝냈어요. 다시 시도하세요.
problem-extension_failed = 모듈이 작업을 끝내지 못했어요. 자세한 내용은 모듈 로그에 있어요.
problem-extension_not_permitted = 모듈에 허용되지 않은 작업이에요
problem-llm_unavailable = 이 서버에는 언어 모델이 설정되어 있지 않아요
problem-llm_limit_reached = 언어 모델의 하루 한도를 다 썼어요. 내일 다시 시도하세요.
problem-translation_paused = 오늘 모델 예산을 다 썼어요. 내일까지 번역하지 않아요
problem-no_answer = 응답이 없어요
problem-database_not_writable = 데이터베이스에 쓸 수 없어요. 디스크와 권한을 확인하세요
problem-navidrome_no_login = 로그인 정보가 없어요: NAVIDROME_USER, NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome이 설정의 로그인 정보를 받아들이지 않아요
problem-llm_no_key = 키가 없어서 번역하지 않아요: LLM_API_KEY
problem-llm_key_rejected = 언어 모델이 키를 받아들이지 않아요. LLM_API_KEY를 확인하세요
problem-llm_no_answer = 언어 모델이 응답하지 않아요
problem-budget_without_prices = 가격이 없으면 예산이 작동하지 않아요. LLM_PRICE_INPUT과 LLM_PRICE_OUTPUT을 설정하세요
problem-lyrics_no_answer = 응답하는 가사 서비스가 없어요
problem-disk_low = 디스크 공간이 얼마 남지 않았어요
problem-backup_missing = 최근 이틀 동안의 백업이 없어요
problem-backup_unreadable = 최신 백업을 읽을 수 없었어요. 새로 만들고 디스크를 확인하세요.
problem-offsite_no_answer = 사본을 보내는 서비스가 응답하지 않아요
problem-offsite_failed = 마지막 사본을 보내지 못했어요. 자세한 내용은 서버 로그에 있어요.
problem-unexpected = 문제가 발생했어요. 자세한 내용은 서버 로그에 있어요.
problem-unknown = 작업에 실패했어요: { $detail }

## 보관함에서 삭제

delete-button = 삭제
cancel-button = 취소
invitation-share = 제 음악 보관함 초대예요. 링크를 열고 시작을 누르세요.
share-button = 공유
revoke-button = 초대 취소
deletion-title = 보관함에서 삭제할까요?
deletion-tracks = 곡 수: { $count }
deletion-frees = 확보되는 공간: { $size }
deletion-shared = { $size }는 그대로 남아요. 같은 파일을 다른 폴더에서 쓰고 있어요
deletion-unknown = Ownify가 파일을 몰라서 남는 곡: { $count }
deletion-others = 다른 사용자도 요청한 항목이에요. 모두에게서 사라져요
deletion-final = 파일이 가사와 함께 디스크에서 삭제돼요. 되돌릴 수 없어요.
deletion-done = 삭제한 곡: { $count } · 확보한 공간 { $size }
deletion-failed = 삭제하지 못했어요: { $titles }
deletion-mark = 보관함에서 삭제됨
lyrics-replace-question = 직접 수정한 가사예요. 다시 찾으면 가사가 바뀌고 수정한 내용은 사라져요.
lyrics-replace-button = 바꾸기
lyrics-edited-left = 직접 수정되어 그대로 둔 곡: { $count }
storage-title = 저장 공간
storage-free = { $total } 중 { $free } 사용 가능
disk-low-title = 디스크 공간이 부족해요

## 한 사람의 한도

limit-requests = 하루 요청
limit-active = 동시 요청
limit-tokens = 하루 번역 토큰
limit-budget = 하루 모델 예산
limit-none = 제한 없음

## What works and what is not set up; a check is named by the last word of its id

checks-title = 설정 점검
checks-all-good = 모두 설정되어 있어요
checks-problems = 문제: { $count }
# A service nobody switched on
checks-off = 꺼짐
check-bot = 텔레그램 봇
check-database = 데이터베이스
check-translation = 번역
check-lyrics = 가사 검색
check-disk = 디스크 공간
check-backups = 백업
# Copies of the backups in the cloud or on another computer
check-offsite = 이 컴퓨터 밖의 사본

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = 언어 모델
usage-today = 오늘
usage-week = 이번 주
usage-month = 이번 달
# How often the language model was asked
usage-calls = 호출: { $count }
usage-tokens = 토큰: { $count }
usage-everyone = 모두
usage-budget = 오늘 예산: { $budget } 중 { $spent }
usage-no-prices = 서버에 LLM_PRICE_INPUT과 LLM_PRICE_OUTPUT을 설정하면 비용을 알 수 있어요.
usage-by-person = 이번 달 사람별
usage-by-module = 이번 달 모듈별
usage-by-model = 이번 달 모델별
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = 약 { $tokens } 토큰

## Long silence at the ends of tracks

silence-at-start = 처음의 무음: { $length }
silence-at-end = 끝의 무음: { $length }
silence-trim-button = 자르기
silence-leave-button = 그대로 두기

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = 기기
# Under the title
devices-hint = 텔레그램 밖에서 로그인한 곳이에요
# Instead of the list
devices-none = 텔레그램 밖에서 로그인한 곳이 없어요.
# $date: "Jan 10, 2026"
device-last-used = 마지막 사용: { $date }
# Shows a code that is typed on the new device
device-add-button = 기기 추가
# Ends the session on a device; also on the page of the browser itself
device-end-button = 로그아웃
# $name: "Firefox on Linux"
device-end-question = 이 기기에서 로그아웃할까요? { $name }
# Under the code
device-code-hint = 새 기기에서 Ownify를 열고 이 코드를 입력하세요. 10분 안에 한 번만 쓸 수 있어요. 계정이 열리는 코드이니 아무에게도 알려 주지 마세요.
# Signing in on a device
problem-code_invalid = 코드가 틀렸거나 이미 썼거나 오래됐어요. 새 코드를 받으세요.
problem-too_many_devices = 기기 수가 최대예요. 먼저 한 기기에서 로그아웃하세요.
# HTTPS is the encrypted way to open a site
problem-insecure_address = 브라우저에서는 HTTPS로만 로그인할 수 있어요. https:// 로 시작하는 주소로 Ownify를 여세요
problem-telegram_only = 텔레그램에서만 쓸 수 있어요
problem-device_not_found = 이미 로그아웃한 기기예요
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Ownify 페이지에서 온 것이 아니에요. 페이지를 새로 고친 뒤 다시 시도하세요.
# $name: "Firefox on Linux"
device-ended = 로그아웃했어요: { $name }
