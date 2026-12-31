### Teks yang dipakai bot dan Mini App. Teks polos tanpa markup.

retry = Coba lagi
unknown = Tidak diketahui
artist-albums =
    { $count ->
       *[other] { $count } album di pustaka
    }
artist-similar = Artis serupa
album-count =
    { $count ->
       *[other] { $count } album
    }
track-count =
    { $count ->
       *[other] { $count } lagu
    }
artist-count =
    { $count ->
       *[other] { $count } artis
    }
stats-lyrics = Lirik: { $translated } diterjemahkan, { $synced } sinkron
stats-size = { $size } di disk
weekly-title = Album minggu ini
notify-lyrics = Permintaan dari Mini App
notify-scans = Pemindaian pustaka

## Masalah: mengapa sesuatu ditolak atau gagal. Akhir id adalah kode backend.

problem-auth_invalid = Akses belum terkonfirmasi. Buka lagi Mini App dari Telegram; jika tetap gagal, periksa setelan server.
problem-user_not_allowed = Anda tidak punya akses ke Ownify
problem-not_owner = Ini milik pengguna lain
problem-admin_only = Hanya admin yang dapat melakukannya
problem-invitation_invalid = Undangan ini tidak berlaku lagi. Mintalah yang baru.
problem-nothing_shared = Tautan ini tidak mengarah ke mana pun: mungkin musiknya sudah dihapus.
problem-user_not_found = Orang ini tidak punya akses lagi
problem-not_removable = Orang ini tercantum di berkas pengaturan server
problem-request_not_found = Permintaan ini tidak ada
problem-track_not_found = Lagu ini tidak ada dalam permintaan tersebut
problem-lyrics_not_found = Belum ada lirik tersimpan untuk lagu ini
problem-lyrics_changed = Lirik telah berubah sementara itu
problem-lyrics_busy = Lirik lagu ini sedang diproses
problem-invalid_line = Teks ini tidak bisa menjadi baris lirik
problem-lyrics_edited = Lirik ini telah dikoreksi secara manual
problem-lyrics_not_written = File lirik tidak dapat ditulis
problem-invalid_range = Setidaknya 5 detik lagu harus tersisa, dan harus ada yang dipotong
problem-track_changed = Lagu ini telah berubah sementara itu. Coba lihat lagi.
problem-trim_failed = Lagu tidak bisa dipotong. Filenya tetap seperti semula.
problem-invalid_term = Ini tidak bisa menjadi istilah glosarium
problem-glossary_full = Istilah untuk artis ini sudah mencapai batas
problem-term_not_found = Istilah ini sudah tidak ada
problem-library_item_not_found = Ini tidak ada di pustaka
problem-artist_not_found = Artis itu tidak ada
problem-invalid_request = Ada yang salah pada permintaan: periksa lalu coba lagi
problem-invalid_setting = Nilai ini tidak diizinkan
problem-already_running =
    { $what ->
        [lyrics] Lirik sedang diproses: tunggu sampai selesai
        [audio] Analisis volume sedang berjalan
        [request] Permintaan yang sama sedang berjalan
        [scan] Pemindaian pustaka sedang berjalan: laporannya segera datang
       *[other] Ini sedang berjalan
    }
problem-wrong_state = Permintaan masih berjalan: tunggu sampai selesai
problem-not_retryable = Hanya permintaan yang gagal yang bisa diulang
problem-album_busy = Sebuah permintaan masih mengerjakan file ini: tunggu sampai selesai
problem-cleanup_running = Pembersihan sedang berjalan
problem-not_registered = Ownify belum mengenal file ini. Pindai pustaka, lalu coba lagi
problem-no_tracks = Tidak ada lagu dari permintaan ini di pustaka
problem-up_to_date = Lirik sudah yang terbaru
problem-translation_disabled = Terjemahan dinonaktifkan di server ini
problem-weekly_album_disabled = Album minggu ini dinonaktifkan di server ini
problem-rate_limited =
    { $seconds ->
       *[other] Terlalu banyak permintaan: coba lagi dalam { $seconds } detik
    }
problem-daily_limit = Batas permintaan harian Anda sudah habis: { $limit }. Coba lagi besok.
problem-active_limit = Permintaan yang berjalan bersamaan paling banyak { $limit }. Tunggu sampai salah satunya selesai.
problem-translation_limit = Batas terjemahan Anda hari ini sudah habis. Coba lagi besok.
problem-navidrome_unavailable = Pustaka musik (Navidrome) tidak merespons. Coba lagi nanti.
problem-not_ready = Ownify belum siap. Coba lagi dalam satu menit.
problem-extension_unavailable = Modul ini tidak merespons. Coba lagi nanti.
problem-extension_refused = Modul tidak dapat melakukannya sekarang
problem-extension_timeout = Modul terlalu lama bekerja, jadi penantian dihentikan. Coba lagi.
problem-extension_failed = Modul tidak dapat menyelesaikan tugas. Rinciannya ada di lognya.
problem-extension_not_permitted = Modul tidak diizinkan melakukan ini
problem-llm_unavailable = Model bahasa belum disiapkan di server ini
problem-llm_limit_reached = Batas harian model bahasa sudah habis. Coba lagi besok.
problem-translation_paused = Anggaran model untuk hari ini habis: tidak ada yang diterjemahkan sampai besok
problem-no_answer = Tidak merespons
problem-database_not_writable = Basis data tidak dapat ditulisi: periksa disk dan izinnya
problem-navidrome_no_login = Login belum diatur: NAVIDROME_USER dan NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome tidak menerima login dari pengaturan
problem-llm_no_key = Kunci belum diatur, jadi tidak ada yang diterjemahkan: LLM_API_KEY
problem-llm_key_rejected = Model bahasa tidak menerima kunci: periksa LLM_API_KEY
problem-llm_no_answer = Model bahasa tidak merespons
problem-budget_without_prices = Tanpa harga, anggaran tidak berlaku: atur LLM_PRICE_INPUT dan LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Tidak ada layanan lirik yang merespons
problem-disk_low = Disk hampir penuh
problem-backup_missing = Tidak ada cadangan dari dua hari terakhir
problem-backup_unreadable = Cadangan terbaru tidak dapat dibaca. Buat yang baru dan periksa disk.
problem-offsite_no_answer = Layanan yang mengirim salinan tidak merespons
problem-offsite_failed = Salinan terakhir gagal dikirim. Detailnya ada di log server.
problem-unexpected = Terjadi kesalahan. Detailnya ada di log server.
problem-unknown = Tidak berhasil: { $detail }

