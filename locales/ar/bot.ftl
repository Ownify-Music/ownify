### رسائل بوت Telegram. تنسيق HTML في Telegram: <b> و<i> و<code> فقط؛
### وتُكتب الرموز "<" و">" و"&" خارج التنسيق هكذا: &lt; &gt; &amp;

bot-description =
    🎵 يعتني Ownify بمكتبتك الموسيقية: كلمات متزامنة مع ترجمتها، ومستوى صوت متوازن، ومكتبة سهلة التصفح في Mini App.

    هذا بوت خاص: لا يرد إلا على من سمح لهم مالكه.
bot-short-description = مكتبتك الموسيقية: كلمات متزامنة وترجمة ومستوى صوت متوازن.

start-text =
    🎵 <b>مرحبًا بك في Ownify!</b>

    يعتني Ownify بمكتبتك الموسيقية: كلمات متزامنة مع ترجمتها، ومستوى صوت متوازن، ومكتبة سهلة التصفح في Mini App.

help-text =
    📖 <b>الأوامر:</b>
    /start — رسالة الترحيب
    /help — هذه المساعدة
    /library — فتح المكتبة في Mini App
    /artist <code>الاسم</code> — معلومات عن فنان
    /status — حالة آخر طلب
    /status <code>id</code> — حالة طلب محدد
    /history — طلباتك؛ وللبحث فيها: <code>/history فيروز</code>
    /queue — ما يجري تنفيذه للجميع
    /retranslate <code>id</code> [force] [lang:xx] — إعادة معالجة كلمات طلب
    /lyrics <code>id</code> <code>track</code> — معاينة كلمات مقطع
    /retrylyrics <code>id</code> <code>track</code> — إعادة ترجمة مقطع واحد
    /scan — إضافة المجلدات الجديدة في المكتبة
    /stats — المكتبة بالأرقام
    /coverage — كم من المكتبة لديه كلمات
    /cost — تكلفة النموذج اللغوي
    /settings — إعدادات الترجمة واللغة والمظهر
    /devices — المتصفحات والبرامج التي سجّلت الدخول فيها

    🎶 لإضافة موسيقى، ضعها في مجلد المكتبة ثم أرسل /scan (أو انتظر الفحص التالي).

invitation-accepted = 👋 أصبح لديك حق الوصول الآن.
invitation-known = لديك حق الوصول بالفعل: ما زال الرابط صالحًا لشخص آخر.
invitation-text =
    🔗 <b>دعوة</b>

    { $link }

    يمكن لشخص واحد استخدام هذا الرابط حتى { $date }. لن يظهر مرة أخرى.
invitation-revoked = 🔗 أُلغيت الدعوة: لم يعد الرابط يعمل.
help-invite = 🔗 /invite — رابط يمنح شخصًا آخر حق الوصول (أنت مسؤول)
help-doctor = 🩺 /doctor — ما يعمل وما لم يُعَدّ بعد

## إجابات مشتركة بين كل الأوامر

unknown-message = 🤔 لم أفهم هذه الرسالة. إليك ما يمكنني فعله: /help
backend-down = 🛠 الخادم غير متاح. حاول مرة أخرى لاحقًا.
unexpected-error = 💥 خطأ غير متوقع. سُجّلت المشكلة.
invalid-selection-alert = اختيار غير صالح
something-wrong-alert = حدث خطأ ما
button-expired-alert = لم يعد هذا الزر يعمل
unknown-error = خطأ غير معروف
list-separator = { "، " }
and-more = …و{ $count } غيرها

## قائمة الأوامر في Telegram

