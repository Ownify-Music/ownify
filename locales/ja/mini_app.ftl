### Mini App の画面。プレーンテキスト。<link>…</link> のようなタグは画面が
### 要素に変える部分を示し、どの翻訳にも残す。

## エラー

error-unreachable = Ownify が応答しません。もう一度お試しください。
error-session-expired = セッションの有効期限が切れました。Telegram からアプリを開き直してください。
error-unexpected = 問題が発生しました。もう一度お試しください。

## ジャケットのタグ（短い言葉で2語まで）

cover-hi-res = ハイレゾ
cover-lossy = 非可逆

## 存在しないページ

not-found-title = ページが見つかりません
not-found-hint = アプリのこの部分がサーバーで無効になっているか、リンクが古くなっています。
not-found-home-button = ホームへ

## ナビゲーション

nav-home = ホーム
nav-library = ライブラリ
nav-search = 検索
nav-queue = キュー
nav-settings = 設定

nav-more = その他

nav-label = アプリのページ
nav-back = 戻る

nav-queue-waiting = 回答待ちのリクエスト：{ $count }件

## いくつかの場所で使うもの

open = 開く
close = 閉じる

more-actions = その他の操作
remote-actions-button = その他
remote-done = 完了：{ $action }
load-more-button = さらに読み込む
clear-filters-button = フィルターを解除
select-button = 選択
selection-count = 選択中: { $count }
names-more = ほか { $count } 件
picker-search = 検索
picker-nothing = 該当なし
search-clear = 検索をクリア

setting-default = デフォルト
setting-reset-button = デフォルトに戻す

step-of = { $step } / { $count } · { $name }

## リクエストの状態（小さなラベル）

request-status-queued = 待機中
request-status-importing = 追加中
request-status-imported = 追加済み
request-status-processing_lyrics = 歌詞
request-status-completed = 完了

request-status-completed_partial = 一部のみ
request-status-failed = 失敗
request-status-cancelled = キャンセル済み

## 曲の歌詞（小さなラベル）

lyrics-chip-translated = 翻訳済み
lyrics-chip-translated_low_quality = 一部翻訳

lyrics-chip-untranslated = 原文のみ
lyrics-chip-instrumental = インスト
lyrics-chip-not_found = 歌詞なし
lyrics-chip-pending = 待機中
lyrics-chip-failed = 失敗

lyrics-synced = 同期あり

track-not-requested = リクエスト外

## 歌詞：できること

lyrics-translate-button = { $count }曲を翻訳
lyrics-language-title = 翻訳先の言語
lyrics-retry-button = 歌詞を処理し直す
lyrics-retry-hint = 見つからなかった歌詞をもう一度探し、まだ十分に翻訳できていないものを翻訳します。
lyrics-replace-title = 修正した歌詞を置き換えますか？
lyrics-edited-chip = 編集済み
lyrics-edit-hint = 行をタップすると修正できます
lyrics-line-original = 原文
lyrics-line-translation = 翻訳
lyrics-line-text = テキスト
lyrics-line-saved = 行を保存しました
lyrics-line-conflict = その間に歌詞が変更されました。現在の行：
save-button = 保存
discard-button = 破棄
discard-title = 保存せずに閉じますか？
discard-hint = 入力した内容は失われます。
lyrics-retranslate-button = 再翻訳…
lyrics-retranslate-hint = すべての曲を好きな言語に翻訳し直します。
lyrics-run-started = { $count }曲の歌詞を処理しています

## アルバムのファイル

album-gapless = ギャップレス

album-not-continuous = 曲間あり

## ホーム

home-greeting = こんにちは、{ $name }さん

stat-artists =
    { $count ->
       *[other] アーティスト
    }
stat-albums =
    { $count ->
       *[other] アルバム
    }
stat-tracks =
    { $count ->
       *[other] 曲
    }
