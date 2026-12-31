### Mini App की स्क्रीन। सादा टेक्स्ट; <link>…</link> जैसा टैग वह हिस्सा
### दिखाता है जिसे स्क्रीन एलिमेंट बनाती है, और हर अनुवाद में रहता है।

## गड़बड़ियाँ

error-unreachable = Ownify से जवाब नहीं मिल रहा। फिर कोशिश करें।
error-session-expired = सेशन ख़त्म हो गया। ऐप को Telegram से दोबारा खोलें।
error-unexpected = कुछ गड़बड़ हो गई। फिर कोशिश करें।

## कवर पर टैग

cover-hi-res = Hi-Res
cover-lossy = लॉसी

## जो पेज नहीं है

not-found-title = पेज नहीं मिला
not-found-hint = ऐप का यह हिस्सा सर्वर पर बंद है, या लिंक पुराना है।
not-found-home-button = होम पर जाएँ

## नेविगेशन

nav-home = होम
nav-library = लाइब्रेरी
nav-search = खोज
nav-queue = कतार
nav-settings = सेटिंग

nav-more = और

nav-label = ऐप के पेज
nav-back = वापस

nav-queue-waiting =
    { $count ->
        [one] { $count } अनुरोध को आपके जवाब का इंतज़ार है
       *[other] { $count } अनुरोधों को आपके जवाब का इंतज़ार है
    }

## कई जगह इस्तेमाल

open = खोलें
close = बंद करें

more-actions = और विकल्प
remote-actions-button = और
remote-done = हो गया: { $action }
load-more-button = और दिखाएँ
clear-filters-button = फ़िल्टर हटाएँ
select-button = चुनें
selection-count = चुने गए: { $count }
names-more = और { $count } और
picker-search = खोजें
picker-nothing = कुछ मेल नहीं खाता
search-clear = खोज साफ़ करें

setting-default = डिफ़ॉल्ट
setting-reset-button = डिफ़ॉल्ट पर लौटाएँ

step-of = { $step } / { $count } · { $name }

## अनुरोध की स्थिति, छोटे लेबल पर

request-status-queued = कतार में
request-status-importing = जुड़ रहा है
request-status-imported = जुड़ गया
request-status-processing_lyrics = लिरिक्स
request-status-completed = पूरा

request-status-completed_partial = आंशिक
request-status-failed = असफल
request-status-cancelled = रद्द

## ट्रैक के लिरिक्स, छोटे लेबल पर

lyrics-chip-translated = अनुवादित
lyrics-chip-translated_low_quality = आंशिक अनुवाद

lyrics-chip-untranslated = सिर्फ़ मूल
lyrics-chip-instrumental = इंस्ट्रुमेंटल
lyrics-chip-not_found = लिरिक्स नहीं मिले
lyrics-chip-pending = इंतज़ार में
lyrics-chip-failed = असफल

lyrics-synced = सिंक के साथ

track-not-requested = माँगा नहीं गया

## लिरिक्स: क्या किया जा सकता है

lyrics-translate-button =
    { $count ->
        [one] { $count } ट्रैक का अनुवाद करें
       *[other] { $count } ट्रैक का अनुवाद करें
    }
lyrics-language-title = किस भाषा में अनुवाद करें
lyrics-retry-button = लिरिक्स फिर खोजें
lyrics-retry-hint = जो लिरिक्स नहीं मिले, उन्हें फिर खोजता है और जिनका अच्छा अनुवाद नहीं है, उनका अनुवाद करता है।
lyrics-replace-title = सुधारे गए बोल बदलें?
lyrics-edited-chip = संपादित
lyrics-edit-hint = सुधारने के लिए पंक्ति पर टैप करें
lyrics-line-original = मूल
lyrics-line-translation = अनुवाद
lyrics-line-text = पाठ
lyrics-line-saved = पंक्ति सहेजी गई
lyrics-line-conflict = इस बीच बोल बदल गए हैं। पंक्ति अब यह है:
save-button = सहेजें
discard-button = छोड़ दें
discard-title = बिना सहेजे बंद करें?
discard-hint = आपका लिखा हुआ खो जाएगा।
lyrics-retranslate-button = दोबारा अनुवाद करें…
lyrics-retranslate-hint = हर ट्रैक का फिर से अनुवाद करता है, किसी भी भाषा में।
lyrics-run-started =
    { $count ->
        [one] { $count } ट्रैक के लिरिक्स पर काम जारी
       *[other] { $count } ट्रैक के लिरिक्स पर काम जारी
    }

