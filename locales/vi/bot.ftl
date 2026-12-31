### Tin nhắn của bot Telegram. HTML của Telegram: chỉ <b>, <i> và <code>;
### các ký tự "<", ">" và "&" ngoài định dạng được viết là &lt; &gt; &amp;

bot-description =
    🎵 Ownify chăm sóc thư viện nhạc của riêng bạn: lời đồng bộ kèm bản dịch, âm lượng đồng đều và thư viện tiện dụng trong Mini App.

    Đây là bot riêng tư: bot chỉ trả lời những người được chủ sở hữu cho phép.
bot-short-description = Thư viện nhạc của bạn: lời đồng bộ, bản dịch, âm lượng đồng đều.

start-text =
    🎵 <b>Chào mừng đến với Ownify!</b>

    Ownify chăm sóc thư viện nhạc của bạn: lời đồng bộ kèm bản dịch, âm lượng đồng đều và thư viện tiện dụng trong Mini App.

help-text =
    📖 <b>Các lệnh:</b>
    /start — tin nhắn chào mừng
    /help — phần trợ giúp này
    /library — mở thư viện trong Mini App
    /artist <code>tên</code> — về một nghệ sĩ
    /status — trạng thái yêu cầu gần nhất
    /status <code>id</code> — trạng thái của một yêu cầu cụ thể
    /history — các yêu cầu của bạn; tìm bằng <code>/history mỹ tâm</code>
    /queue — những việc đang chạy của mọi người
    /retranslate <code>id</code> [force] [lang:xx] — xử lý lại lời của một yêu cầu
    /lyrics <code>id</code> <code>bài</code> — xem trước lời của một bài hát
    /retrylyrics <code>id</code> <code>bài</code> — dịch lại một bài hát
    /scan — thêm các thư mục mới của thư viện
    /stats — thư viện qua các con số
    /coverage — bao nhiêu phần thư viện có lời
    /cost — chi phí của mô hình ngôn ngữ
    /settings — cài đặt bản dịch, ngôn ngữ và giao diện
    /devices — trình duyệt và chương trình bạn đã đăng nhập

    🎶 Để thêm nhạc, hãy đặt nhạc vào thư mục thư viện rồi gửi /scan (hoặc đợi lần quét tiếp theo).

invitation-accepted = 👋 Bạn đã có quyền truy cập.
invitation-known = Bạn đã có quyền truy cập: liên kết vẫn dùng được cho người khác.
invitation-text =
    🔗 <b>Lời mời</b>

    { $link }

    Một người có thể dùng liên kết này đến { $date }. Liên kết sẽ không hiện lại.
invitation-revoked = 🔗 Đã thu hồi lời mời: liên kết không còn dùng được.
help-invite = 🔗 /invite — liên kết cho thêm một người truy cập (bạn là quản trị viên)
help-doctor = 🩺 /doctor — cái gì hoạt động và cái gì chưa thiết lập

## Câu trả lời chung cho mọi lệnh

unknown-message = 🤔 Tôi không hiểu tin nhắn này. Những gì tôi làm được có ở đây: /help
backend-down = 🛠 Máy chủ hiện không hoạt động. Hãy thử lại sau.
unexpected-error = 💥 Lỗi không mong muốn. Sự cố đã được ghi vào nhật ký.
invalid-selection-alert = Lựa chọn không hợp lệ
something-wrong-alert = Đã xảy ra lỗi
button-expired-alert = Nút này không còn hoạt động
unknown-error = Lỗi không xác định
list-separator = { ", " }
and-more = …và { $count } mục khác

## Menu lệnh trong Telegram

start-command = Tin nhắn chào mừng
help-command = Trợ giúp và cú pháp lệnh
library-command = Mở thư viện trong Mini App
artist-command = &lt;tên&gt; — về một nghệ sĩ
status-command = [id] — trạng thái yêu cầu (mặc định: gần nhất)
history-command = Xem các yêu cầu gần đây
queue-command = Những việc đang chạy của mọi người
scan-command = Thêm các thư mục mới của thư viện
stats-command = Thống kê thư viện
coverage-command = Bao nhiêu phần thư viện có lời
cost-command = Chi phí của mô hình ngôn ngữ
doctor-command = Cái gì hoạt động và cái gì chưa thiết lập
retranslate-command = &lt;id&gt; [force] [lang:mã] — xử lý lại lời bài hát
lyrics-command = &lt;id&gt; &lt;bài&gt; — xem trước lời của một bài hát
retrylyrics-command = &lt;id&gt; &lt;bài&gt; — dịch lại một bài hát
settings-command = Bản dịch, ngôn ngữ, giao diện

## Mini App

