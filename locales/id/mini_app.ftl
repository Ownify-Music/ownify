### Layar Mini App. Teks polos; tag seperti <link>…</link> menandai bagian
### yang diubah layar menjadi elemen dan tetap ada dalam terjemahan.

## Kesalahan

error-unreachable = Ownify tidak merespons. Coba lagi.
error-session-expired = Sesi berakhir. Buka lagi aplikasi dari Telegram.
error-unexpected = Terjadi kesalahan. Coba lagi.

## Label pada sampul (paling banyak dua kata pendek)

cover-hi-res = Hi-Res
cover-lossy = Lossy

## Halaman yang tidak ada

not-found-title = Halaman tidak ditemukan
not-found-hint = Bagian aplikasi ini dinonaktifkan di server, atau tautannya sudah lama.
not-found-home-button = Ke beranda

## Navigasi

nav-home = Beranda
nav-library = Pustaka
nav-search = Cari
nav-queue = Antrean
nav-settings = Setelan

nav-more = Lainnya

nav-label = Halaman aplikasi
nav-back = Kembali

nav-queue-waiting =
    { $count ->
       *[other] { $count } permintaan menunggu jawaban Anda
    }

## Dipakai di beberapa tempat

open = Buka
close = Tutup

more-actions = Tindakan lain
remote-actions-button = Lainnya
remote-done = Selesai: { $action }
load-more-button = Muat lebih banyak
clear-filters-button = Hapus filter
select-button = Pilih
selection-count = Dipilih: { $count }
names-more = dan { $count } lainnya
picker-search = Cari
picker-nothing = Tidak ada yang cocok
search-clear = Hapus pencarian

setting-default = bawaan
setting-reset-button = Kembalikan ke bawaan

step-of = { $step } dari { $count } · { $name }

## Status permintaan, pada label kecil

request-status-queued = Dalam antrean
request-status-importing = Mengimpor
request-status-imported = Sudah diimpor
request-status-processing_lyrics = Lirik
request-status-completed = Selesai

request-status-completed_partial = Sebagian
request-status-failed = Gagal
request-status-cancelled = Dibatalkan

## Lirik sebuah lagu, pada label kecil

lyrics-chip-translated = Diterjemahkan
lyrics-chip-translated_low_quality = Diterjemahkan sebagian

lyrics-chip-untranslated = Lirik asli
lyrics-chip-instrumental = Instrumental
lyrics-chip-not_found = Tanpa lirik
lyrics-chip-pending = Menunggu
lyrics-chip-failed = Gagal

lyrics-synced = tersinkron

track-not-requested = tidak diminta

## Lirik: yang bisa dilakukan

lyrics-translate-button =
    { $count ->
       *[other] Terjemahkan { $count } lagu
    }
lyrics-language-title = Terjemahkan ke
lyrics-retry-button = Cari ulang lirik
lyrics-retry-hint = Mencari lagi lirik yang belum ditemukan dan menerjemahkan yang belum punya terjemahan bagus.
lyrics-replace-title = Ganti lirik yang sudah dikoreksi?
lyrics-edited-chip = Diedit
lyrics-edit-hint = Ketuk baris untuk mengoreksinya
lyrics-line-original = Asli
lyrics-line-translation = Terjemahan
lyrics-line-text = Teks
lyrics-line-saved = Baris disimpan
lyrics-line-conflict = Lirik telah berubah. Barisnya sekarang:
save-button = Simpan
discard-button = Buang
discard-title = Tutup tanpa menyimpan?
discard-hint = Teks yang diketik akan hilang.
lyrics-retranslate-button = Terjemahkan ulang…
lyrics-retranslate-hint = Menerjemahkan ulang semua lagu, ke bahasa apa pun.
lyrics-run-started =
    { $count ->
       *[other] Memproses lirik { $count } lagu
    }

## File sebuah album

album-gapless = Album tanpa jeda

album-not-continuous = Dengan jeda

## Beranda

home-greeting = Halo, { $name }!

stat-artists =
    { $count ->
       *[other] artis
    }
stat-albums =
    { $count ->
       *[other] album
    }
stat-tracks =
    { $count ->
       *[other] lagu
    }
