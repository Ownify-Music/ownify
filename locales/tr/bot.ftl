### Telegram botunun mesajları. Telegram HTML: yalnızca <b>, <i> ve <code>;
### biçimlendirme dışındaki "<", ">" ve "&" işaretleri &lt; &gt; &amp; olarak yazılır

bot-description =
    🎵 Ownify müzik kitaplığınızla ilgilenir: çevirisiyle birlikte senkronize şarkı sözleri, dengeli ses yüksekliği ve Mini App’te kullanışlı bir kitaplık.

    Bu özel bir bottur: yalnızca sahibinin izin verdiği kişilere yanıt verir.
bot-short-description = Müzik kitaplığınız: senkronize şarkı sözleri, çeviri, dengeli ses yüksekliği.

start-text =
    🎵 <b>Ownify’a hoş geldiniz!</b>

    Ownify müzik kitaplığınızla ilgilenir: senkronize şarkı sözleri ve çevirileri, dengeli ses yüksekliği, Mini App’te kullanışlı bir kitaplık.

help-text =
    📖 <b>Komutlar:</b>
    /start — karşılama mesajı
    /help — bu yardım
    /library — kitaplığı Mini App’te aç
    /artist <code>ad</code> — bir sanatçı hakkında
    /status — son isteğinizin durumu
    /status <code>id</code> — belirli bir isteğin durumu
    /history — istekleriniz; <code>/history kino</code> aradığınızı bulur
    /queue — herkes için süren işlemler
    /retranslate <code>id</code> [force] [lang:xx] — bir isteğin şarkı sözlerini yeniden işle
    /lyrics <code>id</code> <code>parça</code> — bir parçanın sözlerini göster
    /retrylyrics <code>id</code> <code>parça</code> — tek bir parçayı yeniden çevir
    /scan — kitaplığın yeni klasörlerini ekle
    /stats — rakamlarla kitaplık
    /coverage — kitaplığın ne kadarının şarkı sözü var
    /cost — dil modelinin maliyeti
    /settings — çeviri, dil ve tema ayarlarınız
    /devices — oturum açtığınız tarayıcılar ve programlar

    🎶 Müzik eklemek için dosyaları kitaplık klasörüne koyun, sonra /scan gönderin (veya sonraki taramayı bekleyin).

invitation-accepted = 👋 Artık erişiminiz var.
invitation-known = Zaten erişiminiz var: bağlantı başka biri için hâlâ geçerli.
invitation-text =
    🔗 <b>Davet</b>

    { $link }

    Bu bağlantıyı bir kişi kullanabilir; son tarih: { $date }. Bir daha gösterilmez.
invitation-revoked = 🔗 Davet geri alındı: bağlantı artık çalışmıyor.
help-invite = 🔗 /invite — bir kişiye daha erişim veren bağlantı (yöneticisiniz)
help-doctor = 🩺 /doctor — ne çalışıyor, ne ayarlanmamış

## Tüm komutların ortak yanıtları

unknown-message = 🤔 Bu mesajı anlamadım. Yapabildiklerim: /help
backend-down = 🛠 Sunucuya ulaşılamıyor. Lütfen daha sonra yeniden deneyin.
unexpected-error = 💥 Beklenmeyen hata. Ayrıntılar sunucu günlüğüne kaydedildi.
invalid-selection-alert = Geçersiz seçim
something-wrong-alert = Bir şeyler ters gitti
button-expired-alert = Bu düğme artık çalışmıyor
unknown-error = Bilinmeyen hata
list-separator = { ", " }
and-more = …ve { $count } tane daha

## Telegram’daki komut menüsü

