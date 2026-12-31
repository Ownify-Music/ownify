### Bot ile Mini App’in ortak metinleri. Düz metin, biçimlendirme yok.

retry = Yeniden dene
unknown = Bilinmiyor
artist-albums =
    { $count ->
        [one] Kitaplıkta { $count } albüm
       *[other] Kitaplıkta { $count } albüm
    }
artist-similar = Benzer sanatçılar
album-count =
    { $count ->
        [one] { $count } albüm
       *[other] { $count } albüm
    }
track-count =
    { $count ->
        [one] { $count } parça
       *[other] { $count } parça
    }
artist-count =
    { $count ->
        [one] { $count } sanatçı
       *[other] { $count } sanatçı
    }
stats-lyrics = Sözler: { $translated } çevrildi, { $synced } eşzamanlı
stats-size = Diskte { $size }
weekly-title = Haftanın albümü
notify-lyrics = Mini App istekleri
notify-scans = Kitaplık taramaları

## Bir şeyin neden reddedildiği veya başarısız olduğu. id’nin sonu backend kodudur.

problem-auth_invalid = Erişim doğrulanamadı. Mini App’i Telegram’dan yeniden açın; işe yaramazsa sunucu ayarlarını kontrol edin.
problem-user_not_allowed = Ownify’a erişiminiz yok
problem-not_owner = Bu, başka bir kullanıcıya ait
problem-admin_only = Bunu yalnızca bir yönetici yapabilir
problem-invitation_invalid = Bu davet artık geçerli değil. Yenisini isteyin.
problem-nothing_shared = Bu bağlantı bir yere gitmiyor: müzik silinmiş olabilir.
problem-user_not_found = Bu kişinin artık erişimi yok
problem-not_removable = Bu kişi sunucunun ayar dosyasında yer alıyor
problem-request_not_found = Böyle bir istek yok
problem-track_not_found = Bu istekte böyle bir parça yok
problem-lyrics_not_found = Bu parça için kayıtlı şarkı sözü yok
problem-lyrics_changed = Şarkı sözleri bu arada değişti
problem-lyrics_busy = Bu parçanın sözleri üzerinde çalışılıyor
problem-invalid_line = Bu metin şarkı sözü satırı olamaz
problem-lyrics_edited = Bu sözler elle düzeltildi
problem-lyrics_not_written = Şarkı sözü dosyası yazılamıyor
problem-invalid_range = Parçadan en az 5 saniye kalmalı ve bir bölüm kesilmeli
problem-track_changed = Parça bu arada değişti. Bir kez daha bakın.
problem-trim_failed = Parça kırpılamadı. Dosya olduğu gibi duruyor.
problem-invalid_term = Bu, sözlük terimi olamaz
problem-glossary_full = Bu sanatçı için en fazla terim sayısına ulaşıldı
problem-term_not_found = Böyle bir terim artık yok
problem-library_item_not_found = Bu, kitaplıkta yok
problem-artist_not_found = Böyle bir sanatçı yok
problem-invalid_request = İstekte bir sorun var: kontrol edip yeniden deneyin
problem-invalid_setting = Bu değere izin verilmiyor
problem-already_running =
    { $what ->
        [lyrics] Şarkı sözleri zaten işleniyor: bitmesini bekleyin
        [audio] Ses yüksekliği analizi zaten sürüyor
        [request] Aynı istek zaten işleniyor
        [scan] Kitaplık zaten taranıyor: sonuç birazdan gelecek
       *[other] Bu işlem zaten sürüyor
    }
