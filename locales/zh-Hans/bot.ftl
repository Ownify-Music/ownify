### Telegram 机器人的消息。Telegram HTML：只用 <b>、<i> 和 <code>；
### 不属于标记的 "<"、">" 和 "&" 写作 &lt; &gt; &amp;

bot-description =
    🎵 Ownify 帮你打理自己的音乐库：带翻译的同步歌词、统一的响度，还有 Mini App 里方便好用的音乐库。

    这是私人机器人，只回应所有者允许的人。
bot-short-description = 你的音乐库：同步歌词、翻译、统一响度。

start-text =
    🎵 <b>欢迎使用 Ownify！</b>

    Ownify 帮你打理音乐库：同步歌词及其翻译、统一的响度，还有 Mini App 里方便好用的音乐库。

help-text =
    📖 <b>命令：</b>
    /start — 欢迎消息
    /help — 本帮助
    /library — 在 Mini App 中打开音乐库
    /artist <code>名字</code> — 关于艺人
    /status — 最近一个任务的状态
    /status <code>id</code> — 指定任务的状态
    /history — 你的任务；<code>/history kino</code> 可查找任务
    /queue — 所有人进行中的任务
    /retranslate <code>id</code> [force] [lang:xx] — 重新处理任务的歌词
    /lyrics <code>id</code> <code>歌曲</code> — 预览一首歌曲的歌词
    /retrylyrics <code>id</code> <code>歌曲</code> — 重新翻译一首歌曲
    /scan — 添加音乐库中的新文件夹
    /stats — 用数字看音乐库
    /coverage — 音乐库中有多少歌曲有歌词
    /cost — 语言模型的费用
    /settings — 翻译、语言和主题设置
    /devices — 已登录的浏览器和程序

    🎶 想添加音乐，把它放进音乐库文件夹，然后发送 /scan（或等待下次扫描）。

invitation-accepted = 👋 你现在可以使用了。
invitation-known = 你已经可以使用，此链接仍可给其他人。
invitation-text =
    🔗 <b>邀请</b>

    { $link }

    此链接仅供一人使用，有效期至 { $date }，之后不会再次显示。
invitation-revoked = 🔗 邀请已撤销，链接不再有效。
help-invite = 🔗 /invite — 生成可让另一个人使用的链接（你是管理员）
help-doctor = 🩺 /doctor — 哪些正常，哪些尚未配置

## 任何命令都可能给出的回复

unknown-message = 🤔 我看不懂这条消息。我能做的都在这里：/help
backend-down = 🛠 服务器暂时不可用，请稍后再试。
unexpected-error = 💥 发生意外错误，已记录到日志。
invalid-selection-alert = 选择无效
something-wrong-alert = 出了点问题
button-expired-alert = 这个按钮已失效
unknown-error = 未知错误
list-separator = { "，" }
and-more = …还有 { $count } 个

## Telegram 中的命令菜单

start-command = 欢迎消息
help-command = 帮助和命令用法
library-command = 在 Mini App 中打开音乐库
artist-command = &lt;名字&gt; — 关于艺人
status-command = [id] — 任务状态（默认为最近一个）
history-command = 列出最近的任务
queue-command = 所有人进行中的任务
scan-command = 添加音乐库中的新文件夹
stats-command = 音乐库统计
coverage-command = 音乐库中有多少歌曲有歌词
cost-command = 语言模型的费用
doctor-command = 哪些正常，哪些尚未配置
retranslate-command = &lt;id&gt; [force] [lang:代码] — 重新处理歌词
lyrics-command = &lt;id&gt; &lt;歌曲&gt; — 预览一首歌曲的歌词
retrylyrics-command = &lt;id&gt; &lt;歌曲&gt; — 重新翻译一首歌曲
settings-command = 翻译、语言、主题

## Mini App

library-menu-button = 📚 音乐库
library-open = 📚 在 Mini App 中浏览你的音乐库。点按下方按钮打开。
library-open-button = 📚 打开音乐库
library-not-configured = 🛠 Mini App 尚未配置。请在服务器的 .env 中设置 MINI_APP_URL。