start-command = رسالة الترحيب
help-command = المساعدة وطريقة كتابة الأوامر
library-command = فتح المكتبة في Mini App
artist-command = &lt;الاسم&gt; — معلومات عن فنان
status-command = [id] — حالة طلب (الأخير إن لم يُذكر id)
history-command = عرض طلباتك الأخيرة
queue-command = ما يجري تنفيذه للجميع
scan-command = إضافة المجلدات الجديدة في المكتبة
stats-command = إحصاءات المكتبة
coverage-command = كم من المكتبة لديه كلمات
cost-command = تكلفة النموذج اللغوي
doctor-command = ما يعمل وما لم يُعَدّ بعد
retranslate-command = &lt;id&gt; [force] [lang:xx] — إعادة معالجة الكلمات
lyrics-command = &lt;id&gt; &lt;track&gt; — معاينة كلمات مقطع
retrylyrics-command = &lt;id&gt; &lt;track&gt; — إعادة ترجمة مقطع واحد
settings-command = الترجمة واللغة والمظهر

## تطبيق Mini App

library-menu-button = 📚 المكتبة
library-open = 📚 مكتبتك أمام عينيك. اضغط الزر أدناه لفتح Mini App.
library-open-button = 📚 فتح المكتبة
library-not-configured = 🛠 لم يتم إعداد Mini App. حدّد قيمة MINI_APP_URL في ملف .env على الخادم.

## فنان: /artist

artist-button = 🎤 عن الفنان
artist-looking-up = 🎤 يجري البحث عن معلومات الفنان…
artist-unknown = لا معلومات عن هذا الفنان بعد.
artist-open-button = 📚 فتح في المكتبة
remote-open-button = 📱 فتح
remote-more-button = 🧩 المزيد
remote-started-alert = 🧩 بدأ العمل. ستصل النتيجة في رسالة.
remote-settings-text = اضغط على قيمة لتغييرها.
artist-usage-name = الاسم

## إحصاءات المكتبة: /stats

stats-title = 📚 مكتبتك
stats-catalog-down = ⚠️ لم يستجب Navidrome: لا ألبومات ولا أنواع في الوقت الحالي
weekly-hint = ما رأيك في الاستماع إليه؟
night-title = 🌙 <b>أثناء ساعات الهدوء</b>

clearcache-title = 🧹 ما يتذكره الخادم
clearcache-lyrics-hint = الكلمات التي عُثر عليها في الإنترنت. من دونها سيسأل البحث التالي خدمات الكلمات من جديد.
clearcache-translations-hint = الترجمات الجاهزة. من دونها ستُدفع تكلفة الأغاني نفسها مرة أخرى.
clearcache-lyrics-button = مسح الكلمات
clearcache-translations-button = مسح الترجمات
clearcache-done =
    🧹 { $count ->
        [zero] لم يُحذف أي إدخال
        [one] حُذف إدخال واحد
        [two] حُذف إدخالان
        [few] حُذفت { $count } إدخالات
        [many] حُذف { $count } إدخالًا
       *[other] حُذف { $count } إدخال
    }

## فحص المكتبة

scan-started = 🔎 يجري فحص المكتبة… سأخبرك بما أجده.
scan-nothing-new = 📚 فحص المكتبة: لا جديد.
scan-added =
    { $count ->
        [zero] 📚 فحص المكتبة: لم يُضف أي مجلد جديد.
        [one] 📚 فحص المكتبة: أُضيف مجلد جديد واحد.
        [two] 📚 فحص المكتبة: أُضيف مجلدان جديدان.
        [few] 📚 فحص المكتبة: أُضيفت { $count } مجلدات جديدة.
        [many] 📚 فحص المكتبة: أُضيف { $count } مجلدًا جديدًا.
       *[other] 📚 فحص المكتبة: أُضيف { $count } مجلد جديد.
    }
scan-single-track = مقطع منفرد
scan-next = 🔎 تلي ذلك معالجة الكلمات ومستوى الصوت لكل مجلد.
scan-settling =
    { $count ->
        [zero] ⏳ لا توجد مجلدات قيد النسخ.
        [one] ⏳ ما زال مجلد واحد قيد النسخ — سيضيفه الفحص التالي.
        [two] ⏳ ما زال مجلدان قيد النسخ — سيضيفهما الفحص التالي.
        [few] ⏳ ما زالت { $count } مجلدات قيد النسخ — سيضيفها الفحص التالي.
        [many] ⏳ ما زال { $count } مجلدًا قيد النسخ — سيضيفها الفحص التالي.
       *[other] ⏳ ما زال { $count } مجلد قيد النسخ — سيضيفها الفحص التالي.
    }
