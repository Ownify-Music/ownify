### Mini App 화면. 일반 텍스트. <link>…</link> 같은 태그는 화면이 요소로 바꾸는
### 부분을 나타내며 모든 번역에 그대로 남긴다.

## 오류

error-unreachable = Ownify가 응답하지 않아요. 다시 시도해 주세요.
error-session-expired = 세션이 만료됐어요. Telegram에서 앱을 다시 열어 주세요.
error-unexpected = 문제가 발생했어요. 다시 시도해 주세요.

## 커버의 태그(짧은 단어 두 개까지)

cover-hi-res = Hi-Res
cover-lossy = 손실

## 없는 페이지

not-found-title = 페이지를 찾을 수 없어요
not-found-hint = 앱의 이 기능이 서버에서 꺼져 있거나 오래된 링크예요.
not-found-home-button = 홈으로

## 내비게이션

nav-home = 홈
nav-library = 보관함
nav-search = 검색
nav-queue = 대기열
nav-settings = 설정

nav-more = 더보기

nav-label = 앱 페이지
nav-back = 뒤로

nav-queue-waiting = 답변을 기다리는 요청 { $count }개

## 여러 곳에서 쓰는 말

open = 열기
close = 닫기

more-actions = 작업 더 보기
remote-actions-button = 더보기
remote-done = 완료: { $action }
load-more-button = 더 불러오기
clear-filters-button = 필터 지우기
select-button = 선택
selection-count = 선택: { $count }
names-more = 외 { $count }개
picker-search = 검색
picker-nothing = 일치하는 항목 없음
search-clear = 검색어 지우기

setting-default = 기본값
setting-reset-button = 기본값으로 되돌리기

step-of = { $step } / { $count } · { $name }

## 요청 상태(작은 라벨)

request-status-queued = 대기 중
request-status-importing = 추가 중
request-status-imported = 추가됨
request-status-processing_lyrics = 가사
request-status-completed = 완료

request-status-completed_partial = 일부 완료
request-status-failed = 실패
request-status-cancelled = 취소됨

## 곡의 가사(작은 라벨)

lyrics-chip-translated = 번역됨
lyrics-chip-translated_low_quality = 일부 번역됨

lyrics-chip-untranslated = 원문만
lyrics-chip-instrumental = 연주곡
lyrics-chip-not_found = 가사 없음
lyrics-chip-pending = 대기 중
lyrics-chip-failed = 실패

lyrics-synced = 싱크 있음

track-not-requested = 요청하지 않은 곡

## 가사: 할 수 있는 작업

lyrics-translate-button = { $count }곡 번역
lyrics-language-title = 번역 언어
lyrics-retry-button = 가사 다시 처리
lyrics-retry-hint = 찾지 못한 가사를 다시 찾고, 아직 제대로 번역되지 않은 가사를 번역해요.
lyrics-replace-title = 수정한 가사를 바꿀까요?
lyrics-edited-chip = 수정됨
lyrics-edit-hint = 줄을 탭하면 수정할 수 있어요
lyrics-line-original = 원문
lyrics-line-translation = 번역
lyrics-line-text = 텍스트
lyrics-line-saved = 줄을 저장했어요
lyrics-line-conflict = 그사이 가사가 바뀌었어요. 현재 줄:
save-button = 저장
discard-button = 버리기
discard-title = 저장하지 않고 닫을까요?
discard-hint = 입력한 내용이 사라져요.
lyrics-retranslate-button = 다시 번역…
lyrics-retranslate-hint = 모든 곡을 원하는 언어로 다시 번역해요.
lyrics-run-started = { $count }곡의 가사를 처리하고 있어요

## 앨범 파일

album-gapless = 갭리스 앨범

album-not-continuous = 곡 사이 간격 있음

## 홈

home-greeting = 안녕하세요, { $name }님!

stat-artists =
    { $count ->
       *[other] 아티스트
    }
stat-albums =
    { $count ->
       *[other] 앨범
    }
stat-tracks =
    { $count ->
       *[other] 곡
    }
home-library-unavailable = 보관함 통계를 볼 수 없어요
home-library-unavailable-hint = Navidrome이 응답하지 않았어요. 요청과 설정은 계속 사용할 수 있어요.
home-in-progress = 진행 중
home-open-queue = 대기열 열기
home-weekly-open = 다시 듣기
home-newest = 최신 앨범
home-all-albums = 모든 앨범