home-library-unavailable = Statistik pustaka tidak tersedia
home-library-unavailable-hint = Navidrome tidak merespons. Permintaan dan setelan tetap berfungsi.
home-in-progress = Sedang berjalan
home-open-queue = Buka antrean
home-weekly-open = Dengarkan lagi
home-newest = Album terbaru
home-all-albums = Semua album

## Pustaka

library-title = Pustaka

library-views = Yang ditampilkan
library-albums = Album
library-artists = Artis
library-empty-title = Pustaka masih kosong
library-empty-hint = Taruh album di folder musik pada server, lalu pindai.
scan-button = Pindai pustaka
scan-running-button = Memindai…
library-scan-added =
    { $count ->
       *[other] { $count } folder baru ditambahkan: lirik dan volume menyusul.
    }
library-scan-nothing-new = Tidak ada yang baru di folder pustaka.
library-scan-settling =
    { $count ->
       *[other] { $count } folder masih disalin: pindai lagi nanti.
    }

album-order = Urutan album
album-order-newest = Terbaru
album-order-recent = Baru diputar

album-order-frequent = Sering diputar
album-order-random = Acak
album-order-by-name = A–Z

genre-filter = Genre
genre-any = Semua genre

quality-filter = Format
quality-any = Semua format
quality-hires = Hi-Res
quality-lossless = Lossless
quality-lossy = Lossy
albums-none-match = Tidak ada album yang cocok
albums-none-played = Belum ada yang diputar
albums-none-played-hint = Album muncul di sini saat pemutar musik melaporkan lagu yang didengarkan ke Navidrome, dengan akun yang sama seperti yang dipakai Ownify.

artists-index = Artis menurut huruf

## Artis

artist-in-library = Di pustaka Anda
artist-empty = Belum ada apa pun dari artis ini
artist-about = Tentang artis ini
artist-genres-source = Genre: { $source }
artist-library-chip = Di pustaka
show-more-button = Tampilkan lebih banyak
show-less-button = Tampilkan lebih sedikit

## Album

album-label = Album
album-disc = Disk { $number }
album-lyrics-title = Lirik
album-lyrics-untranslated =
    { $count ->
       *[other] { $count } lagu hanya punya lirik asli
    }
album-lyrics-missing =
    { $count ->
       *[other] { $count } lagu tanpa lirik
    }
album-lyrics-complete = Semuanya sudah lengkap.
album-from-request = Dari permintaan Anda
album-from-scan = Ditemukan oleh pemindaian pustaka
album-open-request = Buka permintaan
delete-album-button = Hapus album…
delete-track-button = Hapus lagu…

## Pencarian

search-field = Cari di pustaka

search-field-links = Artis, album, lagu, atau tautan
search-button = Cari
search-send-link-button = Kirim tautan
search-too-short = Ketik minimal { $min } karakter.
search-too-long = Pencarian maksimal { $max } karakter.
search-in-library = Di pustaka Anda
search-none-in-library = Tidak ada di pustaka Anda.

search-kind-artist = Artis
search-kind-song = Lagu
search-empty-title = Cari di pustaka
search-empty-hint = Temukan artis, album, dan lagu yang sudah Anda miliki.
search-link-hint = Tautan tidak bisa dicari: ketik nama artis, album, atau lagu.

## Antrean dan riwayat

queue-views = Permintaan yang ditampilkan
queue-active = Aktif
queue-everyone = Semua
queue-history = Riwayat
queue-empty-title = Tidak ada yang berjalan
queue-empty-hint = Impor dan pemrosesan lirik muncul di sini.
queue-everyone-empty = Permintaan semua pengguna server ini muncul di sini.
queue-somebody = Seseorang
queue-recent = Baru selesai
queue-all-history = Semua riwayat
queue-select = Pilih permintaan
history-field = Artis atau judul, aksara apa pun

history-filter = Status
history-any-status = Semua status
history-none-match = Tidak ada permintaan yang cocok
history-empty-title = Belum ada permintaan

## Permintaan

