### Pesan bot Telegram. HTML Telegram: hanya <b>, <i>, dan <code>;
### "<", ">", dan "&" di luar markup ditulis &lt; &gt; &amp;

bot-description =
    🎵 Ownify merawat pustaka musik Anda sendiri: lirik tersinkron dengan terjemahan, volume yang merata, dan pustaka yang nyaman di Mini App.

    Bot pribadi: hanya menjawab orang yang diberi akses oleh pemiliknya.
bot-short-description = Pustaka musik Anda: lirik tersinkron, terjemahan, volume yang merata.

start-text =
    🎵 <b>Selamat datang di Ownify!</b>

    Ownify merawat pustaka musik Anda: lirik tersinkron beserta terjemahannya, volume yang merata, dan pustaka yang nyaman di Mini App.

help-text =
    📖 <b>Perintah:</b>
    /start — pesan sambutan
    /help — bantuan ini
    /library — buka pustaka di Mini App
    /artist <code>nama</code> — tentang artis
    /status — status permintaan terakhir
    /status <code>id</code> — status permintaan tertentu
    /history — daftar permintaan; <code>/history kino</code> untuk mencari
    /queue — yang sedang berjalan untuk semua orang
    /retranslate <code>id</code> [force] [lang:xx] — proses ulang lirik suatu permintaan
    /lyrics <code>id</code> <code>lagu</code> — lihat lirik sebuah lagu
    /retrylyrics <code>id</code> <code>lagu</code> — terjemahkan ulang satu lagu
    /scan — tambahkan folder baru di pustaka
    /stats — pustaka dalam angka
    /coverage — seberapa banyak pustaka yang punya lirik
    /cost — biaya model bahasa
    /settings — setelan terjemahan, bahasa, dan tema
    /devices — peramban dan program tempat Anda masuk

    🎶 Untuk menambah musik, taruh di folder pustaka, lalu kirim /scan (atau tunggu pemindaian berikutnya).

invitation-accepted = 👋 Sekarang Anda punya akses.
invitation-known = Anda sudah punya akses: tautan ini masih berlaku untuk orang lain.
invitation-text =
    🔗 <b>Undangan</b>

    { $link }

    Satu orang dapat memakai tautan ini sampai { $date }. Tautan tidak ditampilkan lagi.
invitation-revoked = 🔗 Undangan dicabut: tautannya tidak berlaku lagi.
help-invite = 🔗 /invite — tautan yang memberi akses kepada satu orang lagi (Anda admin)
help-doctor = 🩺 /doctor — apa yang berfungsi dan apa yang belum diatur

## Jawaban umum untuk semua perintah

unknown-message = 🤔 Pesan ini tidak saya pahami. Lihat yang bisa saya lakukan: /help
backend-down = 🛠 Server sedang tidak tersedia. Coba lagi nanti.
unexpected-error = 💥 Kesalahan tak terduga. Masalah ini sudah dicatat di log.
invalid-selection-alert = Pilihan tidak valid
something-wrong-alert = Terjadi kesalahan
button-expired-alert = Tombol ini sudah tidak berfungsi
unknown-error = Kesalahan tidak diketahui
list-separator = { ", " }
and-more = …dan { $count } lainnya

## Menu perintah di Telegram

start-command = Pesan sambutan
help-command = Bantuan dan cara menulis perintah
library-command = Buka pustaka di Mini App
artist-command = &lt;nama&gt; — tentang artis
status-command = [id] — status permintaan (bawaan: yang terakhir)
history-command = Daftar permintaan terbaru
queue-command = Yang sedang berjalan untuk semua orang
scan-command = Tambahkan folder baru di pustaka
stats-command = Statistik pustaka
coverage-command = Seberapa banyak pustaka yang punya lirik
cost-command = Biaya model bahasa
doctor-command = Apa yang berfungsi dan apa yang belum diatur
retranslate-command = &lt;id&gt; [force] [lang:kode] — proses ulang lirik
lyrics-command = &lt;id&gt; &lt;lagu&gt; — lihat lirik sebuah lagu
retrylyrics-command = &lt;id&gt; &lt;lagu&gt; — terjemahkan ulang satu lagu
settings-command = Terjemahan, bahasa, tema

## Mini App

library-menu-button = 📚 Pustaka
library-open = 📚 Pustaka Anda di Mini App. Ketuk tombol di bawah untuk membukanya.
library-open-button = 📚 Buka pustaka
library-not-configured = 🛠 Mini App belum dikonfigurasi. Isi MINI_APP_URL di file .env server.

