### Các từ dùng chung cho bot và Mini App. Văn bản thuần, không định dạng.

retry = Thử lại
unknown = Không rõ
artist-albums = { $count } album trong thư viện
artist-similar = Nghệ sĩ tương tự
album-count = { $count } album
track-count = { $count } bài hát
artist-count =
    { $count ->
       *[other] { $count } nghệ sĩ
    }
stats-lyrics = Lời bài hát: { $translated } đã dịch, { $synced } đồng bộ
stats-size = { $size } trên đĩa
weekly-title = Album của tuần
notify-lyrics = Yêu cầu từ Mini App
notify-scans = Quét thư viện

## Sự cố: vì sao bị từ chối hoặc không thành công. Phần cuối của id là mã
## của máy chủ.

problem-auth_invalid = Chưa xác nhận được quyền truy cập. Hãy mở lại Mini App từ Telegram; nếu vẫn không được, hãy kiểm tra cài đặt của máy chủ.
problem-user_not_allowed = Bạn không có quyền dùng Ownify
problem-not_owner = Mục này thuộc về người dùng khác
problem-admin_only = Chỉ quản trị viên mới làm được việc này
problem-invitation_invalid = Lời mời này không còn hiệu lực. Hãy xin lời mời mới.
problem-nothing_shared = Liên kết này không dẫn đến đâu: có thể nhạc đã bị xóa.
problem-user_not_found = Người này không còn quyền truy cập
problem-not_removable = Người này có tên trong tệp cấu hình của máy chủ
problem-request_not_found = Không có yêu cầu này
problem-track_not_found = Yêu cầu này không có bài hát đó
problem-lyrics_not_found = Chưa có lời nào được lưu cho bài hát này
problem-lyrics_changed = Lời bài hát đã thay đổi trong lúc này
problem-lyrics_busy = Lời của bài này đang được xử lý
problem-invalid_line = Văn bản này không thể là một dòng lời bài hát
problem-lyrics_edited = Lời bài hát này đã được sửa thủ công
problem-lyrics_not_written = Không thể ghi tệp lời bài hát
problem-invalid_range = Phải giữ lại ít nhất 5 giây của bài hát và phải cắt bớt một phần
problem-track_changed = Bài hát đã thay đổi trong lúc này. Hãy xem lại.
problem-trim_failed = Không thể cắt bài hát. Tệp vẫn như cũ.
problem-invalid_term = Không thể dùng nội dung này làm thuật ngữ
problem-glossary_full = Nghệ sĩ này đã đạt số thuật ngữ tối đa
problem-term_not_found = Thuật ngữ này không còn nữa
problem-library_item_not_found = Mục này không có trong thư viện
problem-artist_not_found = Không có nghệ sĩ này
problem-invalid_request = Yêu cầu có gì đó chưa đúng: hãy kiểm tra rồi thử lại
problem-invalid_setting = Giá trị này không hợp lệ
problem-already_running =
    { $what ->
        [lyrics] Lời bài hát đang được xử lý: hãy đợi đến khi xong
        [audio] Đang phân tích âm lượng rồi
        [request] Yêu cầu giống hệt đang được thực hiện
        [scan] Đang quét thư viện rồi: sắp có kết quả
       *[other] Việc này đang được thực hiện
    }
