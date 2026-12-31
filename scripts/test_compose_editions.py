"""The compose files, as ``docker compose config`` reads them.

The core file alone runs the released images, whose registry and tag come
from the root .env; the file of a public module adds its container. Skipped
without docker.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = "docker-compose.yml"
DEV = "docker-compose.dev.yml"
RADAR = "extensions/discovery/compose.yml"
KARAOKE = "extensions/karaoke/compose.yml"
METRICS = "extensions/metrics/compose.yml"
COLLECTION = "compose.collection.yml"
OWN = ("backend", "tg_bot", "mini_app")
# compose refuses a missing env_file even with --no-env-resolution; a clean
# checkout (CI) has none, so empty ones stand in for the run
SERVICE_ENV_FILES = ("backend/.env", "tg_bot/.env")


@contextmanager
def _service_env_files() -> Iterator[None]:
    """Create the missing service .env files empty; remove them afterwards."""
    created = [ROOT / name for name in SERVICE_ENV_FILES if not (ROOT / name).exists()]
    for path in created:
        path.write_text("", encoding="utf-8")
    try:
        yield
    finally:
        for path in created:
            path.unlink(missing_ok=True)


def _config(*files: str, env: str = "") -> dict:
    """The merged configuration of ``files`` with a root .env of ``env``."""
    with tempfile.TemporaryDirectory() as tmp, _service_env_files():
        env_file = Path(tmp) / "root.env"
        env_file.write_text(
            "TELEGRAM_BOT_TOKEN=x\nBACKEND_INTERNAL_TOKEN=y\n" + env, encoding="utf-8"
        )
        command = ["docker", "compose", "--env-file", str(env_file)]
        for name in files:
            command += ["-f", name]
        command += ["config", "--no-env-resolution", "--format", "json"]
        environ = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("COMPOSE_") and key != "ENABLED_EXTENSIONS"
        }
        result = subprocess.run(
            command, cwd=ROOT, env=environ, capture_output=True, text=True, check=False
        )
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def _docker_compose() -> bool:
    if shutil.which("docker") is None:
        return False
    probe = subprocess.run(
        ["docker", "compose", "version"], capture_output=True, check=False
    )
    return probe.returncode == 0


@unittest.skipUnless(_docker_compose(), "docker compose is not available")
class CoreEditionTests(unittest.TestCase):
    def test_the_core_runs_released_images(self) -> None:
        services = _config(CORE)["services"]

        self.assertEqual(
            sorted(services), ["backend", "gateway", "mini_app", "navidrome", "tg_bot"]
        )
        for name in OWN:
            self.assertEqual(
                services[name]["image"], f"ghcr.io/ownify-music/ownify-{name}:latest"
            )
            self.assertIn("build", services[name])
        self.assertEqual(services["backend"]["environment"]["ENABLED_EXTENSIONS"], "")

    def test_the_registry_and_tag_come_from_the_root_env(self) -> None:
        env = "OWNIFY_REGISTRY=docker.io/someone\nOWNIFY_TAG=0.1.0\n"
        services = _config(CORE, env=env)["services"]

        self.assertEqual(
            services["tg_bot"]["image"], "docker.io/someone/ownify-tg_bot:0.1.0"
        )

    def test_the_clients_are_built_with_the_interface_texts(self) -> None:
        services = _config(CORE)["services"]

        for name in ("tg_bot", "mini_app"):
            contexts = services[name]["build"]["additional_contexts"]
            self.assertEqual(Path(contexts["locales"]), ROOT / "locales")

    def test_the_backend_knows_this_computer(self) -> None:
        hosts = _config(CORE)["services"]["backend"]["extra_hosts"]

        self.assertEqual(hosts, ["host.docker.internal=host-gateway"])

    def test_a_collection_is_read_only(self) -> None:
        services = _config(CORE, COLLECTION, env="COLLECTION_DIR=/srv/my music\n")
        mounts = services["services"]["backend"]["volumes"]
        one = next(mount for mount in mounts if mount["target"] == "/collection")

        self.assertTrue(one["read_only"])
        self.assertTrue(one["source"].endswith("my music"))

    def test_navidrome_sees_client_addresses_without_header_logins(self) -> None:
        environment = _config(CORE)["services"]["navidrome"]["environment"]

        self.assertTrue(environment["ND_EXTAUTH_TRUSTEDSOURCES"])
        # not a valid HTTP header name: no request can log in by it
        self.assertNotRegex(environment["ND_EXTAUTH_USERHEADER"], r"^[\w-]+$")
        gateway = (ROOT / "gateway" / "nginx.conf").read_text(encoding="utf-8")
        block = gateway.split("location /navidrome/ {", 1)[1].split("\n    }", 1)[0]
        self.assertEqual(environment["ND_CLIENTIPHEADER"], "X-Real-IP")
        for header in ("X-Real-IP", "X-Forwarded-For"):
            self.assertIn(f"proxy_set_header {header} $remote_addr;", block)
        self.assertIn('proxy_set_header True-Client-IP "";', block)

    def test_no_container_can_gain_rights(self) -> None:
        env = (
            "COMPOSE_PROFILES=ngrok,caddy,postgres,offsite,files\n"
            "METRICS_TOKEN=x\nGRAFANA_ADMIN_PASSWORD=x\n"
        )
        services = _config(CORE, RADAR, KARAOKE, METRICS, env=env)["services"]

        for name, service in services.items():
            with self.subTest(service=name):
                self.assertEqual(service["security_opt"], ["no-new-privileges:true"])
                self.assertEqual(service["cap_drop"], ["ALL"])

    def test_the_mini_app_runs_its_own_scripts_only(self) -> None:
        gateway = (ROOT / "gateway" / "nginx.conf").read_text(encoding="utf-8")

        self.assertIn("default-src 'self'", gateway)
        self.assertNotIn("script-src", gateway)
        self.assertIn("frame-ancestors 'self' https://web.telegram.org", gateway)


@unittest.skipUnless(_docker_compose(), "docker compose is not available")
class OffsiteTests(unittest.TestCase):
    def test_rclone_sees_the_archives_and_the_backend_only(self) -> None:
        env = "COMPOSE_PROFILES=offsite\nOFFSITE_PASSWORD=secret\n"
        services = _config(CORE, env=env)["services"]
        rclone = services["rclone"]

        self.assertNotIn("ports", rclone)
        self.assertEqual(rclone["environment"]["RCLONE_RC_PASS"], "secret")
        self.assertEqual(
            services["backend"]["environment"]["OFFSITE_PASSWORD"], "secret"
        )
        folders = {
            volume["target"]: volume.get("read_only", False)
            for volume in rclone["volumes"]
        }
        self.assertEqual(folders, {"/config": False, "/archives": True})
        neighbours = [
            name
            for name, service in services.items()
            if "offsite-net" in service["networks"]
        ]
        self.assertEqual(sorted(neighbours), ["backend", "rclone"])


@unittest.skipUnless(_docker_compose(), "docker compose is not available")
class FileManagerTests(unittest.TestCase):
    def test_it_is_reached_by_the_gateway_only(self) -> None:
        services = _config(CORE, env="COMPOSE_PROFILES=ngrok,files\n")["services"]
        files = services["filebrowser"]

        self.assertNotIn("ports", files)
        self.assertEqual(list(files["networks"]), ["files-net"])
        neighbours = [
            name
            for name, service in services.items()
            if "files-net" in (service.get("networks") or {})
        ]
        self.assertEqual(sorted(neighbours), ["filebrowser", "gateway"])
        folders = {
            volume["target"]: volume.get("read_only", False)
            for volume in files["volumes"]
        }
        self.assertEqual(
            folders,
            {
                "/config.yaml": True,
                "/state": False,
                "/srv/import": False,
                "/srv/library": True,
            },
        )
        self.assertEqual(
            services["backend"]["environment"]["COMPOSE_PROFILES"], "ngrok,files"
        )

    def test_the_gateway_names_the_user_itself(self) -> None:
        gateway = (ROOT / "gateway" / "nginx.conf").read_text(encoding="utf-8")
        block = gateway.split("location /files/ {", 1)[1].split("\n    }", 1)[0]

        self.assertIn("auth_request /_files_session;", block)
        self.assertIn("proxy_set_header X-Forwarded-User $files_user;", block)


@unittest.skipUnless(_docker_compose(), "docker compose is not available")
class RadarTests(unittest.TestCase):
    def test_the_container_is_reached_by_the_backend_only(self) -> None:
        env = "EXTENSION_DISCOVERY_TOKEN=secret\nOWNIFY_TAG=0.2.0\n"
        services = _config(CORE, RADAR, env=env)["services"]
        radar, backend = services["discovery"], services["backend"]

        self.assertEqual(radar["image"], "ghcr.io/ownify-music/ownify-discovery:0.2.0")
        self.assertNotIn("ports", radar)
        self.assertNotIn("volumes", radar)
        neighbours = [
            name
            for name, service in services.items()
            if "discovery-net" in service["networks"]
        ]
        self.assertEqual(sorted(neighbours), ["backend", "discovery"])
        self.assertIn("ownify-net", backend["networks"])
        for service in (radar, backend):
            self.assertEqual(
                service["environment"]["EXTENSION_DISCOVERY_TOKEN"], "secret"
            )
        self.assertEqual(
            backend["environment"]["EXTENSION_DISCOVERY_URL"], "http://discovery:8100"
        )

    def test_the_example_lines_switch_it_on(self) -> None:
        env = (ROOT / "extensions/discovery/compose.env.example").read_text(
            encoding="utf-8"
        )
        self.assertIn(f"COMPOSE_FILE={CORE}:{RADAR}\n", env)
        services = _config(CORE, RADAR, env=env)["services"]

        for name in ("backend", "tg_bot"):
            self.assertEqual(
                services[name]["environment"]["ENABLED_EXTENSIONS"], "discovery"
            )


@unittest.skipUnless(_docker_compose(), "docker compose is not available")
class KaraokeTests(unittest.TestCase):
    def test_the_container_has_its_models_and_no_music(self) -> None:
        env = "EXTENSION_KARAOKE_TOKEN=secret\nKARAOKE_THREADS=3\n"
        services = _config(CORE, KARAOKE, env=env)["services"]
        karaoke, backend = services["karaoke"], services["backend"]

        self.assertEqual(karaoke["image"], "ghcr.io/ownify-music/ownify-karaoke:latest")
        self.assertNotIn("ports", karaoke)
        self.assertEqual(
            [(v["type"], v["source"], v["target"]) for v in karaoke["volumes"]],
            [("volume", "karaoke-models", "/models")],
        )
        self.assertEqual(karaoke["environment"]["KARAOKE_THREADS"], "3")
        neighbours = [
            name
            for name, service in services.items()
            if "karaoke-net" in service["networks"]
        ]
        self.assertEqual(sorted(neighbours), ["backend", "karaoke"])
        self.assertIn("ownify-net", backend["networks"])
        for service in (karaoke, backend):
            self.assertEqual(
                service["environment"]["EXTENSION_KARAOKE_TOKEN"], "secret"
            )
        self.assertEqual(
            backend["environment"]["EXTENSION_KARAOKE_URL"], "http://karaoke:8100"
        )

    def test_the_example_lines_switch_it_on(self) -> None:
        env = (ROOT / "extensions/karaoke/compose.env.example").read_text(
            encoding="utf-8"
        )
        self.assertIn(f"COMPOSE_FILE={CORE}:{KARAOKE}\n", env)
        services = _config(CORE, KARAOKE, env=env)["services"]

        for name in ("backend", "tg_bot"):
            self.assertEqual(
                services[name]["environment"]["ENABLED_EXTENSIONS"], "karaoke"
            )


@unittest.skipUnless(_docker_compose(), "docker compose is not available")
class MetricsTests(unittest.TestCase):
    ENV = "METRICS_TOKEN=secret\nGRAFANA_ADMIN_PASSWORD=mine\n"

    def test_only_grafana_is_published_and_on_this_host_alone(self) -> None:
        config = _config(CORE, METRICS, env=self.ENV)
        services = config["services"]
        grafana, prometheus = services["grafana"], services["prometheus"]

        self.assertNotIn("ports", prometheus)
        self.assertEqual([port["host_ip"] for port in grafana["ports"]], ["127.0.0.1"])
        neighbours = [
            name
            for name, service in services.items()
            if "metrics-net" in service["networks"]
        ]
        self.assertEqual(sorted(neighbours), ["backend", "grafana", "prometheus"])
        for service in (grafana, prometheus):
            self.assertEqual(list(service["networks"]), ["metrics-net"])
        for service in (services["backend"], prometheus):
            self.assertEqual(service["environment"]["METRICS_TOKEN"], "secret")
        self.assertNotIn("METRICS_TOKEN", grafana["environment"])

    def test_it_does_not_start_without_its_secrets(self) -> None:
        for missing in ("METRICS_TOKEN", "GRAFANA_ADMIN_PASSWORD"):
            lines = [line for line in self.ENV.splitlines() if missing not in line]
            with self.assertRaisesRegex(AssertionError, missing):
                _config(CORE, METRICS, env="\n".join(lines))

    def test_the_example_lines_switch_it_on(self) -> None:
        env = (ROOT / "extensions/metrics/compose.env.example").read_text(
            encoding="utf-8"
        )
        self.assertIn(f"COMPOSE_FILE={CORE}:{METRICS}\n", env)
        services = _config(CORE, METRICS, env=env + self.ENV)["services"]
        self.assertEqual(
            services["backend"]["environment"]["ENABLED_EXTENSIONS"], "metrics"
        )


if __name__ == "__main__":
    unittest.main()
