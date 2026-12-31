### شاشات Mini App. نص عادي؛ والوسم مثل <link>…</link> يحدد جزءًا
### تحوّله الشاشة إلى عنصر، ويبقى في كل ترجمة.

## الأخطاء

error-unreachable = لا يستجيب Ownify. حاول مرة أخرى.
error-session-expired = انتهت الجلسة. افتح التطبيق من Telegram من جديد.
error-unexpected = حدث خطأ ما. حاول مرة أخرى.

## علامات على الأغلفة

cover-hi-res = Hi-Res
cover-lossy = مع فقدان

## صفحة غير موجودة

not-found-title = الصفحة غير موجودة
not-found-hint = هذا الجزء من التطبيق معطّل على الخادم، أو أن الرابط قديم.
not-found-home-button = إلى الرئيسية

## التنقل

nav-home = الرئيسية
nav-library = المكتبة
nav-search = البحث
nav-queue = الانتظار
nav-settings = الإعدادات

nav-more = المزيد

nav-label = صفحات التطبيق
nav-back = رجوع

nav-queue-waiting =
    { $count ->
        [zero] لا طلبات تنتظر إجابتك
        [one] طلب واحد ينتظر إجابتك
        [two] طلبان ينتظران إجابتك
        [few] { $count } طلبات تنتظر إجابتك
        [many] { $count } طلبًا تنتظر إجابتك
       *[other] { $count } طلب تنتظر إجابتك
    }

## مستخدم في عدة أماكن

open = فتح
close = إغلاق

more-actions = إجراءات أخرى
remote-actions-button = المزيد
remote-done = تم: { $action }
load-more-button = عرض المزيد
clear-filters-button = مسح الفلاتر
select-button = تحديد
selection-count = المحدد: { $count }
names-more = و{ $count } أخرى
picker-search = بحث
picker-nothing = لا توجد نتائج مطابقة
search-clear = مسح البحث

setting-default = افتراضي
setting-reset-button = استعادة الافتراضي

step-of = { $step } من { $count } · { $name }

## حالة الطلب، على علامة صغيرة

request-status-queued = في الانتظار
request-status-importing = قيد الإضافة
request-status-imported = أُضيف
request-status-processing_lyrics = الكلمات
request-status-completed = مكتمل

request-status-completed_partial = جزئي
request-status-failed = فشل
request-status-cancelled = ملغى

## كلمات المقطع، على علامة صغيرة

lyrics-chip-translated = مترجمة
lyrics-chip-translated_low_quality = مترجمة جزئيًا

lyrics-chip-untranslated = الأصل فقط
lyrics-chip-instrumental = بلا غناء
lyrics-chip-not_found = لا كلمات
lyrics-chip-pending = قيد الانتظار
lyrics-chip-failed = فشلت

lyrics-synced = متزامنة

track-not-requested = لم يُطلب

## الكلمات: ما يمكن فعله

lyrics-translate-button =
    { $count ->
        [zero] ترجمة { $count } مقطع
        [one] ترجمة مقطع واحد
        [two] ترجمة مقطعين
        [few] ترجمة { $count } مقاطع
        [many] ترجمة { $count } مقطعًا
       *[other] ترجمة { $count } مقطع
    }
lyrics-language-title = الترجمة إلى
lyrics-retry-button = إعادة البحث عن الكلمات
lyrics-retry-hint = يعيد البحث عن الكلمات التي لم يُعثر عليها، ويترجم ما ليست له ترجمة جيدة بعد.
lyrics-replace-title = هل تريد استبدال الكلمات المصحّحة؟
lyrics-edited-chip = معدّلة
lyrics-edit-hint = اضغط على سطر لتصحيحه
lyrics-line-original = الأصل
lyrics-line-translation = الترجمة
lyrics-line-text = النص
lyrics-line-saved = حُفظ السطر
lyrics-line-conflict = تغيّرت الكلمات في هذه الأثناء. السطر الآن:
save-button = حفظ
discard-button = تجاهل
discard-title = هل تريد الإغلاق دون حفظ؟
discard-hint = سيضيع ما كتبته.
lyrics-retranslate-button = إعادة الترجمة…
lyrics-retranslate-hint = يترجم كل المقاطع من جديد، إلى أي لغة.
lyrics-run-started =
    { $count ->
        [zero] لا توجد كلمات للمعالجة
        [one] تجري معالجة كلمات مقطع واحد
        [two] تجري معالجة كلمات مقطعين
        [few] تجري معالجة كلمات { $count } مقاطع
        [many] تجري معالجة كلمات { $count } مقطعًا
       *[other] تجري معالجة كلمات { $count } مقطع
    }

