"""The words every test song is sung to, and what they mean in Russian."""

TRANSLATION = {
    "The morning comes across the quiet river": "Утро приходит через тихую реку",
    "And every window opens to the light": "И каждое окно открывается свету",
    "I leave my shadow standing at the station": "Я оставляю свою тень на вокзале",
    "The train is slow but everything is right": "Поезд идёт медленно, но всё хорошо",
    "We counted stars until the lamps were burning": "Мы считали звёзды, пока горели лампы",
    "The street remembers every word we said": "Улица помнит каждое наше слово",
}

LINES = tuple(TRANSLATION)
SYNCED = "\n".join(
    f"[00:{second:02d}.00] {line}"
    for second, line in zip(range(1, 13, 2), LINES, strict=False)
)
PLAIN = "\n".join(LINES)