library-menu-button = 📚 Thư viện
library-open = 📚 Thư viện của bạn, trực quan hơn. Chạm vào nút bên dưới để mở Mini App.
library-open-button = 📚 Mở thư viện
library-not-configured = 🛠 Mini App chưa được thiết lập. Hãy đặt MINI_APP_URL trong tệp .env của máy chủ.

## Nghệ sĩ: /artist

artist-button = 🎤 Về nghệ sĩ
artist-looking-up = 🎤 Đang tìm thông tin nghệ sĩ…
artist-unknown = Chưa có thông tin về nghệ sĩ này.
artist-open-button = 📚 Mở trong thư viện
remote-open-button = 📱 Mở
remote-more-button = 🧩 Thêm
remote-started-alert = 🧩 Đã bắt đầu. Kết quả sẽ đến trong một tin nhắn.
remote-settings-text = Nhấn vào một giá trị để thay đổi.
artist-usage-name = tên

## Thống kê thư viện: /stats

stats-title = 📚 Thư viện của bạn
stats-catalog-down = ⚠️ Navidrome không phản hồi: tạm thời chưa có album và thể loại
weekly-hint = Hay là nghe thử nhé?
night-title = 🌙 <b>Trong giờ yên tĩnh</b>

clearcache-title = 🧹 Những gì máy chủ ghi nhớ
clearcache-lyrics-hint = Lời bài hát tìm được trên mạng. Nếu xóa, lần tìm sau sẽ hỏi lại các dịch vụ lời bài hát.
clearcache-translations-hint = Các bản dịch đã xong. Nếu xóa, những bài hát đó sẽ phải trả tiền dịch lại.
clearcache-lyrics-button = Xóa lời bài hát
clearcache-translations-button = Xóa bản dịch
clearcache-done =
    🧹 { $count ->
       *[other] Đã xóa { $count } mục
    }

## Quét thư viện

scan-started = 🔎 Đang quét thư viện… Tôi sẽ báo kết quả.
scan-nothing-new = 📚 Quét thư viện: không có gì mới.
scan-added = 📚 Quét thư viện: đã thêm { $count } thư mục mới.
scan-single-track = Bài hát lẻ
scan-next = 🔎 Tiếp theo là xử lý lời và âm lượng cho từng mục.
scan-settling = ⏳ { $count } thư mục vẫn đang được sao chép — lần quét sau sẽ thêm vào.
scan-finished = ✅ Đã quét xong thư viện: { $count } thư mục sẵn sàng, gồm cả lời và âm lượng.
scan-failed = ⚠️ { $count } mục trong số đó bị lỗi — xem /history.
inbox-title = 📥 Đã nhập xong
inbox-nothing-new = 📥 Đã nhập xong: không có gì mới
inbox-tracks = Bài hát mới: { $count }
inbox-present = Đã có trong thư viện: { $count }
inbox-left = ⚠️ Bị bỏ qua: { $count }. Xem lý do trong Mini App.
inbox-stopped-cancelled = ⏹ Đã dừng việc nhập.
inbox-stopped-disk-full = ⚠️ Việc nhập bị ngắt: ổ đĩa gần đầy.
inbox-stopped-failed = ⚠️ Việc nhập bị ngắt do lỗi.

## Yêu cầu: /status và /history

status-queued = Trong hàng đợi
status-queued-emoji = ⏳
status-importing = Đang thêm vào thư viện
status-importing-emoji = 📚
status-imported = Đã thêm, đang xử lý lời bài hát
status-imported-emoji = 📥
status-processing_lyrics = Đang xử lý lời bài hát
status-processing_lyrics-emoji = 📝
status-completed = Hoàn tất
status-completed-emoji = ✅
status-completed_partial = Hoàn tất một phần
status-completed_partial-emoji = ✅
status-failed = Lỗi
status-failed-emoji = ❌
status-cancelled = Đã hủy
status-cancelled-emoji = 🚫
request-status = ℹ️ Trạng thái: { $status }
request-status-usage = Cách dùng: <code>/status</code> — yêu cầu gần nhất, hoặc <code>/status &lt;id yêu cầu&gt;</code> — id gồm 32 ký tự trên thẻ yêu cầu.
no-requests = 📭 Bạn chưa có yêu cầu nào.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Không tìm thấy gì.
history-page = Trang { $page }/{ $pages }
queue-title = ⏳ <b>Đang chạy của mọi người</b>
queue-empty = ✅ Hiện không có việc nào đang chạy.
queue-percent = { $percent }%
queue-own = 👤 bạn
queue-more = … và { $count } yêu cầu nữa

## Shared links

