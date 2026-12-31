"""The Russian texts of the wizard, by their English."""

RUSSIAN = {
    # terminal
    "Y/n": "Д/н",
    "y/N": "д/Н",
    "This is needed.": "Без этого нельзя.",
    "set, Enter keeps it": "задано, Enter — оставить",
    "not shown while typing": "при вводе не видно",
    "Number": "Номер",
    "Numbers to switch, Enter when it is right": (
        "Номера, которые переключить; Enter, когда всё верно"
    ),
    "Stopped.": "Остановлено.",
    # telegram
    "A token looks like 123456789:ABC-DEF… — copy all of it from BotFather.": (
        "Токен выглядит как 123456789:ABC-DEF… — скопируйте его у BotFather целиком."
    ),
    "An address looks like socks5://host:1080 or http://user:word@host:3128.": (
        "Адрес выглядит как socks5://host:1080 или http://user:word@host:3128."
    ),
    "Numbers, separated by commas. @userinfobot tells you yours.": (
        "Числа через запятую. Ваше подскажет @userinfobot."
    ),
    "Open @BotFather in Telegram, send /newbot and copy the token it gives.": (
        "Откройте в Telegram @BotFather, отправьте /newbot и скопируйте токен, "
        "который он даст."
    ),
    "Token of the bot": "Токен бота",
    "Telegram does not know this token.": "Telegram не знает такого токена.",
    "This is @{name}.": "Это @{name}.",
    "Open https://t.me/{name} and send /start.": (
        "Откройте https://t.me/{name} и отправьте /start."
    ),
    "Telegram cannot be reached from here, so the token is not tried.": (
        "Telegram отсюда недоступен, поэтому токен не проверен."
    ),
    "Where Telegram is blocked, the bot needs a SOCKS or HTTP proxy.": (
        "Там, где Telegram заблокирован, боту нужен прокси SOCKS или HTTP."
    ),
    "Address of the proxy (empty: none)": "Адрес прокси (пусто — без него)",
    "Your Telegram id (several people: separated by commas, you first)": (
        "Ваш id в Telegram (если людей несколько — через запятую, вы первым)"
    ),
    "Send any message to @{name} now, and your id is found by itself.": (
        "Напишите сейчас что угодно боту @{name}, и ваш id определится сам."
    ),
    "{who} has written. Is this you?": "Пришло сообщение от {who}. Это вы?",
    "Nobody has written. @userinfobot tells you your id.": (
        "Никто не написал. Ваш id подскажет @userinfobot."
    ),
    # public address
    "Public address": "Публичный адрес",
    "A domain looks like music.example.org.": ("Домен выглядит как music.example.org."),
    "The address begins with https://": "Адрес начинается с https://",
    "The Mini App in Telegram needs an HTTPS address; the bot works without it.": (
        "Mini App в Telegram нужен адрес HTTPS; бот работает и без него."
    ),
    "How is this server reached from outside?": (
        "Как до этого сервера добраться снаружи?"
    ),
    "ngrok: a tunnel, needs a free account and no open port": (
        "ngrok: туннель, нужен бесплатный аккаунт, порты открывать не надо"
    ),
    "own domain: a public IP address and ports 80 and 443 forwarded": (
        "свой домен: публичный IP-адрес и проброшенные порты 80 и 443"
    ),
    "a reverse proxy or tunnel I have already": (
        "обратный прокси или туннель, который у меня уже есть"
    ),
    "not at all: only the bot and the home network": (
        "никак: только бот и домашняя сеть"
    ),
    "Optional: in @BotFather /newapp with the address {address} gives the Mini App "
    "a link of its own.": (
        "По желанию: /newapp у @BotFather с адресом {address} даст Mini App "
        "собственную ссылку."
    ),
    "On dashboard.ngrok.com: Your Authtoken, and Domains for a free address.": (
        "На dashboard.ngrok.com: Your Authtoken и Domains — там бесплатный адрес."
    ),
    "Authtoken of ngrok": "Authtoken ngrok",
    "Your address at ngrok": "Ваш адрес в ngrok",
    "Domain that points to your router": "Домен, который указывает на ваш роутер",
    "{domain} is not in the DNS yet; no certificate before.": (
        "{domain} пока не найден в DNS; до этого сертификата не будет."
    ),
    "On the router: forward TCP 80, TCP 443 and UDP 443 to this server.": (
        "На роутере: пробросьте TCP 80, TCP 443 и UDP 443 на этот сервер."
    ),
    "Point it at 127.0.0.1:{port}; it has to set X-Forwarded-For itself.": (
        "Направьте его на 127.0.0.1:{port}; X-Forwarded-For он должен ставить сам."
    ),
    "Address of the Mini App (empty: later)": "Адрес Mini App (пусто — позже)",
    # language model
    "Translation of lyrics": "Перевод текстов",
    "The address begins with http:// or https://": (
        "Адрес начинается с http:// или https://"
    ),
    "A language model translates them. Without one they stay in the original.": (
        "Их переводит языковая модель. Без неё они остаются в оригинале."
    ),
    "Which model?": "Какая модель?",
    "Ollama on this computer": "Ollama на этом компьютере",
    "another one with an OpenAI-compatible address": (
        "другая, с адресом, совместимым с OpenAI"
    ),
    "none for now": "пока никакой",
    "Address": "Адрес",
    "API key": "Ключ API",
    "Name of the model": "Название модели",
    "It does not answer: {error}": "Не отвечает: {error}",
    "It refuses this key. Lyrics will stay in the original.": (
        "Ключ не принят. Тексты останутся в оригинале."
    ),
    "It does not tell its models, so nothing is tried.": (
        "Список моделей не получен, поэтому ничего не проверено."
    ),
    "The key and the model are right.": "Ключ и модель подходят.",
    "The key is right, but it has no model {model}.": (
        "Ключ подходит, но модели {model} там нет."
    ),
    # navidrome
    "Navidrome plays the music. Its administrator is created with this name.": (
        "Музыку играет Navidrome. Его администратор будет создан с этим именем."
    ),
    "Name": "Имя",
    "Password": "Пароль",
    "Password (empty: a random one)": "Пароль (пусто — случайный)",
    "It stands in backend/.env as NAVIDROME_PASSWORD.": (
        "Он записан в backend/.env как NAVIDROME_PASSWORD."
    ),
    "Navidrome does not answer: docker compose logs navidrome": (
        "Navidrome не отвечает: docker compose logs navidrome"
    ),
    "Navidrome has its administrator.": "Администратор Navidrome создан.",
    "Navidrome accepts the name and the password.": (
        "Navidrome принимает имя и пароль."
    ),
    "Navidrome has users already and refuses this name and password. "
    "Run ./ownify init again with the right ones.": (
        "В Navidrome уже есть пользователи, и это имя с паролем он не принимает. "
        "Запустите ./ownify init ещё раз и введите верные."
    ),
    # server
    "This server": "Этот сервер",
    "A time zone looks like Europe/Berlin.": (
        "Часовой пояс выглядит как Europe/Berlin."
    ),
    "Time zone": "Часовой пояс",
    "Only {free} GB are free on this disk.": "На этом диске свободно только {free} ГБ.",
    # modules
    "Optional parts": "Необязательные части",
    "What else shall run? All of it can be switched later.": (
        "Что ещё запустить? Всё это можно переключить и потом."
    ),
    "File manager": "Файловый менеджер",
    "puts music into the import folder from the browser": (
        "кладёт музыку в папку импорта из браузера"
    ),
    "512 MB of memory": "512 МБ памяти",
    # collection
    "Your music": "Ваша музыка",
    "Sorted albums can be copied into data/music, one folder each.": (
        "Разобранные альбомы можно скопировать в data/music, каждый в своей папке."
    ),
    "Is there music on this computer that Ownify shall import now?": (
        "Есть на этом компьютере музыка, которую импортировать сейчас?"
    ),
    "There is no such folder.": "Такой папки нет.",
    "This is the library itself: /scan in the bot registers new albums.": (
        "Это сама библиотека: новые альбомы регистрирует /scan в боте."
    ),
    "Folder with the music": "Папка с музыкой",
    "Try it again with ./ownify import": "Повторить можно командой ./ownify import",
    "There is no audio file in it.": "В ней нет ни одного звукового файла.",
    "{files} audio files, {size} GB. They are copied, the originals stay as they "
    "are; {free} GB are free.": (
        "Звуковых файлов: {files}, {size} ГБ. Они копируются, оригиналы не меняются; "
        "свободно {free} ГБ."
    ),
    "The disk of Ownify is too small for a copy.": (
        "На диске Ownify не хватит места для копии."
    ),
    # steps
    "Docker is missing: https://docs.docker.com/engine/install/": (
        "Docker не установлен: https://docs.docker.com/engine/install/"
    ),
    "Docker Compose {needed} or newer is needed.": (
        "Нужен Docker Compose {needed} или новее."
    ),
    "Docker does not answer. Is it running, and may you use it? "
    "On Linux: sudo usermod -aG docker $USER, then sign in again.": (
        "Docker не отвечает. Он запущен, и вам можно им пользоваться? "
        "В Linux: sudo usermod -aG docker $USER, затем войдите заново."
    ),
    "Enter takes the answer in brackets. Nothing is written before you agree.": (
        "Enter принимает ответ в скобках. Без вашего согласия ничего не записывается."
    ),
    "Start Ownify now?": "Запустить Ownify сейчас?",
    "Later: ./ownify init again, or docker compose up -d --wait": (
        "Позже: снова ./ownify init или docker compose up -d --wait"
    ),
    "Writing": "Запись",
    "Nothing changes.": "Ничего не меняется.",
    "a new file": "новый файл",
    "Write this?": "Записать?",
    "Nothing was written.": "Ничего не записано.",
    "Written.": "Записано.",
    "Starting": "Запуск",
    "The first time this takes several minutes.": (
        "В первый раз это занимает несколько минут."
    ),
    "This did not work: {error}": "Не получилось: {error}",
    "docker compose ps shows what is down, docker compose logs why.": (
        "docker compose ps покажет, что не работает, docker compose logs — почему."
    ),
    "Ownify runs.": "Ownify работает.",
    "The images cannot be fetched. Build them here instead?": (
        "Образы не удалось получить. Собрать их здесь?"
    ),
    "Left to do": "Осталось сделать",
    "/doctor in the bot tells what works and what is not set up.": (
        "/doctor в боте скажет, что работает, а что не настроено."
    ),
    "Switch: ./ownify modules on NAME, ./ownify modules off NAME": (
        "Переключить: ./ownify modules on ИМЯ, ./ownify modules off ИМЯ"
    ),
    "Name one or more of: {known}": "Назовите что-нибудь из этого: {known}",
    "Ownify is not set up yet: ./ownify init": "Ownify ещё не настроен: ./ownify init",
}