## एल्बम की फ़ाइलें

album-gapless = गैपलेस एल्बम

album-not-continuous = ट्रैक के बीच अंतराल

## होम

home-greeting = नमस्ते, { $name }!

stat-artists =
    { $count ->
        [one] कलाकार
       *[other] कलाकार
    }
stat-albums =
    { $count ->
        [one] एल्बम
       *[other] एल्बम
    }
stat-tracks =
    { $count ->
        [one] ट्रैक
       *[other] ट्रैक
    }
home-library-unavailable = लाइब्रेरी के आँकड़े उपलब्ध नहीं हैं
home-library-unavailable-hint = Navidrome से जवाब नहीं मिला। अनुरोध और सेटिंग फिर भी काम करते हैं।
home-in-progress = जारी
home-open-queue = कतार खोलें
home-weekly-open = फिर से सुनें
home-newest = सबसे नए एल्बम
home-all-albums = सभी एल्बम

## लाइब्रेरी

library-title = लाइब्रेरी

library-views = क्या दिखाएँ
library-albums = एल्बम
library-artists = कलाकार
library-empty-title = आपकी लाइब्रेरी ख़ाली है
library-empty-hint = सर्वर के म्यूज़िक फ़ोल्डर में एल्बम रखें, फिर स्कैन करें।
scan-button = लाइब्रेरी स्कैन करें
scan-running-button = स्कैन हो रहा है…
library-scan-added =
    { $count ->
        [one] { $count } नया फ़ोल्डर जोड़ा गया: अब लिरिक्स और आवाज़ के स्तर पर काम होगा।
       *[other] { $count } नए फ़ोल्डर जोड़े गए: अब लिरिक्स और आवाज़ के स्तर पर काम होगा।
    }
library-scan-nothing-new = लाइब्रेरी फ़ोल्डर में कुछ नया नहीं है।
library-scan-settling =
    { $count ->
        [one] { $count } फ़ोल्डर अभी कॉपी हो रहा है: बाद में फिर स्कैन करें।
       *[other] { $count } फ़ोल्डर अभी कॉपी हो रहे हैं: बाद में फिर स्कैन करें।
    }

album-order = एल्बम का क्रम
album-order-newest = सबसे नए
album-order-recent = हाल में सुने

album-order-frequent = अक्सर सुने
album-order-random = रैंडम
album-order-by-name = नाम से

genre-filter = शैली
genre-any = कोई भी शैली

quality-filter = फ़ॉर्मैट
quality-any = कोई भी फ़ॉर्मैट
quality-hires = Hi-Res
quality-lossless = लॉसलेस
quality-lossy = लॉसी
albums-none-match = कोई एल्बम मेल नहीं खाता
albums-none-played = अभी तक कुछ नहीं सुना
albums-none-played-hint = एल्बम यहाँ तब दिखेंगे जब प्लेयर Navidrome को बताएगा कि आपने क्या सुना, उसी खाते से जिसे Ownify इस्तेमाल करता है।

artists-index = अक्षर के हिसाब से कलाकार

## कलाकार

artist-in-library = आपकी लाइब्रेरी में
artist-empty = इस कलाकार का अभी कुछ नहीं है
artist-about = इस कलाकार के बारे में
artist-genres-source = शैलियाँ: { $source }
artist-library-chip = लाइब्रेरी में
show-more-button = और दिखाएँ
show-less-button = कम दिखाएँ

## एल्बम

album-label = एल्बम
album-disc = डिस्क { $number }
album-lyrics-title = लिरिक्स
album-lyrics-untranslated =
    { $count ->
        [one] { $count } ट्रैक में सिर्फ़ मूल लिरिक्स हैं
       *[other] { $count } ट्रैक में सिर्फ़ मूल लिरिक्स हैं
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } ट्रैक बिना लिरिक्स के
       *[other] { $count } ट्रैक बिना लिरिक्स के
    }
album-lyrics-complete = यहाँ कोई कमी नहीं है।
album-from-request = आपके अनुरोध से
album-from-scan = लाइब्रेरी स्कैन में मिला
album-open-request = अनुरोध खोलें
delete-album-button = एल्बम हटाएँ…
delete-track-button = ट्रैक हटाएँ…

## खोज

search-field = अपनी लाइब्रेरी में खोजें