scan-finished =
    { $count ->
        [zero] ✅ انتهى فحص المكتبة: لا توجد مجلدات جاهزة.
        [one] ✅ انتهى فحص المكتبة: مجلد واحد جاهز بكلماته ومستوى صوته.
        [two] ✅ انتهى فحص المكتبة: مجلدان جاهزان بالكلمات ومستوى الصوت.
        [few] ✅ انتهى فحص المكتبة: { $count } مجلدات جاهزة بالكلمات ومستوى الصوت.
        [many] ✅ انتهى فحص المكتبة: { $count } مجلدًا جاهزًا بالكلمات ومستوى الصوت.
       *[other] ✅ انتهى فحص المكتبة: { $count } مجلد جاهز بالكلمات ومستوى الصوت.
    }
scan-failed = ⚠️ فشل منها { $count } — انظر /history.
inbox-title = 📥 انتهى الاستيراد
inbox-nothing-new = 📥 انتهى الاستيراد: لا جديد
inbox-tracks = مقاطع جديدة: { $count }
inbox-present = موجودة في المكتبة من قبل: { $count }
inbox-left = ⚠️ ملفات لم تُستورد: { $count }. الأسباب في Mini App.
inbox-stopped-cancelled = ⏹ أُوقف الاستيراد.
inbox-stopped-disk-full = ⚠️ توقف الاستيراد: القرص شبه ممتلئ.
inbox-stopped-failed = ⚠️ توقف الاستيراد بسبب خطأ.

## الطلبات: /status و/history

status-queued = في قائمة الانتظار
status-queued-emoji = ⏳
status-importing = قيد الإضافة إلى المكتبة
status-importing-emoji = 📚
status-imported = أُضيف إلى المكتبة، وتجري معالجة الكلمات
status-imported-emoji = 📥
status-processing_lyrics = تجري معالجة الكلمات
status-processing_lyrics-emoji = 📝
status-completed = مكتمل
status-completed-emoji = ✅
status-completed_partial = مكتمل جزئيًا
status-completed_partial-emoji = ✅
status-failed = فشل
status-failed-emoji = ❌
status-cancelled = ملغى
status-cancelled-emoji = 🚫
request-status = ℹ️ الحالة: { $status }
request-status-usage = طريقة الاستخدام: <code>/status</code> لآخر طلب، أو <code>/status &lt;request id&gt;</code> لطلب محدد، بالمعرّف المكوّن من 32 رمزًا والمذكور في بطاقة الطلب.
no-requests = 📭 ليست لديك طلبات بعد.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = لم يُعثر على شيء.
history-page = صفحة { $page } من { $pages }
queue-title = ⏳ <b>قيد التنفيذ للجميع</b>
queue-empty = ✅ لا شيء قيد التنفيذ الآن.
queue-percent = { $percent }%
queue-own = 👤 أنت
queue-more = … و{ $count } غيرها

## Shared links

shared-gone = ليس في المكتبة الآن.
shared-request-button = ➕ طلب
shared-requested = ⏳ تم قبول الطلب.
retry-button = 🔁 إعادة المحاولة
retry-started = 🔁 أحاول مرة أخرى…
status-delete-button = 🗑 حذف من المكتبة
deletion-ask-again = هذا السؤال قديم: راجعه مرة أخرى
request-failed = ❌ فشل الطلب في مرحلة <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ صيغة مع فقدان: { $format }
lossy-format-unknown = ⚠️ صيغة مع فقدان

## كلمات مقطع واحد: ما الذي آلت إليه

lyrics-status-pending = قيد الانتظار
lyrics-status-not_found = لم يُعثر على كلمات
lyrics-status-translated = مترجمة
lyrics-status-translated_low_quality = مترجمة جزئيًا
lyrics-status-failed = فشلت المعالجة
lyrics-status-instrumental = موسيقى بلا غناء
lyrics-status-untranslated = غير مترجمة