## ملفات الألبوم

album-gapless = بلا فواصل بين المقاطع

album-not-continuous = بفواصل بين المقاطع

## الرئيسية

home-greeting = مرحبًا، { $name }!

stat-artists =
    { $count ->
        [zero] فنان
        [one] فنان
        [two] فنانان
        [few] فنانين
        [many] فنانًا
       *[other] فنان
    }
stat-albums =
    { $count ->
        [zero] ألبوم
        [one] ألبوم
        [two] ألبومان
        [few] ألبومات
        [many] ألبومًا
       *[other] ألبوم
    }
stat-tracks =
    { $count ->
        [zero] مقطع
        [one] مقطع
        [two] مقطعان
        [few] مقاطع
        [many] مقطعًا
       *[other] مقطع
    }
home-library-unavailable = إحصاءات المكتبة غير متاحة
home-library-unavailable-hint = لم يستجب Navidrome. ما زالت الطلبات والإعدادات تعمل.
home-in-progress = قيد التنفيذ
home-open-queue = فتح قائمة الانتظار
home-weekly-open = استمع إليه مجددًا
home-newest = أحدث الألبومات
home-all-albums = كل الألبومات

## المكتبة

library-title = المكتبة

library-views = ما الذي يُعرض
library-albums = الألبومات
library-artists = الفنانون
library-empty-title = مكتبتك فارغة
library-empty-hint = ضع الألبومات في مجلد الموسيقى على الخادم، ثم ابدأ الفحص.
scan-button = فحص المكتبة
scan-running-button = يجري الفحص…
library-scan-added =
    { $count ->
        [zero] لم يُضف أي مجلد جديد.
        [one] أُضيف مجلد جديد واحد: تليه معالجة الكلمات ومستوى الصوت.
        [two] أُضيف مجلدان جديدان: تليهما معالجة الكلمات ومستوى الصوت.
        [few] أُضيفت { $count } مجلدات جديدة: تليها معالجة الكلمات ومستوى الصوت.
        [many] أُضيف { $count } مجلدًا جديدًا: تليها معالجة الكلمات ومستوى الصوت.
       *[other] أُضيف { $count } مجلد جديد: تليها معالجة الكلمات ومستوى الصوت.
    }
library-scan-nothing-new = لا جديد في مجلد المكتبة.
library-scan-settling =
    { $count ->
        [zero] لا توجد مجلدات قيد النسخ.
        [one] ما زال مجلد واحد قيد النسخ: أعد الفحص لاحقًا.
        [two] ما زال مجلدان قيد النسخ: أعد الفحص لاحقًا.
        [few] ما زالت { $count } مجلدات قيد النسخ: أعد الفحص لاحقًا.
        [many] ما زال { $count } مجلدًا قيد النسخ: أعد الفحص لاحقًا.
       *[other] ما زال { $count } مجلد قيد النسخ: أعد الفحص لاحقًا.
    }

album-order = ترتيب الألبومات
album-order-newest = الأحدث
album-order-recent = سُمعت مؤخرًا

album-order-frequent = الأكثر سماعًا
album-order-random = عشوائي
album-order-by-name = أ–ي

genre-filter = النوع
genre-any = كل الأنواع

quality-filter = الصيغة
quality-any = كل الصيغ
quality-hires = Hi-Res
quality-lossless = بدون فقدان
quality-lossy = مع فقدان
albums-none-match = لا توجد ألبومات مطابقة
albums-none-played = لم تستمع إلى شيء بعد
albums-none-played-hint = ستظهر الألبومات هنا عندما يُبلغ المشغّل Navidrome بما تستمع إليه، بالحساب نفسه الذي يستخدمه Ownify.

artists-index = الفنانون حسب الحرف

## الفنان