problem-wrong_state = İstek hâlâ sürüyor: bitmesini bekleyin
problem-not_retryable = Yalnızca başarısız bir istek yeniden denenebilir
problem-album_busy = Bir istek hâlâ bu dosyalar üzerinde çalışıyor: bitmesini bekleyin
problem-cleanup_running = Temizlik zaten sürüyor
problem-not_registered = Ownify bu dosyaları henüz tanımıyor. Kitaplığı tarayıp yeniden deneyin
problem-no_tracks = Bu isteğin kitaplıkta parçası yok
problem-up_to_date = Şarkı sözleri zaten güncel
problem-translation_disabled = Bu sunucuda çeviri kapalı
problem-weekly_album_disabled = Bu sunucuda haftanın albümü kapalı
problem-rate_limited =
    { $seconds ->
        [one] Çok fazla istek: { $seconds } saniye sonra yeniden deneyin
       *[other] Çok fazla istek: { $seconds } saniye sonra yeniden deneyin
    }
problem-daily_limit = Günlük istek sınırınız doldu: { $limit }. Yarın yeniden deneyin.
problem-active_limit = Aynı anda en fazla { $limit } istek işlenebilir. Birinin bitmesini bekleyin.
problem-translation_limit = Bugünkü çeviri sınırınız doldu. Yarın yeniden deneyin.
problem-navidrome_unavailable = Müzik kitaplığı (Navidrome) yanıt vermiyor. Daha sonra yeniden deneyin.
problem-not_ready = Ownify henüz hazır değil. Bir dakika sonra yeniden deneyin.
problem-extension_unavailable = Bu modül yanıt vermiyor. Daha sonra yeniden deneyin.
problem-extension_refused = Modül bunu şu anda yapamıyor
problem-extension_timeout = Modül çok uzun sürdü, bekleme sonlandırıldı. Yeniden deneyin.
problem-extension_failed = Modül işi tamamlayamadı. Ayrıntılar kendi günlüğünde.
problem-extension_not_permitted = Modülün bunu yapma izni yok
problem-llm_unavailable = Bu sunucuda ayarlanmış bir dil modeli yok
problem-llm_limit_reached = Dil modelinin günlük sınırı doldu. Yarın yeniden deneyin.
problem-translation_paused = Modelin bugünkü bütçesi bitti: yarına kadar hiçbir şey çevrilmez
problem-no_answer = Yanıt vermiyor
problem-database_not_writable = Veritabanına yazılamıyor: diski ve izinlerini denetleyin
problem-navidrome_no_login = Giriş bilgisi ayarlanmamış: NAVIDROME_USER ve NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome ayarlardaki giriş bilgisini kabul etmiyor
problem-llm_no_key = Anahtar ayarlanmamış, bu yüzden hiçbir şey çevrilmiyor: LLM_API_KEY
problem-llm_key_rejected = Dil modeli anahtarı kabul etmiyor: LLM_API_KEY değerini denetleyin
problem-llm_no_answer = Dil modeli yanıt vermiyor
problem-budget_without_prices = Fiyatlar olmadan bütçe işe yaramaz: LLM_PRICE_INPUT ve LLM_PRICE_OUTPUT değerlerini ayarlayın
problem-lyrics_no_answer = Şarkı sözü hizmetlerinin hiçbiri yanıt vermiyor
problem-disk_low = Disk dolmak üzere
problem-backup_missing = Son iki güne ait yedek yok
problem-backup_unreadable = Son yedek okunamadı. Yeni bir yedek alın ve diski denetleyin.
problem-offsite_no_answer = Kopyaları gönderen hizmet yanıt vermiyor
problem-offsite_failed = Son kopya gönderilemedi. Ayrıntılar sunucu günlüğünde.
problem-unexpected = Bir şeyler ters gitti. Ayrıntılar sunucu günlüğünde.
problem-unknown = İşlem başarısız: { $detail }

## Kitaplıktan silme