## 艺人: /artist

artist-button = 🎤 关于艺人
artist-looking-up = 🎤 正在查找艺人资料……
artist-unknown = 暂时没有这位艺人的资料。
artist-open-button = 📚 在音乐库中打开
remote-open-button = 📱 打开
remote-more-button = 🧩 更多
remote-started-alert = 🧩 已开始，结果会以消息发送。
remote-settings-text = 点按某个值即可更改。
artist-usage-name = 名字

## 音乐库统计: /stats

stats-title = 📚 你的音乐库
stats-catalog-down = ⚠️ Navidrome 没有响应：暂时无法显示专辑和流派
weekly-hint = 要不要听一听？
night-title = 🌙 <b>免打扰期间</b>

clearcache-title = 🧹 服务器记住的内容
clearcache-lyrics-hint = 在网上找到的歌词。清空后，下次搜索会重新查询歌词服务。
clearcache-translations-hint = 已完成的翻译。清空后，相同的歌曲需要重新付费翻译。
clearcache-lyrics-button = 清空歌词
clearcache-translations-button = 清空翻译
clearcache-done =
    🧹 { $count ->
       *[other] 已删除 { $count } 条记录
    }

## 音乐库扫描

scan-started = 🔎 正在扫描音乐库……完成后告诉你结果。
scan-nothing-new = 📚 音乐库扫描：没有新内容。
scan-added = 📚 音乐库扫描：已添加 { $count } 个新文件夹。
scan-single-track = 单独的歌曲
scan-next = 🔎 接下来会逐一处理歌词和响度。
scan-settling = ⏳ { $count } 个文件夹仍在复制中，下次扫描时添加。
scan-finished = ✅ 音乐库扫描完成：{ $count } 个文件夹已就绪，歌词和响度均已处理。
scan-failed = ⚠️ 其中 { $count } 个失败，详见 /history。
inbox-title = 📥 导入完成
inbox-nothing-new = 📥 导入完成：没有新内容
inbox-tracks = 新曲目：{ $count }
inbox-present = 音乐库中已有：{ $count }
inbox-left = ⚠️ 未导入：{ $count }。原因见 Mini App。
inbox-stopped-cancelled = ⏹ 导入已停止。
inbox-stopped-disk-full = ⚠️ 导入中断：磁盘空间即将用完。
inbox-stopped-failed = ⚠️ 导入因出错而中断。

## 任务：/status 和 /history

status-queued = 排队中
status-queued-emoji = ⏳
status-importing = 正在入库
status-importing-emoji = 📚
status-imported = 已入库，正在处理歌词
status-imported-emoji = 📥
status-processing_lyrics = 正在处理歌词
status-processing_lyrics-emoji = 📝
status-completed = 已完成
status-completed-emoji = ✅
status-completed_partial = 已完成（部分）
status-completed_partial-emoji = ✅
status-failed = 失败
status-failed-emoji = ❌
status-cancelled = 已取消
status-cancelled-emoji = 🚫
request-status = ℹ️ 状态：{ $status }
request-status-usage = 用法：<code>/status</code> 查看最近一个任务，<code>/status &lt;任务 id&gt;</code> 查看指定任务。id 是任务卡片上的 32 位字符。
no-requests = 📭 你还没有任务。
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = 没有找到。
history-page = 第 { $page } 页，共 { $pages } 页
queue-title = ⏳ <b>所有人进行中的任务</b>
queue-empty = ✅ 目前没有进行中的任务。
queue-percent = { $percent }%
queue-own = 👤 你
queue-more = ……还有 { $count } 个

## Shared links

shared-gone = 目前不在音乐库中。
shared-request-button = ➕ 提交任务
shared-requested = ⏳ 任务已接受。
retry-button = 🔁 重试
retry-started = 🔁 正在重试……
status-delete-button = 🗑 从音乐库删除
deletion-ask-again = 这个问题已过时：请再确认一次
request-failed = ❌ 任务在 <i>{ $stage }</i> 阶段失败：{ $error }
lossy-format = ⚠️ 有损格式：{ $format }
lossy-format-unknown = ⚠️ 有损格式