search-field-links = कलाकार, एल्बम, गाना या लिंक
search-button = खोजें
search-send-link-button = लिंक भेजें
search-too-short = कम से कम { $min } अक्षर लिखें।
search-too-long = खोज में ज़्यादा से ज़्यादा { $max } अक्षर हो सकते हैं।
search-in-library = आपकी लाइब्रेरी में
search-none-in-library = आपकी लाइब्रेरी में कुछ नहीं मिला।

search-kind-artist = कलाकार
search-kind-song = गाना
search-empty-title = अपनी लाइब्रेरी में खोजें
search-empty-hint = जो कलाकार, एल्बम और गाने आपके पास हैं, उन्हें खोजें।
search-link-hint = लिंक से खोज नहीं होती: कलाकार, एल्बम या गाने का नाम लिखें।

## कतार और इतिहास

queue-views = कौन से अनुरोध दिखाएँ
queue-active = सक्रिय
queue-everyone = सभी
queue-history = इतिहास
queue-empty-title = अभी कुछ नहीं चल रहा
queue-empty-hint = संगीत जोड़ने और लिरिक्स के काम यहाँ दिखेंगे।
queue-everyone-empty = सर्वर इस्तेमाल करने वाले सभी लोगों के अनुरोध यहाँ दिखेंगे।
queue-somebody = कोई
queue-recent = हाल में पूरे हुए
queue-all-history = पूरा इतिहास
queue-select = कोई अनुरोध चुनें
history-field = कलाकार या नाम, किसी भी लिपि में

history-filter = स्थिति
history-any-status = कोई भी स्थिति
history-none-match = कोई अनुरोध मेल नहीं खाता
history-empty-title = अभी कोई अनुरोध नहीं है

## अनुरोध

request-kind-album = एल्बम
request-kind-track = ट्रैक
request-kind-playlist = प्लेलिस्ट
request-kind-scan = लाइब्रेरी स्कैन
request-open-album-button = लाइब्रेरी में खोलें
share-title = शेयर करें
share-hint = लिंक वही खोल सकते हैं जिनके पास इस सर्वर का एक्सेस है।
request-retried = अनुरोध फिर से भेज दिया गया
request-no-tracks = लाइब्रेरी में आने के बाद ट्रैक यहाँ दिखेंगे।

## ट्रैक की आवाज़, जैसी मापी गई

sound-loudness = आवाज़ का स्तर
sound-track-gain = ट्रैक गेन
sound-album-gain = एल्बम गेन
sound-peak = पीक

sound-padding = डिले / पैडिंग

sound-silence = ख़ामोशी, मि.से.
sound-not-analyzed = आवाज़ का स्तर अभी नहीं मापा गया है।
sound-range = लाउडनेस रेंज
sound-bit-depth = बिट डेप्थ
sound-sample-rate = सैंपल रेट
sound-bitrate = बिटरेट
sound-bits = { $value } बिट
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = ट्रैक { $number }
track-position-disc = ट्रैक { $number } · डिस्क { $disc }
track-sound-title = साउंड
track-sound-analyzed = मापा गया
track-sound-pending = माप बाकी
track-sound-unknown = मापा नहीं गया
track-sound-pending-hint = फ़ाइल आने के कुछ ही देर बाद मापी जाती है।
track-sound-unknown-hint = लाइब्रेरी स्कैन को यह एल्बम अभी नहीं मिला है।
track-gain-hint = ReplayGain वाला प्लेयर आवाज़ को इतना घटाता या बढ़ाता है, ताकि सारा संगीत एक जैसा तेज़ सुनाई दे।
track-lyrics-all = पूरे बोल दिखाएँ
track-similar-title = मिलते-जुलते ट्रैक
track-similar-source = ListenBrainz के डेटा के आधार पर
track-in-library = लाइब्रेरी में
track-in-queue = कतार में

## सेटिंग

settings-group-messages = सूचनाएँ
notify-lyrics-hint = जब यहाँ से माँगी गई चीज़ तैयार हो। चैट के अनुरोधों का जवाब हमेशा वहीं मिलता है।
notify-scans-hint = नियमित स्कैन में क्या मिला और ट्रैक में लंबी ख़ामोशी
quiet-title = शांत घंटे
quiet-hint = शांत घंटों में सिर्फ़ सवाल आते हैं, बिना आवाज़ के। बाकी सब सुबह एक संदेश में आता है। समय सर्वर का है।
quiet-from = से
quiet-to = तक
settings-weekly-hint = हफ़्ते में एक बार, बिना आवाज़ का संदेश किसी ऐसे एल्बम के बारे में जिसे आप शायद भूल गए हों
settings-group-interface = इंटरफ़ेस
settings-interface-language = इंटरफ़ेस की भाषा
settings-interface-language-hint = ऐप और बॉट