## 보관함

library-title = 보관함

library-views = 표시할 항목
library-albums = 앨범
library-artists = 아티스트
library-empty-title = 보관함이 비어 있어요
library-empty-hint = 서버의 음악 폴더에 앨범을 넣은 다음 스캔해 주세요.
scan-button = 보관함 스캔
scan-running-button = 스캔 중…
library-scan-added = 새 폴더 { $count }개를 추가했어요. 이어서 가사와 음량을 처리해요.
library-scan-nothing-new = 보관함 폴더에 새로운 항목이 없어요.
library-scan-settling = 폴더 { $count }개는 아직 복사 중이에요. 나중에 다시 스캔해 주세요.

album-order = 앨범 정렬
album-order-newest = 최신
album-order-recent = 최근 재생

album-order-frequent = 자주 재생
album-order-random = 무작위
album-order-by-name = 이름순

genre-filter = 장르
genre-any = 모든 장르

quality-filter = 포맷
quality-any = 모든 포맷
quality-hires = Hi-Res
quality-lossless = 무손실
quality-lossy = 손실
albums-none-match = 일치하는 앨범이 없어요
albums-none-played = 아직 재생한 앨범이 없어요
albums-none-played-hint = 플레이어가 Ownify와 같은 계정으로 재생 기록을 Navidrome에 보내면 앨범이 여기에 표시돼요.

artists-index = 첫 글자로 아티스트 찾기

## 아티스트

artist-in-library = 내 보관함
artist-empty = 아직 이 아티스트의 음악이 없어요
artist-about = 아티스트 정보
artist-genres-source = 장르: { $source }
artist-library-chip = 보관함에 있음
show-more-button = 더 보기
show-less-button = 접기

## 앨범

album-label = 앨범
album-disc = 디스크 { $number }
album-lyrics-title = 가사
album-lyrics-untranslated = { $count }곡은 원문 가사만 있어요
album-lyrics-missing = { $count }곡은 가사가 없어요
album-lyrics-complete = 빠진 가사가 없어요.
album-from-request = 내 요청으로 추가됨
album-from-scan = 보관함 스캔으로 추가됨
album-open-request = 요청 열기
delete-album-button = 앨범 삭제…
delete-track-button = 곡 삭제…

## 검색

search-field = 보관함 검색

search-field-links = 아티스트, 앨범, 곡 또는 링크
search-button = 검색
search-send-link-button = 링크 보내기
search-too-short = { $min }자 이상 입력해 주세요.
search-too-long = 검색어는 { $max }자까지 입력할 수 있어요.
search-in-library = 내 보관함
search-none-in-library = 보관함에 없어요.

search-kind-artist = 아티스트
search-kind-song = 곡
search-empty-title = 보관함 검색
search-empty-hint = 이미 가지고 있는 아티스트, 앨범, 곡을 찾아보세요.
search-link-hint = 링크는 검색할 수 없어요. 아티스트, 앨범 또는 곡 이름을 입력해 주세요.

## 대기열과 기록

queue-views = 표시할 요청
queue-active = 진행 중
queue-everyone = 모두
queue-history = 기록
queue-empty-title = 진행 중인 요청이 없어요
queue-empty-hint = 보관함 추가와 가사 처리가 여기에 표시돼요.
queue-everyone-empty = 서버를 쓰는 모두의 요청이 여기에 표시돼요.
queue-somebody = 누군가
queue-recent = 최근 완료
queue-all-history = 전체 기록
queue-select = 요청을 선택해 주세요
history-field = 아티스트 또는 제목(문자 종류 무관)

history-filter = 상태
history-any-status = 모든 상태
history-none-match = 일치하는 요청이 없어요
history-empty-title = 아직 요청이 없어요

## 요청

request-kind-album = 앨범
request-kind-track = 곡
request-kind-playlist = 플레이리스트
request-kind-scan = 보관함 스캔
request-open-album-button = 보관함에서 열기
share-title = 공유
share-hint = 이 서버를 쓸 수 있는 사람만 링크를 열 수 있어요.
request-retried = 요청을 다시 보냈어요
request-no-tracks = 곡이 보관함에 추가되면 여기에 표시돼요.

## 측정한 곡의 소리

