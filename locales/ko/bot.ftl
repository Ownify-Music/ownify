### Telegram 봇의 메시지. Telegram HTML: <b>, <i>, <code>만 사용.
### 마크업이 아닌 "<", ">", "&"는 &lt; &gt; &amp;로 적는다.

bot-description =
    🎵 Ownify가 내 음악 보관함을 관리해 드려요. 번역이 있는 싱크 가사, 고른 음량, Mini App에서 편하게 보는 보관함까지.

    비공개 봇이에요. 소유자가 허용한 사람에게만 응답해요.
bot-short-description = 내 음악 보관함에 싱크 가사와 번역, 고른 음량을 더해요.

start-text =
    🎵 <b>Ownify에 오신 것을 환영해요!</b>

    Ownify가 내 음악 보관함을 관리해 드려요. 싱크 가사와 번역, 고른 음량, Mini App에서 편하게 보는 보관함까지.

help-text =
    📖 <b>명령어:</b>
    /start — 환영 메시지
    /help — 이 도움말
    /library — Mini App에서 보관함 열기
    /artist <code>이름</code> — 아티스트 정보
    /status — 최근 요청의 상태
    /status <code>id</code> — 특정 요청의 상태
    /history — 내 요청 목록. <code>/history kino</code>로 검색
    /queue — 모두의 진행 중인 요청
    /retranslate <code>id</code> [force] [lang:xx] — 요청의 가사 다시 처리
    /lyrics <code>id</code> <code>곡</code> — 곡 가사 미리보기
    /retrylyrics <code>id</code> <code>곡</code> — 한 곡만 다시 번역
    /scan — 보관함의 새 폴더 추가
    /stats — 숫자로 보는 보관함
    /coverage — 보관함에서 가사가 있는 비율
    /cost — 언어 모델 비용
    /settings — 번역, 언어, 테마 설정
    /devices — 로그인한 브라우저와 프로그램

    🎶 음악을 추가하려면 보관함 폴더에 넣고 /scan을 보내 주세요(다음 스캔을 기다려도 돼요).

invitation-accepted = 👋 이제 이용할 수 있어요.
invitation-known = 이미 이용할 수 있어요. 이 링크는 다른 사람이 쓸 수 있어요.
invitation-text =
    🔗 <b>초대</b>

    { $link }

    이 링크는 { $date }까지 한 사람만 쓸 수 있어요. 다시 표시되지 않아요.
invitation-revoked = 🔗 초대를 취소했어요. 링크는 더 이상 작동하지 않아요.
help-invite = 🔗 /invite — 한 사람을 더 초대하는 링크(관리자 전용)
help-doctor = 🩺 /doctor — 작동하는 것과 설정되지 않은 것

## 어느 명령에서나 나올 수 있는 응답

unknown-message = 🤔 무슨 메시지인지 모르겠어요. 할 수 있는 일은 여기에 있어요: /help
backend-down = 🛠 서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요.
unexpected-error = 💥 예기치 않은 오류가 발생했어요. 로그에 기록했어요.
invalid-selection-alert = 잘못된 선택이에요
something-wrong-alert = 문제가 발생했어요
button-expired-alert = 더 이상 사용할 수 없는 버튼이에요
unknown-error = 알 수 없는 오류
list-separator = { ", " }
and-more = …외 { $count }개

## Telegram 명령어 메뉴

start-command = 환영 메시지
help-command = 도움말과 명령어 사용법
library-command = Mini App에서 보관함 열기
artist-command = &lt;이름&gt; — 아티스트 정보
status-command = [id] — 요청 상태(생략하면 최근 요청)
history-command = 최근 요청 목록
queue-command = 모두의 진행 중인 요청
scan-command = 보관함의 새 폴더 추가
stats-command = 보관함 통계
coverage-command = 보관함에서 가사가 있는 비율
cost-command = 언어 모델 비용
doctor-command = 작동하는 것과 설정되지 않은 것
retranslate-command = &lt;id&gt; [force] [lang:코드] — 가사 다시 처리
lyrics-command = &lt;id&gt; &lt;곡&gt; — 곡 가사 미리보기
retrylyrics-command = &lt;id&gt; &lt;곡&gt; — 한 곡만 다시 번역
settings-command = 번역, 언어, 테마

## Mini App

library-menu-button = 📚 보관함
library-open = 📚 보관함을 Mini App에서 한눈에 볼 수 있어요. 아래 버튼을 눌러 열어 주세요.
library-open-button = 📚 보관함 열기
library-not-configured = 🛠 Mini App이 설정되지 않았어요. 서버의 .env에 MINI_APP_URL을 설정해 주세요.