request-kind-album = Album
request-kind-track = Lagu
request-kind-playlist = Playlist
request-kind-scan = Pemindaian pustaka
request-open-album-button = Buka di pustaka
share-title = Bagikan
share-hint = Hanya orang yang punya akses ke server ini yang bisa membuka tautan.
request-retried = Permintaan sudah dikirim ulang
request-no-tracks = Lagu muncul di sini setelah masuk ke pustaka.

## Suara sebuah lagu menurut hasil pengukuran

sound-loudness = Volume
sound-track-gain = Gain lagu
sound-album-gain = Gain album
sound-peak = Puncak

sound-padding = Delay / padding

sound-silence = Hening, md
sound-not-analyzed = Volume belum diukur.
sound-range = Rentang kekerasan suara
sound-bit-depth = Kedalaman bit
sound-sample-rate = Laju sampel
sound-bitrate = Laju bit
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = Lagu { $number }
track-position-disc = Lagu { $number } · disk { $disc }
track-sound-title = Suara
track-sound-analyzed = Sudah diukur
track-sound-pending = Menunggu pengukuran
track-sound-unknown = Belum diukur
track-sound-pending-hint = Berkas diukur tak lama setelah masuk.
track-sound-unknown-hint = Pemindaian pustaka belum menemukan album ini.
track-gain-hint = Pemutar dengan ReplayGain menaikkan atau menurunkan volume sebesar ini agar semua musik terdengar sama keras.
track-lyrics-all = Tampilkan seluruh lirik
track-similar-title = Lagu serupa
track-similar-source = Berdasarkan data ListenBrainz
track-in-library = Di pustaka
track-in-queue = Dalam antrean

## Setelan

settings-group-messages = Notifikasi
notify-lyrics-hint = Saat yang diminta di sini sudah siap. Permintaan dari chat selalu dijawab di sana.
notify-scans-hint = Yang ditemukan pemindaian rutin dan hening panjang di lagu
quiet-title = Jam tenang
quiet-hint = Pada jam tenang hanya pertanyaan yang dikirim, tanpa suara. Sisanya digabung dalam satu pesan di pagi hari. Waktunya mengikuti server.
quiet-from = Dari
quiet-to = Sampai
settings-weekly-hint = Seminggu sekali, pesan senyap tentang album yang mungkin Anda lupakan
settings-group-interface = Antarmuka
settings-interface-language = Bahasa antarmuka
settings-interface-language-hint = Aplikasi dan bot

settings-as-in-telegram = Seperti di Telegram

settings-machine-translated = terjemahan mesin
settings-look = Tema

theme-system = Sistem
theme-light = Terang
theme-dark = Gelap
settings-group-lyrics = Lirik
settings-translate = Terjemahan
settings-translate-hint = Manual: lirik tetap dalam bahasa asli sampai Anda mengetuk “Terjemahkan”.
translate-auto = Otomatis
translate-manual = Manual
settings-lyrics-language = Bahasa lirik
settings-lyrics-language-hint = Lirik diterjemahkan ke bahasa ini

glossary-title = Glosarium
glossary-about = Kata-kata artis yang selalu diterjemahkan sama
glossary-lead = Istilah di sini selalu diterjemahkan sama untuk artis ini. Semua orang di server ini memakainya bersama.
glossary-artist = Artis
glossary-choose = Pilih artis
glossary-terms = Istilah: { $count }
glossary-empty = Belum ada istilah.
glossary-empty-hint = Nama, tempat, dan kiasan yang berulang layak ditambahkan.
glossary-add-button = Tambah istilah
glossary-add-line = Ke glosarium
glossary-note = Catatan (opsional)
glossary-note-example = sapaan akrab
glossary-saved = Istilah disimpan
glossary-affected = Lagu terjemahan yang memuatnya: { $count }. Terjemahkan ulang albumnya untuk menerapkannya.
glossary-hints-title = Diterjemahkan berbeda-beda
glossary-hints-lead = Baris ini muncul di beberapa lagu. Ketuk salah satunya untuk menjadikannya istilah.
glossary-delete-title = Hapus istilah ini?
glossary-delete-hint = Terjemahan yang dibuat dengannya tetap seperti semula.

