### ボットと Mini App の両方で使う言葉。プレーンテキスト（マークアップなし）。

retry = 再試行
unknown = 不明
artist-albums = ライブラリにアルバム{ $count }枚
artist-similar = 似たアーティスト
album-count = アルバム{ $count }枚
track-count = { $count }曲
artist-count = アーティスト{ $count }組
stats-lyrics = 歌詞：翻訳済み{ $translated }、同期{ $synced }
stats-size = ディスク使用量 { $size }
weekly-title = 今週のアルバム
notify-lyrics = Mini App からのリクエスト
notify-scans = ライブラリのスキャン

## 問題：拒否または失敗の理由。id の末尾は backend のコード。

problem-auth_invalid = アクセスを確認できませんでした。Telegram から Mini App を開き直してください。それでも解決しない場合は、サーバーの設定を確認してください。
problem-user_not_allowed = Ownify を利用する権限がありません
problem-not_owner = これは別のユーザーのものです
problem-admin_only = この操作は管理者のみ行えます
problem-invitation_invalid = この招待はもう使えません。新しい招待をお願いしてください。
problem-nothing_shared = このリンクの先には何もありません。音楽が削除された可能性があります。
problem-user_not_found = この人はもうアクセスできません
problem-not_removable = この人はサーバーの設定ファイルに書かれています
problem-request_not_found = そのリクエストは見つかりません
problem-track_not_found = このリクエストにその曲はありません
problem-lyrics_not_found = この曲の歌詞は保存されていません
problem-lyrics_changed = その間に歌詞が変更されました
problem-lyrics_busy = この曲の歌詞は処理中です
problem-invalid_line = この文字列は歌詞の行にできません
problem-lyrics_edited = この歌詞は手動で修正されています
problem-lyrics_not_written = 歌詞ファイルを書き込めません
problem-invalid_range = 曲は5秒以上残し、どこかを切り取る必要があります
problem-track_changed = その間に曲が変更されました。もう一度確認してください。
problem-trim_failed = 曲を切り取れませんでした。ファイルは元のままです。
problem-invalid_term = これは用語集に登録できません
problem-glossary_full = このアーティストの用語は上限に達しています
problem-term_not_found = この用語はもうありません
problem-library_item_not_found = ライブラリにありません
problem-artist_not_found = そのアーティストは見つかりません
problem-invalid_request = 入力内容に誤りがあります。確認してもう一度お試しください
problem-invalid_setting = この値は設定できません
problem-already_running =
    { $what ->
        [lyrics] 歌詞はすでに処理中です。終わるまでお待ちください
        [audio] 音量の解析はすでに実行中です
        [request] 同じリクエストがすでに進行中です
        [scan] ライブラリのスキャンはすでに実行中です。まもなく結果をお知らせします
       *[other] すでに実行中です
    }
problem-wrong_state = リクエストはまだ処理中です。終わるまでお待ちください
problem-not_retryable = 再試行できるのは失敗したリクエストだけです
problem-album_busy = これらのファイルはまだリクエストが処理中です。終わるまでお待ちください
problem-cleanup_running = すでにクリーンアップ中です
problem-not_registered = Ownify はまだこれらのファイルを認識していません。ライブラリをスキャンしてから、もう一度お試しください
problem-no_tracks = このリクエストの曲はライブラリにありません
problem-up_to_date = 歌詞はすでに最新です
problem-translation_disabled = このサーバーでは翻訳が無効になっています
problem-weekly_album_disabled = このサーバーでは今週のアルバムが無効になっています
problem-rate_limited = 操作が多すぎます。{ $seconds }秒後にもう一度お試しください
problem-daily_limit = 1 日のリクエスト上限（{ $limit }）に達しました。明日もう一度お試しください。
problem-active_limit = 同時に進められるリクエストは { $limit } 件までです。1 件終わるまでお待ちください。
problem-translation_limit = 本日の翻訳の上限に達しました。明日もう一度お試しください。
problem-navidrome_unavailable = 音楽ライブラリ（Navidrome）が応答しません。しばらくしてからもう一度お試しください。
problem-not_ready = Ownify はまだ準備中です。1分ほどしてからもう一度お試しください。
problem-extension_unavailable = このモジュールが応答しません。後でもう一度お試しください。
problem-extension_refused = モジュールは今この操作を実行できません
problem-extension_timeout = モジュールの処理に時間がかかりすぎたため、待機を終了しました。もう一度お試しください。
problem-extension_failed = モジュールは処理を完了できませんでした。詳細はモジュールのログにあります。
problem-extension_not_permitted = このモジュールには許可されていない操作です
problem-llm_unavailable = このサーバーには言語モデルが設定されていません
problem-llm_limit_reached = 言語モデルの1日の上限に達しました。明日もう一度お試しください。
problem-translation_paused = 今日のモデル予算を使い切りました。明日まで翻訳されません
problem-no_answer = 応答がありません
problem-database_not_writable = データベースに書き込めません。ディスクと権限を確認してください
problem-navidrome_no_login = ログイン情報が未設定です：NAVIDROME_USER と NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome が設定のログイン情報を受け付けません
problem-llm_no_key = キーが未設定のため翻訳されません：LLM_API_KEY
problem-llm_key_rejected = 言語モデルがキーを受け付けません。LLM_API_KEY を確認してください
problem-llm_no_answer = 言語モデルが応答しません
problem-budget_without_prices = 価格がないと予算は働きません。LLM_PRICE_INPUT と LLM_PRICE_OUTPUT を設定してください
problem-lyrics_no_answer = 応答する歌詞サービスがありません
problem-disk_low = ディスクの空きが少なくなっています
problem-backup_missing = 過去 2 日間のバックアップがありません
problem-backup_unreadable = 最新のバックアップを読み取れませんでした。新しく作成し、ディスクを確認してください。
problem-offsite_no_answer = コピーを送るサービスが応答しません
problem-offsite_failed = 最後のコピーを送れませんでした。詳しくはサーバーのログにあります。
problem-unexpected = 問題が発生しました。詳細はサーバーのログにあります。
problem-unknown = うまくいきませんでした：{ $detail }