## 아티스트: /artist

artist-button = 🎤 아티스트 정보
artist-looking-up = 🎤 아티스트 정보를 찾고 있어요…
artist-unknown = 아직 이 아티스트에 대한 정보가 없어요.
artist-open-button = 📚 보관함에서 열기
remote-open-button = 📱 열기
remote-more-button = 🧩 더보기
remote-started-alert = 🧩 시작했어요. 결과는 메시지로 보내 드려요.
remote-settings-text = 바꾸려면 값을 누르세요.
artist-usage-name = 이름

## 보관함 통계: /stats

stats-title = 📚 내 보관함
stats-catalog-down = ⚠️ Navidrome이 응답하지 않아 지금은 앨범과 장르를 볼 수 없어요
weekly-hint = 한번 들어 볼까요?
night-title = 🌙 <b>방해 금지 시간에 온 소식</b>

clearcache-title = 🧹 서버가 기억하는 내용
clearcache-lyrics-hint = 인터넷에서 찾은 가사예요. 지우면 다음 검색 때 가사 서비스에 다시 요청해요.
clearcache-translations-hint = 완료된 번역이에요. 지우면 같은 곡에 비용이 다시 들어요.
clearcache-lyrics-button = 가사 지우기
clearcache-translations-button = 번역 지우기
clearcache-done =
    🧹 { $count ->
       *[other] { $count }개 항목을 삭제했어요
    }

## 보관함 스캔

scan-started = 🔎 보관함을 스캔하고 있어요… 결과를 알려 드릴게요.
scan-nothing-new = 📚 보관함 스캔: 새로운 항목이 없어요.
scan-added = 📚 보관함 스캔: 새 폴더 { $count }개를 추가했어요.
scan-single-track = 개별 곡
scan-next = 🔎 이어서 각 폴더의 가사와 음량을 처리해요.
scan-settling = ⏳ 폴더 { $count }개는 아직 복사 중이에요. 다음 스캔 때 추가할게요.
scan-finished = ✅ 보관함 스캔 완료: 폴더 { $count }개의 가사와 음량 처리를 마쳤어요.
scan-failed = ⚠️ 그중 { $count }개는 실패했어요. /history에서 확인해 주세요.
inbox-title = 📥 가져오기가 끝났어요
inbox-nothing-new = 📥 가져오기가 끝났어요. 새로운 항목은 없어요
inbox-tracks = 새 트랙: { $count }
inbox-present = 이미 보관함에 있음: { $count }
inbox-left = ⚠️ 제외된 파일: { $count }. 이유는 Mini App에서 볼 수 있어요.
inbox-stopped-cancelled = ⏹ 가져오기를 중지했어요.
inbox-stopped-disk-full = ⚠️ 디스크가 거의 가득 차서 가져오기가 중단됐어요.
inbox-stopped-failed = ⚠️ 오류 때문에 가져오기가 중단됐어요.

## 요청: /status와 /history

status-queued = 대기 중
status-queued-emoji = ⏳
status-importing = 보관함에 추가 중
status-importing-emoji = 📚
status-imported = 추가됨, 가사 처리 중
status-imported-emoji = 📥
status-processing_lyrics = 가사 처리 중
status-processing_lyrics-emoji = 📝
status-completed = 완료
status-completed-emoji = ✅
status-completed_partial = 완료(일부)
status-completed_partial-emoji = ✅
status-failed = 실패
status-failed-emoji = ❌
status-cancelled = 취소됨
status-cancelled-emoji = 🚫
request-status = ℹ️ 상태: { $status }
request-status-usage = 사용법: <code>/status</code> — 최근 요청, <code>/status &lt;요청 id&gt;</code> — 특정 요청. id는 요청 카드에 있는 32자리 문자예요.
no-requests = 📭 아직 요청이 없어요.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = 검색 결과가 없어요.
history-page = { $page } / { $pages }페이지
queue-title = ⏳ <b>모두의 진행 중인 요청</b>
queue-empty = ✅ 지금 진행 중인 요청이 없어요.
queue-percent = { $percent }%
queue-own = 👤 나
queue-more = … 외 { $count }개

## Shared links

