### 机器人和 Mini App 共用的词语。纯文本，不含标记。

retry = 重试
unknown = 未知
artist-albums = 音乐库中有 { $count } 张专辑
artist-similar = 相似艺人
album-count = { $count } 张专辑
track-count = { $count } 首歌曲
artist-count = { $count } 位艺人
stats-lyrics = 歌词：已翻译 { $translated }，已同步 { $synced }
stats-size = 占用磁盘 { $size }
weekly-title = 每周专辑
notify-lyrics = 来自 Mini App 的任务
notify-scans = 音乐库扫描

## 问题：操作被拒绝或失败的原因。id 末尾是 backend 的代码。

problem-auth_invalid = 无法确认访问权限。请从 Telegram 重新打开 Mini App；如果仍然不行，请检查服务器设置。
problem-user_not_allowed = 你没有使用 Ownify 的权限
problem-not_owner = 这属于其他用户
problem-admin_only = 只有管理员才能执行此操作
problem-invitation_invalid = 此邀请已失效，请索取新的邀请。
problem-nothing_shared = 此链接已失效：音乐可能已被删除。
problem-user_not_found = 此人已没有访问权限
problem-not_removable = 此人写在服务器的配置文件中
problem-request_not_found = 没有这个任务
problem-track_not_found = 这个任务中没有这首歌曲
problem-lyrics_not_found = 这首歌曲没有已保存的歌词
problem-lyrics_changed = 歌词在此期间已更改
problem-lyrics_busy = 正在处理这首歌的歌词
problem-invalid_line = 此文本不能作为一行歌词
problem-lyrics_edited = 这份歌词经过手动修改
problem-lyrics_not_written = 无法写入歌词文件
problem-invalid_range = 歌曲至少要保留 5 秒，并且要剪掉一部分
problem-track_changed = 歌曲在此期间已更改，请重新查看。
problem-trim_failed = 无法剪辑歌曲，文件保持原样。
problem-invalid_term = 这不能作为词汇表条目
problem-glossary_full = 该艺人的词条已达上限
problem-term_not_found = 该词条已不存在
problem-library_item_not_found = 音乐库中没有此内容
problem-artist_not_found = 没有这位艺人
problem-invalid_request = 提交的内容有误，请检查后重试
problem-invalid_setting = 不能使用这个值
problem-already_running =
    { $what ->
        [lyrics] 歌词正在处理中，请等待完成
        [audio] 响度分析正在进行中
        [request] 相同的任务正在进行中
        [scan] 音乐库正在扫描中，稍后会告诉你结果
       *[other] 已在进行中
    }
problem-wrong_state = 任务仍在进行中，请等待完成
problem-not_retryable = 只有失败的任务才能重试
problem-album_busy = 仍有任务在处理这些文件：请等待完成
problem-cleanup_running = 清理正在进行中
problem-not_registered = Ownify 还不认识这些文件。请先扫描音乐库，然后重试
problem-no_tracks = 这个任务在音乐库中没有歌曲
problem-up_to_date = 歌词已是最新
problem-translation_disabled = 此服务器已关闭翻译
problem-weekly_album_disabled = 此服务器已关闭每周专辑
problem-rate_limited = 操作过于频繁，请在 { $seconds } 秒后重试
problem-daily_limit = 今天的任务数已达上限（{ $limit }）。请明天再试。
problem-active_limit = 同时进行的任务最多 { $limit } 个。请等其中一个完成。
problem-translation_limit = 今天的翻译额度已用完。请明天再试。
problem-navidrome_unavailable = 音乐库（Navidrome）没有响应，请稍后再试。
problem-not_ready = Ownify 尚未准备好，请过一分钟再试。
problem-extension_unavailable = 该模块没有响应，请稍后再试。
problem-extension_refused = 该模块现在无法执行此操作
problem-extension_timeout = 该模块耗时过长，已停止等待。请重试。
problem-extension_failed = 该模块未能完成任务，详情见它的日志。
problem-extension_not_permitted = 该模块无权执行此操作
problem-llm_unavailable = 此服务器未设置语言模型
problem-llm_limit_reached = 语言模型今天的额度已用完，请明天再试。
problem-translation_paused = 今天的模型预算已用完，明天之前不再翻译
problem-no_answer = 没有响应
problem-database_not_writable = 无法写入数据库：请检查磁盘及其权限
problem-navidrome_no_login = 未设置登录信息：NAVIDROME_USER 和 NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome 不接受设置中的登录信息
problem-llm_no_key = 未设置密钥，因此不会翻译：LLM_API_KEY
problem-llm_key_rejected = 语言模型不接受该密钥：请检查 LLM_API_KEY
problem-llm_no_answer = 语言模型没有响应
problem-budget_without_prices = 没有价格，预算不起作用：请设置 LLM_PRICE_INPUT 和 LLM_PRICE_OUTPUT
problem-lyrics_no_answer = 所有歌词服务都没有响应
problem-disk_low = 磁盘空间即将用完
problem-backup_missing = 最近两天没有备份
problem-backup_unreadable = 无法读取最新的备份。请重新备份并检查磁盘。
problem-offsite_no_answer = 负责发送副本的服务没有响应
problem-offsite_failed = 最近一次副本发送失败。详情见服务器日志。
problem-unexpected = 出了点问题，详情见服务器日志。
problem-unknown = 操作未成功：{ $detail }