delete-button = Sil
cancel-button = Vazgeç
invitation-share = Müzik kitaplığıma erişiminiz burada. Bağlantıyı açıp Başlat’a dokunun.
share-button = Paylaş
revoke-button = Geri al
deletion-title = Kitaplıktan silinsin mi?
deletion-tracks = Parça: { $count }
deletion-frees = { $size } yer açar
deletion-shared = { $size } dolu kalır: aynı dosyalar başka bir klasörde kullanılıyor
deletion-unknown = Ownify dosyalarını tanımadığı için kalacak parça: { $count }
deletion-others = Bunu başka bir kullanıcı da istemişti: ikiniz için de silinir
deletion-final = Dosyalar sözleriyle birlikte diskten silinir. Bu geri alınamaz.
deletion-done = Silinen parça: { $count } · açılan yer { $size }
deletion-failed = Silinemedi: { $titles }
deletion-mark = Kitaplıktan silindi
lyrics-replace-question = Bu sözler elle düzeltildi. Yeni bir arama onları değiştirir ve düzeltmeler kaybolur.
lyrics-replace-button = Değiştir
lyrics-edited-left = Elle düzeltilmiş, olduğu gibi bırakılan: { $count }
storage-title = Depolama
storage-free = { $total } alanın { $free } kadarı boş
disk-low-title = Diskte az yer kaldı

## Bir kişinin sınırları

limit-requests = Günlük istek
limit-active = Aynı anda istek
limit-tokens = Günlük çeviri tokenı
limit-budget = Günlük model bütçesi
limit-none = sınırsız

## What works and what is not set up; a check is named by the last word of its id

checks-title = Yapılandırma denetimi
checks-all-good = Her şey ayarlı
checks-problems = Sorunlar: { $count }
# A service nobody switched on
checks-off = kapalı
check-bot = Telegram botu
check-database = Veritabanı
check-translation = Çeviri
check-lyrics = Şarkı sözü araması
check-disk = Disk alanı
check-backups = Yedekler
# Copies of the backups in the cloud or on another computer
check-offsite = Bu bilgisayarın dışındaki kopyalar

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Dil modeli
usage-today = Bugün
usage-week = Bu hafta
usage-month = Bu ay
# How often the language model was asked
usage-calls = Çağrılar: { $count }
usage-tokens = Tokenlar: { $count }
usage-everyone = Herkes
usage-budget = Bugünkü bütçe: { $spent } / { $budget }
usage-no-prices = Maliyet, sunucuda LLM_PRICE_INPUT ve LLM_PRICE_OUTPUT ayarlanınca görünür.
usage-by-person = Bu ay kişilere göre
usage-by-module = Bu ay modüllere göre
usage-by-model = Bu ay modellere göre
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Yaklaşık { $tokens } token

## Long silence at the ends of tracks

silence-at-start = Baştaki sessizlik: { $length }
silence-at-end = Sondaki sessizlik: { $length }
silence-trim-button = Kırp
silence-leave-button = Bırak

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Cihazlar
# Under the title
devices-hint = Telegram dışında oturum açtığınız yerler
# Instead of the list
devices-none = Telegram dışında hiçbir yerde oturum açık değil.
# $date: "Jan 10, 2026"
device-last-used = Son kullanım: { $date }
# Shows a code that is typed on the new device
device-add-button = Cihaz ekle
# Ends the session on a device; also on the page of the browser itself
device-end-button = Oturumu kapat
# $name: "Firefox on Linux"
device-end-question = Bu cihazdaki oturum kapatılsın mı: { $name }?
# Under the code
device-code-hint = Yeni cihazda Ownify’ı açın ve bu kodu oraya yazın. Kod 10 dakika içinde bir kez çalışır. Kimseye vermeyin: hesabınızı açar.
# Signing in on a device
problem-code_invalid = Bu kod yanlış, kullanılmış ya da süresi dolmuş. Yeni bir kod isteyin.
problem-too_many_devices = Cihaz sayısı üst sınıra ulaştı. Önce birinde oturumu kapatın.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Tarayıcıda yalnızca HTTPS üzerinden oturum açılır. Ownify’ı https:// ile başlayan adresinden açın
problem-telegram_only = Bu yalnızca Telegram’da çalışır
problem-device_not_found = Bu cihazda oturum zaten kapalı
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Bu, bir Ownify sayfasından gelmedi. Sayfayı yenileyip tekrar deneyin.
# $name: "Firefox on Linux"
device-ended = Oturum kapatıldı: { $name }