## Artis: /artist

artist-button = 🎤 Tentang artis
artist-looking-up = 🎤 Mencari info artis…
artist-unknown = Belum ada info tentang artis ini.
artist-open-button = 📚 Buka di pustaka
remote-open-button = 📱 Buka
remote-more-button = 🧩 Lainnya
remote-started-alert = 🧩 Dimulai. Hasilnya akan dikirim lewat pesan.
remote-settings-text = Ketuk nilai untuk mengubahnya.
artist-usage-name = nama

## Statistik pustaka: /stats

stats-title = 📚 Pustaka Anda
stats-catalog-down = ⚠️ Navidrome tidak menjawab: album dan genre belum bisa ditampilkan
weekly-hint = Mungkin saatnya mendengarkannya?
night-title = 🌙 <b>Selama jam tenang</b>

clearcache-title = 🧹 Yang diingat server
clearcache-lyrics-hint = Lirik yang ditemukan di internet. Tanpanya, pencarian berikutnya akan bertanya lagi ke layanan lirik.
clearcache-translations-hint = Terjemahan yang sudah jadi. Tanpanya, lagu yang sama harus dibayar lagi.
clearcache-lyrics-button = Hapus lirik
clearcache-translations-button = Hapus terjemahan
clearcache-done =
    🧹 { $count ->
       *[other] { $count } entri dihapus
    }

## Pemindaian pustaka

scan-started = 🔎 Memindai pustaka… Hasilnya akan saya kabarkan.
scan-nothing-new = 📚 Pemindaian pustaka: tidak ada yang baru.
scan-added =
    { $count ->
       *[other] 📚 Pemindaian pustaka: { $count } folder baru ditambahkan.
    }
scan-single-track = Satu lagu
scan-next = 🔎 Selanjutnya, lirik dan volume tiap folder akan diproses.
scan-settling =
    { $count ->
       *[other] ⏳ { $count } folder masih disalin — akan ditambahkan pada pemindaian berikutnya.
    }
scan-finished =
    { $count ->
       *[other] ✅ Pemindaian pustaka selesai: { $count } folder siap, lengkap dengan lirik dan volume.
    }
scan-failed = ⚠️ { $count } di antaranya gagal — lihat /history.
inbox-title = 📥 Impor selesai
inbox-nothing-new = 📥 Impor selesai: tidak ada yang baru
inbox-tracks = Lagu baru: { $count }
inbox-present = Sudah ada di pustaka: { $count }
inbox-left = ⚠️ Dilewati: { $count }. Alasannya ada di Mini App.
inbox-stopped-cancelled = ⏹ Impor dihentikan.
inbox-stopped-disk-full = ⚠️ Impor terhenti: disk hampir penuh.
inbox-stopped-failed = ⚠️ Impor terhenti karena kesalahan.

## Permintaan: /status dan /history

status-queued = Dalam antrean
status-queued-emoji = ⏳
status-importing = Mengimpor
status-importing-emoji = 📚
status-imported = Sudah diimpor, memproses lirik
status-imported-emoji = 📥
status-processing_lyrics = Memproses lirik
status-processing_lyrics-emoji = 📝
status-completed = Selesai
status-completed-emoji = ✅
status-completed_partial = Selesai (sebagian)
status-completed_partial-emoji = ✅
status-failed = Gagal
status-failed-emoji = ❌
status-cancelled = Dibatalkan
status-cancelled-emoji = 🚫
request-status = ℹ️ Status: { $status }
request-status-usage = Cara pakai: <code>/status</code> — permintaan terakhir, atau <code>/status &lt;id permintaan&gt;</code> — id 32 karakter dari kartu permintaan.
no-requests = 📭 Belum ada permintaan.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Tidak ada hasil.
history-page = Halaman { $page } dari { $pages }
queue-title = ⏳ <b>Sedang berjalan untuk semua orang</b>
queue-empty = ✅ Saat ini tidak ada yang berjalan.
queue-percent = { $percent }%
queue-own = 👤 Anda
queue-more = … dan { $count } lagi

## Shared links

shared-gone = Saat ini tidak ada di pustaka.
shared-request-button = ➕ Minta
shared-requested = ⏳ Permintaan diterima.
retry-button = 🔁 Coba lagi
retry-started = 🔁 Mencoba lagi…
status-delete-button = 🗑 Hapus dari pustaka
deletion-ask-again = Pertanyaan ini sudah lama: periksa sekali lagi
request-failed = ❌ Permintaan gagal pada tahap <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Format lossy: { $format }
lossy-format-unknown = ⚠️ Format lossy

