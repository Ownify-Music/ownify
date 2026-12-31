### كلمات يعرضها البوت وMini App معًا. نص عادي بلا تنسيق.

retry = إعادة المحاولة
unknown = غير معروف
artist-albums =
    { $count ->
        [zero] لا ألبومات في المكتبة
        [one] ألبوم واحد في المكتبة
        [two] ألبومان في المكتبة
        [few] { $count } ألبومات في المكتبة
        [many] { $count } ألبومًا في المكتبة
       *[other] { $count } ألبوم في المكتبة
    }
artist-similar = فنانون مشابهون
album-count =
    { $count ->
        [zero] لا ألبومات
        [one] ألبوم واحد
        [two] ألبومان
        [few] { $count } ألبومات
        [many] { $count } ألبومًا
       *[other] { $count } ألبوم
    }
track-count =
    { $count ->
        [zero] لا مقاطع
        [one] مقطع واحد
        [two] مقطعان
        [few] { $count } مقاطع
        [many] { $count } مقطعًا
       *[other] { $count } مقطع
    }
artist-count =
    { $count ->
        [zero] لا فنانين
        [one] فنان واحد
        [two] فنانان
        [few] { $count } فنانين
        [many] { $count } فنانًا
       *[other] { $count } فنان
    }
stats-lyrics = الكلمات: { $translated } مترجمة، { $synced } متزامنة
stats-size = { $size } على القرص
weekly-title = ألبوم الأسبوع
notify-lyrics = الطلبات من Mini App
notify-scans = فحص المكتبة

## المشكلات: سبب الرفض أو الفشل. نهاية المعرّف هي رمز الخادم.

problem-auth_invalid = لم يتم تأكيد الوصول. افتح Mini App من Telegram مرة أخرى، وإن لم ينجح ذلك فتحقق من إعدادات الخادم.
problem-user_not_allowed = ليس لديك إذن لاستخدام Ownify
problem-not_owner = هذا يخص مستخدمًا آخر
problem-admin_only = لا يمكن إلا لمسؤول فعل ذلك
problem-invitation_invalid = لم تعد هذه الدعوة صالحة. اطلب دعوة جديدة.
problem-nothing_shared = هذا الرابط لا يؤدي إلى شيء: ربما حُذفت الموسيقى.
problem-user_not_found = لم يعد لهذا الشخص حق الوصول
problem-not_removable = هذا الشخص مذكور في ملف إعدادات الخادم
problem-request_not_found = لا يوجد طلب كهذا
problem-track_not_found = لا يوجد مقطع كهذا في هذا الطلب
problem-lyrics_not_found = لا توجد كلمات محفوظة لهذا المقطع
problem-lyrics_changed = تغيّرت الكلمات في هذه الأثناء
problem-lyrics_busy = يجري العمل على كلمات هذا المقطع
problem-invalid_line = لا يمكن أن يكون هذا النص سطرًا من الكلمات
problem-lyrics_edited = صُحّحت هذه الكلمات يدويًا
problem-lyrics_not_written = تعذّرت كتابة ملف الكلمات
problem-invalid_range = يجب أن تبقى 5 ثوانٍ على الأقل من المقطع، وأن يُقص شيء منه
problem-track_changed = تغيّر المقطع في هذه الأثناء. ألقِ نظرة أخرى عليه.
problem-trim_failed = تعذّر قص المقطع. بقي ملفه كما كان.
problem-invalid_term = لا يمكن أن يكون هذا مصطلحًا في المسرد
problem-glossary_full = بلغ هذا الفنان الحد الأقصى من المصطلحات
problem-term_not_found = لم يعد هذا المصطلح موجودًا
problem-library_item_not_found = هذا غير موجود في المكتبة
problem-artist_not_found = لا يوجد فنان بهذا الاسم
problem-invalid_request = هناك خطأ ما في الطلب: تحقق منه وحاول مرة أخرى
problem-invalid_setting = هذه القيمة غير مسموح بها
problem-already_running =
    { $what ->
        [lyrics] تجري معالجة الكلمات بالفعل: انتظر حتى تنتهي
        [audio] يجري تحليل مستوى الصوت بالفعل
        [request] الطلب نفسه قيد التنفيذ بالفعل
        [scan] يجري فحص المكتبة بالفعل: ستصلك النتيجة قريبًا
       *[other] هذه العملية جارية بالفعل
    }