artist-in-library = في مكتبتك
artist-empty = لا شيء لهذا الفنان بعد
artist-about = عن هذا الفنان
artist-genres-source = الأنواع: { $source }
artist-library-chip = في المكتبة
show-more-button = عرض المزيد
show-less-button = عرض أقل

## الألبوم

album-label = ألبوم
album-disc = القرص { $number }
album-lyrics-title = الكلمات
album-lyrics-untranslated =
    { $count ->
        [zero] لا مقاطع بكلمات أصلية فقط
        [one] مقطع واحد بكلمات أصلية فقط
        [two] مقطعان بكلمات أصلية فقط
        [few] { $count } مقاطع بكلمات أصلية فقط
        [many] { $count } مقطعًا بكلمات أصلية فقط
       *[other] { $count } مقطع بكلمات أصلية فقط
    }
album-lyrics-missing =
    { $count ->
        [zero] لا مقاطع بلا كلمات
        [one] مقطع واحد بلا كلمات
        [two] مقطعان بلا كلمات
        [few] { $count } مقاطع بلا كلمات
        [many] { $count } مقطعًا بلا كلمات
       *[other] { $count } مقطع بلا كلمات
    }
album-lyrics-complete = لا ينقص شيء هنا.
album-from-request = من طلبك
album-from-scan = عُثر عليه عند فحص المكتبة
album-open-request = فتح الطلب
delete-album-button = حذف الألبوم…
delete-track-button = حذف المقطع…

## البحث

search-field = ابحث في مكتبتك

search-field-links = فنان أو ألبوم أو أغنية أو رابط
search-button = بحث
search-send-link-button = إرسال الرابط
search-too-short = أقل عدد من الأحرف للبحث: { $min }.
search-too-long = أقصى عدد من الأحرف للبحث: { $max }.
search-in-library = في مكتبتك
search-none-in-library = لا شيء في مكتبتك.

search-kind-artist = فنان
search-kind-song = أغنية
search-empty-title = ابحث في مكتبتك
search-empty-hint = اعثر على ما لديك من فنانين وألبومات وأغانٍ.
search-link-hint = لا يمكن البحث بالروابط: اكتب اسم فنان أو ألبوم أو أغنية.

## قائمة الانتظار والسجل

queue-views = الطلبات المعروضة
queue-active = النشطة
queue-everyone = الجميع
queue-history = السجل
queue-empty-title = لا شيء قيد التنفيذ
queue-empty-hint = هنا تظهر إضافة الموسيقى ومعالجة الكلمات.
queue-everyone-empty = هنا تظهر طلبات كل من يستخدم الخادم.
queue-somebody = شخص ما
queue-recent = انتهت مؤخرًا
queue-all-history = السجل كاملًا
queue-select = اختر طلبًا
history-field = الفنان أو العنوان، بأي أبجدية

history-filter = الحالة
history-any-status = كل الحالات
history-none-match = لا توجد طلبات مطابقة
history-empty-title = لا طلبات بعد

## الطلب

request-kind-album = ألبوم
request-kind-track = مقطع
request-kind-playlist = قائمة تشغيل
request-kind-scan = فحص المكتبة
request-open-album-button = فتح في المكتبة
share-title = مشاركة
share-hint = لا يمكن فتح الرابط إلا لمن لديه حق الوصول إلى هذا الخادم.
request-retried = أُرسل الطلب مرة أخرى
request-no-tracks = ستظهر المقاطع هنا بعد إضافتها إلى المكتبة.

## صوت المقطع كما قيس

sound-loudness = مستوى الصوت
sound-track-gain = كسب المقطع
sound-album-gain = كسب الألبوم
sound-peak = الذروة

sound-padding = حشو البداية / النهاية

sound-silence = الصمت، مللي ثانية
sound-not-analyzed = لم يُقس مستوى الصوت بعد.
sound-range = نطاق شدة الصوت
sound-bit-depth = عمق البت
sound-sample-rate = معدل العينات
sound-bitrate = معدل البت
sound-bits = { $value } بت
sound-khz = { $value } كيلوهرتز
sound-kbps = { $value } كيلوبت/ث

## A track of the library