settings-as-in-telegram = Telegram के अनुसार

settings-machine-translated = मशीनी अनुवाद
settings-look = थीम

theme-system = सिस्टम
theme-light = लाइट
theme-dark = डार्क
settings-group-lyrics = लिरिक्स
settings-translate = अनुवाद
settings-translate-hint = मैन्युअल: जब तक आप “अनुवाद करें” पर टैप नहीं करते, लिरिक्स मूल भाषा में रहते हैं।
translate-auto = ऑटोमैटिक
translate-manual = मैन्युअल
settings-lyrics-language = लिरिक्स की भाषा
settings-lyrics-language-hint = लिरिक्स का अनुवाद इसी भाषा में होता है

glossary-title = शब्दावली
glossary-about = कलाकार के वे शब्द जिनका अनुवाद हमेशा एक-सा होता है
glossary-lead = इस कलाकार के लिए इन शब्दों का अनुवाद हमेशा एक-सा होता है। इस सर्वर पर सभी इन्हें साझा करते हैं।
glossary-artist = कलाकार
glossary-choose = कलाकार चुनें
glossary-terms = शब्द: { $count }
glossary-empty = अभी कोई शब्द नहीं है।
glossary-empty-hint = नाम, जगहें और बार-बार आने वाले बिंब जोड़ना अच्छा रहता है।
glossary-add-button = शब्द जोड़ें
glossary-add-line = शब्दावली में
glossary-note = टिप्पणी (वैकल्पिक)
glossary-note-example = अनौपचारिक संबोधन
glossary-saved = शब्द सहेजा गया
glossary-affected = इसे रखने वाले अनूदित गीत: { $count }। इसे लागू करने के लिए उनके एल्बम का फिर से अनुवाद करें।
glossary-hints-title = अलग-अलग तरह से अनूदित
glossary-hints-lead = ये पंक्तियाँ कई गीतों में आती हैं। शब्द बनाने के लिए किसी एक पर टैप करें।
glossary-delete-title = यह शब्द हटाएँ?
glossary-delete-hint = इससे बने अनुवाद वैसे ही रहेंगे।

storage-area-library = लाइब्रेरी
storage-area-backups = बैकअप
storage-area-import = इंपोर्ट के इंतज़ार में
storage-area-cleanable = खाली हो सकता है: { $size }
storage-scan = नए संगीत की खोज
storage-scan-every = हर { $hours } घंटे
storage-scan-manual = शुरू होने पर और हाथ से
storage-clean-button = साफ़ करें
storage-clean-title = डिस्क साफ़ करें?
storage-clean-hint = अस्थायी फ़ाइलें और अधूरे काम के अवशेष हटाए जाते हैं। लाइब्रेरी का संगीत बना रहता है।
storage-clean-done = खाली हुआ: { $size }

server-settings-title = सर्वर की सेटिंग
server-settings-hint = ये सेटिंग सब पर लागू होती हैं।
server-translate-hint = बंद होने पर किसी के बोल का अनुवाद नहीं होता।
server-group-defaults = जिन्होंने खुद नहीं चुना
server-as-interface = इंटरफ़ेस जैसी
server-interface-language-hint = उनके लिए जिनका Telegram ऐसी भाषा में है जो Ownify में नहीं है।
server-group-limits = हर व्यक्ति की सीमाएँ
limit-requests-hint = एक प्लेलिस्ट या इंपोर्ट एक गिना जाता है।
limit-tokens-hint = एक गाने में करीब 2000 लगते हैं। उसके बाद बोल बिना अनुवाद के रहते हैं।
limit-as-server = सबके जैसा: { $value }