shared-gone = Hiện không có trong thư viện.
shared-request-button = ➕ Yêu cầu
shared-requested = ⏳ Đã nhận yêu cầu.
retry-button = 🔁 Thử lại
retry-started = 🔁 Đang thử lại…
status-delete-button = 🗑 Xóa khỏi thư viện
deletion-ask-again = Câu hỏi này đã cũ: hãy kiểm tra lại
request-failed = ❌ Yêu cầu bị lỗi ở bước <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Định dạng lossy: { $format }
lossy-format-unknown = ⚠️ Định dạng lossy

## Lời của một bài hát: kết quả ra sao

lyrics-status-pending = đang chờ
lyrics-status-not_found = không tìm thấy lời
lyrics-status-translated = đã dịch
lyrics-status-translated_low_quality = đã dịch một phần
lyrics-status-failed = lỗi
lyrics-status-instrumental = nhạc không lời
lyrics-status-untranslated = chưa dịch

## Xử lý lời bài hát

lyrics-started = 🔎 Đang tìm và dịch lời: <b>{ $artist } — { $title }</b> <i>({ $count } bài hát)</i>
retranslation-complete = 🔄 Đã dịch lại xong.
lyrics-saved = ✅ <b>{ $artist } — { $title }</b>: đã lưu { $count } bài hát ({ $details })
lyrics-kind-synced = lời đồng bộ
lyrics-kind-plain = lời không đồng bộ
lyrics-kind-mixed = { $synced } đồng bộ, { $plain } không đồng bộ
lyrics-count-instrumental = { $count } nhạc không lời
lyrics-count-translated = { $count } đã dịch
lyrics-all-translated = đã dịch
lyrics-problems = ⚠️ { $not_found } không tìm thấy lời, { $failed } bị lỗi
lyrics-problems-partial = ⚠️ { $not_found } không tìm thấy lời, { $failed } bị lỗi, { $partial } dịch một phần
lyrics-missing-tracks = ⚠️ Album còn thiếu { $count } bài hát
lyrics-untranslated = 🌐 { $count } chưa dịch — đã lưu lời gốc
translate-tracks-button = 🌐 Dịch ({ $count } bài hát)
lyrics-track-retried =
    🔄 Đã xử lý lại bài { $number }: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Cách dùng: { $usage }

    Ví dụ: { $example }
command-usage-examples =
    Cách dùng: { $usage }

    Ví dụ:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Trạng thái: { $status } · Ngôn ngữ: { $language }
lyrics-unknown = không rõ
lyrics-truncated = ⋯ đã lược bớt
lyrics-retry-started = 🔄 Đang dịch lại bài { $number } của <code>{ $id }</code>. Tôi sẽ báo khi xong.
retranslate-started = 🔄 Đã bắt đầu dịch lại <code>{ $id }</code>: { $count } bài hát trong hàng đợi ({ $skipped } bài đã là bản mới nhất). Tôi sẽ báo khi xong.
choose-language = 🌐 Chọn ngôn ngữ dịch:
retranslate-all-button = ⚡ Dịch lại tất cả

## /settings

settings-title = ⚙️ <b>Cài đặt</b>
settings-default-mark = <i>mặc định</i>
settings-translation =
    { $value ->
        [manual] 🌐 Dịch: thủ công (nút “🌐 Dịch”)
        [off] 🌐 Dịch: tắt
       *[auto] 🌐 Dịch: tự động
    }
settings-translation-locked = 🌐 Dịch: tắt — { $reason }
settings-language = 🗣 Ngôn ngữ: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Lời: bản gốc + bản dịch
       *[translated] 📝 Lời: chỉ bản dịch
    }
settings-romanize =
    { $value ->
        [on] 🈁 Phiên âm Latinh cho CJK: bật
       *[off] 🈁 Phiên âm Latinh cho CJK: tắt
    }
settings-quiet = 🌙 Giờ yên tĩnh: { $hours }
settings-quiet-off = tắt
settings-interface = 🌍 Ngôn ngữ hiển thị: { $language }
settings-interface-follows = <i>theo Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Giao diện Mini App: sáng
        [dark] 🎨 Giao diện Mini App: tối
       *[system] 🎨 Giao diện Mini App: theo thiết bị
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Chuyển sang dịch thủ công
       *[auto] 🌐 Chuyển sang dịch tự động
    }
settings-language-button = 🗣 Ngôn ngữ dịch
settings-mode-button = 📝 Lời
settings-messages-button = 🔔 Tin nhắn
settings-romanize-button =
    { $target ->
        [on] 🈁 Bật phiên âm Latinh
       *[off] 🈁 Tắt phiên âm Latinh
    }