## 单首歌曲的歌词结果

lyrics-status-pending = 等待中
lyrics-status-not_found = 未找到歌词
lyrics-status-translated = 已翻译
lyrics-status-translated_low_quality = 已翻译（部分）
lyrics-status-failed = 失败
lyrics-status-instrumental = 纯音乐
lyrics-status-untranslated = 未翻译

## 歌词处理

lyrics-started = 🔎 正在查找并翻译歌词：<b>{ $artist } — { $title }</b> <i>（{ $count } 首歌曲）</i>
retranslation-complete = 🔄 重新翻译已完成。
lyrics-saved = ✅ <b>{ $artist } — { $title }</b>：已保存 { $count } 首歌曲（{ $details }）
lyrics-kind-synced = 同步歌词
lyrics-kind-plain = 非同步歌词
lyrics-kind-mixed = { $synced } 首同步，{ $plain } 首非同步
lyrics-count-instrumental = { $count } 首纯音乐
lyrics-count-translated = { $count } 首已翻译
lyrics-all-translated = 已翻译
lyrics-problems = ⚠️ { $not_found } 首没有歌词，{ $failed } 首失败
lyrics-problems-partial = ⚠️ { $not_found } 首没有歌词，{ $failed } 首失败，{ $partial } 首仅部分翻译
lyrics-missing-tracks = ⚠️ 专辑缺少 { $count } 首歌曲
lyrics-untranslated = 🌐 { $count } 首未翻译，已保存原文歌词
translate-tracks-button = 🌐 翻译（{ $count } 首歌曲）
lyrics-track-retried =
    🔄 第 { $number } 首歌曲的重新翻译结果：{ $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics、/retrylyrics、/retranslate

command-usage =
    用法：{ $usage }

    示例：{ $example }
command-usage-examples =
    用法：{ $usage }

    示例：
    { $examples }
lyrics-preview =
    🎤 { $title }（{ $number }）
    状态：{ $status } · 语言：{ $language }
lyrics-unknown = 未知
lyrics-truncated = ⋯ 后文已省略
lyrics-retry-started = 🔄 正在重新翻译 <code>{ $id }</code> 的第 { $number } 首歌曲，完成后会通知你。
retranslate-started = 🔄 已开始重新翻译 <code>{ $id }</code>：{ $count } 首歌曲已加入队列（{ $skipped } 首已是最新）。完成后会通知你。
choose-language = 🌐 选择翻译语言：
retranslate-all-button = ⚡ 全部重新翻译

## /settings

settings-title = ⚙️ <b>设置</b>
settings-default-mark = <i>默认</i>
settings-translation =
    { $value ->
        [manual] 🌐 翻译：手动（“🌐 翻译”按钮）
        [off] 🌐 翻译：关闭
       *[auto] 🌐 翻译：自动
    }
settings-translation-locked = 🌐 翻译：关闭 — { $reason }
settings-language = 🗣 翻译语言：{ $language }
settings-mode =
    { $value ->
        [bilingual] 📝 歌词：原文 + 译文
       *[translated] 📝 歌词：仅译文
    }
settings-romanize =
    { $value ->
        [on] 🈁 中日韩罗马音：开启
       *[off] 🈁 中日韩罗马音：关闭
    }
settings-quiet = 🌙 免打扰时段：{ $hours }
settings-quiet-off = 关闭
settings-interface = 🌍 界面语言：{ $language }
settings-interface-follows = <i>跟随 Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Mini App 主题：浅色
        [dark] 🎨 Mini App 主题：深色
       *[system] 🎨 Mini App 主题：跟随系统
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 切换为手动翻译
       *[auto] 🌐 切换为自动翻译
    }
settings-language-button = 🗣 翻译语言
settings-mode-button = 📝 歌词
settings-messages-button = 🔔 消息
settings-romanize-button =
    { $target ->
        [on] 🈁 罗马音：开启
       *[off] 🈁 罗马音：关闭
    }