## معالجة الكلمات

lyrics-started =
    { $count ->
        [zero] 🔎 يجري البحث عن الكلمات وترجمتها: <b>{ $artist } — { $title }</b>
        [one] 🔎 يجري البحث عن الكلمات وترجمتها: <b>{ $artist } — { $title }</b> <i>(مقطع واحد)</i>
        [two] 🔎 يجري البحث عن الكلمات وترجمتها: <b>{ $artist } — { $title }</b> <i>(مقطعان)</i>
        [few] 🔎 يجري البحث عن الكلمات وترجمتها: <b>{ $artist } — { $title }</b> <i>({ $count } مقاطع)</i>
        [many] 🔎 يجري البحث عن الكلمات وترجمتها: <b>{ $artist } — { $title }</b> <i>({ $count } مقطعًا)</i>
       *[other] 🔎 يجري البحث عن الكلمات وترجمتها: <b>{ $artist } — { $title }</b> <i>({ $count } مقطع)</i>
    }
retranslation-complete = 🔄 اكتملت إعادة الترجمة.
lyrics-saved =
    { $count ->
        [zero] ✅ <b>{ $artist } — { $title }</b>: لم تُحفظ أي مقاطع ({ $details })
        [one] ✅ <b>{ $artist } — { $title }</b>: حُفظ مقطع واحد ({ $details })
        [two] ✅ <b>{ $artist } — { $title }</b>: حُفظ مقطعان ({ $details })
        [few] ✅ <b>{ $artist } — { $title }</b>: حُفظت { $count } مقاطع ({ $details })
        [many] ✅ <b>{ $artist } — { $title }</b>: حُفظ { $count } مقطعًا ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: حُفظ { $count } مقطع ({ $details })
    }
lyrics-kind-synced = كلمات متزامنة
lyrics-kind-plain = كلمات غير متزامنة
lyrics-kind-mixed = متزامنة: { $synced }، غير متزامنة: { $plain }
lyrics-count-instrumental = بلا غناء: { $count }
lyrics-count-translated = مترجمة: { $count }
lyrics-all-translated = مع الترجمة
lyrics-problems = ⚠️ بلا كلمات: { $not_found }، فشلت: { $failed }
lyrics-problems-partial = ⚠️ بلا كلمات: { $not_found }، فشلت: { $failed }، مترجمة جزئيًا: { $partial }
lyrics-missing-tracks =
    { $count ->
        [zero] ⚠️ لا ينقص الألبوم أي مقطع
        [one] ⚠️ ينقص الألبوم مقطع واحد
        [two] ⚠️ ينقص الألبوم مقطعان
        [few] ⚠️ ينقص الألبوم { $count } مقاطع
        [many] ⚠️ ينقص الألبوم { $count } مقطعًا
       *[other] ⚠️ ينقص الألبوم { $count } مقطع
    }
lyrics-untranslated = 🌐 بلا ترجمة: { $count } — حُفظت الكلمات الأصلية
translate-tracks-button =
    { $count ->
        [zero] 🌐 ترجمة ({ $count } مقطع)
        [one] 🌐 ترجمة (مقطع واحد)
        [two] 🌐 ترجمة (مقطعان)
        [few] 🌐 ترجمة ({ $count } مقاطع)
        [many] 🌐 ترجمة ({ $count } مقطعًا)
       *[other] 🌐 ترجمة ({ $count } مقطع)
    }
lyrics-track-retried =
    🔄 أُعيدت معالجة المقطع { $number }: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics و/retrylyrics و/retranslate

command-usage =
    طريقة الاستخدام: { $usage }

    مثال: { $example }
command-usage-examples =
    طريقة الاستخدام: { $usage }

    أمثلة:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    الحالة: { $status } · اللغة: { $language }