settings-interface-button = 🌍 Hiển thị
settings-interface-telegram-button = Theo Telegram
settings-default-button = ↩️ Mặc định
settings-back-button = ‹ Quay lại
settings-saved-alert = ✅ Đã lưu
settings-language-menu =
    🗣 <b>Ngôn ngữ dịch</b>
    Chọn bên dưới, hoặc gửi <code>/settings language xx</code> với mã ngôn ngữ hai chữ cái bất kỳ.
settings-language-usage = Cách dùng: <code>/settings language xx</code> — mã ngôn ngữ hai chữ cái, ví dụ <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Lời</b>
    Chỉ bản dịch, hay dòng gốc kèm bản dịch?
settings-mode-translated-button = Chỉ bản dịch
settings-mode-bilingual-button = Bản gốc + bản dịch
settings-messages-menu =
    🔔 <b>Tin nhắn</b>
    Nhấn vào một loại để bật hoặc tắt. Câu hỏi và thông báo lỗi luôn được gửi.

    🌙 Trong giờ yên tĩnh chỉ có câu hỏi được gửi, không kèm âm thanh. Phần còn lại gộp thành một tin nhắn vào buổi sáng. Giờ tính theo máy chủ.
settings-interface-menu =
    🌍 <b>Hiển thị</b>
    Ngôn ngữ của bot và Mini App, cùng giao diện sáng hoặc tối của Mini App.
settings-interface-machine = * dịch máy: một số câu có thể nghe chưa tự nhiên
settings-theme-system-button = 📱 Theo thiết bị
settings-theme-light-button = ☀️ Sáng
settings-theme-dark-button = 🌙 Tối
server-button = 🛠 Máy chủ
server-title =
    🛠 <b>Máy chủ</b>
    Các cài đặt này áp dụng cho mọi người.
server-translation =
    { $value ->
        [on] 🌐 Bản dịch: bật
       *[off] 🌐 Bản dịch: tắt
    }
server-translation-button =
    { $target ->
        [on] 🌐 Bật bản dịch
       *[off] 🌐 Tắt bản dịch
    }
server-defaults-title = Khi người dùng chưa tự chọn:
server-language-as-interface = giống giao diện
server-language-menu =
    🗣 <b>Ngôn ngữ dịch</b>
    Dành cho người chưa chọn ngôn ngữ.
server-interface-menu =
    🌍 <b>Giao diện</b>
    Dành cho người dùng Telegram bằng ngôn ngữ Ownify không có.
server-limits-button = 🚦 Giới hạn
server-limits-menu =
    🚦 <b>Giới hạn</b>
    Áp dụng cho mọi người trừ quản trị viên.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Cho toàn máy chủ:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Lời bài hát trong thư viện</b>
coverage-synced = Đồng bộ
# Lyrics without a time for the lines
coverage-plain = Không đồng bộ
coverage-instrumental = Nhạc không lời
coverage-missing = Không có lời
coverage-translated = Đã dịch
# Above the names of the lyrics services
coverage-providers = Nguồn lời bài hát
coverage-empty = Chưa có bài nào để đếm.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>Đã dùng { $percent }% ngân sách mô hình ngôn ngữ hôm nay</b>: { $spent } / { $budget }
budget-spent = 💸 <b>Đã hết ngân sách mô hình ngôn ngữ hôm nay</b>: { $spent } / { $budget }. Lời mới giữ nguyên bản gốc cho đến ngày mai.
service-degraded = 🔴 <b>{ $name }</b>: không hoạt động
service-recovered = 🟢 <b>{ $name }</b>: hoạt động trở lại
service-was-down = Gián đoạn: { $minutes } phút

## Long silence was found

silence-title = Khoảng lặng dài
silence-question = Cắt bỏ? Âm nhạc không thay đổi, nhưng phần đã cắt không thể khôi phục.
silence-working = Đang cắt…
silence-trimmed = Xong. Khoảng lặng đã bớt { $length }
silence-failed = Không thể cắt: { $titles }
silence-left = Khoảng lặng được giữ nguyên. Sẽ không hỏi lại nữa.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Thiết bị đã đăng nhập ngoài Telegram
# Answer in a group
devices-private = 🔐 Thiết bị chỉ hiển thị trong cuộc trò chuyện riêng với tôi.
# Above the code
device-code-title = Mã cho thiết bị mới
# Of the server, or of the new device: "192.0.2.1"
device-address = Địa chỉ: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Mã ở đây không còn dùng được. Lấy mã mới: /devices
device-signed-in = Đăng nhập trên thiết bị mới
# Signs the new device out
device-not-me-button = Không phải tôi
# To an administrator. $count is at least 100
device-codes-guessed = Có người đang thử mã đăng nhập: { $count } mã sai trong vài phút. Không thể đoán ra mã như vậy, nhưng nếu tiếp diễn, hãy xem ai đang truy cập máy chủ.