problem-wrong_state = ما زال الطلب قيد التنفيذ: انتظر حتى ينتهي
problem-not_retryable = لا يمكن إعادة سوى الطلبات التي فشلت
problem-album_busy = ما زال أحد الطلبات يعمل على هذه الملفات: انتظر حتى ينتهي
problem-cleanup_running = التنظيف جارٍ بالفعل
problem-not_registered = لا يعرف Ownify هذه الملفات بعد. افحص المكتبة ثم حاول مرة أخرى
problem-no_tracks = لا توجد في المكتبة مقاطع لهذا الطلب
problem-up_to_date = الكلمات محدّثة بالفعل
problem-translation_disabled = الترجمة معطّلة على هذا الخادم
problem-weekly_album_disabled = ألبوم الأسبوع معطّل على هذا الخادم
problem-rate_limited =
    { $seconds ->
        [zero] طلبات كثيرة جدًا: حاول مرة أخرى بعد { $seconds } ثانية
        [one] طلبات كثيرة جدًا: حاول مرة أخرى بعد ثانية واحدة
        [two] طلبات كثيرة جدًا: حاول مرة أخرى بعد ثانيتين
        [few] طلبات كثيرة جدًا: حاول مرة أخرى بعد { $seconds } ثوانٍ
        [many] طلبات كثيرة جدًا: حاول مرة أخرى بعد { $seconds } ثانية
       *[other] طلبات كثيرة جدًا: حاول مرة أخرى بعد { $seconds } ثانية
    }
problem-daily_limit = بلغت حد الطلبات اليومي: { $limit }. حاول غدًا.
problem-active_limit = الحد الأقصى للطلبات الجارية معًا: { $limit }. انتظر حتى ينتهي أحدها.
problem-translation_limit = بلغت حد الترجمة لهذا اليوم. حاول غدًا.
problem-navidrome_unavailable = مكتبة الموسيقى (Navidrome) لا تستجيب. حاول مرة أخرى لاحقًا.
problem-not_ready = لم يصبح Ownify جاهزًا بعد. حاول مرة أخرى بعد دقيقة.
problem-extension_unavailable = هذه الوحدة لا تستجيب. حاول مرة أخرى لاحقًا.
problem-extension_refused = لا يمكن للوحدة تنفيذ ذلك الآن
problem-extension_timeout = استغرقت الوحدة وقتًا طويلًا فتوقف الانتظار. حاول مرة أخرى.
problem-extension_failed = لم تتمكن الوحدة من إكمال المهمة. التفاصيل في سجلها.
problem-extension_not_permitted = غير مسموح للوحدة بتنفيذ ذلك
problem-llm_unavailable = لم يُضبط نموذج لغوي على هذا الخادم
problem-llm_limit_reached = نفد الحد اليومي للنموذج اللغوي. حاول مرة أخرى غدًا.
problem-translation_paused = نفدت ميزانية النموذج لهذا اليوم: لن يُترجم شيء حتى الغد
problem-no_answer = لا يستجيب
problem-database_not_writable = تعذّرت الكتابة في قاعدة البيانات: تحقق من القرص وأذوناته
problem-navidrome_no_login = لم تُضبط بيانات الدخول: NAVIDROME_USER و NAVIDROME_PASSWORD
problem-navidrome_login_rejected = لا يقبل Navidrome بيانات الدخول الموجودة في الإعدادات
problem-llm_no_key = لم يُضبط المفتاح، لذلك لا يُترجم شيء: LLM_API_KEY
problem-llm_key_rejected = لا يقبل النموذج اللغوي المفتاح: تحقق من LLM_API_KEY
problem-llm_no_answer = النموذج اللغوي لا يستجيب
problem-budget_without_prices = لا تعمل الميزانية بلا أسعار: اضبط LLM_PRICE_INPUT و LLM_PRICE_OUTPUT
problem-lyrics_no_answer = لا تستجيب أي من خدمات الكلمات
problem-disk_low = القرص يوشك أن يمتلئ
problem-backup_missing = لا توجد نسخة احتياطية من آخر يومين
problem-backup_unreadable = تعذّرت قراءة أحدث نسخة احتياطية. أنشئ نسخة جديدة وتحقق من القرص.
problem-offsite_no_answer = الخدمة التي ترسل النسخ لا تستجيب
problem-offsite_failed = تعذّر إرسال آخر نسخة. التفاصيل في سجل الخادم.
problem-unexpected = حدث خطأ ما. التفاصيل في سجل الخادم.
problem-unknown = لم تنجح العملية: { $detail }

## الحذف من المكتبة

