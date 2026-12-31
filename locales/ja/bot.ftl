### Telegram ボットのメッセージ。Telegram HTML：<b>、<i>、<code> のみ。
### マークアップではない "<"、">"、"&" は &lt; &gt; &amp; と書く。

bot-description =
    🎵 Ownify は手持ちの音楽ライブラリを整えます。翻訳付きの同期歌詞、そろった音量、Mini App で見やすいライブラリ。

    これはプライベートなボットです。オーナーが許可した人にだけ応答します。
bot-short-description = 手持ちの音楽ライブラリに、同期歌詞と翻訳、そろった音量を。

start-text =
    🎵 <b>Ownify へようこそ！</b>

    Ownify は手持ちの音楽ライブラリを整えます。同期歌詞とその翻訳、音量の調整、Mini App で見やすいライブラリ。

help-text =
    📖 <b>コマンド：</b>
    /start — はじめのメッセージ
    /help — このヘルプ
    /library — Mini App でライブラリを開く
    /artist <code>名前</code> — アーティストについて
    /status — 最新のリクエストの状態
    /status <code>id</code> — 指定したリクエストの状態
    /history — リクエストの履歴。<code>/history kino</code> で検索
    /queue — 全員の進行中のリクエスト
    /retranslate <code>id</code> [force] [lang:xx] — リクエストの歌詞を処理し直す
    /lyrics <code>id</code> <code>曲</code> — 曲の歌詞を表示
    /retrylyrics <code>id</code> <code>曲</code> — 1曲だけ再翻訳
    /scan — ライブラリの新しいフォルダを追加
    /stats — 数字で見るライブラリ
    /coverage — ライブラリのうち歌詞がある割合
    /cost — 言語モデルの費用
    /settings — 翻訳、言語、テーマの設定
    /devices — サインイン中のブラウザーとプログラム

    🎶 音楽を追加するには、ライブラリのフォルダに入れて /scan を送ってください（次のスキャンを待ってもかまいません）。

invitation-accepted = 👋 アクセスできるようになりました。
invitation-known = すでにアクセスできます。このリンクはほかの人が使えます。
invitation-text =
    🔗 <b>招待</b>

    { $link }

    このリンクは { $date } まで一人だけが使えます。再表示はされません。
invitation-revoked = 🔗 招待を取り消しました。リンクはもう使えません。
help-invite = 🔗 /invite — もう一人を招待するリンク（管理者向け）
help-doctor = 🩺 /doctor — 動いているものと未設定のもの

## どのコマンドでも返す応答

unknown-message = 🤔 このメッセージは理解できませんでした。できることはこちら：/help
backend-down = 🛠 サーバーに接続できません。しばらくしてからもう一度お試しください。
unexpected-error = 💥 予期しないエラーが発生しました。ログに記録しました。
invalid-selection-alert = 無効な選択です
something-wrong-alert = 問題が発生しました
button-expired-alert = このボタンはもう使えません
unknown-error = 不明なエラー
list-separator = { "、" }
and-more = …ほか { $count }件

## Telegram のコマンドメニュー

start-command = はじめのメッセージ
help-command = ヘルプとコマンドの使い方
library-command = Mini App でライブラリを開く
artist-command = &lt;名前&gt; — アーティストについて
status-command = [id] — リクエストの状態（省略時は最新）
history-command = 最近のリクエストの一覧
queue-command = 全員の進行中のリクエスト
scan-command = ライブラリの新しいフォルダを追加
stats-command = ライブラリの統計
coverage-command = ライブラリのうち歌詞がある割合
cost-command = 言語モデルの費用
doctor-command = 動いているものと未設定のもの
retranslate-command = &lt;id&gt; [force] [lang:コード] — 歌詞を処理し直す
lyrics-command = &lt;id&gt; &lt;曲&gt; — 曲の歌詞を表示
retrylyrics-command = &lt;id&gt; &lt;曲&gt; — 1曲だけ再翻訳
settings-command = 翻訳、言語、テーマ

## Mini App

library-menu-button = 📚 ライブラリ
library-open = 📚 ライブラリを Mini App で見られます。下のボタンをタップして開いてください。
library-open-button = 📚 ライブラリを開く
library-not-configured = 🛠 Mini App が設定されていません。サーバーの .env に MINI_APP_URL を設定してください。

## アーティスト: /artist

