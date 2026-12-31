### Mini App 的界面。纯文本；<link>…</link> 这样的标签标出界面会变成元素的
### 部分，每种译文都要保留。

## 错误

error-unreachable = Ownify 没有响应，请重试。
error-session-expired = 会话已过期，请从 Telegram 重新打开应用。
error-unexpected = 出了点问题，请重试。

## 封面上的标签（最多两个短词）

cover-hi-res = Hi-Res
cover-lossy = 有损

## 不存在的页面

not-found-title = 页面不存在
not-found-hint = 应用的这一部分已在服务器上关闭，或者链接已过期。
not-found-home-button = 回到首页

## 导航

nav-home = 首页
nav-library = 音乐库
nav-search = 搜索
nav-queue = 队列
nav-settings = 设置

nav-more = 更多

nav-label = 应用页面
nav-back = 返回

nav-queue-waiting = { $count } 个任务等待你的答复

## 多处使用

open = 打开
close = 关闭

more-actions = 更多操作
remote-actions-button = 更多
remote-done = 完成：{ $action }
load-more-button = 加载更多
clear-filters-button = 清除筛选
select-button = 选择
selection-count = 已选：{ $count }
names-more = 以及另外 { $count } 项
picker-search = 搜索
picker-nothing = 没有匹配项
search-clear = 清除搜索内容

setting-default = 默认
setting-reset-button = 恢复默认

step-of = { $step } / { $count } · { $name }

## 任务状态（小标签）

request-status-queued = 排队中
request-status-importing = 入库中
request-status-imported = 已入库
request-status-processing_lyrics = 歌词
request-status-completed = 已完成

request-status-completed_partial = 部分完成
request-status-failed = 失败
request-status-cancelled = 已取消

## 歌曲的歌词（小标签）

lyrics-chip-translated = 已翻译
lyrics-chip-translated_low_quality = 部分翻译

lyrics-chip-untranslated = 仅原文
lyrics-chip-instrumental = 纯音乐
lyrics-chip-not_found = 未找到歌词
lyrics-chip-pending = 等待中
lyrics-chip-failed = 失败

lyrics-synced = 同步

track-not-requested = 专辑附带

## 歌词：可用操作

lyrics-translate-button = 翻译 { $count } 首歌曲
lyrics-language-title = 翻译语言
lyrics-retry-button = 重新处理歌词
lyrics-retry-hint = 重新查找未找到的歌词，并翻译还没有理想译文的歌曲。
lyrics-replace-title = 替换修改过的歌词？
lyrics-edited-chip = 已修改
lyrics-edit-hint = 点按某一行即可修改
lyrics-line-original = 原文
lyrics-line-translation = 译文
lyrics-line-text = 文本
lyrics-line-saved = 已保存该行
lyrics-line-conflict = 歌词在此期间已更改。该行现在是：
save-button = 保存
discard-button = 放弃
discard-title = 不保存就关闭？
discard-hint = 输入的内容将丢失。
lyrics-retranslate-button = 重新翻译…
lyrics-retranslate-hint = 重新翻译所有歌曲，可选择任意语言。
lyrics-run-started = 正在处理 { $count } 首歌曲的歌词

## 专辑文件

album-gapless = 无缝专辑

album-not-continuous = 曲间有停顿

## 首页

home-greeting = 你好，{ $name }！

stat-artists =
    { $count ->
       *[other] 艺人
    }
stat-albums =
    { $count ->
       *[other] 专辑
    }
stat-tracks =
    { $count ->
       *[other] 歌曲
    }
home-library-unavailable = 音乐库统计暂不可用
home-library-unavailable-hint = Navidrome 没有响应。任务和设置仍可使用。
home-in-progress = 进行中
home-open-queue = 打开队列
home-weekly-open = 重温一下
home-newest = 最新专辑
home-all-albums = 全部专辑

## 音乐库

library-title = 音乐库

library-views = 显示内容
library-albums = 专辑
library-artists = 艺人
library-empty-title = 音乐库是空的
library-empty-hint = 把专辑放进服务器上的音乐文件夹，然后扫描。
scan-button = 扫描音乐库
scan-running-button = 正在扫描…
library-scan-added = 已添加 { $count } 个新文件夹，接下来会处理歌词和响度。
library-scan-nothing-new = 音乐库文件夹中没有新内容。
library-scan-settling = { $count } 个文件夹仍在复制中，请稍后再扫描。

album-order = 专辑排序
album-order-newest = 最新
album-order-recent = 最近播放

album-order-frequent = 常听
album-order-random = 随机
album-order-by-name = 按名称

