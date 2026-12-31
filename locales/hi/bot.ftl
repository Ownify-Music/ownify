### Telegram बॉट के मैसेज। Telegram HTML: सिर्फ़ <b>, <i> और <code>;
### मार्कअप के बाहर "<", ">" और "&" को &lt; &gt; &amp; लिखा जाता है

bot-description =
    🎵 Ownify आपकी अपनी म्यूज़िक लाइब्रेरी का ख़याल रखता है: अनुवाद के साथ सिंक किए हुए लिरिक्स, एक जैसा आवाज़ का स्तर और Mini App में आसान लाइब्रेरी।

    यह निजी बॉट है: सिर्फ़ उन्हीं को जवाब देता है जिन्हें इसके मालिक ने अनुमति दी है।
bot-short-description = आपकी म्यूज़िक लाइब्रेरी: सिंक किए हुए लिरिक्स, अनुवाद, एक जैसा आवाज़ का स्तर।

start-text =
    🎵 <b>Ownify में आपका स्वागत है!</b>

    Ownify आपकी म्यूज़िक लाइब्रेरी का ख़याल रखता है: सिंक किए हुए लिरिक्स और उनका अनुवाद, एक जैसा आवाज़ का स्तर और Mini App में आसान लाइब्रेरी।

help-text =
    📖 <b>कमांड:</b>
    /start — स्वागत मैसेज
    /help — यह मदद
    /library — Mini App में लाइब्रेरी खोलें
    /artist <code>नाम</code> — कलाकार के बारे में
    /status — आपके सबसे नए अनुरोध की स्थिति
    /status <code>id</code> — किसी ख़ास अनुरोध की स्थिति
    /history — आपके अनुरोध; <code>/history लता</code> से खोजें
    /queue — सबके चल रहे अनुरोध
    /retranslate <code>id</code> [force] [lang:xx] — अनुरोध के लिरिक्स पर दोबारा काम करें
    /lyrics <code>id</code> <code>ट्रैक</code> — ट्रैक के लिरिक्स देखें
    /retrylyrics <code>id</code> <code>ट्रैक</code> — एक ट्रैक का दोबारा अनुवाद करें
    /scan — लाइब्रेरी के नए फ़ोल्डर जोड़ें
    /stats — आँकड़ों में लाइब्रेरी
    /coverage — लाइब्रेरी के कितने हिस्से के लिरिक्स हैं
    /cost — भाषा मॉडल का ख़र्च
    /settings — अनुवाद, भाषा और थीम की सेटिंग
    /devices — जिन ब्राउज़र और प्रोग्राम में आपने साइन इन किया है

    🎶 संगीत जोड़ने के लिए उसे लाइब्रेरी फ़ोल्डर में रखें, फिर /scan भेजें (या अगले स्कैन का इंतज़ार करें)।

invitation-accepted = 👋 अब आपके पास एक्सेस है।
invitation-known = आपके पास पहले से एक्सेस है: लिंक अब भी किसी और के काम आ सकता है।
invitation-text =
    🔗 <b>आमंत्रण</b>

    { $link }

    इस लिंक को { $date } तक एक व्यक्ति इस्तेमाल कर सकता है। यह दोबारा नहीं दिखेगा।
invitation-revoked = 🔗 आमंत्रण वापस लिया गया: लिंक अब काम नहीं करता।
help-invite = 🔗 /invite — एक और व्यक्ति को एक्सेस देने वाला लिंक (आप एडमिन हैं)
help-doctor = 🩺 /doctor — क्या चल रहा है और क्या सेट नहीं है

## किसी भी कमांड के जवाब

unknown-message = 🤔 यह मैसेज समझ नहीं आया। मैं क्या-क्या कर सकता हूँ, यहाँ देखें: /help
backend-down = 🛠 सर्वर उपलब्ध नहीं है। बाद में फिर कोशिश करें।
unexpected-error = 💥 अनपेक्षित गड़बड़ी। इसे लॉग में दर्ज कर लिया गया है।
invalid-selection-alert = यह विकल्प मान्य नहीं है
something-wrong-alert = कुछ गड़बड़ हो गई
button-expired-alert = यह बटन अब काम नहीं करता
unknown-error = अज्ञात गड़बड़ी
list-separator = { ", " }
and-more = …और { $count } अन्य

## Telegram में कमांड का मेन्यू