sound-loudness = 음량
sound-track-gain = 트랙 게인
sound-album-gain = 앨범 게인
sound-peak = 피크

sound-padding = 딜레이 / 패딩

sound-silence = 무음(ms)
sound-not-analyzed = 음량을 아직 측정하지 않았어요.
sound-range = 라우드니스 범위
sound-bit-depth = 비트 심도
sound-sample-rate = 샘플 레이트
sound-bitrate = 비트레이트
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = 트랙 { $number }
track-position-disc = 트랙 { $number } · 디스크 { $disc }
track-sound-title = 사운드
track-sound-analyzed = 측정 완료
track-sound-pending = 측정 대기 중
track-sound-unknown = 측정 안 됨
track-sound-pending-hint = 파일은 추가된 뒤 곧 측정돼요.
track-sound-unknown-hint = 보관함 스캔에서 이 앨범을 아직 찾지 못했어요.
track-gain-hint = ReplayGain을 지원하는 플레이어는 모든 음악이 같은 크기로 들리도록 음량을 이만큼 조절해요.
track-lyrics-all = 전체 가사 보기
track-similar-title = 비슷한 곡
track-similar-source = ListenBrainz 데이터 기준
track-in-library = 보관함에 있음
track-in-queue = 대기열에 있음

## 설정

settings-group-messages = 알림
notify-lyrics-hint = 여기서 요청한 음악이 준비되면 알려요. 채팅에서 한 요청에는 항상 채팅으로 답해요.
notify-scans-hint = 정기 스캔에서 찾은 음악과 트랙의 긴 무음
quiet-title = 방해 금지 시간
quiet-hint = 방해 금지 시간에는 질문만 소리 없이 와요. 나머지는 아침에 메시지 하나로 모아 보내요. 시간은 서버 기준이에요.
quiet-from = 시작
quiet-to = 끝
settings-weekly-hint = 일주일에 한 번, 잊고 있었을 앨범을 소리 없이 알려 드려요
settings-group-interface = 화면
settings-interface-language = 화면 언어
settings-interface-language-hint = 앱과 봇

settings-as-in-telegram = Telegram과 동일

settings-machine-translated = 기계 번역
settings-look = 테마

theme-system = 시스템
theme-light = 라이트
theme-dark = 다크
settings-group-lyrics = 가사
settings-translate = 번역
settings-translate-hint = 수동: ‘번역’을 누를 때까지 가사가 원문으로 유지돼요.
translate-auto = 자동
translate-manual = 수동
settings-lyrics-language = 번역 언어
settings-lyrics-language-hint = 가사를 이 언어로 번역해요

glossary-title = 용어집
glossary-about = 항상 똑같이 번역할 아티스트의 단어
glossary-lead = 여기의 용어는 이 아티스트에게 항상 똑같이 번역돼요. 이 서버의 모든 사용자가 함께 써요.
glossary-artist = 아티스트
glossary-choose = 아티스트 선택
glossary-terms = 용어: { $count }
glossary-empty = 아직 용어가 없어요.
glossary-empty-hint = 이름, 장소, 반복되는 표현을 넣어 두면 좋아요.
glossary-add-button = 용어 추가
glossary-add-line = 용어집에 추가
glossary-note = 메모(선택)
glossary-note-example = 친근한 호칭
glossary-saved = 용어를 저장했어요
glossary-affected = 이 용어가 있는 번역된 곡: { $count }. 적용하려면 해당 앨범을 다시 번역하세요.
glossary-hints-title = 다르게 번역된 줄
glossary-hints-lead = 여러 곡에 나오는 줄이에요. 탭하면 용어로 만들 수 있어요.
glossary-delete-title = 이 용어를 삭제할까요?
glossary-delete-hint = 이 용어로 만든 번역은 그대로 남아요.

storage-area-library = 보관함
storage-area-backups = 백업
storage-area-import = 가져오기 대기 중
storage-area-cleanable = 확보 가능: { $size }
storage-scan = 새 음악 찾기
storage-scan-every = { $hours }시간마다
storage-scan-manual = 시작할 때와 수동으로
storage-clean-button = 정리
storage-clean-title = 디스크를 정리할까요?
storage-clean-hint = 임시 파일과 중단된 작업의 잔여물을 삭제해요. 보관함의 음악은 그대로 남아요.
storage-clean-done = 확보한 공간: { $size }