shared-gone = 지금은 보관함에 없어요.
shared-request-button = ➕ 요청하기
shared-requested = ⏳ 요청을 받았어요.
retry-button = 🔁 다시 시도
retry-started = 🔁 다시 시도하고 있어요…
status-delete-button = 🗑 보관함에서 삭제
deletion-ask-again = 오래된 질문이에요. 다시 한번 확인해 주세요
request-failed = ❌ <i>{ $stage }</i> 단계에서 요청이 실패했어요: { $error }
lossy-format = ⚠️ 손실 포맷: { $format }
lossy-format-unknown = ⚠️ 손실 포맷

## 한 곡의 가사 처리 결과

lyrics-status-pending = 대기 중
lyrics-status-not_found = 가사 없음
lyrics-status-translated = 번역됨
lyrics-status-translated_low_quality = 일부 번역됨
lyrics-status-failed = 실패
lyrics-status-instrumental = 연주곡
lyrics-status-untranslated = 번역 안 됨

## 가사 처리

lyrics-started = 🔎 가사를 찾아 번역하고 있어요: <b>{ $artist } — { $title }</b> <i>({ $count }곡)</i>
retranslation-complete = 🔄 가사를 다시 번역했어요.
lyrics-saved = ✅ <b>{ $artist } — { $title }</b>: { $count }곡 저장됨({ $details })
lyrics-kind-synced = 싱크 가사
lyrics-kind-plain = 싱크 없는 가사
lyrics-kind-mixed = 싱크 있음 { $synced }곡, 싱크 없음 { $plain }곡
lyrics-count-instrumental = 연주곡 { $count }곡
lyrics-count-translated = 번역됨 { $count }곡
lyrics-all-translated = 번역됨
lyrics-problems = ⚠️ 가사 없음 { $not_found }곡, 실패 { $failed }곡
lyrics-problems-partial = ⚠️ 가사 없음 { $not_found }곡, 실패 { $failed }곡, 일부 번역됨 { $partial }곡
lyrics-missing-tracks = ⚠️ 앨범에서 { $count }곡이 빠져 있어요
lyrics-untranslated = 🌐 번역 안 됨 { $count }곡 — 원문 가사를 저장했어요
translate-tracks-button = 🌐 번역({ $count }곡)
lyrics-track-retried =
    🔄 { $number }번 곡 다시 번역: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    사용법: { $usage }

    예: { $example }
command-usage-examples =
    사용법: { $usage }

    예:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    상태: { $status } · 언어: { $language }
lyrics-unknown = 알 수 없음
lyrics-truncated = ⋯ 이하 생략
lyrics-retry-started = 🔄 <code>{ $id }</code> 요청의 { $number }번 곡을 다시 번역하고 있어요. 끝나면 알려 드릴게요.
retranslate-started = 🔄 <code>{ $id }</code> 요청을 다시 번역하기 시작했어요: { $count }곡을 대기열에 추가했어요({ $skipped }곡은 이미 최신). 끝나면 알려 드릴게요.
choose-language = 🌐 번역 언어를 선택해 주세요:
retranslate-all-button = ⚡ 모두 다시 번역

## /settings

settings-title = ⚙️ <b>설정</b>
settings-default-mark = <i>기본값</i>
settings-translation =
    { $value ->
        [manual] 🌐 번역: 수동(‘🌐 번역’ 버튼)
        [off] 🌐 번역: 끔
       *[auto] 🌐 번역: 자동
    }
settings-translation-locked = 🌐 번역: 끔 — { $reason }
settings-language = 🗣 번역 언어: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 가사: 원문 + 번역
       *[translated] 📝 가사: 번역만
    }
settings-romanize =
    { $value ->
        [on] 🈁 한중일 로마자 표기: 켬
       *[off] 🈁 한중일 로마자 표기: 끔
    }
settings-quiet = 🌙 방해 금지 시간: { $hours }
settings-quiet-off = 꺼짐
settings-interface = 🌍 화면 언어: { $language }
settings-interface-follows = <i>Telegram과 동일</i>
settings-theme =
    { $value ->
        [light] 🎨 Mini App 테마: 라이트
        [dark] 🎨 Mini App 테마: 다크
       *[system] 🎨 Mini App 테마: 기기와 동일
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 수동 번역으로 전환
       *[auto] 🌐 자동 번역으로 전환
    }
settings-language-button = 🗣 번역 언어
settings-mode-button = 📝 가사
settings-messages-button = 🔔 메시지
settings-romanize-button =
    { $target ->
        [on] 🈁 로마자 표기: 켬
       *[off] 🈁 로마자 표기: 끔
    }
