"""Karaoke for the wizard (``./ownify``)."""

from installer.modules import Module

MODULE = Module(
    title="Karaoke",
    about="lights up the words as they are sung, makes tracks without the voice",
    needs="a 64-bit processor, 2 GB of memory while it works, 2 GB of disk",
    secrets=("EXTENSION_KARAOKE_TOKEN",),
    russian={
        "Karaoke": "Караоке",
        "lights up the words as they are sung, makes tracks without the voice": (
            "подсвечивает слова по мере пения, делает треки без голоса"
        ),
        "a 64-bit processor, 2 GB of memory while it works, 2 GB of disk": (
            "64-битный процессор, 2 ГБ памяти во время работы, 2 ГБ на диске"
        ),
    },
)