start-command = स्वागत मैसेज
help-command = मदद और कमांड लिखने का तरीका
library-command = Mini App में लाइब्रेरी खोलें
artist-command = &lt;नाम&gt; — कलाकार के बारे में
status-command = [id] — अनुरोध की स्थिति (id के बिना: सबसे नया)
history-command = हाल के अनुरोध देखें
queue-command = सबके चल रहे अनुरोध
scan-command = लाइब्रेरी के नए फ़ोल्डर जोड़ें
stats-command = लाइब्रेरी के आँकड़े
coverage-command = लाइब्रेरी के कितने हिस्से के लिरिक्स हैं
cost-command = भाषा मॉडल का ख़र्च
doctor-command = क्या चल रहा है और क्या सेट नहीं है
retranslate-command = &lt;id&gt; [force] [lang:कोड] — लिरिक्स पर दोबारा काम करें
lyrics-command = &lt;id&gt; &lt;ट्रैक&gt; — ट्रैक के लिरिक्स देखें
retrylyrics-command = &lt;id&gt; &lt;ट्रैक&gt; — एक ट्रैक का दोबारा अनुवाद
settings-command = अनुवाद, भाषा, थीम

## Mini App

library-menu-button = 📚 लाइब्रेरी
library-open = 📚 आपकी लाइब्रेरी, कवर के साथ। Mini App खोलने के लिए नीचे टैप करें।
library-open-button = 📚 लाइब्रेरी खोलें
library-not-configured = 🛠 Mini App सेट नहीं है। सर्वर की .env में MINI_APP_URL डालें।

## कलाकार: /artist

artist-button = 🎤 कलाकार के बारे में
artist-looking-up = 🎤 कलाकार की जानकारी खोजी जा रही है…
artist-unknown = इस कलाकार के बारे में अभी कुछ पता नहीं है।
artist-open-button = 📚 लाइब्रेरी में खोलें
remote-open-button = 📱 खोलें
remote-more-button = 🧩 और
remote-started-alert = 🧩 शुरू हो गया। नतीजा संदेश में आएगा।
remote-settings-text = बदलने के लिए किसी मान पर टैप करें।
artist-usage-name = नाम

## लाइब्रेरी के आँकड़े: /stats

stats-title = 📚 आपकी लाइब्रेरी
stats-catalog-down = ⚠️ Navidrome ने जवाब नहीं दिया: अभी एल्बम और शैलियाँ नहीं दिखेंगी
weekly-hint = क्यों न इसे सुना जाए?
night-title = 🌙 <b>शांत घंटों के दौरान</b>

clearcache-title = 🧹 सर्वर को क्या याद है
clearcache-lyrics-hint = इंटरनेट पर मिले बोल। इनके बिना अगली खोज बोल सेवाओं से फिर पूछेगी।
clearcache-translations-hint = तैयार अनुवाद। इनके बिना उन्हीं गानों के लिए फिर से भुगतान होगा।
clearcache-lyrics-button = बोल साफ़ करें
clearcache-translations-button = अनुवाद साफ़ करें
clearcache-done =
    🧹 { $count ->
        [one] { $count } प्रविष्टि हटाई गई
       *[other] { $count } प्रविष्टियाँ हटाई गईं
    }

## लाइब्रेरी स्कैन

scan-started = 🔎 लाइब्रेरी स्कैन हो रही है… जो मिलेगा, बता दूँगा।
scan-nothing-new = 📚 लाइब्रेरी स्कैन: कुछ नया नहीं।
scan-added =
    { $count ->
        [one] 📚 लाइब्रेरी स्कैन: { $count } नया फ़ोल्डर जोड़ा गया।
       *[other] 📚 लाइब्रेरी स्कैन: { $count } नए फ़ोल्डर जोड़े गए।
    }
scan-single-track = अकेला ट्रैक
scan-next = 🔎 अब हर एक के लिरिक्स और आवाज़ के स्तर पर काम होगा।
scan-settling =
    { $count ->
        [one] ⏳ { $count } फ़ोल्डर अभी कॉपी हो रहा है — अगला स्कैन उसे जोड़ देगा।
       *[other] ⏳ { $count } फ़ोल्डर अभी कॉपी हो रहे हैं — अगला स्कैन उन्हें जोड़ देगा।
    }
scan-finished =
    { $count ->
        [one] ✅ लाइब्रेरी स्कैन पूरा: { $count } फ़ोल्डर तैयार — लिरिक्स और आवाज़ का स्तर भी।
       *[other] ✅ लाइब्रेरी स्कैन पूरा: { $count } फ़ोल्डर तैयार — लिरिक्स और आवाज़ का स्तर भी।
    }
