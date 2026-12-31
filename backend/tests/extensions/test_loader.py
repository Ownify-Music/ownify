"""Tests of the extension loader and of the application reading the registry."""

from __future__ import annotations

import importlib
import sys
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType

import httpx
import pytest

from app.extensions import ExtensionError, ExtensionRegistry, load_extensions

HELLO = """
from fastapi import APIRouter

router = APIRouter()


@router.get("/hello")
async def hello():
    return {"hello": "%s"}


def register(registry):
    registry.add_router(router, prefix="/ext")
"""


@pytest.fixture
def make_package(tmp_path: Path) -> Iterator[Callable[[dict[str, str]], ModuleType]]:
    """Build a throw-away package whose sub-packages are extensions."""
    names: list[str] = []

    def _make(extensions: dict[str, str]) -> ModuleType:
        name = f"ext_{uuid.uuid4().hex}"
        root = tmp_path / name
        root.mkdir()
        (root / "__init__.py").write_text("", encoding="utf-8")
        (root / "helpers.py").write_text("NOT_AN_EXTENSION = 1\n", encoding="utf-8")
        for ext, source in extensions.items():
            (root / ext).mkdir()
            (root / ext / "__init__.py").write_text(source, encoding="utf-8")
        names.append(name)
        importlib.invalidate_caches()
        return importlib.import_module(name)

    sys.path.insert(0, str(tmp_path))
    yield _make
    sys.path.remove(str(tmp_path))
    for module in [m for m in sys.modules if m.split(".")[0] in names]:
        del sys.modules[module]


def test_every_sub_package_registers_in_name_order(make_package) -> None:
    package = make_package({"zeta": HELLO % "z", "alpha": HELLO % "a"})

    registry = load_extensions(package=package)

    assert registry.names == ["alpha", "zeta"]
    assert [item.owner for item in registry.routers] == ["alpha", "zeta"]


def test_plain_modules_are_not_extensions(make_package) -> None:
    registry = load_extensions(package=make_package({}))

    assert registry.names == []


def test_an_extension_without_register_stops_the_start(make_package) -> None:
    package = make_package({"broken": "VALUE = 1\n"})

    with pytest.raises(ExtensionError, match="'broken' has no register"):
        load_extensions(package=package)


def test_a_failing_register_names_the_extension(make_package) -> None:
    package = make_package(
        {"bad": "def register(registry):\n    raise ValueError('boom')\n"}
    )

    with pytest.raises(ExtensionError, match="'bad' failed to register: boom"):
        load_extensions(package=package)


def test_a_failing_import_names_the_extension(make_package) -> None:
    package = make_package({"bad": "import does_not_exist_anywhere\n"})

    with pytest.raises(ExtensionError, match="'bad' failed to import"):
        load_extensions(package=package)


def test_the_application_package_loads() -> None:
    registry = load_extensions()

    assert isinstance(registry, ExtensionRegistry)


async def test_the_application_includes_extension_routers(make_package) -> None:
    from app.main import create_app

    registry = load_extensions(package=make_package({"hello": HELLO % "world"}))
    app = create_app(registry)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/ext/hello")

    assert response.json() == {"hello": "world"}
    assert app.state.extensions is registry


@pytest.fixture
def module_root(tmp_path: Path) -> Iterator[Path]:
    """A folder of module folders; the default finder root comes back after."""
    from app.extensions.folders import extensions_root, install_finder

    yield tmp_path
    install_finder("app.extensions", extensions_root(), "backend")
    for name in [m for m in sys.modules if m.startswith("app.extensions.demo_")]:
        del sys.modules[name]


def test_module_folders_load_their_backend_part(module_root: Path) -> None:
    name = f"demo_{uuid.uuid4().hex[:8]}"
    (module_root / name / "backend").mkdir(parents=True)
    (module_root / name / "backend" / "__init__.py").write_text(
        HELLO % "folder", encoding="utf-8"
    )
    (module_root / name / "backend" / "extra.py").write_text(
        "VALUE = 7\n", encoding="utf-8"
    )
    (module_root / "bot_only" / "tg_bot").mkdir(parents=True)
    (module_root / "bot_only" / "tg_bot" / "__init__.py").write_text("", "utf-8")

    registry = load_extensions(root=module_root)
    extra = importlib.import_module(f"app.extensions.{name}.extra")

    assert registry.names == [name]
    assert extra.VALUE == 7


def test_only_enabled_module_folders_load(
    module_root: Path, caplog: pytest.LogCaptureFixture
) -> None:
    on, off = (f"demo_{uuid.uuid4().hex[:8]}" for _ in range(2))
    for name in (on, off):
        (module_root / name / "backend").mkdir(parents=True)
        (module_root / name / "backend" / "__init__.py").write_text(
            HELLO % name, encoding="utf-8"
        )
    caplog.set_level("INFO")

    registry = load_extensions(root=module_root, enabled={on, "missing_one"})
    load_extensions(root=module_root, enabled={on, "missing_one"})

    assert registry.names == [on]
    assert f"extension {off!r} is installed but not enabled" in caplog.text
    assert caplog.text.count("'missing_one', but no such extension") == 1


def test_enabled_names_come_from_the_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.extensions.folders import enabled_names

    monkeypatch.setenv("ENABLED_EXTENSIONS", " sources, ,karaoke ")
    assert enabled_names() == {"sources", "karaoke"}
    monkeypatch.delenv("ENABLED_EXTENSIONS")
    assert enabled_names() == set()


def test_switched_off_modules_keep_their_migrations_known(tmp_path: Path) -> None:
    from app.extensions.runtime import dormant_migrations

    for name in ("on", "off", "no_tables"):
        (tmp_path / name / "backend").mkdir(parents=True)
        (tmp_path / name / "backend" / "__init__.py").write_text("", "utf-8")
    for name in ("on", "off"):
        (tmp_path / name / "backend" / "migrations").mkdir()
    registry = ExtensionRegistry()
    registry.begin("on")

    assert dormant_migrations(registry, tmp_path) == [
        tmp_path / "off" / "backend" / "migrations"
    ]