server-settings-title = 서버 설정
server-settings-hint = 이 설정은 모두에게 적용돼요.
server-translate-hint = 끄면 누구의 가사도 번역되지 않아요.
server-group-defaults = 직접 고르지 않은 사람의 설정
server-as-interface = 인터페이스와 같게
server-interface-language-hint = Telegram 언어를 Ownify가 지원하지 않는 사람에게 적용돼요.
server-group-limits = 한 사람당 한도
limit-requests-hint = 플레이리스트나 가져오기는 하나로 세요.
limit-tokens-hint = 한 곡에 약 2000이 들어요. 다 쓰면 가사를 번역하지 않아요.
limit-as-server = 모두와 같게: { $value }

settings-group-administration = 관리
people-title = 사람
people-hint = 봇과 Mini App을 쓸 수 있는 사람
people-you-chip = 나
people-admin = 관리자
people-named = 서버 설정에 등록됨
people-use-today = 오늘: 요청 { $requests }, 번역 토큰 { $tokens }
people-limits-button = 한도
people-limits-title = { $name } 님의 한도
people-joined = 초대로 참여, { $date }
people-unnamed = 사용자 { $id }
people-remove-button = 내보내기
people-remove-title = { $name } 님의 접근을 막을까요?
people-remove-hint = 1분 안에 봇과 Mini App이 응답하지 않게 돼요. 음악과 기록은 남아요.
people-removed = 접근을 막았어요: { $name }
invitations-open = 사용 가능한 초대
invitation-until = { $date }까지
invitation-made = { $date }에 만듦
invitation-made-by = { $name }, { $date }
invitation-new-button = 새 초대
invitation-title = 초대
invitation-hint = 이 링크는 { $date }까지 한 사람만 쓸 수 있어요. 다시 표시되지 않아요.
invitation-revoked-toast = 링크가 더 이상 작동하지 않아요
link-copy-button = 링크 복사
link-copied = 링크를 복사했어요
link-no-bot = 봇 주소를 아직 몰라요. 봇을 시작한 뒤 이 페이지를 다시 열어 주세요.

settings-lines = 가사 표시
lines-translated = 번역만
lines-bilingual = 원문 + 번역
settings-romanized = 한중일 로마자 표기
settings-romanized-hint = 중국어, 일본어, 한국어 가사에 로마자 발음을 덧붙여요
settings-group-about = 정보
about-version = 버전
about-modules = 모듈

about-no-modules = 없음
about-changes = 새로운 기능
about-changes-button = 변경 내역

## Configuration check

checks-again-button = 다시 점검
checks-just-now = 방금 다시 점검했어요
server-budget-hint = 서버 전체 예산이에요. 다 쓰면 다음 날까지 번역하지 않아요.

## Import of own files

import-title = 가져오기
import-hint = 서버 폴더에 있는 내 파일
import-intro = Ownify가 태그와 파일 이름을 읽어 음악을 보관함에 정리하고 가사와 커버를 추가해요. 서버 폴더:
import-open-files-button = 파일 열기
import-originals = 원본 파일
import-originals-keep = 남겨 두기
import-originals-move = 옮기기
import-originals-keep-hint = 폴더에 그대로 남아요. 보관함과 합쳐 공간을 두 배로 차지할 수 있어요.
import-originals-move-hint = 보관함에 들어가면 폴더에서 사라져요. 파일이 많을 때 가장 좋아요.
import-translate = 가사 번역
import-translate-hint = 언어 모델 요청을 사용해요. 앨범은 나중에도 번역할 수 있어요.
import-start-button = 가져오기
import-check-button = 먼저 확인
import-stop-button = 중지
import-checking = 파일을 살펴보는 중
import-running = 가져오는 중
import-cancelled = 가져오기를 중지했어요. 이미 보관함에 들어간 음악은 그대로 남아요.
import-disk-full = 디스크가 거의 가득 차서 가져오기가 중단됐어요.
import-failed = 오류 때문에 가져오기가 중단됐어요.
import-nothing-new = 폴더에 새로운 항목이 없어요.
import-result-check = 확인만 했어요. 바뀐 것은 없어요
import-result-done = 최근 가져오기
import-stat-new = 새 트랙
import-stat-present = 이미 있음
import-stat-left = 제외됨
import-settling = 아직 복사 중인 파일: { $count }. 잠시 후 다시 가져와 주세요.
import-recognition-failed = 소리로 노래를 알아내는 서비스가 응답하지 않았어요. 이름을 모르는 파일이 남아 있을 수 있어요.
import-left-title = 제외된 파일
import-albums-title = 앨범과 트랙
import-reason-conflict = 보관함에 이 트랙의 다른 파일이 있어요. 어떻게 할지 고르고 다시 가져와 주세요.
import-reason-unknown = 태그와 파일 이름으로는 어떤 노래인지 알 수 없어요.
import-reason-unreadable = 파일이 손상됐거나 음악이 아니에요.
import-reason-not-replaced = 보관함의 파일을 바꾸지 못했어요.
import-reason-failed = 파일을 가져오지 못했어요.
import-decide-skip = 건너뛰기
import-decide-replace = 바꾸기
import-decide-both = 둘 다 두기

