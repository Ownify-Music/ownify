### Mini App ekranları. Düz metin; <link>…</link> gibi bir etiket, ekranın bir
### öğeye dönüştürdüğü bölümü gösterir ve her çeviride kalır.

## Hatalar

error-unreachable = Ownify yanıt vermiyor. Lütfen yeniden deneyin.
error-session-expired = Oturumun süresi doldu. Uygulamayı Telegram’dan yeniden açın.
error-unexpected = Bir şeyler ters gitti. Lütfen yeniden deneyin.

## Kapaklardaki etiketler

cover-hi-res = Hi-Res
cover-lossy = Kayıplı

## Var olmayan sayfa

not-found-title = Sayfa bulunamadı
not-found-hint = Uygulamanın bu bölümü sunucuda kapalı veya bağlantı eski.
not-found-home-button = Ana sayfaya git

## Gezinme

nav-home = Ana sayfa
nav-library = Kitaplık
nav-search = Ara
nav-queue = Kuyruk
nav-settings = Ayarlar

nav-more = Daha fazla

nav-label = Uygulamanın sayfaları
nav-back = Geri

nav-queue-waiting =
    { $count ->
        [one] { $count } istek yanıtınızı bekliyor
       *[other] { $count } istek yanıtınızı bekliyor
    }

## Birden çok yerde kullanılanlar

open = Aç
close = Kapat

more-actions = Diğer işlemler
remote-actions-button = Daha fazla
remote-done = Tamam: { $action }
load-more-button = Daha fazla göster
clear-filters-button = Filtreleri temizle
select-button = Seç
selection-count = Seçilen: { $count }
names-more = ve { $count } tane daha
picker-search = Ara
picker-nothing = Eşleşen yok
search-clear = Aramayı temizle

setting-default = varsayılan
setting-reset-button = Varsayılana dön

step-of = { $step }/{ $count } · { $name }

## İsteğin durumu, küçük bir etikette

request-status-queued = Kuyrukta
request-status-importing = İçe aktarılıyor
request-status-imported = İçe aktarıldı
request-status-processing_lyrics = Şarkı sözleri
request-status-completed = Tamamlandı

request-status-completed_partial = Kısmen
request-status-failed = Başarısız
request-status-cancelled = İptal edildi

## Parçanın sözleri, küçük bir etikette

lyrics-chip-translated = Çevrildi
lyrics-chip-translated_low_quality = Kısmen çevrildi

lyrics-chip-untranslated = Yalnızca orijinal
lyrics-chip-instrumental = Enstrümantal
lyrics-chip-not_found = Söz bulunamadı
lyrics-chip-pending = Bekliyor
lyrics-chip-failed = Başarısız

lyrics-synced = senkronize

track-not-requested = istek dışında

## Şarkı sözleri: neler yapılabilir

lyrics-translate-button =
    { $count ->
        [one] { $count } parçayı çevir
       *[other] { $count } parçayı çevir
    }
lyrics-language-title = Çeviri dili
lyrics-retry-button = Sözleri yeniden dene
lyrics-retry-hint = Bulunamayan şarkı sözlerini yeniden arar ve henüz iyi bir çevirisi olmayanları çevirir.
lyrics-replace-title = Düzeltilen sözler değiştirilsin mi?
lyrics-edited-chip = Düzenlendi
lyrics-edit-hint = Düzeltmek için bir satıra dokunun
lyrics-line-original = Orijinal
lyrics-line-translation = Çeviri
lyrics-line-text = Metin
lyrics-line-saved = Satır kaydedildi
lyrics-line-conflict = Sözler bu arada değişti. Satır şimdi şöyle:
save-button = Kaydet
discard-button = Kaydetme
discard-title = Kaydetmeden kapatılsın mı?
discard-hint = Yazdıklarınız kaybolur.
lyrics-retranslate-button = Yeniden çevir…
lyrics-retranslate-hint = Tüm parçaları istediğiniz dile yeniden çevirir.
lyrics-run-started =
    { $count ->
        [one] { $count } parçanın sözleri işleniyor
       *[other] { $count } parçanın sözleri işleniyor
    }

## Albümün dosyaları

album-gapless = Kesintisiz albüm

album-not-continuous = Parçalar arası boşluklu

## Ana sayfa

home-greeting = Merhaba, { $name }!

stat-artists =
    { $count ->
        [one] sanatçı
       *[other] sanatçı
    }
stat-albums =
    { $count ->
        [one] albüm
       *[other] albüm
    }
stat-tracks =
    { $count ->
        [one] parça
       *[other] parça
    }