storage-area-library = Pustaka
storage-area-backups = Cadangan
storage-area-import = Menunggu diimpor
storage-area-cleanable = Dapat dikosongkan: { $size }
storage-scan = Mencari musik baru
storage-scan-every = setiap { $hours } jam
storage-scan-manual = saat mulai dan manual
storage-clean-button = Bersihkan
storage-clean-title = Bersihkan disk?
storage-clean-hint = File sementara dan sisa pekerjaan yang terputus dihapus. Musik di pustaka tetap ada.
storage-clean-done = Dikosongkan: { $size }

server-settings-title = Pengaturan server
server-settings-hint = Pengaturan ini berlaku untuk semua orang.
server-translate-hint = Nonaktif: lirik siapa pun tidak diterjemahkan.
server-group-defaults = Bagi yang belum memilih
server-as-interface = Sama dengan antarmuka
server-interface-language-hint = Untuk orang yang bahasa Telegram-nya tidak ada di Ownify.
server-group-limits = Batas per orang
limit-requests-hint = Satu playlist atau impor dihitung satu.
limit-tokens-hint = Satu lagu memakai sekitar 2000. Setelah itu lirik tidak diterjemahkan.
limit-as-server = Sama seperti semua: { $value }

settings-group-administration = Administrasi
people-title = Orang
people-hint = Siapa yang boleh memakai bot dan Mini App
people-you-chip = Anda
people-admin = Admin
people-named = Tercantum di pengaturan server
people-use-today = Hari ini: permintaan { $requests }, token terjemahan { $tokens }
people-limits-button = Batas
people-limits-title = Batas: { $name }
people-joined = Lewat undangan, { $date }
people-unnamed = Pengguna { $id }
people-remove-button = Keluarkan
people-remove-title = Cabut akses { $name }?
people-remove-hint = Bot dan Mini App berhenti menjawab dalam semenit. Musik dan riwayat tetap ada.
people-removed = Akses dicabut: { $name }
invitations-open = Undangan yang berlaku
invitation-until = Sampai { $date }
invitation-made = Dibuat { $date }
invitation-made-by = Oleh { $name }, { $date }
invitation-new-button = Undangan baru
invitation-title = Undangan
invitation-hint = Satu orang dapat memakai tautan ini sampai { $date }. Tautan tidak ditampilkan lagi.
invitation-revoked-toast = Tautan tidak berlaku lagi
link-copy-button = Salin tautan
link-copied = Tautan disalin
link-no-bot = Alamat bot belum diketahui: jalankan bot lalu buka halaman ini lagi.

settings-lines = Baris
lines-translated = Hanya terjemahan
lines-bilingual = Asli + terjemahan
settings-romanized = Romanisasi CJK
settings-romanized-hint = Menambahkan cara baca dalam huruf Latin pada baris berbahasa Mandarin, Jepang, dan Korea
settings-group-about = Tentang
about-version = Versi
about-modules = Modul

about-no-modules = tidak ada
about-changes = Yang baru
about-changes-button = Daftar perubahan

## Configuration check

checks-again-button = Periksa lagi
checks-just-now = Baru saja diperiksa lagi
server-budget-hint = Untuk seluruh server. Jika habis, tidak ada yang diterjemahkan sampai hari berikutnya.

## Import of own files

import-title = Impor
import-hint = File sendiri dari folder di server
import-intro = Ownify membaca tag dan nama file, menatanya di pustaka, lalu menambahkan lirik dan sampul. Folder di server:
import-open-files-button = Buka file
import-originals = File asli
import-originals-keep = Simpan
import-originals-move = Pindahkan
import-originals-keep-hint = Tetap di folder. Bersama pustaka, ruang yang terpakai bisa dua kali lipat.
import-originals-move-hint = Keluar dari folder begitu masuk ke pustaka. Paling cocok untuk arsip besar.
import-translate = Terjemahkan lirik
import-translate-hint = Memakai permintaan ke model bahasa. Album juga bisa diterjemahkan nanti.
import-start-button = Impor
import-check-button = Periksa dulu
import-stop-button = Hentikan
import-checking = Memeriksa file
import-running = Mengimpor
import-cancelled = Impor dihentikan. Yang sudah ada di pustaka tetap di sana.
import-disk-full = Impor terhenti: disk hampir penuh.
import-failed = Impor terhenti karena kesalahan.
import-nothing-new = Tidak ada yang baru di folder.
import-result-check = Hanya pemeriksaan: tidak ada yang diubah
import-result-done = Impor terakhir
import-stat-new = Baru
import-stat-present = Sudah di pustaka
import-stat-left = Dilewati
import-settling = File yang masih disalin: { $count }. Impor lagi sebentar lagi.
import-recognition-failed = Layanan yang mengenali lagu dari suaranya tidak menjawab. Beberapa file mungkin tetap tanpa nama.
import-left-title = Dilewati
import-albums-title = Album dan lagu
import-reason-conflict = Pustaka sudah punya file lain untuk lagu ini. Pilih tindakannya, lalu impor lagi.
import-reason-unknown = Tag maupun nama file tidak menunjukkan lagu apa ini.
import-reason-unreadable = File rusak atau bukan musik.
import-reason-not-replaced = File di pustaka tidak bisa diganti.
import-reason-failed = File tidak bisa diimpor.
import-decide-skip = Lewati
import-decide-replace = Ganti
import-decide-both = Simpan keduanya