start-command = Karşılama mesajı
help-command = Yardım ve komutların kullanımı
library-command = Kitaplığı Mini App’te aç
artist-command = &lt;ad&gt; — bir sanatçı hakkında
status-command = [id] — isteğin durumu (id yoksa sonuncusu)
history-command = Son istekleriniz
queue-command = Herkes için süren işlemler
scan-command = Kitaplığın yeni klasörlerini ekle
stats-command = Kitaplık istatistikleri
coverage-command = Kitaplığın ne kadarının şarkı sözü var
cost-command = Dil modelinin maliyeti
doctor-command = Ne çalışıyor, ne ayarlanmamış
retranslate-command = &lt;id&gt; [force] [lang:kod] — sözleri yeniden işle
lyrics-command = &lt;id&gt; &lt;parça&gt; — parçanın sözlerini göster
retrylyrics-command = &lt;id&gt; &lt;parça&gt; — tek bir parçayı yeniden işle
settings-command = Çeviri, dil, tema

## Mini App

library-menu-button = 📚 Kitaplık
library-open = 📚 Kapaklarıyla kitaplığınız. Mini App’i açmak için aşağıya dokunun.
library-open-button = 📚 Kitaplığı aç
library-not-configured = 🛠 Mini App yapılandırılmamış. Sunucudaki .env dosyasında MINI_APP_URL değerini ayarlayın.

## Sanatçı: /artist

artist-button = 🎤 Sanatçı hakkında
artist-looking-up = 🎤 Sanatçı hakkında bilgi aranıyor…
artist-unknown = Bu sanatçı hakkında henüz bir şey bilinmiyor.
artist-open-button = 📚 Kitaplıkta aç
remote-open-button = 📱 Aç
remote-more-button = 🧩 Daha fazla
remote-started-alert = 🧩 Başladı. Sonuç mesaj olarak gelecek.
remote-settings-text = Değiştirmek için bir değere dokunun.
artist-usage-name = ad

## Kitaplık istatistikleri: /stats

stats-title = 📚 Kitaplığınız
stats-catalog-down = ⚠️ Navidrome yanıt vermedi: şimdilik albüm ve tür bilgisi yok
weekly-hint = Dinleme zamanı gelmiş olabilir mi?
night-title = 🌙 <b>Sessiz saatlerde</b>

clearcache-title = 🧹 Sunucunun hatırladıkları
clearcache-lyrics-hint = İnternette bulunan şarkı sözleri. Bunlar silinirse sonraki arama söz servislerine yeniden sorar.
clearcache-translations-hint = Tamamlanmış çeviriler. Bunlar silinirse aynı şarkılar için yeniden ödeme yapılır.
clearcache-lyrics-button = Sözleri temizle
clearcache-translations-button = Çevirileri temizle
clearcache-done =
    🧹 { $count ->
       *[other] { $count } kayıt silindi
    }

## Kitaplık taraması

scan-started = 🔎 Kitaplık taranıyor… Ne bulduğumu haber vereceğim.
scan-nothing-new = 📚 Kitaplık taraması: yeni bir şey yok.
scan-added =
    { $count ->
        [one] 📚 Kitaplık taraması: { $count } yeni klasör eklendi.
       *[other] 📚 Kitaplık taraması: { $count } yeni klasör eklendi.
    }
scan-single-track = Tek parça
scan-next = 🔎 Sırada her biri için şarkı sözleri ve ses yüksekliği var.
scan-settling =
    { $count ->
        [one] ⏳ { $count } klasör hâlâ kopyalanıyor — sonraki taramada eklenecek.
       *[other] ⏳ { $count } klasör hâlâ kopyalanıyor — sonraki taramada eklenecek.
    }
scan-finished =
    { $count ->
        [one] ✅ Kitaplık taraması bitti: { $count } klasör hazır — şarkı sözleri ve ses yüksekliği tamam.
       *[other] ✅ Kitaplık taraması bitti: { $count } klasör hazır — şarkı sözleri ve ses yüksekliği tamam.
    }