artist-button = 🎤 アーティストについて
artist-looking-up = 🎤 アーティストの情報を調べています…
artist-unknown = このアーティストの情報はまだありません。
artist-open-button = 📚 ライブラリで開く
remote-open-button = 📱 開く
remote-more-button = 🧩 その他
remote-started-alert = 🧩 開始しました。結果はメッセージで届きます。
remote-settings-text = 変更するには値をタップしてください。
artist-usage-name = 名前

## ライブラリの統計: /stats

stats-title = 📚 あなたのライブラリ
stats-catalog-down = ⚠️ Navidromeが応答しないため、アルバムとジャンルは今は表示できません
weekly-hint = 聴いてみませんか？
night-title = 🌙 <b>おやすみ時間中のお知らせ</b>

clearcache-title = 🧹 サーバーが記憶している内容
clearcache-lyrics-hint = インターネットで見つけた歌詞です。消去すると、次の検索で歌詞サービスに再度問い合わせます。
clearcache-translations-hint = 完成した翻訳です。消去すると、同じ曲に再び料金がかかります。
clearcache-lyrics-button = 歌詞を消去
clearcache-translations-button = 翻訳を消去
clearcache-done =
    🧹 { $count ->
       *[other] { $count }件を削除しました
    }

## ライブラリのスキャン

scan-started = 🔎 ライブラリをスキャンしています… 結果はあとでお知らせします。
scan-nothing-new = 📚 ライブラリのスキャン：新しいものはありませんでした。
scan-added = 📚 ライブラリのスキャン：新しいフォルダを{ $count }個追加しました。
scan-single-track = 単独の曲
scan-next = 🔎 続けて、それぞれの歌詞と音量を処理します。
scan-settling = ⏳ { $count }個のフォルダはまだコピー中です。次のスキャンで追加します。
scan-finished = ✅ ライブラリのスキャンが完了しました：{ $count }個のフォルダの歌詞と音量を処理しました。
scan-failed = ⚠️ うち{ $count }件が失敗しました。/history で確認できます。
inbox-title = 📥 インポートが完了しました
inbox-nothing-new = 📥 インポートが完了しました。新しいものはありません
inbox-tracks = 新しい曲: { $count }
inbox-present = すでにライブラリにある曲: { $count }
inbox-left = ⚠️ 取り込まなかったファイル: { $count }。理由はMini Appで確認できます。
inbox-stopped-cancelled = ⏹ インポートを停止しました。
inbox-stopped-disk-full = ⚠️ ディスクの空きがほとんどないため、インポートを中断しました。
inbox-stopped-failed = ⚠️ エラーのため、インポートを中断しました。

## リクエスト：/status と /history

status-queued = 待機中
status-queued-emoji = ⏳
status-importing = ライブラリに追加中
status-importing-emoji = 📚
status-imported = 追加済み、歌詞を処理中
status-imported-emoji = 📥
status-processing_lyrics = 歌詞を処理中
status-processing_lyrics-emoji = 📝
status-completed = 完了
status-completed-emoji = ✅
status-completed_partial = 完了（一部のみ）
status-completed_partial-emoji = ✅
status-failed = 失敗
status-failed-emoji = ❌
status-cancelled = キャンセル済み
status-cancelled-emoji = 🚫
request-status = ℹ️ 状態：{ $status }
request-status-usage = 使い方：<code>/status</code> で最新のリクエスト、<code>/status &lt;リクエストid&gt;</code> で指定したリクエスト。id はリクエストのカードにある32文字です。
no-requests = 📭 リクエストはまだありません。
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = 見つかりませんでした。
history-page = { $page } / { $pages } ページ
queue-title = ⏳ <b>全員の進行中のリクエスト</b>
queue-empty = ✅ 進行中のリクエストはありません。
queue-percent = { $percent }%
queue-own = 👤 自分
queue-more = … ほか { $count } 件

## Shared links

shared-gone = 現在ライブラリにありません。
shared-request-button = ➕ リクエスト
shared-requested = ⏳ リクエストを受け付けました。
retry-button = 🔁 再試行
retry-started = 🔁 もう一度試しています…
status-delete-button = 🗑 ライブラリから削除
deletion-ask-again = この質問は古くなっています。もう一度ご確認ください
request-failed = ❌ リクエストが <i>{ $stage }</i> の段階で失敗しました：{ $error }
lossy-format = ⚠️ 非可逆圧縮の形式：{ $format }
lossy-format-unknown = ⚠️ 非可逆圧縮の形式