settings-interface-button = 🌍 화면
settings-interface-telegram-button = Telegram과 동일
settings-default-button = ↩️ 기본값
settings-back-button = ‹ 뒤로
settings-saved-alert = ✅ 저장했어요
settings-language-menu =
    🗣 <b>번역 언어</b>
    아래에서 선택하거나 <code>/settings language xx</code> 형식으로 두 글자 언어 코드를 보내 주세요.
settings-language-usage = 사용법: <code>/settings language xx</code> — xx는 두 글자 언어 코드예요. 예: <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>가사</b>
    번역만 볼까요, 원문과 번역을 함께 볼까요?
settings-mode-translated-button = 번역만
settings-mode-bilingual-button = 원문 + 번역
settings-messages-menu =
    🔔 <b>메시지</b>
    종류를 누르면 켜거나 끌 수 있어요. 질문과 실패 알림은 항상 와요.

    🌙 방해 금지 시간에는 질문만 소리 없이 와요. 나머지는 아침에 메시지 하나로 모아 보내요. 시간은 서버 기준이에요.
settings-interface-menu =
    🌍 <b>화면</b>
    봇과 Mini App의 언어, 그리고 Mini App의 테마예요.
settings-interface-machine = * 기계 번역: 어색한 표현이 있을 수 있어요
settings-theme-system-button = 📱 기기와 동일
settings-theme-light-button = ☀️ 라이트
settings-theme-dark-button = 🌙 다크
server-button = 🛠 서버
server-title =
    🛠 <b>서버</b>
    이 설정은 모두에게 적용돼요.
server-translation =
    { $value ->
        [on] 🌐 번역: 켬
       *[off] 🌐 번역: 끔
    }
server-translation-button =
    { $target ->
        [on] 🌐 번역 켜기
       *[off] 🌐 번역 끄기
    }
server-defaults-title = 직접 고르기 전까지 쓰는 설정:
server-language-as-interface = 인터페이스와 같게
server-language-menu =
    🗣 <b>번역 언어</b>
    언어를 고르지 않은 사람에게 적용돼요.
server-interface-menu =
    🌍 <b>인터페이스</b>
    Telegram 언어를 Ownify가 지원하지 않는 사람에게 적용돼요.
server-limits-button = 🚦 한도
server-limits-menu =
    🚦 <b>한도</b>
    관리자를 뺀 모두에게 적용돼요.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = 서버 전체:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>보관함의 가사</b>
coverage-synced = 싱크 가사
# Lyrics without a time for the lines
coverage-plain = 싱크 없는 가사
coverage-instrumental = 연주곡
coverage-missing = 가사 없음
coverage-translated = 번역됨
# Above the names of the lyrics services
coverage-providers = 가사 출처
coverage-empty = 아직 셀 트랙이 없어요.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>오늘 언어 모델 예산의 { $percent }%를 썼어요</b>: { $budget } 중 { $spent }
budget-spent = 💸 <b>오늘 언어 모델 예산을 다 썼어요</b>: { $budget } 중 { $spent }. 새 가사는 내일까지 원문으로 남아요.
service-degraded = 🔴 <b>{ $name }</b>: 작동하지 않아요
service-recovered = 🟢 <b>{ $name }</b>: 다시 작동해요
service-was-down = 멈춘 시간: { $minutes }분

## Long silence was found

silence-title = 긴 무음
silence-question = 잘라낼까요? 음악은 그대로지만 잘라낸 부분은 되돌릴 수 없어요.
silence-working = 자르는 중…
silence-trimmed = 완료했어요. 줄어든 무음: { $length }
silence-failed = 자르지 못했어요: { $titles }
silence-left = 무음을 그대로 둘게요. 다시 묻지 않아요.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = 텔레그램 밖에서 로그인한 기기
# Answer in a group
devices-private = 🔐 기기는 봇과의 개인 채팅에서만 보여 줘요.
# Above the code
device-code-title = 새 기기용 코드
# Of the server, or of the new device: "192.0.2.1"
device-address = 주소: { $address }
# Replaces the message with the code
device-code-gone = 🔑 여기 있던 코드는 더 이상 쓸 수 없어요. 새 코드: /devices
device-signed-in = 새 기기에서 로그인했어요
# Signs the new device out
device-not-me-button = 제가 아니에요
# To an administrator. $count is at least 100
device-codes-guessed = 누군가 로그인 코드를 시도하고 있어요. 몇 분 사이에 { $count }번 틀렸어요. 이렇게는 맞힐 수 없지만, 계속되면 누가 서버에 접속하는지 확인하세요.
