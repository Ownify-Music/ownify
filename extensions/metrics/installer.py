"""Metrics for the wizard (``./ownify``)."""

from installer.modules import Module
from installer.setup import Setup
from installer.texts import t


def _after_start(setup: Setup) -> None:
    port = setup.project.root.get("GRAFANA_PORT") or "3000"
    setup.left_to_do.append(
        t(
            "Charts: http://127.0.0.1:{port} on this computer, user admin, "
            "GRAFANA_ADMIN_PASSWORD from .env.",
            port=port,
        )
    )


MODULE = Module(
    title="Metrics",
    about="charts of requests, lyrics and services in Grafana",
    needs="400 MB of memory, 1.5 GB of disk",
    secrets=("METRICS_TOKEN", "GRAFANA_ADMIN_PASSWORD"),
    after_start=_after_start,
    russian={
        "Metrics": "Метрики",
        "charts of requests, lyrics and services in Grafana": (
            "графики запросов, текстов и сервисов в Grafana"
        ),
        "400 MB of memory, 1.5 GB of disk": "400 МБ памяти, 1,5 ГБ на диске",
        "Charts: http://127.0.0.1:{port} on this computer, user admin, "
        "GRAFANA_ADMIN_PASSWORD from .env.": (
            "Графики: http://127.0.0.1:{port} на этом компьютере, пользователь "
            "admin, пароль — GRAFANA_ADMIN_PASSWORD из .env."
        ),
    },
)