genre-filter = 流派
genre-any = 所有流派

quality-filter = 格式
quality-any = 所有格式
quality-hires = Hi-Res
quality-lossless = 无损
quality-lossy = 有损
albums-none-match = 没有匹配的专辑
albums-none-played = 还没有播放记录
albums-none-played-hint = 播放器使用与 Ownify 相同的账户向 Navidrome 上报播放记录后，专辑会显示在这里。

artists-index = 按字母查找艺人

## 艺人

artist-in-library = 在你的音乐库中
artist-empty = 还没有这位艺人的内容
artist-about = 关于这位艺人
artist-genres-source = 流派：{ $source }
artist-library-chip = 已在库中
show-more-button = 显示更多
show-less-button = 收起

## 专辑

album-label = 专辑
album-disc = 碟片 { $number }
album-lyrics-title = 歌词
album-lyrics-untranslated = { $count } 首歌曲只有原文歌词
album-lyrics-missing = { $count } 首歌曲没有歌词
album-lyrics-complete = 歌词都齐了。
album-from-request = 来自你的任务
album-from-scan = 由音乐库扫描发现
album-open-request = 打开任务
delete-album-button = 删除专辑…
delete-track-button = 删除曲目…

## 搜索

search-field = 搜索音乐库

search-field-links = 艺人、专辑、歌曲或链接
search-button = 搜索
search-send-link-button = 发送链接
search-too-short = 请至少输入 { $min } 个字符。
search-too-long = 搜索内容最多 { $max } 个字符。
search-in-library = 在你的音乐库中
search-none-in-library = 音乐库中没有找到。

search-kind-artist = 艺人
search-kind-song = 歌曲
search-empty-title = 搜索音乐库
search-empty-hint = 查找你已有的艺人、专辑和歌曲。
search-link-hint = 无法搜索链接，请输入艺人、专辑或歌曲名称。

## 队列和历史记录

queue-views = 显示哪些任务
queue-active = 进行中
queue-everyone = 所有人
queue-history = 历史记录
queue-empty-title = 没有进行中的任务
queue-empty-hint = 入库和歌词处理会显示在这里。
queue-everyone-empty = 使用此服务器的所有人的任务都会显示在这里。
queue-somebody = 某人
queue-recent = 最近完成
queue-all-history = 全部历史记录
queue-select = 选择一个任务
history-field = 艺人或标题，任何文字均可

history-filter = 状态
history-any-status = 所有状态
history-none-match = 没有匹配的任务
history-empty-title = 还没有任务

## 任务

request-kind-album = 专辑
request-kind-track = 歌曲
request-kind-playlist = 歌单
request-kind-scan = 音乐库扫描
request-open-album-button = 在音乐库中打开
share-title = 分享
share-hint = 只有能访问此服务器的人才能打开链接。
request-retried = 任务已重新提交
request-no-tracks = 歌曲入库后会显示在这里。

## 歌曲声音的测量值

sound-loudness = 响度
sound-track-gain = 音轨增益
sound-album-gain = 专辑增益
sound-peak = 峰值

sound-padding = 延迟 / 填充

sound-silence = 静音（毫秒）
sound-not-analyzed = 尚未测量响度。
sound-range = 响度范围
sound-bit-depth = 位深
sound-sample-rate = 采样率
sound-bitrate = 比特率
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = 第 { $number } 首
track-position-disc = 第 { $number } 首 · 第 { $disc } 碟
track-sound-title = 声音
track-sound-analyzed = 已测量
track-sound-pending = 等待测量
track-sound-unknown = 未测量
track-sound-pending-hint = 文件入库后很快就会测量。
track-sound-unknown-hint = 资料库扫描尚未发现这张专辑。
track-gain-hint = 支持 ReplayGain 的播放器会按此数值调整音量，让所有音乐听起来一样响。
track-lyrics-all = 显示全文
track-similar-title = 相似歌曲
track-similar-source = 基于 ListenBrainz 数据
track-in-library = 已在资料库
track-in-queue = 在队列中

## 设置

settings-group-messages = 通知
notify-lyrics-hint = 在此提交的任务完成时发送。聊天中提交的任务始终会在聊天中回复。
notify-scans-hint = 定期扫描发现的内容，以及歌曲中的长时间静音
quiet-title = 免打扰时段
quiet-hint = 免打扰时段只会收到提问，且没有声音。其余内容会在早上汇总为一条消息。时间以服务器为准。
quiet-from = 开始
quiet-to = 结束
settings-weekly-hint = 每周一次，静音推送一张你可能已经忘记的专辑
settings-group-interface = 界面
settings-interface-language = 界面语言
settings-interface-language-hint = 应用和机器人