home-library-unavailable = Kitaplık istatistikleri alınamıyor
home-library-unavailable-hint = Navidrome yanıt vermedi. İstekler ve ayarlar çalışmaya devam ediyor.
home-in-progress = Sürüyor
home-open-queue = Kuyruğu aç
home-weekly-open = Yeniden dinle
home-newest = En yeni albümler
home-all-albums = Tüm albümler

## Kitaplık

library-title = Kitaplık

library-views = Ne gösterilsin
library-albums = Albümler
library-artists = Sanatçılar
library-empty-title = Kitaplığınız boş
library-empty-hint = Albümleri sunucudaki müzik klasörüne koyun, sonra tarayın.
scan-button = Kitaplığı tara
scan-running-button = Taranıyor…
library-scan-added =
    { $count ->
        [one] { $count } yeni klasör eklendi: sırada şarkı sözleri ve ses yüksekliği var.
       *[other] { $count } yeni klasör eklendi: sırada şarkı sözleri ve ses yüksekliği var.
    }
library-scan-nothing-new = Kitaplık klasöründe yeni bir şey yok.
library-scan-settling =
    { $count ->
        [one] { $count } klasör hâlâ kopyalanıyor: daha sonra yeniden tarayın.
       *[other] { $count } klasör hâlâ kopyalanıyor: daha sonra yeniden tarayın.
    }

album-order = Albümlerin sırası
album-order-newest = En yeni
album-order-recent = Son çalınanlar

album-order-frequent = Sık çalınanlar
album-order-random = Rastgele
album-order-by-name = A–Z

genre-filter = Tür
genre-any = Tüm türler

quality-filter = Biçim
quality-any = Tüm biçimler
quality-hires = Hi-Res
quality-lossless = Kayıpsız
quality-lossy = Kayıplı
albums-none-match = Eşleşen albüm yok
albums-none-played = Henüz bir şey çalınmadı
albums-none-played-hint = Oynatıcı, dinlediklerinizi Ownify'ın kullandığı hesapla Navidrome'a bildirdiğinde albümler burada görünür.

artists-index = Harfe göre sanatçılar

## Sanatçı

artist-in-library = Kitaplığınızda
artist-empty = Bu sanatçıdan henüz bir şey yok
artist-about = Sanatçı hakkında
artist-genres-source = Türler: { $source }
artist-library-chip = Kitaplıkta
show-more-button = Daha fazla göster
show-less-button = Daha az göster

## Albüm

album-label = Albüm
album-disc = Disk { $number }
album-lyrics-title = Şarkı sözleri
album-lyrics-untranslated =
    { $count ->
        [one] { $count } parçada yalnızca orijinal sözler var
       *[other] { $count } parçada yalnızca orijinal sözler var
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } parçanın sözleri yok
       *[other] { $count } parçanın sözleri yok
    }
album-lyrics-complete = Burada eksik yok.
album-from-request = İsteğinizden
album-from-scan = Kitaplık taramasında bulundu
album-open-request = İsteği aç
delete-album-button = Albümü sil…
delete-track-button = Parçayı sil…

## Arama

search-field = Kitaplığınızda arayın

search-field-links = Sanatçı, albüm, şarkı veya bağlantı
search-button = Ara
search-send-link-button = Bağlantıyı gönder
search-too-short = En az { $min } karakter yazın.
search-too-long = Arama en fazla { $max } karakter olabilir.
search-in-library = Kitaplığınızda
search-none-in-library = Kitaplığınızda bir şey bulunamadı.

search-kind-artist = Sanatçı
search-kind-song = Şarkı
search-empty-title = Kitaplığınızda arayın
search-empty-hint = Sahip olduğunuz sanatçıları, albümleri ve şarkıları bulun.
search-link-hint = Bağlantılarla arama yapılamaz: sanatçı, albüm veya şarkı yazın.

## Kuyruk ve geçmiş

queue-views = Gösterilecek istekler
queue-active = Etkin
queue-everyone = Herkes
queue-history = Geçmiş
queue-empty-title = Süren işlem yok
queue-empty-hint = İçe aktarmalar ve şarkı sözü işlemleri burada görünür.
queue-everyone-empty = Sunucuyu kullanan herkesin istekleri burada görünür.
queue-somebody = Biri
queue-recent = Son tamamlananlar
queue-all-history = Tüm geçmiş
queue-select = Bir istek seçin
history-field = Sanatçı veya başlık, herhangi bir alfabeyle

history-filter = Durum
history-any-status = Tüm durumlar
history-none-match = Eşleşen istek yok
history-empty-title = Henüz istek yok