## ライブラリからの削除

delete-button = 削除
cancel-button = キャンセル
invitation-share = 私の音楽ライブラリへの招待です。リンクを開いて「開始」を押してください。
share-button = 共有
revoke-button = 取り消す
deletion-title = ライブラリから削除しますか？
deletion-tracks = 曲数: { $count }
deletion-frees = 空く容量: { $size }
deletion-shared = { $size } は空きません。同じファイルが別のフォルダーで使われています
deletion-unknown = Ownify がファイルを認識していないため残る曲: { $count }
deletion-others = ほかのユーザーもリクエストしています。双方から削除されます
deletion-final = ファイルは歌詞ごとディスクから削除されます。元に戻せません。
deletion-done = 削除した曲: { $count } · 空いた容量 { $size }
deletion-failed = 削除できませんでした: { $titles }
deletion-mark = ライブラリから削除済み
lyrics-replace-question = この歌詞は手動で修正されています。もう一度検索すると置き換えられ、修正は失われます。
lyrics-replace-button = 置き換える
lyrics-edited-left = 手動で修正済みのため変更なし：{ $count }
storage-title = ストレージ
storage-free = 空き { $free } / { $total }
disk-low-title = ディスクの空きが少なくなっています

## 1 人あたりの上限

limit-requests = 1 日のリクエスト
limit-active = 同時リクエスト
limit-tokens = 1 日の翻訳トークン
limit-budget = 1 日のモデル予算
limit-none = 制限なし

## What works and what is not set up; a check is named by the last word of its id

checks-title = 設定チェック
checks-all-good = すべて設定済みです
checks-problems = 問題：{ $count }
# A service nobody switched on
checks-off = オフ
check-bot = Telegram ボット
check-database = データベース
check-translation = 翻訳
check-lyrics = 歌詞の検索
check-disk = ディスクの空き容量
check-backups = バックアップ
# Copies of the backups in the cloud or on another computer
check-offsite = このパソコンの外のコピー

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = 言語モデル
usage-today = 今日
usage-week = 今週
usage-month = 今月
# How often the language model was asked
usage-calls = 呼び出し：{ $count }
usage-tokens = トークン：{ $count }
usage-everyone = 全員
usage-budget = 今日の予算：{ $budget } のうち { $spent }
usage-no-prices = サーバーで LLM_PRICE_INPUT と LLM_PRICE_OUTPUT を設定すると、費用がわかります。
usage-by-person = 今月の人別
usage-by-module = 今月のモジュール別
usage-by-model = 今月のモデル別
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = 約 { $tokens } トークン

## Long silence at the ends of tracks

silence-at-start = 冒頭の無音：{ $length }
silence-at-end = 末尾の無音：{ $length }
silence-trim-button = 切り取る
silence-leave-button = 残す

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = デバイス
# Under the title
devices-hint = Telegram以外でサインインしている場所
# Instead of the list
devices-none = Telegram以外ではサインインしていません。
# $date: "Jan 10, 2026"
device-last-used = 最終使用: { $date }
# Shows a code that is typed on the new device
device-add-button = デバイスを追加
# Ends the session on a device; also on the page of the browser itself
device-end-button = サインアウト
# $name: "Firefox on Linux"
device-end-question = このデバイスからサインアウトしますか：{ $name }
# Under the code
device-code-hint = 新しいデバイスでOwnifyを開き、このコードを入力してください。10分以内に1回だけ使えます。アカウントに入れるコードなので、誰にも教えないでください。
# Signing in on a device
problem-code_invalid = コードが間違っているか、使用済みか、期限切れです。新しいコードを取得してください。
problem-too_many_devices = デバイスの数が上限です。先にどれかをサインアウトしてください。
# HTTPS is the encrypted way to open a site
problem-insecure_address = ブラウザーではHTTPSでのみサインインできます。https:// で始まるアドレスでOwnifyを開いてください
problem-telegram_only = これはTelegramでのみ使えます
problem-device_not_found = このデバイスはすでにサインアウトしています
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Ownifyのページからの操作ではありません。ページを再読み込みしてもう一度お試しください。
# $name: "Firefox on Linux"
device-ended = サインアウトしました: { $name }