## Lirik satu lagu: bagaimana hasilnya

lyrics-status-pending = menunggu
lyrics-status-not_found = lirik tidak ditemukan
lyrics-status-translated = diterjemahkan
lyrics-status-translated_low_quality = diterjemahkan sebagian
lyrics-status-failed = gagal
lyrics-status-instrumental = instrumental
lyrics-status-untranslated = tidak diterjemahkan

## Pemrosesan lirik

lyrics-started =
    { $count ->
       *[other] 🔎 Mencari dan menerjemahkan lirik: <b>{ $artist } — { $title }</b> <i>({ $count } lagu)</i>
    }
retranslation-complete = 🔄 Terjemahan ulang selesai.
lyrics-saved =
    { $count ->
       *[other] ✅ <b>{ $artist } — { $title }</b>: { $count } lagu tersimpan ({ $details })
    }
lyrics-kind-synced = lirik tersinkron
lyrics-kind-plain = lirik tanpa sinkronisasi
lyrics-kind-mixed = { $synced } tersinkron, { $plain } tidak
lyrics-count-instrumental = { $count } instrumental
lyrics-count-translated = { $count } diterjemahkan
lyrics-all-translated = diterjemahkan
lyrics-problems = ⚠️ { $not_found } tanpa lirik, { $failed } gagal
lyrics-problems-partial = ⚠️ { $not_found } tanpa lirik, { $failed } gagal, { $partial } diterjemahkan sebagian
lyrics-missing-tracks =
    { $count ->
       *[other] ⚠️ { $count } lagu dari album ini belum ada
    }
lyrics-untranslated = 🌐 { $count } tidak diterjemahkan — lirik asli tersimpan
translate-tracks-button =
    { $count ->
       *[other] 🌐 Terjemahkan ({ $count } lagu)
    }
lyrics-track-retried =
    🔄 Lagu { $number } diproses ulang: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Cara pakai: { $usage }

    Contoh: { $example }
command-usage-examples =
    Cara pakai: { $usage }

    Contoh:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Status: { $status } · Bahasa: { $language }
lyrics-unknown = tidak diketahui
lyrics-truncated = ⋯ dipotong
lyrics-retry-started = 🔄 Menerjemahkan ulang lagu { $number } dari <code>{ $id }</code>. Saya kabari kalau sudah selesai.
retranslate-started =
    { $count ->
       *[other] 🔄 Terjemahan ulang untuk <code>{ $id }</code> dimulai: { $count } lagu masuk antrean ({ $skipped } sudah yang terbaru). Saya kabari kalau sudah selesai.
    }
choose-language = 🌐 Pilih bahasa terjemahan:
retranslate-all-button = ⚡ Terjemahkan ulang semua

## /settings

settings-title = ⚙️ <b>Setelan</b>
settings-default-mark = <i>bawaan</i>
settings-translation =
    { $value ->
        [manual] 🌐 Terjemahan: manual (tombol “🌐 Terjemahkan”)
        [off] 🌐 Terjemahan: nonaktif
       *[auto] 🌐 Terjemahan: otomatis
    }
settings-translation-locked = 🌐 Terjemahan: nonaktif — { $reason }
settings-language = 🗣 Bahasa: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Lirik: asli + terjemahan
       *[translated] 📝 Lirik: hanya terjemahan
    }
settings-romanize =
    { $value ->
        [on] 🈁 Romanisasi CJK: aktif
       *[off] 🈁 Romanisasi CJK: nonaktif
    }
settings-quiet = 🌙 Jam tenang: { $hours }
settings-quiet-off = nonaktif
settings-interface = 🌍 Antarmuka: { $language }
settings-interface-follows = <i>seperti di Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Tema Mini App: terang
        [dark] 🎨 Tema Mini App: gelap
       *[system] 🎨 Tema Mini App: ikuti perangkat
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Terjemahkan manual
       *[auto] 🌐 Terjemahkan otomatis
    }
settings-language-button = 🗣 Bahasa
settings-mode-button = 📝 Lirik
settings-messages-button = 🔔 Pesan
settings-romanize-button =
    { $target ->
        [on] 🈁 Romanisasi: aktif
       *[off] 🈁 Romanisasi: nonaktif
    }
