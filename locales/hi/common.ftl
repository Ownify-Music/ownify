### बॉट और Mini App, दोनों में दिखने वाले शब्द। सादा टेक्स्ट, बिना मार्कअप।

retry = फिर कोशिश करें
unknown = अज्ञात
artist-albums =
    { $count ->
        [one] लाइब्रेरी में { $count } एल्बम
       *[other] लाइब्रेरी में { $count } एल्बम
    }
artist-similar = मिलते-जुलते कलाकार
album-count =
    { $count ->
        [one] { $count } एल्बम
       *[other] { $count } एल्बम
    }
track-count =
    { $count ->
        [one] { $count } ट्रैक
       *[other] { $count } ट्रैक
    }
artist-count =
    { $count ->
        [one] { $count } कलाकार
       *[other] { $count } कलाकार
    }
stats-lyrics = बोल: { $translated } अनूदित, { $synced } सिंक किए हुए
stats-size = डिस्क पर { $size }
weekly-title = सप्ताह का एल्बम
notify-lyrics = Mini App के अनुरोध
notify-scans = लाइब्रेरी स्कैन

## समस्याएँ: कोई काम क्यों नहीं हुआ। id का अंतिम हिस्सा बैकएंड का कोड है।

problem-auth_invalid = एक्सेस की पुष्टि नहीं हुई। Mini App को Telegram से दोबारा खोलें; फिर भी न चले, तो सर्वर की सेटिंग जाँचें।
problem-user_not_allowed = आपके पास Ownify का एक्सेस नहीं है
problem-not_owner = यह किसी दूसरे यूज़र का है
problem-admin_only = यह केवल एडमिन कर सकता है
problem-invitation_invalid = यह आमंत्रण अब मान्य नहीं है। नया माँगें।
problem-nothing_shared = यह लिंक कहीं नहीं ले जाता: शायद संगीत हटा दिया गया है।
problem-user_not_found = इस व्यक्ति के पास अब एक्सेस नहीं है
problem-not_removable = इस व्यक्ति का नाम सर्वर की सेटिंग फ़ाइल में है
problem-request_not_found = ऐसा कोई अनुरोध नहीं है
problem-track_not_found = इस अनुरोध में ऐसा कोई ट्रैक नहीं है
problem-lyrics_not_found = इस ट्रैक के लिरिक्स सेव नहीं हैं
problem-lyrics_changed = इस बीच बोल बदल गए हैं
problem-lyrics_busy = इस ट्रैक के बोल पर काम चल रहा है
problem-invalid_line = यह पाठ बोल की पंक्ति नहीं हो सकता
problem-lyrics_edited = ये बोल हाथ से सुधारे गए हैं
problem-lyrics_not_written = बोल की फ़ाइल लिखी नहीं जा सकी
problem-invalid_range = ट्रैक के कम से कम 5 सेकंड रहने चाहिए और कुछ हिस्सा कटना चाहिए
problem-track_changed = इस बीच ट्रैक बदल गया है। इसे एक बार फिर देखें।
problem-trim_failed = ट्रैक नहीं काटा जा सका। फ़ाइल पहले जैसी ही है।
problem-invalid_term = यह शब्दावली का शब्द नहीं हो सकता
problem-glossary_full = इस कलाकार के शब्दों की सीमा पूरी हो गई है
problem-term_not_found = यह शब्द अब मौजूद नहीं है
problem-library_item_not_found = यह लाइब्रेरी में नहीं है
problem-artist_not_found = ऐसा कोई कलाकार नहीं है
problem-invalid_request = अनुरोध में कुछ गड़बड़ है: उसे जाँचकर फिर कोशिश करें
problem-invalid_setting = यह वैल्यू मान्य नहीं है
problem-already_running =
    { $what ->
        [lyrics] लिरिक्स पर काम पहले से चल रहा है: पूरा होने तक इंतज़ार करें
        [audio] आवाज़ के स्तर की जाँच पहले से चल रही है
        [request] यही अनुरोध पहले से चल रहा है
        [scan] लाइब्रेरी का स्कैन पहले से चल रहा है: रिपोर्ट जल्द मिलेगी
       *[other] यह पहले से चल रहा है
    }