home-library-unavailable = ライブラリの統計を表示できません
home-library-unavailable-hint = Navidrome が応答しませんでした。リクエストと設定は引き続き使えます。
home-in-progress = 進行中
home-open-queue = キューを開く
home-weekly-open = もう一度聴く
home-newest = 新着アルバム
home-all-albums = すべてのアルバム

## ライブラリ

library-title = ライブラリ

library-views = 表示する内容
library-albums = アルバム
library-artists = アーティスト
library-empty-title = ライブラリは空です
library-empty-hint = サーバーの音楽フォルダにアルバムを入れてから、スキャンしてください。
scan-button = ライブラリをスキャン
scan-running-button = スキャン中…
library-scan-added = 新しいフォルダを{ $count }個追加しました。続けて歌詞と音量を処理します。
library-scan-nothing-new = ライブラリのフォルダに新しいものはありません。
library-scan-settling = { $count }個のフォルダはまだコピー中です。あとでもう一度スキャンしてください。

album-order = アルバムの並び順
album-order-newest = 新着
album-order-recent = 最近再生

album-order-frequent = よく聴く
album-order-random = ランダム
album-order-by-name = 名前順

genre-filter = ジャンル
genre-any = すべてのジャンル

quality-filter = 形式
quality-any = すべての形式
quality-hires = ハイレゾ
quality-lossless = ロスレス
quality-lossy = 非可逆
albums-none-match = 該当するアルバムはありません
albums-none-played = まだ何も再生していません
albums-none-played-hint = Ownify と同じアカウントで、プレーヤーが再生履歴を Navidrome に送ると、アルバムがここに表示されます。

artists-index = アーティストの頭文字

## アーティスト

artist-in-library = ライブラリにあるアルバム
artist-empty = このアーティストのものはまだありません
artist-about = このアーティストについて
artist-genres-source = ジャンル：{ $source }
artist-library-chip = ライブラリにあり
show-more-button = さらに表示
show-less-button = 折りたたむ

## アルバム

album-label = アルバム
album-disc = ディスク { $number }
album-lyrics-title = 歌詞
album-lyrics-untranslated = { $count }曲は原文の歌詞のみです
album-lyrics-missing = { $count }曲は歌詞がありません
album-lyrics-complete = すべてそろっています。
album-from-request = リクエストで追加
album-from-scan = ライブラリのスキャンで追加
album-open-request = リクエストを開く
delete-album-button = アルバムを削除…
delete-track-button = 曲を削除…

## 検索

search-field = ライブラリを検索

search-field-links = アーティスト、アルバム、曲、リンク
search-button = 検索
search-send-link-button = リンクを送信
search-too-short = { $min }文字以上入力してください。
search-too-long = 検索ワードは{ $max }文字までです。
search-in-library = ライブラリ内
search-none-in-library = ライブラリには見つかりませんでした。

search-kind-artist = アーティスト
search-kind-song = 曲
search-empty-title = ライブラリを検索
search-empty-hint = すでに持っているアーティスト、アルバム、曲を探せます。
search-link-hint = リンクは検索できません。アーティスト、アルバム、曲の名前を入力してください。

## キューと履歴

queue-views = 表示するリクエスト
queue-active = 進行中
queue-everyone = 全員
queue-history = 履歴
queue-empty-title = 進行中のものはありません
queue-empty-hint = ライブラリへの追加と歌詞の処理がここに表示されます。
queue-everyone-empty = このサーバーを使う全員のリクエストがここに表示されます。
queue-somebody = だれか
queue-recent = 最近完了したもの
queue-all-history = すべての履歴
queue-select = リクエストを選んでください
history-field = アーティスト名か曲名（表記は自由）

history-filter = 状態
history-any-status = すべての状態
history-none-match = 該当するリクエストはありません
history-empty-title = リクエストはまだありません

## リクエスト

request-kind-album = アルバム
request-kind-track = 曲
request-kind-playlist = プレイリスト
request-kind-scan = ライブラリのスキャン
request-open-album-button = ライブラリで開く
share-title = 共有
share-hint = リンクを開けるのは、このサーバーを利用できる人だけです。
request-retried = リクエストを再送しました
request-no-tracks = ライブラリに追加された曲がここに表示されます。