## İstek

request-kind-album = Albüm
request-kind-track = Parça
request-kind-playlist = Çalma listesi
request-kind-scan = Kitaplık taraması
request-open-album-button = Kitaplıkta aç
share-title = Paylaş
share-hint = Bağlantıyı yalnızca bu sunucuya erişimi olanlar açabilir.
request-retried = İstek yeniden gönderildi
request-no-tracks = Parçalar kitaplığa eklenince burada görünür.

## Ölçülen değerleriyle parçanın sesi

sound-loudness = Ses yüksekliği
sound-track-gain = Parça kazancı
sound-album-gain = Albüm kazancı
sound-peak = Tepe

sound-padding = Gecikme / dolgu

sound-silence = Sessizlik, ms
sound-not-analyzed = Ses yüksekliği henüz ölçülmedi.
sound-range = Ses yüksekliği aralığı
sound-bit-depth = Bit derinliği
sound-sample-rate = Örnekleme hızı
sound-bitrate = Bit hızı
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = Parça { $number }
track-position-disc = Parça { $number } · disk { $disc }
track-sound-title = Ses
track-sound-analyzed = Ölçüldü
track-sound-pending = Ölçüm bekliyor
track-sound-unknown = Ölçülmedi
track-sound-pending-hint = Dosya, kütüphaneye geldikten kısa süre sonra ölçülür.
track-sound-unknown-hint = Kütüphane taraması bu albümü henüz bulmadı.
track-gain-hint = ReplayGain destekli bir oynatıcı, tüm müzik eşit yükseklikte çalsın diye sesi bu kadar açar veya kısar.
track-lyrics-all = Tüm metni göster
track-similar-title = Benzer parçalar
track-similar-source = ListenBrainz verilerine göre
track-in-library = Kütüphanede
track-in-queue = Kuyrukta

## Ayarlar

settings-group-messages = Bildirimler
notify-lyrics-hint = Buradan istediğiniz şey hazır olduğunda. Sohbetteki istekler her zaman orada yanıtlanır.
notify-scans-hint = Düzenli taramanın bulduğu yenilikler ve parçalardaki uzun sessizlikler
quiet-title = Sessiz saatler
quiet-hint = Sessiz saatlerde yalnızca sorular, sessizce gelir. Gerisi sabah tek bir mesajda toplanır. Saat, sunucunun saatidir.
quiet-from = Başlangıç
quiet-to = Bitiş
settings-weekly-hint = Haftada bir, unutmuş olabileceğiniz bir albüm hakkında sessiz bir mesaj
settings-group-interface = Arayüz
settings-interface-language = Arayüz dili
settings-interface-language-hint = Uygulama ve bot

settings-as-in-telegram = Telegram’daki gibi

settings-machine-translated = makine çevirisi
settings-look = Tema

theme-system = Sistem
theme-light = Açık
theme-dark = Koyu
settings-group-lyrics = Şarkı sözleri
settings-translate = Çeviri
settings-translate-hint = Elle: siz “çevir” düğmesine dokunana kadar sözler orijinal dilinde kalır.
translate-auto = Otomatik
translate-manual = Elle
settings-lyrics-language = Şarkı sözü dili
settings-lyrics-language-hint = Şarkı sözleri bu dile çevrilir

glossary-title = Sözlük
glossary-about = Bir sanatçının her zaman aynı çevrilen sözcükleri
glossary-lead = Buradaki terimler bu sanatçı için her zaman aynı çevrilir. Bu sunucudaki herkes onları paylaşır.
glossary-artist = Sanatçı
glossary-choose = Sanatçı seç
glossary-terms = Terim sayısı: { $count }
glossary-empty = Henüz terim yok.
glossary-empty-hint = Adları, yerleri ve yinelenen imgeleri eklemeye değer.
glossary-add-button = Terim ekle
glossary-add-line = Sözlüğe ekle
glossary-note = Not (isteğe bağlı)
glossary-note-example = samimi hitap
glossary-saved = Terim kaydedildi
glossary-affected = Bunu içeren çevrilmiş şarkı sayısı: { $count }. Uygulamak için albümlerini yeniden çevirin.
glossary-hints-title = Farklı çevrilenler
glossary-hints-lead = Bu satırlar birkaç şarkıda geçiyor. Terim yapmak için birine dokunun.
glossary-delete-title = Bu terim silinsin mi?
glossary-delete-hint = Onunla yapılan çeviriler olduğu gibi kalır.