settings-group-administration = प्रशासन
people-title = लोग
people-hint = बॉट और Mini App कौन इस्तेमाल कर सकता है
people-you-chip = आप
people-admin = एडमिन
people-named = सर्वर की सेटिंग में दर्ज
people-use-today = आज: अनुरोध { $requests }, अनुवाद टोकन { $tokens }
people-limits-button = सीमाएँ
people-limits-title = { $name } की सीमाएँ
people-joined = आमंत्रण से, { $date }
people-unnamed = यूज़र { $id }
people-remove-button = हटाएँ
people-remove-title = { $name } का एक्सेस हटाएँ?
people-remove-hint = बॉट और Mini App एक मिनट में जवाब देना बंद कर देंगे। संगीत और इतिहास बने रहेंगे।
people-removed = एक्सेस हटाया गया: { $name }
invitations-open = खुले आमंत्रण
invitation-until = { $date } तक
invitation-made = { $date } को बनाया
invitation-made-by = { $name }, { $date }
invitation-new-button = नया आमंत्रण
invitation-title = आमंत्रण
invitation-hint = इस लिंक को { $date } तक एक व्यक्ति इस्तेमाल कर सकता है। यह दोबारा नहीं दिखेगा।
invitation-revoked-toast = लिंक अब काम नहीं करता
link-copy-button = लिंक कॉपी करें
link-copied = लिंक कॉपी हुआ
link-no-bot = बॉट का पता अभी मालूम नहीं: बॉट शुरू करें और यह पेज फिर खोलें।

settings-lines = पंक्तियाँ
lines-translated = सिर्फ़ अनुवाद
lines-bilingual = मूल + अनुवाद
settings-romanized = CJK रोमन लिपि में
settings-romanized-hint = चीनी, जापानी और कोरियाई पंक्तियों के साथ रोमन लिपि में उच्चारण जोड़ता है
settings-group-about = ऐप के बारे में
about-version = वर्शन
about-modules = मॉड्यूल

about-no-modules = कोई नहीं
about-changes = नया क्या है
about-changes-button = बदलावों की सूची

## Configuration check

checks-again-button = फिर से जाँचें
checks-just-now = अभी फिर से जाँचा गया
server-budget-hint = पूरे सर्वर के लिए। ख़त्म होने पर अगले दिन तक कुछ भी अनुवाद नहीं होता।

## Import of own files

import-title = इंपोर्ट
import-hint = सर्वर के फ़ोल्डर से आपकी अपनी फ़ाइलें
import-intro = Ownify फ़ाइलों के टैग और नाम पढ़कर संगीत को लाइब्रेरी में सजाता है और लिरिक्स व कवर जोड़ता है। सर्वर पर फ़ोल्डर:
import-open-files-button = फ़ाइलें खोलें
import-originals = मूल फ़ाइलें
import-originals-keep = रहने दें
import-originals-move = ले जाएँ
import-originals-keep-hint = ये फ़ोल्डर में ही रहेंगी। लाइब्रेरी के साथ मिलकर दोगुनी जगह ले सकती हैं।
import-originals-move-hint = लाइब्रेरी में पहुँचते ही ये फ़ोल्डर से हट जाएँगी। बड़े संग्रह के लिए सबसे अच्छा।
import-translate = लिरिक्स का अनुवाद करें
import-translate-hint = इसमें भाषा मॉडल के अनुरोध खर्च होते हैं। एल्बम का अनुवाद बाद में भी हो सकता है।
import-start-button = इंपोर्ट करें
import-check-button = पहले जाँचें
import-stop-button = रोकें
import-checking = फ़ाइलें देखी जा रही हैं
import-running = इंपोर्ट हो रहा है
import-cancelled = इंपोर्ट रोक दिया गया। जो लाइब्रेरी में आ चुका है, वह वहीं रहेगा।
import-disk-full = इंपोर्ट रुक गया: डिस्क लगभग भर गई है।
import-failed = गड़बड़ी के कारण इंपोर्ट रुक गया।
import-nothing-new = फ़ोल्डर में कुछ नया नहीं है।
import-result-check = यह सिर्फ़ जाँच है: कुछ बदला नहीं गया
import-result-done = पिछला इंपोर्ट
import-stat-new = नए
import-stat-present = पहले से मौजूद
import-stat-left = छोड़ी गईं
import-settling = अभी कॉपी हो रही फ़ाइलें: { $count }। थोड़ी देर बाद फिर इंपोर्ट करें।
import-recognition-failed = आवाज़ से गाने पहचानने वाली सेवा ने जवाब नहीं दिया। हो सकता है कुछ फ़ाइलें बिना नाम के रह गई हों।
import-left-title = छोड़ी गई फ़ाइलें
import-albums-title = एल्बम और ट्रैक
import-reason-conflict = लाइब्रेरी में इस ट्रैक की दूसरी फ़ाइल है। चुनें कि क्या करना है और फिर इंपोर्ट करें।
import-reason-unknown = न टैग से, न नाम से पता चलता है कि यह कौन सा गाना है।
import-reason-unreadable = फ़ाइल ख़राब है या संगीत नहीं है।
import-reason-not-replaced = लाइब्रेरी की फ़ाइल बदली नहीं जा सकी।
import-reason-failed = फ़ाइल इंपोर्ट नहीं हो सकी।
import-decide-skip = छोड़ें
import-decide-replace = बदलें
import-decide-both = दोनों रखें