## Menghapus dari pustaka

delete-button = Hapus
cancel-button = Batal
invitation-share = Ini akses ke pustaka musik saya. Buka tautan lalu tekan Mulai.
share-button = Bagikan
revoke-button = Cabut
deletion-title = Hapus dari pustaka?
deletion-tracks = Lagu: { $count }
deletion-frees = Mengosongkan { $size }
deletion-shared = { $size } tetap terpakai: file yang sama dipakai di folder lain
deletion-unknown = Lagu yang tetap ada karena Ownify tidak mengenal filenya: { $count }
deletion-others = Pengguna lain juga memintanya: hilang untuk kalian berdua
deletion-final = File dihapus dari disk beserta liriknya. Ini tidak bisa dibatalkan.
deletion-done = Lagu dihapus: { $count } · dikosongkan { $size }
deletion-failed = Tidak bisa dihapus: { $titles }
deletion-mark = Dihapus dari pustaka
lyrics-replace-question = Lirik ini telah dikoreksi secara manual. Pencarian baru akan menggantinya dan koreksinya hilang.
lyrics-replace-button = Ganti
lyrics-edited-left = Dikoreksi manual, dibiarkan: { $count }
storage-title = Penyimpanan
storage-free = { $free } kosong dari { $total }
disk-low-title = Ruang disk hampir habis

## Batas seseorang

limit-requests = Permintaan per hari
limit-active = Permintaan bersamaan
limit-tokens = Token terjemahan per hari
limit-budget = Anggaran model per hari
limit-none = tanpa batas

## What works and what is not set up; a check is named by the last word of its id

checks-title = Pemeriksaan konfigurasi
checks-all-good = Semuanya sudah diatur
checks-problems = Masalah: { $count }
# A service nobody switched on
checks-off = mati
check-bot = Bot Telegram
check-database = Basis data
check-translation = Terjemahan
check-lyrics = Pencarian lirik
check-disk = Ruang disk
check-backups = Cadangan
# Copies of the backups in the cloud or on another computer
check-offsite = Salinan di luar komputer ini

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Model bahasa
usage-today = Hari ini
usage-week = Minggu ini
usage-month = Bulan ini
# How often the language model was asked
usage-calls = Panggilan: { $count }
usage-tokens = Token: { $count }
usage-everyone = Semua orang
usage-budget = Anggaran hari ini: { $spent } dari { $budget }
usage-no-prices = Biaya diketahui setelah LLM_PRICE_INPUT dan LLM_PRICE_OUTPUT diatur di server.
usage-by-person = Per orang bulan ini
usage-by-module = Per modul bulan ini
usage-by-model = Per model bulan ini
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Sekitar { $tokens } token

## Long silence at the ends of tracks

silence-at-start = Hening di awal: { $length }
silence-at-end = Hening di akhir: { $length }
silence-trim-button = Potong
silence-leave-button = Biarkan

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Perangkat
# Under the title
devices-hint = Tempat Anda masuk di luar Telegram
# Instead of the list
devices-none = Anda tidak masuk di mana pun di luar Telegram.
# $date: "Jan 10, 2026"
device-last-used = Terakhir dipakai: { $date }
# Shows a code that is typed on the new device
device-add-button = Tambah perangkat
# Ends the session on a device; also on the page of the browser itself
device-end-button = Keluar
# $name: "Firefox on Linux"
device-end-question = Keluar dari perangkat ini: { $name }?
# Under the code
device-code-hint = Buka Ownify di perangkat baru dan ketik kode ini di sana. Kode berlaku sekali, selama 10 menit. Jangan berikan kepada siapa pun: kode ini membuka akun Anda.
# Signing in on a device
problem-code_invalid = Kode ini salah, sudah dipakai, atau kedaluwarsa. Minta yang baru.
problem-too_many_devices = Jumlah perangkat sudah maksimal. Keluar dulu dari salah satunya.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Di peramban, Anda hanya bisa masuk lewat HTTPS. Buka Ownify dengan alamat yang diawali https://
problem-telegram_only = Ini hanya berfungsi di Telegram
problem-device_not_found = Perangkat ini sudah keluar
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Ini tidak berasal dari halaman Ownify. Muat ulang halaman lalu coba lagi.
# $name: "Firefox on Linux"
device-ended = Sudah keluar: { $name }