lyrics-unknown = غير معروفة
lyrics-truncated = ⋯ اختُصر النص
lyrics-retry-started = 🔄 تجري إعادة ترجمة المقطع { $number } من <code>{ $id }</code>. سأخبرك عند الانتهاء.
retranslate-started =
    { $count ->
        [zero] 🔄 بدأت إعادة ترجمة <code>{ $id }</code>: لا مقاطع في قائمة الانتظار (المحدّثة بالفعل: { $skipped }). سأخبرك عند الانتهاء.
        [one] 🔄 بدأت إعادة ترجمة <code>{ $id }</code>: مقطع واحد في قائمة الانتظار (المحدّثة بالفعل: { $skipped }). سأخبرك عند الانتهاء.
        [two] 🔄 بدأت إعادة ترجمة <code>{ $id }</code>: مقطعان في قائمة الانتظار (المحدّثة بالفعل: { $skipped }). سأخبرك عند الانتهاء.
        [few] 🔄 بدأت إعادة ترجمة <code>{ $id }</code>: { $count } مقاطع في قائمة الانتظار (المحدّثة بالفعل: { $skipped }). سأخبرك عند الانتهاء.
        [many] 🔄 بدأت إعادة ترجمة <code>{ $id }</code>: { $count } مقطعًا في قائمة الانتظار (المحدّثة بالفعل: { $skipped }). سأخبرك عند الانتهاء.
       *[other] 🔄 بدأت إعادة ترجمة <code>{ $id }</code>: { $count } مقطع في قائمة الانتظار (المحدّثة بالفعل: { $skipped }). سأخبرك عند الانتهاء.
    }
choose-language = 🌐 اختر لغة الترجمة:
retranslate-all-button = ⚡ إعادة ترجمة الكل

## /settings

settings-title = ⚙️ <b>الإعدادات</b>
settings-default-mark = <i>افتراضي</i>
settings-translation =
    { $value ->
        [manual] 🌐 الترجمة: يدوية (زر «🌐 ترجمة»)
        [off] 🌐 الترجمة: معطّلة
       *[auto] 🌐 الترجمة: تلقائية
    }
settings-translation-locked = 🌐 الترجمة: معطّلة — { $reason }
settings-language = 🗣 اللغة: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 الكلمات: الأصل + الترجمة
       *[translated] 📝 الكلمات: الترجمة فقط
    }
settings-romanize =
    { $value ->
        [on] 🈁 كتابة CJK بحروف لاتينية: مفعّلة
       *[off] 🈁 كتابة CJK بحروف لاتينية: معطّلة
    }
settings-quiet = 🌙 ساعات الهدوء: { $hours }
settings-quiet-off = متوقفة
settings-interface = 🌍 الواجهة: { $language }
settings-interface-follows = <i>كما في Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 مظهر Mini App: فاتح
        [dark] 🎨 مظهر Mini App: داكن
       *[system] 🎨 مظهر Mini App: حسب الجهاز
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 التبديل إلى ترجمة يدوية
       *[auto] 🌐 التبديل إلى ترجمة تلقائية
    }
settings-language-button = 🗣 اللغة
settings-mode-button = 📝 الكلمات
settings-messages-button = 🔔 الرسائل
settings-romanize-button =
    { $target ->
        [on] 🈁 تفعيل الحروف اللاتينية
       *[off] 🈁 تعطيل الحروف اللاتينية
    }
settings-interface-button = 🌍 الواجهة
settings-interface-telegram-button = كما في Telegram
settings-default-button = ↩️ الافتراضي
settings-back-button = ‹ رجوع
settings-saved-alert = ✅ تم الحفظ
settings-language-menu =
    🗣 <b>لغة الترجمة</b>
    اختر لغة أدناه، أو أرسل <code>/settings language xx</code> مع أي رمز لغة من حرفين.
settings-language-usage = طريقة الاستخدام: <code>/settings language xx</code> مع رمز لغة من حرفين، مثل <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>الكلمات</b>
    الترجمة فقط، أم السطر الأصلي مع ترجمته؟