## Trimming a track, and the page of long silence

trim-title = Potong
trim-hint = Simpan sebagian lagu saja, misalnya tanpa akhir yang panjang.
trim-silence-button = Potong bagian hening
trim-choose-button = Pilih bagian
trim-start = Awal
trim-end = Akhir
trim-keep = Yang tersisa: { $start } – { $end } · { $length }
trim-listen-button = Dengarkan
trim-listen-end-button = Dengarkan akhirnya
trim-stop-button = Hentikan
trim-question = Potong lagu ini?
trim-question-hint = Akan dipotong selamanya: { $length }. Lirik ikut bergeser.
trim-done = Selesai. Durasi lagu sekarang { $length }
silence-page-title = Hening panjang
silence-page-hint = Lagu yang diawali atau diakhiri hening panjang. Yang dipotong tidak bisa dikembalikan.
silence-none = Tidak ada hening panjang
silence-trim-all-button = Potong semua
silence-all-question = Potong semua lagu ini?
silence-all-hint = Bagian hening panjangnya akan dipotong selamanya.
silence-all-done = Lagu yang dipotong: { $count }
silence-all-failed = Tidak bisa dipotong: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Bernyanyi
# What there is: times of every word; a copy without the voice
sing-chip-words = Per kata
sing-chip-instrumental = Tanpa vokal
sing-open-button = Buka karaoke
sing-remove-words-button = Hapus waktu kata…
sing-remove-instrumental-button = Hapus instrumental…
sing-remove-words-question = Hapus waktu setiap kata?
sing-remove-instrumental-question = Hapus versi tanpa vokal?
sing-remove-hint = Trek dan liriknya tetap ada. Yang dihapus dapat dibuat lagi.
sing-removed = Dihapus
# Instead of the text on the page of singing
sing-no-times = Belum diketahui kapan setiap baris dinyanyikan.
# Labels for screen readers
sing-play = Putar
sing-pause = Jeda
sing-position = Posisi dalam trek
# With or without the voice of the singer
sing-version = Suara penyanyi
sing-without-voice = Tanpa vokal
sing-with-voice = Dengan vokal

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Perangkat ini
# What a device is; also its name when nothing else is known
device-kind-browser = Peramban
device-kind-program = Program
device-kind-android = Aplikasi Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Untuk menambah perangkat, kirim /devices ke bot Ownify di Telegram.
# $name: "Firefox on Linux"
device-added = Sudah masuk: { $name }
# $time: "9:41"
device-code-left = Berlaku { $time } lagi
device-code-expired = Kode ini sudah kedaluwarsa.
device-code-new-button = Kode baru
device-code-copy-button = Salin kode
device-code-copied = Kode disalin
sign-in-title = Masuk ke Ownify
# Where the code comes from
sign-in-hint = Kirim /devices ke bot Ownify di Telegram, lalu pilih “Tambah perangkat”: bot akan menampilkan kode.
# Above the field for the code
sign-in-code = Kode
# Above the field for the name
sign-in-device = Nama perangkat ini
# "Firefox on Linux"
sign-in-device-name = { $browser } di { $system }
sign-in-button = Masuk