track-position = المقطع { $number }
track-position-disc = المقطع { $number } · القرص { $disc }
track-sound-title = الصوت
track-sound-analyzed = تم القياس
track-sound-pending = بانتظار القياس
track-sound-unknown = لم يُقَس
track-sound-pending-hint = يُقاس الملف بعد وصوله بوقت قصير.
track-sound-unknown-hint = لم يعثر فحص المكتبة على هذا الألبوم بعد.
track-gain-hint = يرفع المشغّل الذي يدعم ReplayGain مستوى الصوت أو يخفضه بهذا المقدار لتُسمَع كل الموسيقى بالشدة نفسها.
track-lyrics-all = عرض النص كاملاً
track-similar-title = مقاطع مشابهة
track-similar-source = استنادًا إلى بيانات ListenBrainz
track-in-library = في المكتبة
track-in-queue = في قائمة الانتظار

## الإعدادات

settings-group-messages = الإشعارات
notify-lyrics-hint = عندما يجهز ما طلبته هنا. أما الطلبات من المحادثة فيُرد عليها هناك دائمًا.
notify-scans-hint = ما وجده الفحص الدوري والصمت الطويل في المقاطع
quiet-title = ساعات الهدوء
quiet-hint = في ساعات الهدوء تصل الأسئلة فقط، ومن دون صوت. ويصل الباقي في رسالة واحدة صباحًا. التوقيت هو توقيت الخادم.
quiet-from = من
quiet-to = إلى
settings-weekly-hint = مرة في الأسبوع، رسالة صامتة عن ألبوم ربما نسيته
settings-group-interface = الواجهة
settings-interface-language = لغة الواجهة
settings-interface-language-hint = التطبيق والبوت

settings-as-in-telegram = كما في Telegram

settings-machine-translated = ترجمة آلية
settings-look = المظهر

theme-system = النظام
theme-light = فاتح
theme-dark = داكن
settings-group-lyrics = الكلمات
settings-translate = الترجمة
settings-translate-hint = يدوية: تبقى الكلمات بلغتها الأصلية حتى تضغط «ترجمة».
translate-auto = تلقائية
translate-manual = يدوية
settings-lyrics-language = لغة الكلمات
settings-lyrics-language-hint = تُترجم الكلمات إليها

glossary-title = المسرد
glossary-about = كلمات لفنان تُترجم دائمًا بالطريقة نفسها
glossary-lead = تُترجم هذه المصطلحات دائمًا بالطريقة نفسها لهذا الفنان، ويتشاركها كل من على هذا الخادم.
glossary-artist = الفنان
glossary-choose = اختيار فنان
glossary-terms = المصطلحات: { $count }
glossary-empty = لا توجد مصطلحات بعد.
glossary-empty-hint = من المفيد إضافة الأسماء والأماكن والصور المتكررة.
glossary-add-button = إضافة مصطلح
glossary-add-line = إلى المسرد
glossary-note = ملاحظة (اختيارية)
glossary-note-example = مخاطبة غير رسمية
glossary-saved = حُفظ المصطلح
glossary-affected = الأغاني المترجمة التي تحتويه: { $count }. أعد ترجمة ألبوماتها لتطبيقه.
glossary-hints-title = تُرجمت بطرق مختلفة
glossary-hints-lead = ترد هذه الأسطر في عدة أغانٍ. اضغط على أحدها لجعله مصطلحًا.
glossary-delete-title = هل تريد حذف هذا المصطلح؟
glossary-delete-hint = تبقى الترجمات التي استخدمته كما هي.

storage-area-library = المكتبة
storage-area-backups = النسخ الاحتياطية
storage-area-import = في انتظار الاستيراد
storage-area-cleanable = يمكن تحرير: { $size }
storage-scan = البحث عن موسيقى جديدة
storage-scan-every = كل { $hours } ساعة
storage-scan-manual = عند التشغيل ويدويًا
storage-clean-button = تنظيف
storage-clean-title = هل تريد تنظيف القرص؟
storage-clean-hint = تُحذف الملفات المؤقتة وبقايا الأعمال المتوقفة. تبقى موسيقى المكتبة.
storage-clean-done = تم تحرير: { $size }