settings-mode-translated-button = الترجمة فقط
settings-mode-bilingual-button = الأصل + الترجمة
settings-messages-menu =
    🔔 <b>الرسائل</b>
    اضغط على نوع لتشغيله أو إيقافه. الأسئلة ورسائل الفشل تصل دائمًا.

    🌙 في ساعات الهدوء تصل الأسئلة فقط، ومن دون صوت. ويصل الباقي في رسالة واحدة صباحًا. التوقيت هو توقيت الخادم.
settings-interface-menu =
    🌍 <b>الواجهة</b>
    لغة البوت وMini App، ومظهر Mini App.
settings-interface-machine = * ترجمة آلية: قد تبدو بعض العبارات غريبة
settings-theme-system-button = 📱 حسب الجهاز
settings-theme-light-button = ☀️ فاتح
settings-theme-dark-button = 🌙 داكن
server-button = 🛠 الخادم
server-title =
    🛠 <b>الخادم</b>
    تسري هذه الإعدادات على الجميع.
server-translation =
    { $value ->
        [on] 🌐 الترجمة: مفعّلة
       *[off] 🌐 الترجمة: معطّلة
    }
server-translation-button =
    { $target ->
        [on] 🌐 تفعيل الترجمة
       *[off] 🌐 تعطيل الترجمة
    }
server-defaults-title = إلى أن يختار الشخص بنفسه:
server-language-as-interface = مثل الواجهة
server-language-menu =
    🗣 <b>لغة الترجمة</b>
    لمن لم يختر لغة.
server-interface-menu =
    🌍 <b>الواجهة</b>
    لمن يستخدم Telegram بلغة لا يدعمها Ownify.
server-limits-button = 🚦 الحدود
server-limits-menu =
    🚦 <b>الحدود</b>
    للجميع ما عدا المسؤولين.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = للخادم كله:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>كلمات المكتبة</b>
coverage-synced = متزامنة
# Lyrics without a time for the lines
coverage-plain = غير متزامنة
coverage-instrumental = موسيقى بلا غناء
coverage-missing = بلا كلمات
coverage-translated = مترجمة
# Above the names of the lyrics services
coverage-providers = مصدرها
coverage-empty = لا توجد مقاطع لإحصائها بعد.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>أُنفق { $percent }% من ميزانية النموذج اللغوي لهذا اليوم</b>: { $spent } من { $budget }
budget-spent = 💸 <b>نفدت ميزانية النموذج اللغوي لهذا اليوم</b>: { $spent } من { $budget }. تبقى الكلمات الجديدة بلغتها الأصلية حتى الغد.
service-degraded = 🔴 <b>{ $name }</b>: لا يعمل
service-recovered = 🟢 <b>{ $name }</b>: عاد إلى العمل
service-was-down = مدة التوقف: { $minutes } دقيقة

## Long silence was found

silence-title = صمت طويل
silence-question = هل تريد قصّه؟ لن تتغير الموسيقى، لكن ما يُقص لا يمكن استعادته.
silence-working = جارٍ القص…
silence-trimmed = تم. الصمت المحذوف: { $length }
silence-failed = تعذّر القص: { $titles }
silence-left = سيبقى الصمت، ولن يتكرر هذا السؤال.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = أجهزتك المسجّلة خارج Telegram
# Answer in a group
devices-private = 🔐 لا تظهر الأجهزة إلا في محادثة خاصة معي.
# Above the code
device-code-title = رمز لجهاز جديد
# Of the server, or of the new device: "192.0.2.1"
device-address = العنوان: { $address }
# Replaces the message with the code
device-code-gone = 🔑 لم يعد الرمز الذي كان هنا صالحًا. رمز جديد: /devices
device-signed-in = تسجيل دخول من جهاز جديد
# Signs the new device out
device-not-me-button = لم يكن هذا أنا
# To an administrator. $count is at least 100
device-codes-guessed = يحاول أحدهم تجربة رموز الدخول: { $count } محاولة خاطئة خلال دقائق. لا يمكن تخمين الرمز هكذا، لكن إن استمر ذلك فتحقق ممّن يتصل بخادمك.