## Trimming a track, and the page of long silence

trim-title = काट-छाँट
trim-hint = ट्रैक का सिर्फ़ एक हिस्सा रखें, जैसे लंबे अंत के बिना।
trim-silence-button = ख़ामोशी काटें
trim-choose-button = हिस्सा चुनें
trim-start = शुरुआत
trim-end = अंत
trim-keep = बचेगा: { $start } – { $end } · { $length }
trim-listen-button = सुनें
trim-listen-end-button = अंत सुनें
trim-stop-button = रोकें
trim-question = ट्रैक काटें?
trim-question-hint = हमेशा के लिए कटेगा: { $length }। बोल भी संगीत के साथ खिसकेंगे।
trim-done = हो गया। ट्रैक की नई लंबाई: { $length }
silence-page-title = लंबी ख़ामोशी
silence-page-hint = लंबी ख़ामोशी से शुरू या ख़त्म होने वाले ट्रैक। कटा हुआ हिस्सा वापस नहीं आता।
silence-none = कहीं लंबी ख़ामोशी नहीं है
silence-trim-all-button = सभी काटें
silence-all-question = ये सभी ट्रैक काटें?
silence-all-hint = इनकी लंबी ख़ामोशी हमेशा के लिए कट जाएगी।
silence-all-done = काटे गए ट्रैक: { $count }
silence-all-failed = नहीं काटे जा सके: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = साथ गाएँ
# What there is: times of every word; a copy without the voice
sing-chip-words = शब्द-दर-शब्द
sing-chip-instrumental = बिना आवाज़
sing-open-button = कराओके खोलें
sing-remove-words-button = शब्दों का समय हटाएँ…
sing-remove-instrumental-button = इंस्ट्रुमेंटल हटाएँ…
sing-remove-words-question = शब्दों का समय हटाना है?
sing-remove-instrumental-question = बिना आवाज़ वाला संस्करण हटाना है?
sing-remove-hint = ट्रैक और उसके बोल बने रहेंगे। हटाई गई चीज़ दोबारा बनाई जा सकती है।
sing-removed = हटा दिया गया
# Instead of the text on the page of singing
sing-no-times = अभी पता नहीं कि कौन-सी पंक्ति कब गाई जाती है।
# Labels for screen readers
sing-play = चलाएँ
sing-pause = रोकें
sing-position = ट्रैक में स्थान
# With or without the voice of the singer
sing-version = गायक की आवाज़
sing-without-voice = बिना आवाज़
sing-with-voice = आवाज़ के साथ

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = यह डिवाइस
# What a device is; also its name when nothing else is known
device-kind-browser = ब्राउज़र
device-kind-program = प्रोग्राम
device-kind-android = Android ऐप
# In a browser: a new device is added only from Telegram
device-add-in-telegram = डिवाइस जोड़ने के लिए Telegram में Ownify बॉट को /devices भेजें।
# $name: "Firefox on Linux"
device-added = साइन इन हुआ: { $name }
# $time: "9:41"
device-code-left = { $time } और मान्य
device-code-expired = इस कोड की अवधि ख़त्म हो गई।
device-code-new-button = नया कोड
device-code-copy-button = कोड कॉपी करें
device-code-copied = कोड कॉपी हुआ
sign-in-title = Ownify में साइन इन करें
# Where the code comes from
sign-in-hint = Telegram में Ownify बॉट को /devices भेजें और “डिवाइस जोड़ें” चुनें: वह कोड दिखाएगा।
# Above the field for the code
sign-in-code = कोड
# Above the field for the name
sign-in-device = इस डिवाइस का नाम
# "Firefox on Linux"
sign-in-device-name = { $browser }, { $system }
sign-in-button = साइन इन करें