scan-failed = ⚠️ Bunlardan { $count } tanesi başarısız — bkz. /history.
inbox-title = 📥 İçe aktarma tamamlandı
inbox-nothing-new = 📥 İçe aktarma tamamlandı: yeni bir şey yok
inbox-tracks = Yeni parçalar: { $count }
inbox-present = Zaten kitaplıkta: { $count }
inbox-left = ⚠️ Atlanan: { $count }. Nedenleri Mini App'te.
inbox-stopped-cancelled = ⏹ İçe aktarma durduruldu.
inbox-stopped-disk-full = ⚠️ İçe aktarma yarıda kaldı: disk neredeyse dolu.
inbox-stopped-failed = ⚠️ İçe aktarma bir hata yüzünden yarıda kaldı.

## İstekler: /status ve /history

status-queued = Kuyrukta
status-queued-emoji = ⏳
status-importing = İçe aktarılıyor
status-importing-emoji = 📚
status-imported = İçe aktarıldı, şarkı sözleri işleniyor
status-imported-emoji = 📥
status-processing_lyrics = Şarkı sözleri işleniyor
status-processing_lyrics-emoji = 📝
status-completed = Tamamlandı
status-completed-emoji = ✅
status-completed_partial = Tamamlandı (kısmen)
status-completed_partial-emoji = ✅
status-failed = Başarısız
status-failed-emoji = ❌
status-cancelled = İptal edildi
status-cancelled-emoji = 🚫
request-status = ℹ️ Durum: { $status }
request-status-usage = Kullanım: <code>/status</code> — son isteğiniz veya <code>/status &lt;istek id&gt;</code> — istek kartındaki 32 karakterlik id.
no-requests = 📭 Henüz isteğiniz yok.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Hiçbir şey bulunamadı.
history-page = Sayfa { $page }/{ $pages }
queue-title = ⏳ <b>Herkes için sürenler</b>
queue-empty = ✅ Şu anda süren bir işlem yok.
queue-percent = %{ $percent }
queue-own = 👤 siz
queue-more = … ve { $count } tane daha

## Shared links

shared-gone = Şu anda kitaplıkta değil.
shared-request-button = ➕ İste
shared-requested = ⏳ İstek alındı.
retry-button = 🔁 Yeniden dene
retry-started = 🔁 Yeniden deneniyor…
status-delete-button = 🗑 Kitaplıktan sil
deletion-ask-again = Bu soru eskidi: lütfen yeniden kontrol edin
request-failed = ❌ İstek <i>{ $stage }</i> aşamasında başarısız oldu: { $error }
lossy-format = ⚠️ Kayıplı biçim: { $format }
lossy-format-unknown = ⚠️ Kayıplı biçim

## Bir parçanın sözleri: ne oldu

lyrics-status-pending = bekliyor
lyrics-status-not_found = şarkı sözü bulunamadı
lyrics-status-translated = çevrildi
lyrics-status-translated_low_quality = çevrildi (kısmen)
lyrics-status-failed = başarısız
lyrics-status-instrumental = enstrümantal
lyrics-status-untranslated = çevrilmedi

## Şarkı sözlerinin işlenmesi

lyrics-started =
    { $count ->
        [one] 🔎 Şarkı sözleri aranıyor ve çevriliyor: <b>{ $artist } — { $title }</b> <i>({ $count } parça)</i>
       *[other] 🔎 Şarkı sözleri aranıyor ve çevriliyor: <b>{ $artist } — { $title }</b> <i>({ $count } parça)</i>
    }
retranslation-complete = 🔄 Yeniden çeviri tamamlandı.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: { $count } parça kaydedildi ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: { $count } parça kaydedildi ({ $details })
    }
lyrics-kind-synced = senkronize sözler
lyrics-kind-plain = senkronize olmayan sözler
lyrics-kind-mixed = { $synced } senkronize, { $plain } senkronize değil
lyrics-count-instrumental = { $count } enstrümantal
lyrics-count-translated = { $count } çevrildi
lyrics-all-translated = çevrildi
lyrics-problems = ⚠️ Sözü bulunamayan: { $not_found }, başarısız: { $failed }
lyrics-problems-partial = ⚠️ Sözü bulunamayan: { $not_found }, başarısız: { $failed }, kısmen çevrilen: { $partial }
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ Albümde { $count } parça eksik
       *[other] ⚠️ Albümde { $count } parça eksik
    }