settings-interface-button = 🌍 Antarmuka
settings-interface-telegram-button = Seperti di Telegram
settings-default-button = ↩️ Bawaan
settings-back-button = ‹ Kembali
settings-saved-alert = ✅ Tersimpan
settings-language-menu =
    🗣 <b>Bahasa terjemahan</b>
    Pilih di bawah, atau kirim <code>/settings language xx</code> dengan kode dua huruf apa pun.
settings-language-usage = Cara pakai: <code>/settings language xx</code> — kode bahasa dua huruf, misalnya <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Lirik</b>
    Hanya terjemahan, atau baris asli beserta terjemahannya?
settings-mode-translated-button = Hanya terjemahan
settings-mode-bilingual-button = Asli + terjemahan
settings-messages-menu =
    🔔 <b>Pesan</b>
    Ketuk satu jenis untuk mengaktifkan atau menonaktifkannya. Pertanyaan dan kegagalan selalu dikirim.

    🌙 Pada jam tenang hanya pertanyaan yang dikirim, tanpa suara. Sisanya digabung dalam satu pesan di pagi hari. Waktunya mengikuti server.
settings-interface-menu =
    🌍 <b>Antarmuka</b>
    Bahasa bot dan Mini App, serta tema Mini App.
settings-interface-machine = * terjemahan mesin: beberapa kalimat mungkin terdengar janggal
settings-theme-system-button = 📱 Ikuti perangkat
settings-theme-light-button = ☀️ Terang
settings-theme-dark-button = 🌙 Gelap
server-button = 🛠 Server
server-title =
    🛠 <b>Server</b>
    Pengaturan ini berlaku untuk semua orang.
server-translation =
    { $value ->
        [on] 🌐 Terjemahan: aktif
       *[off] 🌐 Terjemahan: nonaktif
    }
server-translation-button =
    { $target ->
        [on] 🌐 Aktifkan terjemahan
       *[off] 🌐 Matikan terjemahan
    }
server-defaults-title = Selama orang belum memilih sendiri:
server-language-as-interface = sama dengan antarmuka
server-language-menu =
    🗣 <b>Bahasa terjemahan</b>
    Untuk orang yang belum memilih.
server-interface-menu =
    🌍 <b>Antarmuka</b>
    Untuk orang yang bahasa Telegram-nya tidak ada di Ownify.
server-limits-button = 🚦 Batas
server-limits-menu =
    🚦 <b>Batas</b>
    Untuk semua kecuali admin.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Untuk seluruh server:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Lirik pustaka</b>
coverage-synced = Tersinkron
# Lyrics without a time for the lines
coverage-plain = Tanpa sinkronisasi
coverage-instrumental = Instrumental
coverage-missing = Tanpa lirik
coverage-translated = Diterjemahkan
# Above the names of the lyrics services
coverage-providers = Asal lirik
coverage-empty = Belum ada lagu untuk dihitung.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>{ $percent }% anggaran model bahasa hari ini sudah terpakai</b>: { $spent } dari { $budget }
budget-spent = 💸 <b>Anggaran model bahasa hari ini habis</b>: { $spent } dari { $budget }. Lirik baru tetap dalam bahasa asli sampai besok.
service-degraded = 🔴 <b>{ $name }</b>: tidak berfungsi
service-recovered = 🟢 <b>{ $name }</b>: berfungsi lagi
service-was-down = Terhenti: { $minutes } menit

## Long silence was found

silence-title = Hening panjang
silence-question = Potong? Musiknya tidak berubah, tetapi yang dipotong tidak bisa dikembalikan.
silence-working = Memotong…
silence-trimmed = Selesai. Hening berkurang { $length }
silence-failed = Tidak bisa dipotong: { $titles }
silence-left = Bagian hening tetap ada. Ini tidak akan ditanyakan lagi.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Perangkat yang masuk di luar Telegram
# Answer in a group
devices-private = 🔐 Perangkat hanya ditampilkan di obrolan pribadi dengan saya.
# Above the code
device-code-title = Kode untuk perangkat baru
# Of the server, or of the new device: "192.0.2.1"
device-address = Alamat: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Kode yang tadi ada di sini tidak berlaku lagi. Kode baru: /devices
device-signed-in = Masuk di perangkat baru
# Signs the new device out
device-not-me-button = Itu bukan saya
# To an administrator. $count is at least 100
device-codes-guessed = Seseorang mencoba kode masuk: { $count } kode salah dalam beberapa menit. Kode tidak bisa ditebak seperti ini, tetapi jika terus terjadi, periksa siapa yang mengakses server Anda.