settings-as-in-telegram = 跟随 Telegram

settings-machine-translated = 机器翻译
settings-look = 主题

theme-system = 跟随系统
theme-light = 浅色
theme-dark = 深色
settings-group-lyrics = 歌词
settings-translate = 翻译
settings-translate-hint = 手动：点按“翻译”之前，歌词保持原文。
translate-auto = 自动
translate-manual = 手动
settings-lyrics-language = 翻译语言
settings-lyrics-language-hint = 歌词会翻译成这种语言

glossary-title = 词汇表
glossary-about = 某位艺人的固定译法
glossary-lead = 对于该艺人，这里的词条始终采用相同译法。此服务器上的所有人共用。
glossary-artist = 艺人
glossary-choose = 选择艺人
glossary-terms = 词条：{ $count }
glossary-empty = 还没有词条。
glossary-empty-hint = 建议添加人名、地名和反复出现的意象。
glossary-add-button = 添加词条
glossary-add-line = 加入词汇表
glossary-note = 备注（可选）
glossary-note-example = 非正式称呼
glossary-saved = 词条已保存
glossary-affected = 包含它的已翻译歌曲：{ $count }。重新翻译相应专辑即可生效。
glossary-hints-title = 译法不一致
glossary-hints-lead = 这些歌词行出现在多首歌中。点按即可设为词条。
glossary-delete-title = 删除此词条？
glossary-delete-hint = 已使用它的翻译保持不变。

storage-area-library = 音乐库
storage-area-backups = 备份
storage-area-import = 等待导入
storage-area-cleanable = 可释放：{ $size }
storage-scan = 查找新音乐
storage-scan-every = 每 { $hours } 小时
storage-scan-manual = 启动时和手动
storage-clean-button = 清理
storage-clean-title = 清理磁盘？
storage-clean-hint = 将删除临时文件和中断任务留下的残余。音乐库中的音乐会保留。
storage-clean-done = 已释放：{ $size }

server-settings-title = 服务器设置
server-settings-hint = 这些设置对所有人生效。
server-translate-hint = 关闭后，所有人的歌词都不会翻译。
server-group-defaults = 适用于未自行选择的人
server-as-interface = 与界面相同
server-interface-language-hint = 适用于 Telegram 语言不受 Ownify 支持的人。
server-group-limits = 每人限额
limit-requests-hint = 一个歌单或一次导入算一个。
limit-tokens-hint = 一首歌约用 2000。用完后歌词不再翻译。
limit-as-server = 与所有人相同：{ $value }

settings-group-administration = 管理
people-title = 成员
people-hint = 谁可以使用机器人和 Mini App
people-you-chip = 你
people-admin = 管理员
people-named = 在服务器配置中指定
people-use-today = 今天：任务 { $requests }，翻译 token { $tokens }
people-limits-button = 限额
people-limits-title = { $name } 的限额
people-joined = 通过邀请加入，{ $date }
people-unnamed = 用户 { $id }
people-remove-button = 移除
people-remove-title = 移除 { $name } 的访问权限？
people-remove-hint = 机器人和 Mini App 将在一分钟内停止响应。音乐和历史记录会保留。
people-removed = 已移除访问权限：{ $name }
invitations-open = 有效的邀请
invitation-until = 有效期至 { $date }
invitation-made = 创建于 { $date }
invitation-made-by = { $name }，{ $date }
invitation-new-button = 新建邀请
invitation-title = 邀请
invitation-hint = 此链接仅供一人使用，有效期至 { $date }，之后不会再次显示。
invitation-revoked-toast = 链接已失效
link-copy-button = 复制链接
link-copied = 链接已复制
link-no-bot = 尚不知道机器人的地址，请启动机器人后重新打开此页面。

settings-lines = 歌词显示
lines-translated = 仅译文
lines-bilingual = 原文 + 译文
settings-romanized = 中日韩罗马音
settings-romanized-hint = 为中文、日文和韩文歌词加上拉丁字母注音
settings-group-about = 关于
about-version = 版本
about-modules = 模块

about-no-modules = 无
about-changes = 更新内容
about-changes-button = 更新日志

## Configuration check

checks-again-button = 重新检查
checks-just-now = 刚刚重新检查过
server-budget-hint = 针对整个服务器。用完后，第二天之前不再翻译。

## Import of own files