problem-wrong_state = Yêu cầu vẫn đang được thực hiện: hãy đợi đến khi xong
problem-not_retryable = Chỉ có thể thử lại yêu cầu bị lỗi
problem-album_busy = Một yêu cầu vẫn đang xử lý các tệp này: hãy đợi đến khi xong
problem-cleanup_running = Đang dọn dẹp rồi
problem-not_registered = Ownify chưa biết các tệp này. Hãy quét thư viện rồi thử lại
problem-no_tracks = Yêu cầu này không có bài hát nào trong thư viện
problem-up_to_date = Lời bài hát đã là bản mới nhất
problem-translation_disabled = Máy chủ này đã tắt tính năng dịch
problem-weekly_album_disabled = Máy chủ này đã tắt album của tuần
problem-rate_limited = Quá nhiều yêu cầu: hãy thử lại sau { $seconds } giây
problem-daily_limit = Bạn đã dùng hết giới hạn yêu cầu trong ngày: { $limit }. Hãy thử lại vào ngày mai.
problem-active_limit = Chỉ được có tối đa { $limit } yêu cầu cùng lúc. Hãy đợi một yêu cầu hoàn tất.
problem-translation_limit = Bạn đã dùng hết giới hạn dịch hôm nay. Hãy thử lại vào ngày mai.
problem-navidrome_unavailable = Thư viện nhạc (Navidrome) không phản hồi. Hãy thử lại sau.
problem-not_ready = Ownify chưa sẵn sàng. Hãy thử lại sau một phút.
problem-extension_unavailable = Mô-đun này không phản hồi. Hãy thử lại sau.
problem-extension_refused = Mô-đun hiện không thể làm việc này
problem-extension_timeout = Mô-đun chạy quá lâu nên đã ngừng chờ. Hãy thử lại.
problem-extension_failed = Mô-đun không hoàn thành được. Chi tiết có trong nhật ký của nó.
problem-extension_not_permitted = Mô-đun không được phép làm việc này
problem-llm_unavailable = Máy chủ này chưa thiết lập mô hình ngôn ngữ
problem-llm_limit_reached = Đã hết giới hạn trong ngày của mô hình ngôn ngữ. Hãy thử lại vào ngày mai.
problem-translation_paused = Ngân sách mô hình hôm nay đã hết: không dịch gì cho đến ngày mai
problem-no_answer = Không phản hồi
problem-database_not_writable = Không ghi được vào cơ sở dữ liệu: hãy kiểm tra ổ đĩa và quyền truy cập
problem-navidrome_no_login = Chưa đặt thông tin đăng nhập: NAVIDROME_USER và NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome không chấp nhận thông tin đăng nhập trong cài đặt
problem-llm_no_key = Chưa đặt khóa nên không dịch gì: LLM_API_KEY
problem-llm_key_rejected = Mô hình ngôn ngữ không chấp nhận khóa: hãy kiểm tra LLM_API_KEY
problem-llm_no_answer = Mô hình ngôn ngữ không phản hồi
problem-budget_without_prices = Không có giá thì ngân sách không có tác dụng: hãy đặt LLM_PRICE_INPUT và LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Không dịch vụ lời bài hát nào phản hồi
problem-disk_low = Ổ đĩa sắp đầy
problem-backup_missing = Không có bản sao lưu nào trong hai ngày qua
problem-backup_unreadable = Không đọc được bản sao lưu mới nhất. Hãy tạo bản mới và kiểm tra ổ đĩa.
problem-offsite_no_answer = Dịch vụ gửi bản sao đi không phản hồi
problem-offsite_failed = Không gửi được bản sao gần nhất. Chi tiết có trong nhật ký máy chủ.
problem-unexpected = Đã xảy ra lỗi. Chi tiết có trong nhật ký máy chủ.
problem-unknown = Không thực hiện được: { $detail }

## Xóa khỏi thư viện

delete-button = Xóa
cancel-button = Hủy
invitation-share = Đây là quyền truy cập thư viện nhạc của tôi. Hãy mở liên kết và nhấn Bắt đầu.
share-button = Chia sẻ
revoke-button = Thu hồi
deletion-title = Xóa khỏi thư viện?
deletion-tracks = Số bài: { $count }
deletion-frees = Giải phóng { $size }
deletion-shared = { $size } vẫn bị chiếm: chính các tệp này đang được dùng ở thư mục khác
deletion-unknown = Bài được giữ lại vì Ownify không biết tệp của chúng: { $count }
deletion-others = Người khác cũng đã yêu cầu mục này: cả hai sẽ mất
deletion-final = Tệp bị xóa khỏi ổ đĩa cùng lời bài hát. Không thể hoàn tác.
deletion-done = Đã xóa: { $count } bài · giải phóng { $size }
deletion-failed = Không xóa được: { $titles }
deletion-mark = Đã xóa khỏi thư viện
lyrics-replace-question = Lời bài hát này đã được sửa thủ công. Tìm lại sẽ thay thế nó và các chỗ sửa sẽ mất.
lyrics-replace-button = Thay thế
lyrics-edited-left = Đã sửa thủ công, giữ nguyên: { $count }
storage-title = Lưu trữ
storage-free = Còn trống { $free } trên { $total }
disk-low-title = Ổ đĩa sắp đầy