lyrics-untranslated = 🌐 Çevrilmeyen: { $count } — orijinal sözler kaydedildi
translate-tracks-button =
    { $count ->
        [one] 🌐 Çevir ({ $count } parça)
       *[other] 🌐 Çevir ({ $count } parça)
    }
lyrics-track-retried =
    🔄 Parça { $number }, yeniden çeviri: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Kullanım: { $usage }

    Örnek: { $example }
command-usage-examples =
    Kullanım: { $usage }

    Örnekler:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Durum: { $status } · Dil: { $language }
lyrics-unknown = bilinmiyor
lyrics-truncated = ⋯ kısaltıldı
lyrics-retry-started = 🔄 Yeniden çevriliyor: <code>{ $id }</code>, parça { $number }. Bitince haber vereceğim.
retranslate-started =
    { $count ->
        [one] 🔄 <code>{ $id }</code> için yeniden çeviri başladı: { $count } parça kuyrukta (zaten güncel: { $skipped }). Bitince haber vereceğim.
       *[other] 🔄 <code>{ $id }</code> için yeniden çeviri başladı: { $count } parça kuyrukta (zaten güncel: { $skipped }). Bitince haber vereceğim.
    }
choose-language = 🌐 Çeviri dilini seçin:
retranslate-all-button = ⚡ Tümünü yeniden çevir

## /settings

settings-title = ⚙️ <b>Ayarlar</b>
settings-default-mark = <i>varsayılan</i>
settings-translation =
    { $value ->
        [manual] 🌐 Çeviri: elle (“🌐 Çevir” düğmesi)
        [off] 🌐 Çeviri: kapalı
       *[auto] 🌐 Çeviri: otomatik
    }
settings-translation-locked = 🌐 Çeviri: kapalı — { $reason }
settings-language = 🗣 Dil: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Şarkı sözleri: orijinal + çeviri
       *[translated] 📝 Şarkı sözleri: yalnızca çeviri
    }
settings-romanize =
    { $value ->
        [on] 🈁 CJK için Latin harfleri: açık
       *[off] 🈁 CJK için Latin harfleri: kapalı
    }
settings-quiet = 🌙 Sessiz saatler: { $hours }
settings-quiet-off = kapalı
settings-interface = 🌍 Arayüz: { $language }
settings-interface-follows = <i>Telegram’daki gibi</i>
settings-theme =
    { $value ->
        [light] 🎨 Mini App teması: açık
        [dark] 🎨 Mini App teması: koyu
       *[system] 🎨 Mini App teması: cihazdaki gibi
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Elle çeviriye geç
       *[auto] 🌐 Otomatik çeviriye geç
    }
settings-language-button = 🗣 Dil
settings-mode-button = 📝 Şarkı sözleri
settings-messages-button = 🔔 Mesajlar
settings-romanize-button =
    { $target ->
        [on] 🈁 Latin harflerini aç
       *[off] 🈁 Latin harflerini kapat
    }
settings-interface-button = 🌍 Arayüz
settings-interface-telegram-button = Telegram’daki gibi
settings-default-button = ↩️ Varsayılan
settings-back-button = ‹ Geri
settings-saved-alert = ✅ Kaydedildi
settings-language-menu =
    🗣 <b>Çeviri dili</b>
    Aşağıdan seçin veya iki harfli herhangi bir kodla <code>/settings language xx</code> gönderin.
settings-language-usage = Kullanım: <code>/settings language xx</code> — iki harfli dil kodu, örneğin <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Şarkı sözleri</b>
    Yalnızca çeviri mi, yoksa orijinal satır ile çevirisi mi?