import-title = 导入
import-hint = 服务器文件夹中你自己的文件
import-intro = Ownify 会读取标签和文件名，把音乐整理到音乐库，并添加歌词和封面。服务器上的文件夹：
import-open-files-button = 打开文件
import-originals = 原始文件
import-originals-keep = 保留
import-originals-move = 移动
import-originals-keep-hint = 留在文件夹中，连同音乐库可能占用双倍空间。
import-originals-move-hint = 进入音乐库后即从文件夹中移走，最适合大量文件。
import-translate = 翻译歌词
import-translate-hint = 会消耗语言模型的请求。专辑也可以以后再翻译。
import-start-button = 导入
import-check-button = 先检查
import-stop-button = 停止
import-checking = 正在查看文件
import-running = 正在导入
import-cancelled = 导入已停止。已进入音乐库的内容会保留。
import-disk-full = 导入中断：磁盘空间即将用完。
import-failed = 导入因出错而中断。
import-nothing-new = 文件夹中没有新内容。
import-result-check = 仅检查：未作任何更改
import-result-done = 上次导入
import-stat-new = 新增
import-stat-present = 已在库中
import-stat-left = 未导入
import-settling = 仍在复制的文件：{ $count }。请稍后再次导入。
import-recognition-failed = 通过声音识别歌曲的服务没有响应，部分文件可能仍没有名称。
import-left-title = 未导入的文件
import-albums-title = 专辑和曲目
import-reason-conflict = 音乐库中已有这首曲目的另一个文件。请选择处理方式，然后再次导入。
import-reason-unknown = 标签和文件名都无法说明这是哪首歌。
import-reason-unreadable = 文件已损坏或不是音乐。
import-reason-not-replaced = 无法替换音乐库中的文件。
import-reason-failed = 无法导入该文件。
import-decide-skip = 跳过
import-decide-replace = 替换
import-decide-both = 两者都保留

## Trimming a track, and the page of long silence

trim-title = 剪辑
trim-hint = 可以只保留歌曲的一部分，例如去掉过长的结尾。
trim-silence-button = 剪掉静音
trim-choose-button = 选择片段
trim-start = 开始
trim-end = 结束
trim-keep = 保留：{ $start } – { $end } · { $length }
trim-listen-button = 试听
trim-listen-end-button = 试听结尾
trim-stop-button = 停止
trim-question = 要剪辑这首歌曲吗？
trim-question-hint = 将永久剪掉 { $length }。歌词会随音乐一起移动。
trim-done = 已完成，歌曲现在时长 { $length }
silence-page-title = 长时间静音
silence-page-hint = 开头或结尾有长时间静音的歌曲。剪掉的部分无法恢复。
silence-none = 没有长时间静音
silence-trim-all-button = 全部剪辑
silence-all-question = 要剪辑所有这些歌曲吗？
silence-all-hint = 它们的长时间静音将被永久剪掉。
silence-all-done = 已剪辑歌曲：{ $count }
silence-all-failed = 无法剪辑：{ $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = 跟唱
# What there is: times of every word; a copy without the voice
sing-chip-words = 逐字
sing-chip-instrumental = 无人声
sing-open-button = 打开卡拉OK
sing-remove-words-button = 删除逐字时间…
sing-remove-instrumental-button = 删除伴奏…
sing-remove-words-question = 删除逐字时间？
sing-remove-instrumental-question = 删除无人声版本？
sing-remove-hint = 曲目和歌词会保留。删除的内容可以重新生成。
sing-removed = 已删除
# Instead of the text on the page of singing
sing-no-times = 尚不清楚每一行的演唱时间。
# Labels for screen readers
sing-play = 播放
sing-pause = 暂停
sing-position = 播放位置
# With or without the voice of the singer
sing-version = 歌手的声音
sing-without-voice = 无人声
sing-with-voice = 有人声

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = 此设备
# What a device is; also its name when nothing else is known
device-kind-browser = 浏览器
device-kind-program = 程序
device-kind-android = Android 应用
# In a browser: a new device is added only from Telegram
device-add-in-telegram = 要添加设备，请在 Telegram 中向 Ownify 机器人发送 /devices。
# $name: "Firefox on Linux"
device-added = 已登录：{ $name }
# $time: "9:41"
device-code-left = 剩余有效时间 { $time }
device-code-expired = 此代码已过期。
device-code-new-button = 新代码
device-code-copy-button = 复制代码
device-code-copied = 代码已复制
sign-in-title = 登录 Ownify
# Where the code comes from
sign-in-hint = 在 Telegram 中向 Ownify 机器人发送 /devices，然后选择“添加设备”，即可看到代码。
# Above the field for the code
sign-in-code = 代码
# Above the field for the name
sign-in-device = 此设备的名称
# "Firefox on Linux"
sign-in-device-name = { $browser }（{ $system }）
sign-in-button = 登录