settings-interface-button = 🌍 界面
settings-interface-telegram-button = 跟随 Telegram
settings-default-button = ↩️ 默认
settings-back-button = ‹ 返回
settings-saved-alert = ✅ 已保存
settings-language-menu =
    🗣 <b>翻译语言</b>
    从下方选择，或发送 <code>/settings language xx</code>，xx 可为任意两位字母的语言代码。
settings-language-usage = 用法：<code>/settings language xx</code>，xx 为两位字母的语言代码，例如 <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>歌词</b>
    只显示译文，还是原文和译文逐行对照？
settings-mode-translated-button = 仅译文
settings-mode-bilingual-button = 原文 + 译文
settings-messages-menu =
    🔔 <b>消息</b>
    点按某类消息即可开启或关闭。提问和失败消息始终会发送。

    🌙 免打扰时段只会收到提问，且没有声音。其余内容会在早上汇总为一条消息。时间以服务器为准。
settings-interface-menu =
    🌍 <b>界面</b>
    机器人和 Mini App 的语言，以及 Mini App 的主题。
settings-interface-machine = * 机器翻译：部分语句可能不够自然
settings-theme-system-button = 📱 跟随系统
settings-theme-light-button = ☀️ 浅色
settings-theme-dark-button = 🌙 深色
server-button = 🛠 服务器
server-title =
    🛠 <b>服务器</b>
    这些设置对所有人生效。
server-translation =
    { $value ->
        [on] 🌐 翻译：开
       *[off] 🌐 翻译：关
    }
server-translation-button =
    { $target ->
        [on] 🌐 开启翻译
       *[off] 🌐 关闭翻译
    }
server-defaults-title = 在用户自行选择之前：
server-language-as-interface = 与界面相同
server-language-menu =
    🗣 <b>翻译语言</b>
    适用于尚未选择语言的人。
server-interface-menu =
    🌍 <b>界面</b>
    适用于 Telegram 语言不受 Ownify 支持的人。
server-limits-button = 🚦 限额
server-limits-menu =
    🚦 <b>限额</b>
    适用于管理员以外的所有人。
server-limit-line = { $name }：{ $value }
# Above the budget: it holds for everybody together
server-budget-note = 整个服务器：

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>音乐库的歌词</b>
coverage-synced = 同步歌词
# Lyrics without a time for the lines
coverage-plain = 非同步歌词
coverage-instrumental = 纯音乐
coverage-missing = 没有歌词
coverage-translated = 已翻译
# Above the names of the lyrics services
coverage-providers = 歌词来源
coverage-empty = 还没有可统计的曲目。

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>今天的语言模型预算已用 { $percent }%</b>：{ $spent } / { $budget }
budget-spent = 💸 <b>今天的语言模型预算已用完</b>：{ $spent } / { $budget }。明天之前新歌词保留原文。
service-degraded = 🔴 <b>{ $name }</b>：无法工作
service-recovered = 🟢 <b>{ $name }</b>：已恢复
service-was-down = 中断时间：{ $minutes } 分钟

## Long silence was found

silence-title = 长时间静音
silence-question = 要剪掉吗？音乐不会改变，但剪掉的部分无法恢复。
silence-working = 正在剪辑…
silence-trimmed = 已完成，静音减少 { $length }
silence-failed = 无法剪辑：{ $titles }
silence-left = 静音已保留，以后不再询问。

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = 在 Telegram 之外登录的设备
# Answer in a group
devices-private = 🔐 设备只在与我的私聊中显示。
# Above the code
device-code-title = 新设备的代码
# Of the server, or of the new device: "192.0.2.1"
device-address = 地址：{ $address }
# Replaces the message with the code
device-code-gone = 🔑 这里的代码已失效。获取新代码：/devices
device-signed-in = 在新设备上登录
# Signs the new device out
device-not-me-button = 不是我本人
# To an administrator. $count is at least 100
device-codes-guessed = 有人在尝试登录代码：几分钟内错误 { $count } 次。这样猜不中代码，但如果持续发生，请查看是谁在访问服务器。
