"""How the Mini App is reached from the Internet."""

from __future__ import annotations

import re
import socket

from installer.setup import Setup
from installer.terminal import Choice
from installer.texts import t

NGROK, CADDY, OWN, NONE = "ngrok", "caddy", "own", "none"
_DOMAIN = re.compile(r"(?=.{4,253}$)([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z0-9-]{2,}")


def bare(address: str) -> str:
    """The host of an address: no scheme, port or path."""
    return re.sub(r"^https?://", "", address.strip().lower()).split("/")[0]


def _check_domain(address: str) -> str | None:
    if _DOMAIN.fullmatch(bare(address)):
        return None
    return t("A domain looks like music.example.org.")


def _check_address(address: str) -> str | None:
    if re.fullmatch(r"https://[^\s/]+(/\S*)?", address):
        return None
    return t("The address begins with https://")


def _now(setup: Setup) -> str:
    profiles = setup.project.profiles()
    for way in (NGROK, CADDY):
        if way in profiles:
            return way
    return OWN if setup.project.bot.get("MINI_APP_URL") else NONE


def ask(setup: Setup) -> None:
    """The way in, and the address of the Mini App."""
    terminal, project = setup.terminal, setup.project
    terminal.heading(t("Public address"))
    terminal.say(
        t("The Mini App in Telegram needs an HTTPS address; the bot works without it.")
    )
    way = terminal.choose(
        t("How is this server reached from outside?"),
        [
            Choice(NGROK, t("ngrok: a tunnel, needs a free account and no open port")),
            Choice(
                CADDY,
                t("own domain: a public IP address and ports 80 and 443 forwarded"),
            ),
            Choice(OWN, t("a reverse proxy or tunnel I have already")),
            Choice(NONE, t("not at all: only the bot and the home network")),
        ],
        _now(setup),
    )
    project.use_profile(NGROK, way == NGROK)
    project.use_profile(CADDY, way == CADDY)
    address = {NGROK: _ngrok, CADDY: _caddy, OWN: _own, NONE: lambda _: ""}[way](setup)
    if way in (OWN, NONE) or not project.bot.get("MINI_APP_URL").startswith(address):
        project.bot.set("MINI_APP_URL", address)
    if address:
        setup.left_to_do.append(
            t(
                "Optional: in @BotFather /newapp with the address {address} "
                "gives the Mini App a link of its own.",
                address=address,
            )
        )


def _ngrok(setup: Setup) -> str:
    terminal, root = setup.terminal, setup.project.root
    terminal.say(
        t("On dashboard.ngrok.com: Your Authtoken, and Domains for a free address.")
    )
    token = terminal.ask_secret(
        t("Authtoken of ngrok"), root.get("NGROK_AUTHTOKEN"), required=True
    )
    root.set("NGROK_AUTHTOKEN", token)
    domain = terminal.ask(
        t("Your address at ngrok"),
        bare(root.get("NGROK_URL")),
        check=_check_domain,
        required=True,
    )
    root.set("NGROK_URL", f"https://{bare(domain)}")
    return root.get("NGROK_URL")


def _caddy(setup: Setup) -> str:
    terminal, root = setup.terminal, setup.project.root
    domain = bare(
        terminal.ask(
            t("Domain that points to your router"),
            root.get("PUBLIC_DOMAIN"),
            check=_check_domain,
            required=True,
        )
    )
    root.set("PUBLIC_DOMAIN", domain)
    try:
        socket.getaddrinfo(domain, 443)
    except OSError:
        terminal.warn(
            t("{domain} is not in the DNS yet; no certificate before.", domain=domain)
        )
    port = root.get("PUBLIC_HTTPS_PORT") or "443"
    setup.left_to_do.append(
        t("On the router: forward TCP 80, TCP 443 and UDP 443 to this server.")
    )
    return f"https://{domain}" + ("" if port == "443" else f":{port}")


def _own(setup: Setup) -> str:
    terminal, project = setup.terminal, setup.project
    port = project.root.get("GATEWAY_PORT") or "8088"
    terminal.say(
        t(
            "Point it at 127.0.0.1:{port}; it has to set X-Forwarded-For itself.",
            port=port,
        )
    )
    return terminal.ask(
        t("Address of the Mini App (empty: later)"),
        project.bot.get("MINI_APP_URL"),
        check=_check_address,
    ).rstrip("/")