scan-failed = ⚠️ इनमें से { $count } असफल रहे — /history देखें।
inbox-title = 📥 इंपोर्ट पूरा हुआ
inbox-nothing-new = 📥 इंपोर्ट पूरा हुआ: कुछ नया नहीं
inbox-tracks = नए ट्रैक: { $count }
inbox-present = लाइब्रेरी में पहले से: { $count }
inbox-left = ⚠️ छोड़ी गई फ़ाइलें: { $count }। कारण Mini App में हैं।
inbox-stopped-cancelled = ⏹ इंपोर्ट रोक दिया गया।
inbox-stopped-disk-full = ⚠️ इंपोर्ट रुक गया: डिस्क लगभग भर गई है।
inbox-stopped-failed = ⚠️ गड़बड़ी के कारण इंपोर्ट रुक गया।

## अनुरोध: /status और /history

status-queued = कतार में
status-queued-emoji = ⏳
status-importing = लाइब्रेरी में जोड़ा जा रहा है
status-importing-emoji = 📚
status-imported = लाइब्रेरी में जुड़ गया, लिरिक्स पर काम जारी
status-imported-emoji = 📥
status-processing_lyrics = लिरिक्स पर काम जारी
status-processing_lyrics-emoji = 📝
status-completed = पूरा हुआ
status-completed-emoji = ✅
status-completed_partial = आंशिक रूप से पूरा
status-completed_partial-emoji = ✅
status-failed = असफल
status-failed-emoji = ❌
status-cancelled = रद्द
status-cancelled-emoji = 🚫
request-status = ℹ️ स्थिति: { $status }
request-status-usage = इस्तेमाल: <code>/status</code> — आपका सबसे नया अनुरोध, या <code>/status &lt;अनुरोध id&gt;</code> — अनुरोध कार्ड पर दी गई 32 अक्षरों की id।
no-requests = 📭 अभी आपका कोई अनुरोध नहीं है।
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = कुछ नहीं मिला।
history-page = पेज { $page } / { $pages }
queue-title = ⏳ <b>सबके चल रहे अनुरोध</b>
queue-empty = ✅ अभी कुछ नहीं चल रहा।
queue-percent = { $percent }%
queue-own = 👤 आप
queue-more = … और { $count } अन्य

## Shared links

shared-gone = यह अभी लाइब्रेरी में नहीं है।
shared-request-button = ➕ अनुरोध करें
shared-requested = ⏳ अनुरोध स्वीकार हुआ।
retry-button = 🔁 फिर कोशिश करें
retry-started = 🔁 फिर कोशिश हो रही है…
status-delete-button = 🗑 लाइब्रेरी से हटाएँ
deletion-ask-again = यह सवाल पुराना है: एक बार फिर देख लें
request-failed = ❌ अनुरोध <i>{ $stage }</i> चरण पर असफल रहा: { $error }
lossy-format = ⚠️ लॉसी फ़ॉर्मैट: { $format }
lossy-format-unknown = ⚠️ लॉसी फ़ॉर्मैट

## एक ट्रैक के लिरिक्स का क्या हुआ

lyrics-status-pending = इंतज़ार में
lyrics-status-not_found = लिरिक्स नहीं मिले
lyrics-status-translated = अनुवाद हो गया
lyrics-status-translated_low_quality = आंशिक अनुवाद
lyrics-status-failed = असफल
lyrics-status-instrumental = इंस्ट्रुमेंटल
lyrics-status-untranslated = अनुवाद नहीं हुआ

## लिरिक्स पर काम

lyrics-started =
    { $count ->
        [one] 🔎 लिरिक्स की खोज और अनुवाद जारी: <b>{ $artist } — { $title }</b> <i>({ $count } ट्रैक)</i>
       *[other] 🔎 लिरिक्स की खोज और अनुवाद जारी: <b>{ $artist } — { $title }</b> <i>({ $count } ट्रैक)</i>
    }
retranslation-complete = 🔄 दोबारा अनुवाद पूरा हुआ।
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: { $count } ट्रैक सेव हुआ ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: { $count } ट्रैक सेव हुए ({ $details })
    }
lyrics-kind-synced = सिंक किए हुए लिरिक्स
lyrics-kind-plain = बिना सिंक के लिरिक्स
lyrics-kind-mixed = { $synced } सिंक के साथ, { $plain } बिना सिंक के
lyrics-count-instrumental = { $count } इंस्ट्रुमेंटल
lyrics-count-translated = { $count } का अनुवाद
lyrics-all-translated = अनुवाद के साथ
lyrics-problems = ⚠️ बिना लिरिक्स: { $not_found }, असफल: { $failed }
lyrics-problems-partial = ⚠️ बिना लिरिक्स: { $not_found }, असफल: { $failed }, आंशिक अनुवाद: { $partial }
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ एल्बम का { $count } ट्रैक नहीं है
       *[other] ⚠️ एल्बम के { $count } ट्रैक नहीं हैं
    }