## Giới hạn của một người

limit-requests = Yêu cầu mỗi ngày
limit-active = Yêu cầu cùng lúc
limit-tokens = Token dịch mỗi ngày
limit-budget = Ngân sách mô hình mỗi ngày
limit-none = không giới hạn

## What works and what is not set up; a check is named by the last word of its id

checks-title = Kiểm tra cấu hình
checks-all-good = Mọi thứ đã được thiết lập
checks-problems = Vấn đề: { $count }
# A service nobody switched on
checks-off = tắt
check-bot = Bot Telegram
check-database = Cơ sở dữ liệu
check-translation = Dịch
check-lyrics = Tìm lời bài hát
check-disk = Dung lượng ổ đĩa
check-backups = Bản sao lưu
# Copies of the backups in the cloud or on another computer
check-offsite = Bản sao ngoài máy tính này

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Mô hình ngôn ngữ
usage-today = Hôm nay
usage-week = Tuần này
usage-month = Tháng này
# How often the language model was asked
usage-calls = Lượt gọi: { $count }
usage-tokens = Token: { $count }
usage-everyone = Mọi người
usage-budget = Ngân sách hôm nay: { $spent } / { $budget }
usage-no-prices = Chi phí sẽ hiện khi LLM_PRICE_INPUT và LLM_PRICE_OUTPUT được đặt trên máy chủ.
usage-by-person = Theo người trong tháng này
usage-by-module = Theo mô-đun trong tháng này
usage-by-model = Theo mô hình trong tháng này
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Khoảng { $tokens } token

## Long silence at the ends of tracks

silence-at-start = Khoảng lặng ở đầu: { $length }
silence-at-end = Khoảng lặng ở cuối: { $length }
silence-trim-button = Cắt
silence-leave-button = Giữ nguyên

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Thiết bị
# Under the title
devices-hint = Nơi bạn đã đăng nhập ngoài Telegram
# Instead of the list
devices-none = Bạn chưa đăng nhập ở đâu ngoài Telegram.
# $date: "Jan 10, 2026"
device-last-used = Dùng lần cuối: { $date }
# Shows a code that is typed on the new device
device-add-button = Thêm thiết bị
# Ends the session on a device; also on the page of the browser itself
device-end-button = Đăng xuất
# $name: "Firefox on Linux"
device-end-question = Đăng xuất khỏi thiết bị này: { $name }?
# Under the code
device-code-hint = Mở Ownify trên thiết bị mới và nhập mã này ở đó. Mã dùng được một lần, trong 10 phút. Đừng đưa cho ai: mã này mở tài khoản của bạn.
# Signing in on a device
problem-code_invalid = Mã này sai, đã dùng hoặc đã hết hạn. Hãy lấy mã mới.
problem-too_many_devices = Đã đạt số thiết bị tối đa. Hãy đăng xuất khỏi một thiết bị trước.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Trên trình duyệt chỉ đăng nhập được qua HTTPS. Hãy mở Ownify bằng địa chỉ bắt đầu bằng https://
problem-telegram_only = Chỉ dùng được trong Telegram
problem-device_not_found = Thiết bị này đã đăng xuất rồi
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Yêu cầu này không đến từ trang của Ownify. Hãy tải lại trang rồi thử lại.
# $name: "Firefox on Linux"
device-ended = Đã đăng xuất: { $name }