storage-area-library = Kitaplık
storage-area-backups = Yedekler
storage-area-import = İçe aktarılmayı bekleyenler
storage-area-cleanable = Boşaltılabilir: { $size }
storage-scan = Yeni müzik arama
storage-scan-every = { $hours } saatte bir
storage-scan-manual = başlangıçta ve elle
storage-clean-button = Temizle
storage-clean-title = Disk temizlensin mi?
storage-clean-hint = Geçici dosyalar ve yarıda kalan işlerin artıkları silinir. Kitaplıktaki müzik kalır.
storage-clean-done = Boşaltılan: { $size }

server-settings-title = Sunucu ayarları
server-settings-hint = Bu ayarlar herkes için geçerlidir.
server-translate-hint = Kapalıyken kimsenin şarkı sözleri çevrilmez.
server-group-defaults = Seçim yapmamış kişiler için
server-as-interface = Arayüzle aynı
server-interface-language-hint = Telegram’ı Ownify’da olmayan bir dilde kullananlar için.
server-group-limits = Kişi başına sınırlar
limit-requests-hint = Bir çalma listesi veya içe aktarma tek istek sayılır.
limit-tokens-hint = Bir şarkı yaklaşık 2000 harcar. Sınır dolunca sözler çevrilmeden kalır.
limit-as-server = Herkesle aynı: { $value }

settings-group-administration = Yönetim
people-title = Kişiler
people-hint = Botu ve Mini App’i kimler kullanabilir
people-you-chip = siz
people-admin = Yönetici
people-named = Sunucu ayarlarında tanımlı
people-use-today = Bugün: istek { $requests }, çeviri tokenı { $tokens }
people-limits-button = Sınırlar
people-limits-title = Sınırlar: { $name }
people-joined = Davetle, { $date }
people-unnamed = Kullanıcı { $id }
people-remove-button = Çıkar
people-remove-title = { $name } için erişim kapatılsın mı?
people-remove-hint = Bot ve Mini App bir dakika içinde yanıt vermeyi bırakır. Müzik ve geçmiş kalır.
people-removed = Erişim kapatıldı: { $name }
invitations-open = Açık davetler
invitation-until = Son gün: { $date }
invitation-made = Oluşturuldu: { $date }
invitation-made-by = { $name }, { $date }
invitation-new-button = Yeni davet
invitation-title = Davet
invitation-hint = Bu bağlantıyı bir kişi kullanabilir; son tarih: { $date }. Bir daha gösterilmez.
invitation-revoked-toast = Bağlantı artık çalışmıyor
link-copy-button = Bağlantıyı kopyala
link-copied = Bağlantı kopyalandı
link-no-bot = Botun adresi henüz bilinmiyor: botu başlatıp sayfayı yeniden açın.

settings-lines = Satırlar
lines-translated = Yalnızca çeviri
lines-bilingual = Orijinal + çeviri
settings-romanized = CJK için Latin harfleri
settings-romanized-hint = Çince, Japonca ve Korece satırlara Latin harfleriyle okunuşunu ekler
settings-group-about = Hakkında
about-version = Sürüm
about-modules = Modüller

about-no-modules = yok
about-changes = Yenilikler
about-changes-button = Değişiklik günlüğü

## Configuration check

checks-again-button = Yeniden denetle
checks-just-now = Az önce denetlendi
server-budget-hint = Bütün sunucu için. Bitince ertesi güne kadar hiçbir şey çevrilmez.

## Import of own files