problem-wrong_state = अनुरोध अभी चल रहा है: पूरा होने तक इंतज़ार करें
problem-not_retryable = सिर्फ़ असफल अनुरोध दोहराया जा सकता है
problem-album_busy = एक अनुरोध अभी इन फ़ाइलों पर काम कर रहा है: पूरा होने तक इंतज़ार करें
problem-cleanup_running = सफ़ाई पहले से चल रही है
problem-not_registered = Ownify इन फ़ाइलों को अभी नहीं जानता। लाइब्रेरी स्कैन करें, फिर कोशिश करें
problem-no_tracks = इस अनुरोध का कोई ट्रैक लाइब्रेरी में नहीं है
problem-up_to_date = लिरिक्स पहले से अप-टू-डेट हैं
problem-translation_disabled = इस सर्वर पर अनुवाद बंद है
problem-weekly_album_disabled = इस सर्वर पर सप्ताह का एल्बम बंद है
problem-rate_limited =
    { $seconds ->
        [one] बहुत ज़्यादा अनुरोध: { $seconds } सेकंड बाद फिर कोशिश करें
       *[other] बहुत ज़्यादा अनुरोध: { $seconds } सेकंड बाद फिर कोशिश करें
    }
problem-daily_limit = आज के अनुरोधों की सीमा ({ $limit }) पूरी हो गई। कल फिर कोशिश करें।
problem-active_limit = एक साथ ज़्यादा से ज़्यादा { $limit } अनुरोध चल सकते हैं। एक पूरा होने तक रुकें।
problem-translation_limit = आज की अनुवाद सीमा पूरी हो गई। कल फिर कोशिश करें।
problem-navidrome_unavailable = म्यूज़िक लाइब्रेरी (Navidrome) से जवाब नहीं मिल रहा। बाद में फिर कोशिश करें।
problem-not_ready = Ownify अभी तैयार नहीं है। एक मिनट बाद फिर कोशिश करें।
problem-extension_unavailable = यह मॉड्यूल जवाब नहीं दे रहा। बाद में फिर कोशिश करें।
problem-extension_refused = मॉड्यूल अभी यह नहीं कर सकता
problem-extension_timeout = मॉड्यूल ने बहुत समय लिया, इसलिए इंतज़ार रोक दिया गया। फिर कोशिश करें।
problem-extension_failed = मॉड्यूल काम पूरा नहीं कर सका। विवरण उसके लॉग में है।
problem-extension_not_permitted = मॉड्यूल को यह करने की अनुमति नहीं है
problem-llm_unavailable = इस सर्वर पर कोई भाषा मॉडल सेट नहीं है
problem-llm_limit_reached = भाषा मॉडल की आज की सीमा पूरी हो गई है। कल फिर कोशिश करें।
problem-translation_paused = आज का मॉडल बजट ख़त्म हो गया है: कल तक कुछ भी अनुवाद नहीं होगा
problem-no_answer = जवाब नहीं मिल रहा
problem-database_not_writable = डेटाबेस में लिखा नहीं जा रहा: डिस्क और उसकी अनुमतियाँ जाँचें
problem-navidrome_no_login = लॉगिन सेट नहीं है: NAVIDROME_USER और NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome सेटिंग्स का लॉगिन स्वीकार नहीं कर रहा
problem-llm_no_key = कुंजी सेट नहीं है, इसलिए कुछ भी अनुवाद नहीं होता: LLM_API_KEY
problem-llm_key_rejected = भाषा मॉडल कुंजी स्वीकार नहीं कर रहा: LLM_API_KEY जाँचें
problem-llm_no_answer = भाषा मॉडल जवाब नहीं दे रहा
problem-budget_without_prices = कीमतों के बिना बजट काम नहीं करता: LLM_PRICE_INPUT और LLM_PRICE_OUTPUT सेट करें
problem-lyrics_no_answer = कोई भी लिरिक्स सेवा जवाब नहीं दे रही
problem-disk_low = डिस्क भरने वाली है
problem-backup_missing = पिछले दो दिनों का कोई बैकअप नहीं है
problem-backup_unreadable = सबसे नया बैकअप पढ़ा नहीं जा सका। नया बैकअप बनाएँ और डिस्क जाँचें।
problem-offsite_no_answer = कॉपियाँ भेजने वाली सेवा जवाब नहीं दे रही
problem-offsite_failed = पिछली कॉपी भेजी नहीं जा सकी। विवरण सर्वर लॉग में है।
problem-unexpected = कुछ गड़बड़ हो गई। जानकारी सर्वर के लॉग में है।
problem-unknown = यह नहीं हो पाया: { $detail }

## लाइब्रेरी से हटाना

