"""Radar for the wizard (``./ownify``)."""

from installer.modules import Module

MODULE = Module(
    title="Radar",
    about="suggests music your library does not have",
    needs="a language model, 100 MB of memory",
    secrets=("EXTENSION_DISCOVERY_TOKEN",),
    russian={
        "suggests music your library does not have": (
            "предлагает музыку, которой нет в вашей библиотеке"
        ),
        "a language model, 100 MB of memory": "языковая модель, 100 МБ памяти",
    },
)