server-settings-title = إعدادات الخادم
server-settings-hint = تسري هذه الإعدادات على الجميع.
server-translate-hint = عند التعطيل لا تُترجم كلمات أغاني أحد.
server-group-defaults = لمن لم يختر بنفسه
server-as-interface = مثل الواجهة
server-interface-language-hint = لمن يستخدم Telegram بلغة لا يدعمها Ownify.
server-group-limits = الحدود لكل شخص
limit-requests-hint = تُحسب قائمة التشغيل أو عملية الاستيراد طلبًا واحدًا.
limit-tokens-hint = تستهلك الأغنية نحو 2000. بعد ذلك تبقى الكلمات بلا ترجمة.
limit-as-server = مثل الجميع: { $value }

settings-group-administration = الإدارة
people-title = الأشخاص
people-hint = من يمكنه استخدام البوت وMini App
people-you-chip = أنت
people-admin = مسؤول
people-named = محدّد في إعدادات الخادم
people-use-today = اليوم: الطلبات { $requests }، رموز الترجمة { $tokens }
people-limits-button = الحدود
people-limits-title = الحدود: { $name }
people-joined = بدعوة، { $date }
people-unnamed = المستخدم { $id }
people-remove-button = إزالة
people-remove-title = إلغاء وصول { $name }؟
people-remove-hint = سيتوقف البوت وMini App عن الرد خلال دقيقة. تبقى الموسيقى والسجل.
people-removed = أُلغي الوصول: { $name }
invitations-open = دعوات سارية
invitation-until = حتى { $date }
invitation-made = أُنشئت في { $date }
invitation-made-by = من { $name }، { $date }
invitation-new-button = دعوة جديدة
invitation-title = دعوة
invitation-hint = يمكن لشخص واحد استخدام هذا الرابط حتى { $date }. لن يظهر مرة أخرى.
invitation-revoked-toast = لم يعد الرابط يعمل
link-copy-button = نسخ الرابط
link-copied = نُسخ الرابط
link-no-bot = عنوان البوت غير معروف بعد: شغّل البوت ثم افتح هذه الصفحة من جديد.

settings-lines = الأسطر
lines-translated = الترجمة فقط
lines-bilingual = الأصل + الترجمة
settings-romanized = كتابة CJK بحروف لاتينية
settings-romanized-hint = يضيف النطق بحروف لاتينية إلى الأسطر الصينية واليابانية والكورية
settings-group-about = حول التطبيق
about-version = الإصدار
about-modules = الوحدات

about-no-modules = لا يوجد
about-changes = ما الجديد
about-changes-button = سجل التغييرات

## Configuration check

checks-again-button = إعادة الفحص
checks-just-now = أُعيد الفحص الآن
server-budget-hint = للخادم كله. عند نفادها لا يُترجم شيء حتى اليوم التالي.

## Import of own files

import-title = الاستيراد
import-hint = ملفاتك من مجلد على الخادم
import-intro = يقرأ Ownify الوسوم وأسماء الملفات، ويرتب الموسيقى في المكتبة، ويضيف الكلمات والأغلفة. المجلد على الخادم:
import-open-files-button = فتح الملفات
import-originals = الملفات الأصلية
import-originals-keep = إبقاء
import-originals-move = نقل
import-originals-keep-hint = تبقى في المجلد. وقد تشغل مع المكتبة ضعف المساحة.
import-originals-move-hint = تغادر المجلد فور دخولها المكتبة. الأنسب لأرشيف كبير.
import-translate = ترجمة الكلمات
import-translate-hint = تستهلك طلبات إلى النموذج اللغوي. يمكنك أيضًا ترجمة الألبوم لاحقًا.
import-start-button = استيراد
import-check-button = الفحص أولًا
import-stop-button = إيقاف
import-checking = جارٍ فحص الملفات
import-running = جارٍ الاستيراد
import-cancelled = أُوقف الاستيراد. ما دخل المكتبة يبقى فيها.
import-disk-full = توقف الاستيراد: القرص شبه ممتلئ.
import-failed = توقف الاستيراد بسبب خطأ.
import-nothing-new = لا جديد في المجلد.
import-result-check = مجرد فحص: لم يتغير شيء
import-result-done = آخر استيراد
import-stat-new = جديدة
import-stat-present = في المكتبة
import-stat-left = لم تُستورد
import-settling = ملفات ما زالت تُنسخ: { $count }. أعد الاستيراد بعد قليل.
import-recognition-failed = لم تستجب الخدمة التي تتعرف على الأغاني من صوتها. ربما بقيت بعض الملفات بلا اسم.
import-left-title = ملفات لم تُستورد
import-albums-title = الألبومات والمقاطع
import-reason-conflict = في المكتبة ملف آخر لهذا المقطع. اختر ما تريد فعله ثم أعد الاستيراد.
import-reason-unknown = لا الوسوم ولا الاسم يدلان على الأغنية.
import-reason-unreadable = الملف تالف أو ليس موسيقى.
import-reason-not-replaced = تعذر استبدال الملف الموجود في المكتبة.
import-reason-failed = تعذر استيراد الملف.
import-decide-skip = تخطٍّ
import-decide-replace = استبدال
import-decide-both = إبقاء الاثنين