## 曲の音の測定値

sound-loudness = ラウドネス
sound-track-gain = トラックゲイン
sound-album-gain = アルバムゲイン
sound-peak = ピーク

sound-padding = ディレイ / パディング

sound-silence = 無音（ms）
sound-not-analyzed = ラウドネスはまだ測定されていません。
sound-range = ラウドネスレンジ
sound-bit-depth = ビット深度
sound-sample-rate = サンプルレート
sound-bitrate = ビットレート
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = トラック { $number }
track-position-disc = トラック { $number } · ディスク { $disc }
track-sound-title = 音質
track-sound-analyzed = 測定済み
track-sound-pending = 測定待ち
track-sound-unknown = 未測定
track-sound-pending-hint = ファイルは追加後まもなく測定されます。
track-sound-unknown-hint = ライブラリのスキャンでこのアルバムはまだ見つかっていません。
track-gain-hint = ReplayGain対応のプレーヤーは、すべての曲が同じ音量に聞こえるよう、この分だけ音量を上げ下げします。
track-lyrics-all = すべて表示
track-similar-title = 似ている曲
track-similar-source = ListenBrainzのデータに基づく
track-in-library = ライブラリにあり
track-in-queue = キューにあり

## 設定

settings-group-messages = 通知
notify-lyrics-hint = ここでリクエストしたものが準備できたとき。チャットからのリクエストには必ずチャットで返信します。
notify-scans-hint = 定期スキャンで見つかったものと、曲の中の長い無音
quiet-title = おやすみ時間
quiet-hint = おやすみ時間に届くのは質問だけで、音は鳴りません。それ以外は朝に 1 通にまとめて届きます。時刻はサーバーのものです。
quiet-from = 開始
quiet-to = 終了
settings-weekly-hint = 週に一度、忘れているかもしれないアルバムを通知音なしでお知らせします
settings-group-interface = 表示
settings-interface-language = 表示言語
settings-interface-language-hint = アプリとボット

settings-as-in-telegram = Telegram と同じ

settings-machine-translated = 機械翻訳
settings-look = テーマ

theme-system = システム
theme-light = ライト
theme-dark = ダーク
settings-group-lyrics = 歌詞
settings-translate = 翻訳
settings-translate-hint = 手動：「翻訳」をタップするまで歌詞は原文のままです。
translate-auto = 自動
translate-manual = 手動
settings-lyrics-language = 翻訳先の言語
settings-lyrics-language-hint = 歌詞をこの言語に翻訳します

glossary-title = 用語集
glossary-about = いつも同じ訳にするアーティストの言葉
glossary-lead = ここの用語は、このアーティストでは常に同じ訳になります。このサーバーの全員で共有されます。
glossary-artist = アーティスト
glossary-choose = アーティストを選ぶ
glossary-terms = 用語：{ $count }
glossary-empty = 用語はまだありません。
glossary-empty-hint = 名前や場所、繰り返し出てくる表現を登録すると便利です。
glossary-add-button = 用語を追加
glossary-add-line = 用語集へ
glossary-note = メモ（任意）
glossary-note-example = くだけた呼びかけ
glossary-saved = 用語を保存しました
glossary-affected = この言葉を含む翻訳済みの曲：{ $count }。反映するには、そのアルバムを再翻訳してください。
glossary-hints-title = 訳が分かれている行
glossary-hints-lead = 複数の曲に出てくる行です。タップすると用語にできます。
glossary-delete-title = この用語を削除しますか？
glossary-delete-hint = この用語を使った翻訳はそのまま残ります。

storage-area-library = ライブラリ
storage-area-backups = バックアップ
storage-area-import = インポート待ち
storage-area-cleanable = 解放できる容量: { $size }
storage-scan = 新しい音楽の検索
storage-scan-every = { $hours } 時間ごと
storage-scan-manual = 起動時と手動
storage-clean-button = クリーンアップ
storage-clean-title = ディスクをクリーンアップしますか？
storage-clean-hint = 一時ファイルと中断した処理の残りを削除します。ライブラリの音楽は残ります。
storage-clean-done = 解放した容量: { $size }