delete-button = हटाएँ
cancel-button = रद्द करें
invitation-share = यह मेरी संगीत लाइब्रेरी का एक्सेस है। लिंक खोलें और Start दबाएँ।
share-button = शेयर करें
revoke-button = वापस लें
deletion-title = लाइब्रेरी से हटाएँ?
deletion-tracks = ट्रैक: { $count }
deletion-frees = { $size } जगह खाली होगी
deletion-shared = { $size } भरी रहेगी: वही फ़ाइलें दूसरे फ़ोल्डर में काम आ रही हैं
deletion-unknown = वे ट्रैक जो रहेंगे, क्योंकि Ownify उनकी फ़ाइलें नहीं जानता: { $count }
deletion-others = इसे किसी और ने भी माँगा था: दोनों के लिए हट जाएगा
deletion-final = फ़ाइलें अपने बोलों समेत डिस्क से हट जाएँगी। इसे वापस नहीं लाया जा सकता।
deletion-done = हटाए गए ट्रैक: { $count } · खाली हुई जगह { $size }
deletion-failed = हटाया नहीं जा सका: { $titles }
deletion-mark = लाइब्रेरी से हटाया गया
lyrics-replace-question = ये बोल हाथ से सुधारे गए हैं। नई खोज इन्हें बदल देगी और सुधार खो जाएँगे।
lyrics-replace-button = बदलें
lyrics-edited-left = हाथ से सुधारे गए, जैसे के तैसे: { $count }
storage-title = स्टोरेज
storage-free = { $total } में से { $free } खाली
disk-low-title = डिस्क में जगह कम बची है

## एक व्यक्ति की सीमाएँ

limit-requests = रोज़ के अनुरोध
limit-active = एक साथ अनुरोध
limit-tokens = रोज़ के अनुवाद टोकन
limit-budget = मॉडल का रोज़ का बजट
limit-none = कोई सीमा नहीं

## What works and what is not set up; a check is named by the last word of its id

checks-title = कॉन्फ़िगरेशन की जाँच
checks-all-good = सब कुछ सेट है
checks-problems = समस्याएँ: { $count }
# A service nobody switched on
checks-off = बंद
check-bot = Telegram बॉट
check-database = डेटाबेस
check-translation = अनुवाद
check-lyrics = लिरिक्स की खोज
check-disk = डिस्क की जगह
check-backups = बैकअप
# Copies of the backups in the cloud or on another computer
check-offsite = इस कंप्यूटर के बाहर की कॉपियाँ

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = भाषा मॉडल
usage-today = आज
usage-week = इस हफ़्ते
usage-month = इस महीने
# How often the language model was asked
usage-calls = कॉल: { $count }
usage-tokens = टोकन: { $count }
usage-everyone = सभी
usage-budget = आज का बजट: { $budget } में से { $spent }
usage-no-prices = सर्वर पर LLM_PRICE_INPUT और LLM_PRICE_OUTPUT सेट होने पर लागत दिखेगी।
usage-by-person = इस महीने, व्यक्ति के अनुसार
usage-by-module = इस महीने, मॉड्यूल के अनुसार
usage-by-model = इस महीने, मॉडल के अनुसार
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = लगभग { $tokens } टोकन

## Long silence at the ends of tracks

silence-at-start = शुरुआत में ख़ामोशी: { $length }
silence-at-end = आख़िर में ख़ामोशी: { $length }
silence-trim-button = काटें
silence-leave-button = रहने दें

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = डिवाइस
# Under the title
devices-hint = Telegram के बाहर आपने जहाँ साइन इन किया है
# Instead of the list
devices-none = Telegram के बाहर आपने कहीं साइन इन नहीं किया है।
# $date: "Jan 10, 2026"
device-last-used = पिछला उपयोग: { $date }
# Shows a code that is typed on the new device
device-add-button = डिवाइस जोड़ें
# Ends the session on a device; also on the page of the browser itself
device-end-button = साइन आउट करें
# $name: "Firefox on Linux"
device-end-question = इस डिवाइस से साइन आउट करें: { $name }?
# Under the code
device-code-hint = नए डिवाइस पर Ownify खोलें और वहाँ यह कोड लिखें। यह 10 मिनट के अंदर एक बार काम करता है। इसे किसी को न दें: इससे आपका खाता खुलता है।
# Signing in on a device
problem-code_invalid = यह कोड ग़लत है, इस्तेमाल हो चुका है या पुराना है। नया कोड लें।
problem-too_many_devices = डिवाइसों की सीमा पूरी हो गई है। पहले किसी एक से साइन आउट करें।
# HTTPS is the encrypted way to open a site
problem-insecure_address = ब्राउज़र में केवल HTTPS से साइन इन हो सकता है। Ownify को https:// से शुरू होने वाले पते से खोलें
problem-telegram_only = यह केवल Telegram में काम करता है
problem-device_not_found = इस डिवाइस से पहले ही साइन आउट हो चुका है
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = यह Ownify के पेज से नहीं आया। पेज फिर से लोड करके दोबारा कोशिश करें।
# $name: "Firefox on Linux"
device-ended = साइन आउट हुआ: { $name }