## 1曲の歌詞の結果

lyrics-status-pending = 待機中
lyrics-status-not_found = 歌詞が見つかりません
lyrics-status-translated = 翻訳済み
lyrics-status-translated_low_quality = 一部翻訳済み
lyrics-status-failed = 失敗
lyrics-status-instrumental = インスト
lyrics-status-untranslated = 未翻訳

## 歌詞の処理

lyrics-started = 🔎 歌詞を検索して翻訳しています：<b>{ $artist } — { $title }</b> <i>（{ $count }曲）</i>
retranslation-complete = 🔄 再翻訳が完了しました。
lyrics-saved = ✅ <b>{ $artist } — { $title }</b>：{ $count }曲を保存しました（{ $details }）
lyrics-kind-synced = 同期歌詞
lyrics-kind-plain = 同期なしの歌詞
lyrics-kind-mixed = 同期あり { $synced }曲、同期なし { $plain }曲
lyrics-count-instrumental = インスト { $count }曲
lyrics-count-translated = 翻訳済み { $count }曲
lyrics-all-translated = 翻訳済み
lyrics-problems = ⚠️ 歌詞なし { $not_found }曲、失敗 { $failed }曲
lyrics-problems-partial = ⚠️ 歌詞なし { $not_found }曲、失敗 { $failed }曲、一部翻訳 { $partial }曲
lyrics-missing-tracks = ⚠️ アルバムの{ $count }曲が不足しています
lyrics-untranslated = 🌐 未翻訳 { $count }曲：原文の歌詞を保存しました
translate-tracks-button = 🌐 翻訳（{ $count }曲）
lyrics-track-retried =
    🔄 曲 { $number } の再翻訳：{ $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics、/retrylyrics、/retranslate

command-usage =
    使い方：{ $usage }

    例：{ $example }
command-usage-examples =
    使い方：{ $usage }

    例：
    { $examples }
lyrics-preview =
    🎤 { $title }（{ $number }）
    状態：{ $status } · 言語：{ $language }
lyrics-unknown = 不明
lyrics-truncated = ⋯ 以下省略
lyrics-retry-started = 🔄 <code>{ $id }</code> の曲 { $number } を再翻訳しています。完了したらお知らせします。
retranslate-started = 🔄 <code>{ $id }</code> の再翻訳を始めました：{ $count }曲をキューに追加（{ $skipped }曲はすでに最新）。完了したらお知らせします。
choose-language = 🌐 翻訳先の言語を選んでください：
retranslate-all-button = ⚡ すべて再翻訳

## /settings

settings-title = ⚙️ <b>設定</b>
settings-default-mark = <i>デフォルト</i>
settings-translation =
    { $value ->
        [manual] 🌐 翻訳：手動（「🌐 翻訳」ボタン）
        [off] 🌐 翻訳：オフ
       *[auto] 🌐 翻訳：自動
    }
settings-translation-locked = 🌐 翻訳：オフ — { $reason }
settings-language = 🗣 翻訳先の言語：{ $language }
settings-mode =
    { $value ->
        [bilingual] 📝 歌詞：原文 + 翻訳
       *[translated] 📝 歌詞：翻訳のみ
    }
settings-romanize =
    { $value ->
        [on] 🈁 日中韓のローマ字表記：オン
       *[off] 🈁 日中韓のローマ字表記：オフ
    }
settings-quiet = 🌙 おやすみ時間：{ $hours }
settings-quiet-off = オフ
settings-interface = 🌍 表示言語：{ $language }
settings-interface-follows = <i>Telegram と同じ</i>
settings-theme =
    { $value ->
        [light] 🎨 Mini App のテーマ：ライト
        [dark] 🎨 Mini App のテーマ：ダーク
       *[system] 🎨 Mini App のテーマ：端末と同じ
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 手動翻訳に切り替え
       *[auto] 🌐 自動翻訳に切り替え
    }
settings-language-button = 🗣 翻訳先の言語
settings-mode-button = 📝 歌詞
settings-messages-button = 🔔 メッセージ
settings-romanize-button =
    { $target ->
        [on] 🈁 ローマ字表記：オン
       *[off] 🈁 ローマ字表記：オフ
    }
settings-interface-button = 🌍 表示
settings-interface-telegram-button = Telegram と同じ
settings-default-button = ↩️ デフォルト
settings-back-button = ‹ 戻る
settings-saved-alert = ✅ 保存しました
settings-language-menu =
    🗣 <b>翻訳先の言語</b>
    下から選ぶか、<code>/settings language xx</code> を2文字の言語コードで送ってください。
settings-language-usage = 使い方：<code>/settings language xx</code> — xx は2文字の言語コードです。例：<code>/settings language fr</code>
settings-mode-menu =
    📝 <b>歌詞</b>
    翻訳だけを表示しますか？ それとも原文の行に翻訳を添えますか？
settings-mode-translated-button = 翻訳のみ
settings-mode-bilingual-button = 原文 + 翻訳
settings-messages-menu =
    🔔 <b>メッセージ</b>
    種類をタップするとオン・オフが切り替わります。質問と失敗の通知は必ず届きます。

    🌙 おやすみ時間に届くのは質問だけで、音は鳴りません。それ以外は朝に 1 通にまとめて届きます。時刻はサーバーのものです。
settings-interface-menu =
    🌍 <b>表示</b>
    ボットと Mini App の言語、Mini App のテーマ。
settings-interface-machine = * 機械翻訳：不自然な表現があるかもしれません
settings-theme-system-button = 📱 端末と同じ
settings-theme-light-button = ☀️ ライト
settings-theme-dark-button = 🌙 ダーク
server-button = 🛠 サーバー
server-title =
    🛠 <b>サーバー</b>
    この設定は全員に適用されます。
server-translation =
    { $value ->
        [on] 🌐 翻訳：オン
       *[off] 🌐 翻訳：オフ
    }
server-translation-button =
    { $target ->
        [on] 🌐 翻訳をオンにする
       *[off] 🌐 翻訳をオフにする
    }
server-defaults-title = 本人が選ぶまでの設定：
server-language-as-interface = インターフェースと同じ
server-language-menu =
    🗣 <b>翻訳の言語</b>
    まだ選んでいない人に使われます。
server-interface-menu =
    🌍 <b>インターフェース</b>
    Telegram の言語が Ownify にない人に使われます。
server-limits-button = 🚦 上限
server-limits-menu =
    🚦 <b>上限</b>
    管理者以外の全員に適用されます。
server-limit-line = { $name }：{ $value }
# Above the budget: it holds for everybody together
server-budget-note = サーバー全体：

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>ライブラリの歌詞</b>
coverage-synced = 同期あり
# Lyrics without a time for the lines
coverage-plain = 同期なし
coverage-instrumental = インスト
coverage-missing = 歌詞なし
coverage-translated = 翻訳済み
# Above the names of the lyrics services
coverage-providers = 歌詞の入手元
coverage-empty = まだ数えるトラックがありません。

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>今日の言語モデル予算の { $percent }% を使いました</b>：{ $budget } のうち { $spent }
budget-spent = 💸 <b>今日の言語モデル予算を使い切りました</b>：{ $budget } のうち { $spent }。新しい歌詞は明日まで原文のままです。
service-degraded = 🔴 <b>{ $name }</b>：動いていません
service-recovered = 🟢 <b>{ $name }</b>：復旧しました
service-was-down = 停止時間：{ $minutes } 分

## Long silence was found

silence-title = 長い無音
silence-question = 切り取りますか？音楽は変わりませんが、切り取った部分は元に戻せません。
silence-working = 切り取り中…
silence-trimmed = 完了：無音を{ $length }短縮しました
silence-failed = 切り取れませんでした：{ $titles }
silence-left = 無音はそのまま残します。今後この確認はしません。

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Telegram以外でサインイン中のデバイス
# Answer in a group
devices-private = 🔐 デバイスはボットとの個別チャットでのみ表示します。
# Above the code
device-code-title = 新しいデバイス用のコード
# Of the server, or of the new device: "192.0.2.1"
device-address = アドレス: { $address }
# Replaces the message with the code
device-code-gone = 🔑 ここにあったコードはもう使えません。新しいコード: /devices
device-signed-in = 新しいデバイスでサインインしました
# Signs the new device out
device-not-me-button = 心当たりがない
# To an administrator. $count is at least 100
device-codes-guessed = サインインコードを試している人がいます。数分間に{ $count }回間違えました。これで当たることはありませんが、続くようならサーバーへのアクセス元を確認してください。