server-settings-title = サーバーの設定
server-settings-hint = この設定は全員に適用されます。
server-translate-hint = オフにすると、誰の歌詞も翻訳されません。
server-group-defaults = まだ選んでいない人の設定
server-as-interface = インターフェースと同じ
server-interface-language-hint = Telegram の言語が Ownify にない人に使われます。
server-group-limits = 1 人あたりの上限
limit-requests-hint = プレイリストやインポートは 1 件と数えます。
limit-tokens-hint = 1 曲で約 2000 です。上限を超えると歌詞は翻訳されません。
limit-as-server = 全員と同じ：{ $value }

settings-group-administration = 管理
people-title = メンバー
people-hint = ボットと Mini App を使える人
people-you-chip = 自分
people-admin = 管理者
people-named = サーバーの設定で登録
people-use-today = 今日：リクエスト { $requests }、翻訳トークン { $tokens }
people-limits-button = 上限
people-limits-title = { $name } の上限
people-joined = 招待で参加、{ $date }
people-unnamed = ユーザー { $id }
people-remove-button = 外す
people-remove-title = { $name } のアクセスを取り消しますか？
people-remove-hint = 1分以内にボットと Mini App が応答しなくなります。音楽と履歴は残ります。
people-removed = アクセスを取り消しました：{ $name }
invitations-open = 有効な招待
invitation-until = { $date } まで
invitation-made = 作成日：{ $date }
invitation-made-by = { $name }、{ $date }
invitation-new-button = 招待を作成
invitation-title = 招待
invitation-hint = このリンクは { $date } まで一人だけが使えます。再表示はされません。
invitation-revoked-toast = リンクはもう使えません
link-copy-button = リンクをコピー
link-copied = リンクをコピーしました
link-no-bot = ボットのアドレスがまだ分かりません。ボットを起動して、このページを開き直してください。

settings-lines = 歌詞の行
lines-translated = 翻訳のみ
lines-bilingual = 原文 + 翻訳
settings-romanized = 日中韓のローマ字表記
settings-romanized-hint = 中国語、日本語、韓国語の行にローマ字の読みを添えます
settings-group-about = このアプリについて
about-version = バージョン
about-modules = モジュール

about-no-modules = なし
about-changes = 新機能
about-changes-button = 変更履歴

## Configuration check

checks-again-button = もう一度確認
checks-just-now = たった今確認しました
server-budget-hint = サーバー全体の予算です。使い切ると翌日まで翻訳されません。

## Import of own files

import-title = インポート
import-hint = サーバーのフォルダにある自分のファイル
import-intro = タグとファイル名を読み取って音楽をライブラリに整理し、歌詞とカバーを追加します。サーバー上のフォルダ:
import-open-files-button = ファイルを開く
import-originals = 元のファイル
import-originals-keep = 残す
import-originals-move = 移動する
import-originals-keep-hint = フォルダに残ります。ライブラリと合わせて2倍の容量を使うことがあります。
import-originals-move-hint = ライブラリに入るとフォルダからなくなります。大量のファイルにはこちらが最適です。
import-translate = 歌詞を翻訳
import-translate-hint = 言語モデルへのリクエストを消費します。アルバムはあとからでも翻訳できます。
import-start-button = インポート
import-check-button = 先に確認
import-stop-button = 停止
import-checking = ファイルを確認しています
import-running = インポートしています
import-cancelled = インポートを停止しました。すでにライブラリに入った曲はそのまま残ります。
import-disk-full = ディスクの空きがほとんどないため、インポートを中断しました。
import-failed = エラーのため、インポートを中断しました。
import-nothing-new = フォルダに新しいものはありません。
import-result-check = 確認のみで、何も変更していません
import-result-done = 前回のインポート
import-stat-new = 新規
import-stat-present = ライブラリにあり
import-stat-left = 取り込みなし
import-settling = コピー中のファイル: { $count }。少し待ってからもう一度インポートしてください。
import-recognition-failed = 音から曲を特定するサービスが応答しませんでした。名前がわからないままのファイルがあるかもしれません。
import-left-title = 取り込まなかったファイル
import-albums-title = アルバムと曲
import-reason-conflict = この曲の別のファイルがライブラリにあります。どうするかを選んで、もう一度インポートしてください。
import-reason-unknown = タグからもファイル名からも曲がわかりません。
import-reason-unreadable = ファイルが壊れているか、音楽ではありません。
import-reason-not-replaced = ライブラリのファイルを置き換えられませんでした。
import-reason-failed = ファイルをインポートできませんでした。
import-decide-skip = スキップ
import-decide-replace = 置き換える
import-decide-both = 両方残す