lyrics-untranslated = 🌐 { $count } का अनुवाद नहीं हुआ — मूल लिरिक्स सेव हैं
translate-tracks-button =
    { $count ->
        [one] 🌐 अनुवाद करें ({ $count } ट्रैक)
       *[other] 🌐 अनुवाद करें ({ $count } ट्रैक)
    }
lyrics-track-retried =
    🔄 ट्रैक { $number } पर दोबारा काम हुआ: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    इस्तेमाल: { $usage }

    उदाहरण: { $example }
command-usage-examples =
    इस्तेमाल: { $usage }

    उदाहरण:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    स्थिति: { $status } · भाषा: { $language }
lyrics-unknown = अज्ञात
lyrics-truncated = ⋯ आगे का हिस्सा काटा गया
lyrics-retry-started = 🔄 <code>{ $id }</code> के ट्रैक { $number } का दोबारा अनुवाद हो रहा है। पूरा होने पर बता दूँगा।
retranslate-started =
    { $count ->
        [one] 🔄 <code>{ $id }</code> का दोबारा अनुवाद शुरू: { $count } ट्रैक कतार में ({ $skipped } पहले से अप-टू-डेट)। पूरा होने पर बता दूँगा।
       *[other] 🔄 <code>{ $id }</code> का दोबारा अनुवाद शुरू: { $count } ट्रैक कतार में ({ $skipped } पहले से अप-टू-डेट)। पूरा होने पर बता दूँगा।
    }
choose-language = 🌐 अनुवाद की भाषा चुनें:
retranslate-all-button = ⚡ सबका दोबारा अनुवाद करें

## /settings

settings-title = ⚙️ <b>सेटिंग</b>
settings-default-mark = <i>डिफ़ॉल्ट</i>
settings-translation =
    { $value ->
        [manual] 🌐 अनुवाद: मैन्युअल (“🌐 अनुवाद करें” बटन)
        [off] 🌐 अनुवाद: बंद
       *[auto] 🌐 अनुवाद: ऑटोमैटिक
    }
settings-translation-locked = 🌐 अनुवाद: बंद — { $reason }
settings-language = 🗣 भाषा: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 लिरिक्स: मूल + अनुवाद
       *[translated] 📝 लिरिक्स: सिर्फ़ अनुवाद
    }
settings-romanize =
    { $value ->
        [on] 🈁 CJK रोमन लिपि में: चालू
       *[off] 🈁 CJK रोमन लिपि में: बंद
    }
settings-quiet = 🌙 शांत घंटे: { $hours }
settings-quiet-off = बंद
settings-interface = 🌍 इंटरफ़ेस: { $language }
settings-interface-follows = <i>Telegram के अनुसार</i>
settings-theme =
    { $value ->
        [light] 🎨 Mini App की थीम: लाइट
        [dark] 🎨 Mini App की थीम: डार्क
       *[system] 🎨 Mini App की थीम: डिवाइस के अनुसार
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 मैन्युअल अनुवाद चुनें
       *[auto] 🌐 ऑटोमैटिक अनुवाद चुनें
    }
settings-language-button = 🗣 भाषा
settings-mode-button = 📝 लिरिक्स
settings-messages-button = 🔔 संदेश
settings-romanize-button =
    { $target ->
        [on] 🈁 रोमन लिपि चालू करें
       *[off] 🈁 रोमन लिपि बंद करें
    }
settings-interface-button = 🌍 इंटरफ़ेस
settings-interface-telegram-button = Telegram के अनुसार
settings-default-button = ↩️ डिफ़ॉल्ट
settings-back-button = ‹ वापस
settings-saved-alert = ✅ सेव हो गया
settings-language-menu =
    🗣 <b>अनुवाद की भाषा</b>
    नीचे से चुनें, या दो अक्षरों के किसी भी कोड के साथ <code>/settings language xx</code> भेजें।
settings-language-usage = इस्तेमाल: <code>/settings language xx</code> — भाषा का दो अक्षरों का कोड, जैसे <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>लिरिक्स</b>
    सिर्फ़ अनुवाद, या मूल पंक्ति के साथ उसका अनुवाद?