settings-mode-translated-button = Yalnızca çeviri
settings-mode-bilingual-button = Orijinal + çeviri
settings-messages-menu =
    🔔 <b>Mesajlar</b>
    Bir türü açmak veya kapatmak için dokunun. Sorular ve hatalar her zaman gelir.

    🌙 Sessiz saatlerde yalnızca sorular, sessizce gelir. Gerisi sabah tek bir mesajda toplanır. Saat, sunucunun saatidir.
settings-interface-menu =
    🌍 <b>Arayüz</b>
    Botun ve Mini App’in dili ile Mini App’in teması.
settings-interface-machine = * makine çevirisi: bazı ifadeler tuhaf gelebilir
settings-theme-system-button = 📱 Cihazdaki gibi
settings-theme-light-button = ☀️ Açık
settings-theme-dark-button = 🌙 Koyu
server-button = 🛠 Sunucu
server-title =
    🛠 <b>Sunucu</b>
    Bu ayarlar herkes için geçerlidir.
server-translation =
    { $value ->
        [on] 🌐 Çeviri: açık
       *[off] 🌐 Çeviri: kapalı
    }
server-translation-button =
    { $target ->
        [on] 🌐 Çeviriyi aç
       *[off] 🌐 Çeviriyi kapat
    }
server-defaults-title = Kişi kendisi seçene kadar:
server-language-as-interface = arayüzle aynı
server-language-menu =
    🗣 <b>Çeviri dili</b>
    Dil seçmemiş kişiler için.
server-interface-menu =
    🌍 <b>Arayüz</b>
    Telegram’ı Ownify’da olmayan bir dilde kullananlar için.
server-limits-button = 🚦 Sınırlar
server-limits-menu =
    🚦 <b>Sınırlar</b>
    Yöneticiler dışında herkes için.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Bütün sunucu için:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Kitaplığın şarkı sözleri</b>
coverage-synced = Eşzamanlı
# Lyrics without a time for the lines
coverage-plain = Eşzamansız
coverage-instrumental = Enstrümantal
coverage-missing = Sözü yok
coverage-translated = Çevrilmiş
# Above the names of the lyrics services
coverage-providers = Nereden geldiler
coverage-empty = Henüz sayılacak parça yok.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>Dil modelinin bugünkü bütçesinin %{ $percent } kadarı harcandı</b>: { $spent } / { $budget }
budget-spent = 💸 <b>Dil modelinin bugünkü bütçesi bitti</b>: { $spent } / { $budget }. Yeni sözler yarına kadar özgün dilinde kalır.
service-degraded = 🔴 <b>{ $name }</b>: çalışmıyor
service-recovered = 🟢 <b>{ $name }</b>: yeniden çalışıyor
service-was-down = Çalışmadığı süre: { $minutes } dk

## Long silence was found

silence-title = Uzun sessizlik
silence-question = Kırpılsın mı? Müzik değişmez ama kesilen bölüm geri getirilemez.
silence-working = Kırpılıyor…
silence-trimmed = Tamam, kesilen sessizlik: { $length }
silence-failed = Kırpılamadı: { $titles }
silence-left = Sessizlik kalıyor. Bir daha sorulmayacak.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Telegram dışında açık oturumlar
# Answer in a group
devices-private = 🔐 Cihazlar yalnızca benimle özel sohbette gösterilir.
# Above the code
device-code-title = Yeni cihaz için kod
# Of the server, or of the new device: "192.0.2.1"
device-address = Adres: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Buradaki kod artık çalışmıyor. Yenisi: /devices
device-signed-in = Yeni bir cihazda oturum açıldı
# Signs the new device out
device-not-me-button = Bu ben değildim
# To an administrator. $count is at least 100
device-codes-guessed = Birisi giriş kodlarını deniyor: birkaç dakikada { $count } yanlış kod. Kod böyle tahmin edilemez, ancak sürerse sunucunuza kimin eriştiğine bakın.