import-title = İçe aktarma
import-hint = Sunucudaki bir klasörden kendi dosyalarınız
import-intro = Ownify etiketleri ve dosya adlarını okur, müziği kitaplığa yerleştirir, sözleri ve kapakları ekler. Sunucudaki klasör:
import-open-files-button = Dosyaları aç
import-originals = Asıl dosyalar
import-originals-keep = Kalsın
import-originals-move = Taşınsın
import-originals-keep-hint = Klasörde kalır. Kitaplıkla birlikte iki kat yer kaplayabilir.
import-originals-move-hint = Kitaplığa girince klasörden çıkar. Büyük arşivler için en iyisi.
import-translate = Sözleri çevir
import-translate-hint = Dil modeline istek harcar. Albümü daha sonra da çevirebilirsiniz.
import-start-button = İçe aktar
import-check-button = Önce kontrol et
import-stop-button = Durdur
import-checking = Dosyalar inceleniyor
import-running = İçe aktarılıyor
import-cancelled = İçe aktarma durduruldu. Kitaplığa girenler orada kalır.
import-disk-full = İçe aktarma yarıda kaldı: disk neredeyse dolu.
import-failed = İçe aktarma bir hata yüzünden yarıda kaldı.
import-nothing-new = Klasörde yeni bir şey yok.
import-result-check = Yalnızca kontrol: hiçbir şey değişmedi
import-result-done = Son içe aktarma
import-stat-new = Yeni
import-stat-present = Zaten kitaplıkta
import-stat-left = Atlanan
import-settling = Hâlâ kopyalanan dosyalar: { $count }. Biraz sonra yeniden içe aktarın.
import-recognition-failed = Şarkıları sesinden tanıyan hizmet yanıt vermedi. Bazı dosyalar adsız kalmış olabilir.
import-left-title = Atlananlar
import-albums-title = Albümler ve parçalar
import-reason-conflict = Kitaplıkta bu parçanın başka bir dosyası var. Ne yapılacağını seçin ve yeniden içe aktarın.
import-reason-unknown = Etiketler de dosya adı da bunun hangi şarkı olduğunu söylemiyor.
import-reason-unreadable = Dosya bozuk ya da müzik değil.
import-reason-not-replaced = Kitaplıktaki dosya değiştirilemedi.
import-reason-failed = Dosya içe aktarılamadı.
import-decide-skip = Atla
import-decide-replace = Değiştir
import-decide-both = İkisi de kalsın

## Trimming a track, and the page of long silence

trim-title = Kırpma
trim-hint = Parçanın yalnızca bir bölümü kalsın, örneğin uzun bir son olmadan.
trim-silence-button = Sessizliği kırp
trim-choose-button = Bölüm seç
trim-start = Başlangıç
trim-end = Bitiş
trim-keep = Kalan: { $start } – { $end } · { $length }
trim-listen-button = Dinle
trim-listen-end-button = Sonunu dinle
trim-stop-button = Durdur
trim-question = Parça kırpılsın mı?
trim-question-hint = Kalıcı olarak kesilecek: { $length }. Şarkı sözleri de birlikte kayar.
trim-done = Kırpıldı. Parçanın yeni süresi: { $length }
silence-page-title = Uzun sessizlik
silence-page-hint = Uzun bir sessizlikle başlayan veya biten parçalar. Kesilen bölüm geri getirilemez.
silence-none = Uzun sessizlik yok
silence-trim-all-button = Tümünü kırp
silence-all-question = Bu parçaların tümü kırpılsın mı?
silence-all-hint = Uzun sessizlikleri kalıcı olarak kesilecek.
silence-all-done = Kırpılan parça: { $count }
silence-all-failed = Kırpılamayan: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Birlikte söyle
# What there is: times of every word; a copy without the voice
sing-chip-words = Kelime kelime
sing-chip-instrumental = Vokalsiz
sing-open-button = Karaokeyi aç
sing-remove-words-button = Kelime zamanlarını sil…
sing-remove-instrumental-button = Enstrümantali sil…
sing-remove-words-question = Kelimelerin zamanları silinsin mi?
sing-remove-instrumental-question = Vokalsiz sürüm silinsin mi?
sing-remove-hint = Parça ve sözleri kalır. Silinen yeniden oluşturulabilir.
sing-removed = Silindi
# Instead of the text on the page of singing
sing-no-times = Hangi satırın ne zaman söylendiği henüz bilinmiyor.
# Labels for screen readers
sing-play = Çal
sing-pause = Duraklat
sing-position = Parçadaki konum
# With or without the voice of the singer
sing-version = Şarkıcının sesi
sing-without-voice = Vokalsiz
sing-with-voice = Vokalli

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Bu cihaz
# What a device is; also its name when nothing else is known
device-kind-browser = Tarayıcı
device-kind-program = Program
device-kind-android = Android uygulaması
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Cihaz eklemek için Telegram’da Ownify botuna /devices gönderin.
# $name: "Firefox on Linux"
device-added = Oturum açıldı: { $name }
# $time: "9:41"
device-code-left = Kalan süre: { $time }
device-code-expired = Bu kodun süresi doldu.
device-code-new-button = Yeni kod
device-code-copy-button = Kodu kopyala
device-code-copied = Kod kopyalandı
sign-in-title = Ownify’da oturum açın
# Where the code comes from
sign-in-hint = Telegram’da Ownify botuna /devices gönderin ve “Cihaz ekle”yi seçin: bot bir kod gösterir.
# Above the field for the code
sign-in-code = Kod
# Above the field for the name
sign-in-device = Bu cihazın adı
# "Firefox on Linux"
sign-in-device-name = { $browser }, { $system }
sign-in-button = Oturum aç