settings-mode-translated-button = सिर्फ़ अनुवाद
settings-mode-bilingual-button = मूल + अनुवाद
settings-messages-menu =
    🔔 <b>संदेश</b>
    किसी प्रकार को चालू या बंद करने के लिए उस पर टैप करें। सवाल और विफलताएँ हमेशा आती हैं।

    🌙 शांत घंटों में सिर्फ़ सवाल आते हैं, बिना आवाज़ के। बाकी सब सुबह एक संदेश में आता है। समय सर्वर का है।
settings-interface-menu =
    🌍 <b>इंटरफ़ेस</b>
    बॉट और Mini App की भाषा, और Mini App की थीम।
settings-interface-machine = * मशीनी अनुवाद: कुछ वाक्य अटपटे लग सकते हैं
settings-theme-system-button = 📱 डिवाइस के अनुसार
settings-theme-light-button = ☀️ लाइट
settings-theme-dark-button = 🌙 डार्क
server-button = 🛠 सर्वर
server-title =
    🛠 <b>सर्वर</b>
    ये सेटिंग सब पर लागू होती हैं।
server-translation =
    { $value ->
        [on] 🌐 अनुवाद: चालू
       *[off] 🌐 अनुवाद: बंद
    }
server-translation-button =
    { $target ->
        [on] 🌐 अनुवाद चालू करें
       *[off] 🌐 अनुवाद बंद करें
    }
server-defaults-title = जब तक व्यक्ति खुद न चुने:
server-language-as-interface = इंटरफ़ेस जैसी
server-language-menu =
    🗣 <b>अनुवाद की भाषा</b>
    उनके लिए जिन्होंने कोई भाषा नहीं चुनी।
server-interface-menu =
    🌍 <b>इंटरफ़ेस</b>
    उनके लिए जिनका Telegram ऐसी भाषा में है जो Ownify में नहीं है।
server-limits-button = 🚦 सीमाएँ
server-limits-menu =
    🚦 <b>सीमाएँ</b>
    एडमिन को छोड़कर सबके लिए।
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = पूरे सर्वर के लिए:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>लाइब्रेरी के लिरिक्स</b>
coverage-synced = सिंक किए हुए
# Lyrics without a time for the lines
coverage-plain = बिना सिंक के
coverage-instrumental = इंस्ट्रुमेंटल
coverage-missing = लिरिक्स नहीं
coverage-translated = अनुवादित
# Above the names of the lyrics services
coverage-providers = कहाँ से मिले
coverage-empty = अभी गिनने के लिए कोई ट्रैक नहीं है।

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>आज के भाषा मॉडल बजट का { $percent }% ख़र्च हो गया</b>: { $budget } में से { $spent }
budget-spent = 💸 <b>आज का भाषा मॉडल बजट ख़त्म हो गया</b>: { $budget } में से { $spent }। नए लिरिक्स कल तक मूल भाषा में रहेंगे।
service-degraded = 🔴 <b>{ $name }</b>: काम नहीं कर रहा
service-recovered = 🟢 <b>{ $name }</b>: फिर से काम कर रहा है
service-was-down = बंद रहा: { $minutes } मिनट

## Long silence was found

silence-title = लंबी ख़ामोशी
silence-question = इसे काट दें? संगीत नहीं बदलेगा, लेकिन कटा हुआ हिस्सा वापस नहीं आएगा।
silence-working = काटा जा रहा है…
silence-trimmed = हो गया। हटाई गई ख़ामोशी: { $length }
silence-failed = नहीं काटा जा सका: { $titles }
silence-left = ख़ामोशी बनी रहेगी। इसके बारे में फिर नहीं पूछा जाएगा।

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Telegram के बाहर साइन इन वाले डिवाइस
# Answer in a group
devices-private = 🔐 डिवाइस केवल मेरे साथ निजी चैट में दिखाए जाते हैं।
# Above the code
device-code-title = नए डिवाइस के लिए कोड
# Of the server, or of the new device: "192.0.2.1"
device-address = पता: { $address }
# Replaces the message with the code
device-code-gone = 🔑 यहाँ का कोड अब काम नहीं करता। नया कोड: /devices
device-signed-in = नए डिवाइस पर साइन इन हुआ
# Signs the new device out
device-not-me-button = यह मैं नहीं था
# To an administrator. $count is at least 100
device-codes-guessed = कोई साइन-इन कोड आज़मा रहा है: कुछ मिनटों में { $count } ग़लत कोड। ऐसे कोड का अंदाज़ा नहीं लगता, पर यह जारी रहे तो देखें कि आपके सर्वर से कौन जुड़ रहा है।