## Trimming a track, and the page of long silence

trim-title = القص
trim-hint = يمكنك إبقاء جزء من المقطع فقط، مثلًا من دون نهاية طويلة.
trim-silence-button = قص الصمت
trim-choose-button = اختيار جزء
trim-start = البداية
trim-end = النهاية
trim-keep = سيبقى: { $start } – { $end } · { $length }
trim-listen-button = استماع
trim-listen-end-button = استماع إلى النهاية
trim-stop-button = إيقاف
trim-question = هل تريد قص المقطع؟
trim-question-hint = سيُقص نهائيًا: { $length }. تتحرك الكلمات مع الموسيقى.
trim-done = تم. مدة المقطع الآن { $length }
silence-page-title = صمت طويل
silence-page-hint = مقاطع تبدأ أو تنتهي بصمت طويل. ما يُقص لا يمكن استعادته.
silence-none = لا يوجد صمت طويل
silence-trim-all-button = قص الكل
silence-all-question = هل تريد قص كل هذه المقاطع؟
silence-all-hint = سيُقص صمتها الطويل نهائيًا.
silence-all-done = المقاطع المقصوصة: { $count }
silence-all-failed = تعذّر قصها: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = غنِّ مع الأغنية
# What there is: times of every word; a copy without the voice
sing-chip-words = كلمة كلمة
sing-chip-instrumental = بلا غناء
sing-open-button = افتح الكاريوكي
sing-remove-words-button = حذف توقيت الكلمات…
sing-remove-instrumental-button = حذف النسخة الموسيقية…
sing-remove-words-question = هل تريد حذف توقيت الكلمات؟
sing-remove-instrumental-question = هل تريد حذف النسخة بلا غناء؟
sing-remove-hint = يبقى المقطع وكلماته. ويمكن إنشاء المحذوف من جديد.
sing-removed = تم الحذف
# Instead of the text on the page of singing
sing-no-times = لا يُعرف بعد متى يُغنّى كل سطر.
# Labels for screen readers
sing-play = تشغيل
sing-pause = إيقاف مؤقت
sing-position = الموضع في المقطع
# With or without the voice of the singer
sing-version = صوت المغني
sing-without-voice = بلا غناء
sing-with-voice = مع الغناء

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = هذا الجهاز
# What a device is; also its name when nothing else is known
device-kind-browser = متصفح
device-kind-program = برنامج
device-kind-android = تطبيق Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = لإضافة جهاز، أرسل /devices إلى بوت Ownify في Telegram.
# $name: "Firefox on Linux"
device-added = تم تسجيل الدخول: { $name }
# $time: "9:41"
device-code-left = الوقت المتبقي: { $time }
device-code-expired = انتهت صلاحية هذا الرمز.
device-code-new-button = رمز جديد
device-code-copy-button = نسخ الرمز
device-code-copied = تم نسخ الرمز
sign-in-title = تسجيل الدخول إلى Ownify
# Where the code comes from
sign-in-hint = أرسل /devices إلى بوت Ownify في Telegram واختر «إضافة جهاز»: سيعرض لك رمزًا.
# Above the field for the code
sign-in-code = الرمز
# Above the field for the name
sign-in-device = اسم هذا الجهاز
# "Firefox on Linux"
sign-in-device-name = { $browser } على { $system }
sign-in-button = تسجيل الدخول