## 从音乐库删除

delete-button = 删除
cancel-button = 取消
invitation-share = 这是访问我的音乐库的链接，打开后点按“开始”。
share-button = 分享
revoke-button = 撤销
deletion-title = 从音乐库中删除？
deletion-tracks = 曲目数：{ $count }
deletion-frees = 释放 { $size }
deletion-shared = { $size } 仍被占用：另一个文件夹还在使用这些文件
deletion-unknown = Ownify 不认识其文件而保留的曲目：{ $count }
deletion-others = 另一位用户也添加过：对你们两人都会删除
deletion-final = 文件会连同歌词从磁盘中删除，且无法撤销。
deletion-done = 已删除曲目：{ $count } · 释放 { $size }
deletion-failed = 无法删除：{ $titles }
deletion-mark = 已从音乐库删除
lyrics-replace-question = 这份歌词经过手动修改。重新查找会替换它，修改将丢失。
lyrics-replace-button = 替换
lyrics-edited-left = 经手动修改，保持不变：{ $count }
storage-title = 存储
storage-free = 可用 { $free }，共 { $total }
disk-low-title = 磁盘空间不足

## 个人限额

limit-requests = 每日任务
limit-active = 同时进行的任务
limit-tokens = 每日翻译 token
limit-budget = 模型每日预算
limit-none = 不限

## What works and what is not set up; a check is named by the last word of its id

checks-title = 配置检查
checks-all-good = 一切都已配置好
checks-problems = 问题：{ $count }
# A service nobody switched on
checks-off = 已关闭
check-bot = Telegram 机器人
check-database = 数据库
check-translation = 翻译
check-lyrics = 歌词搜索
check-disk = 磁盘空间
check-backups = 备份
# Copies of the backups in the cloud or on another computer
check-offsite = 存放在别处的副本

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = 语言模型
usage-today = 今天
usage-week = 本周
usage-month = 本月
# How often the language model was asked
usage-calls = 调用：{ $count }
usage-tokens = Token：{ $count }
usage-everyone = 所有人
usage-budget = 今日预算：{ $spent } / { $budget }
usage-no-prices = 在服务器上设置 LLM_PRICE_INPUT 和 LLM_PRICE_OUTPUT 后即可看到费用。
usage-by-person = 本月按用户
usage-by-module = 本月按模块
usage-by-model = 本月按模型
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = 约 { $tokens } 个 token

## Long silence at the ends of tracks

silence-at-start = 开头静音：{ $length }
silence-at-end = 结尾静音：{ $length }
silence-trim-button = 剪掉
silence-leave-button = 保留

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = 设备
# Under the title
devices-hint = 你在 Telegram 之外登录的位置
# Instead of the list
devices-none = 你没有在 Telegram 之外登录。
# $date: "Jan 10, 2026"
device-last-used = 上次使用：{ $date }
# Shows a code that is typed on the new device
device-add-button = 添加设备
# Ends the session on a device; also on the page of the browser itself
device-end-button = 退出登录
# $name: "Firefox on Linux"
device-end-question = 要在此设备上退出登录吗：{ $name }？
# Under the code
device-code-hint = 在新设备上打开 Ownify 并输入此代码。代码只能使用一次，10 分钟内有效。请勿告诉任何人：它可以打开你的账号。
# Signing in on a device
problem-code_invalid = 代码错误、已使用或已过期。请获取新代码。
problem-too_many_devices = 设备数量已达上限。请先退出其中一台。
# HTTPS is the encrypted way to open a site
problem-insecure_address = 浏览器只能通过 HTTPS 登录。请用以 https:// 开头的地址打开 Ownify
problem-telegram_only = 此功能只能在 Telegram 中使用
problem-device_not_found = 此设备已退出登录
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = 此操作并非来自 Ownify 的页面。请刷新页面后重试。
# $name: "Firefox on Linux"
device-ended = 已退出登录：{ $name }