## Trimming a track, and the page of long silence

trim-title = 切り取り
trim-hint = 長い終わりを省くなど、曲の一部だけを残せます。
trim-silence-button = 無音を切り取る
trim-choose-button = 範囲を選ぶ
trim-start = 開始
trim-end = 終了
trim-keep = 残る部分：{ $start } – { $end } · { $length }
trim-listen-button = 聴く
trim-listen-end-button = 終わりを聴く
trim-stop-button = 停止
trim-question = 曲を切り取りますか？
trim-question-hint = { $length }が完全に削除されます。歌詞の時刻も一緒にずれます。
trim-done = 完了：曲の長さは{ $length }になりました
silence-page-title = 長い無音
silence-page-hint = 長い無音で始まる、または終わる曲です。切り取った部分は元に戻せません。
silence-none = 長い無音はありません
silence-trim-all-button = すべて切り取る
silence-all-question = これらの曲をすべて切り取りますか？
silence-all-hint = 長い無音が完全に削除されます。
silence-all-done = 切り取った曲：{ $count }
silence-all-failed = 切り取れなかった曲：{ $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = 一緒に歌う
# What there is: times of every word; a copy without the voice
sing-chip-words = 単語ごと
sing-chip-instrumental = ボーカルなし
sing-open-button = カラオケを開く
sing-remove-words-button = 単語の時間を削除…
sing-remove-instrumental-button = カラオケ音源を削除…
sing-remove-words-question = 単語の時間を削除しますか？
sing-remove-instrumental-question = ボーカルなしのバージョンを削除しますか？
sing-remove-hint = トラックと歌詞は残ります。削除したものは作り直せます。
sing-removed = 削除しました
# Instead of the text on the page of singing
sing-no-times = 各行がいつ歌われるか、まだわかりません。
# Labels for screen readers
sing-play = 再生
sing-pause = 一時停止
sing-position = 再生位置
# With or without the voice of the singer
sing-version = 歌手の声
sing-without-voice = ボーカルなし
sing-with-voice = ボーカルあり

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = このデバイス
# What a device is; also its name when nothing else is known
device-kind-browser = ブラウザー
device-kind-program = プログラム
device-kind-android = Androidアプリ
# In a browser: a new device is added only from Telegram
device-add-in-telegram = デバイスを追加するには、TelegramでOwnifyのボットに /devices を送信してください。
# $name: "Firefox on Linux"
device-added = サインインしました: { $name }
# $time: "9:41"
device-code-left = 残り { $time }
device-code-expired = コードの有効期限が切れました。
device-code-new-button = 新しいコード
device-code-copy-button = コードをコピー
device-code-copied = コードをコピーしました
sign-in-title = Ownifyにサインイン
# Where the code comes from
sign-in-hint = TelegramでOwnifyのボットに /devices を送り、「デバイスを追加」を選ぶと、コードが表示されます。
# Above the field for the code
sign-in-code = コード
# Above the field for the name
sign-in-device = このデバイスの名前
# "Firefox on Linux"
sign-in-device-name = { $browser }（{ $system }）
sign-in-button = サインイン