delete-button = حذف
cancel-button = إلغاء
invitation-share = إليك الوصول إلى مكتبتي الموسيقية. افتح الرابط واضغط على «ابدأ».
share-button = مشاركة
revoke-button = إلغاء الدعوة
deletion-title = الحذف من المكتبة؟
deletion-tracks = المقاطع: { $count }
deletion-frees = تُحرَّر مساحة { $size }
deletion-shared = ستبقى { $size } مشغولة: الملفات نفسها مستخدمة في مجلد آخر
deletion-unknown = مقاطع ستبقى لأن Ownify لا يعرف ملفاتها: { $count }
deletion-others = طلب هذا مستخدم آخر أيضًا: سيُحذف لدى كليكما
deletion-final = تُحذف الملفات من القرص مع كلماتها. لا يمكن التراجع عن ذلك.
deletion-done = المقاطع المحذوفة: { $count } · المساحة المحرّرة { $size }
deletion-failed = تعذّر حذف: { $titles }
deletion-mark = حُذف من المكتبة
lyrics-replace-question = صُحّحت هذه الكلمات يدويًا. سيستبدلها بحث جديد وتضيع التصحيحات.
lyrics-replace-button = استبدال
lyrics-edited-left = مصحّحة يدويًا وتُركت كما هي: { $count }
storage-title = التخزين
storage-free = المتاح { $free } من { $total }
disk-low-title = مساحة القرص توشك على النفاد

## حدود الشخص

limit-requests = الطلبات في اليوم
limit-active = الطلبات في آن واحد
limit-tokens = رموز الترجمة في اليوم
limit-budget = ميزانية النموذج اليومية
limit-none = بلا حد

## What works and what is not set up; a check is named by the last word of its id

checks-title = فحص الإعدادات
checks-all-good = كل شيء مُعَدّ
checks-problems = المشكلات: { $count }
# A service nobody switched on
checks-off = متوقف
check-bot = بوت تيليجرام
check-database = قاعدة البيانات
check-translation = الترجمة
check-lyrics = البحث عن الكلمات
check-disk = مساحة القرص
check-backups = النسخ الاحتياطية
# Copies of the backups in the cloud or on another computer
check-offsite = نسخ خارج هذا الحاسوب

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = النموذج اللغوي
usage-today = اليوم
usage-week = هذا الأسبوع
usage-month = هذا الشهر
# How often the language model was asked
usage-calls = الاستدعاءات: { $count }
usage-tokens = الرموز: { $count }
usage-everyone = الجميع
usage-budget = ميزانية اليوم: { $spent } من { $budget }
usage-no-prices = تظهر التكلفة بعد ضبط LLM_PRICE_INPUT و LLM_PRICE_OUTPUT على الخادم.
usage-by-person = حسب الشخص هذا الشهر
usage-by-module = حسب الوحدة هذا الشهر
usage-by-model = حسب النموذج هذا الشهر
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = نحو { $tokens } رمز

## Long silence at the ends of tracks

silence-at-start = صمت في البداية: { $length }
silence-at-end = صمت في النهاية: { $length }
silence-trim-button = قص
silence-leave-button = إبقاء

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = الأجهزة
# Under the title
devices-hint = الأماكن التي سجّلت الدخول فيها خارج Telegram
# Instead of the list
devices-none = لم تسجّل الدخول في أي مكان خارج Telegram.
# $date: "Jan 10, 2026"
device-last-used = آخر استخدام: { $date }
# Shows a code that is typed on the new device
device-add-button = إضافة جهاز
# Ends the session on a device; also on the page of the browser itself
device-end-button = تسجيل الخروج
# $name: "Firefox on Linux"
device-end-question = هل تريد تسجيل الخروج من هذا الجهاز: { $name }؟
# Under the code
device-code-hint = افتح Ownify على الجهاز الجديد واكتب هذا الرمز هناك. يعمل مرة واحدة خلال 10 دقائق. لا تعطه لأحد: فهو يفتح حسابك.
# Signing in on a device
problem-code_invalid = هذا الرمز خاطئ أو مستخدم أو منتهي الصلاحية. اطلب رمزًا جديدًا.
problem-too_many_devices = بلغت الحد الأقصى من الأجهزة. سجّل الخروج من أحدها أولًا.
# HTTPS is the encrypted way to open a site
problem-insecure_address = لا يمكن تسجيل الدخول في المتصفح إلا عبر HTTPS. افتح Ownify بعنوانه الذي يبدأ بـ https://
problem-telegram_only = يعمل هذا في Telegram فقط
problem-device_not_found = تم تسجيل الخروج من هذا الجهاز بالفعل
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = لم يأتِ هذا من صفحة تابعة لـ Ownify. أعد تحميل الصفحة وحاول مرة أخرى.
# $name: "Firefox on Linux"
device-ended = تم تسجيل الخروج: { $name }