## Trimming a track, and the page of long silence

trim-title = 자르기
trim-hint = 긴 끝부분을 빼는 것처럼 트랙의 일부만 남길 수 있어요.
trim-silence-button = 무음 자르기
trim-choose-button = 구간 선택
trim-start = 시작
trim-end = 끝
trim-keep = 남는 부분: { $start } – { $end } · { $length }
trim-listen-button = 듣기
trim-listen-end-button = 끝부분 듣기
trim-stop-button = 정지
trim-question = 트랙을 자를까요?
trim-question-hint = 완전히 잘라낼 길이: { $length }. 가사도 함께 옮겨져요.
trim-done = 잘랐어요. 이제 트랙 길이는 { $length }이에요
silence-page-title = 긴 무음
silence-page-hint = 긴 무음으로 시작하거나 끝나는 트랙이에요. 잘라낸 부분은 되돌릴 수 없어요.
silence-none = 긴 무음이 없어요
silence-trim-all-button = 모두 자르기
silence-all-question = 이 트랙을 모두 자를까요?
silence-all-hint = 긴 무음이 완전히 잘려 나가요.
silence-all-done = 자른 트랙: { $count }
silence-all-failed = 자르지 못한 트랙: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = 따라 부르기
# What there is: times of every word; a copy without the voice
sing-chip-words = 단어별
sing-chip-instrumental = 보컬 없음
sing-open-button = 노래방 열기
sing-remove-words-button = 단어 시간 삭제…
sing-remove-instrumental-button = 반주 음원 삭제…
sing-remove-words-question = 단어 시간을 삭제할까요?
sing-remove-instrumental-question = 보컬 없는 버전을 삭제할까요?
sing-remove-hint = 트랙과 가사는 그대로 남아요. 삭제한 것은 다시 만들 수 있어요.
sing-removed = 삭제했어요
# Instead of the text on the page of singing
sing-no-times = 각 줄을 언제 부르는지 아직 알 수 없어요.
# Labels for screen readers
sing-play = 재생
sing-pause = 일시정지
sing-position = 재생 위치
# With or without the voice of the singer
sing-version = 가수의 목소리
sing-without-voice = 보컬 없이
sing-with-voice = 보컬 포함

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = 이 기기
# What a device is; also its name when nothing else is known
device-kind-browser = 브라우저
device-kind-program = 프로그램
device-kind-android = Android 앱
# In a browser: a new device is added only from Telegram
device-add-in-telegram = 기기를 추가하려면 텔레그램에서 Ownify 봇에게 /devices 를 보내세요.
# $name: "Firefox on Linux"
device-added = 로그인했어요: { $name }
# $time: "9:41"
device-code-left = 남은 시간 { $time }
device-code-expired = 코드가 만료됐어요.
device-code-new-button = 새 코드
device-code-copy-button = 코드 복사
device-code-copied = 코드를 복사했어요
sign-in-title = Ownify 로그인
# Where the code comes from
sign-in-hint = 텔레그램에서 Ownify 봇에게 /devices 를 보내고 ‘기기 추가’를 누르면 코드가 나와요.
# Above the field for the code
sign-in-code = 코드
# Above the field for the name
sign-in-device = 이 기기의 이름
# "Firefox on Linux"
sign-in-device-name = { $browser }({ $system })
sign-in-button = 로그인
