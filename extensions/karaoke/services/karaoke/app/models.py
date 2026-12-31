"""The two models: fetched once into a volume, checked, loaded for a job."""

from __future__ import annotations

import hashlib
import logging
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import httpx

logger = logging.getLogger(__name__)

_HUB = "https://huggingface.co"
_WORDS = (
    f"{_HUB}/csukuangfj/sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-int8"
    "-2025-11-12/resolve/6abf1ece20cd2308bdb7d13cd78ec1c44fa4c094"
)
_ATTEMPTS = 3
_PAUSE = 5.0
_PIECE = 1024 * 1024


class ModelFile(NamedTuple):
    """A file, where it was published, and what it must be."""

    name: str
    url: str
    size: int
    sha256: str


# HTDemucs fine-tuned for voices, by Meta Research; MIT
VOICE = ModelFile(
    "htdemucs_ft_vocals.onnx",
    f"{_HUB}/StemSplitio/htdemucs-ft-vocals-onnx/resolve/"
    "2ef0d757d3e226d0da85fb8c71514f464fcabdd0/htdemucs_ft_vocals.onnx",
    316_446_953,
    "8c5d5e2da1f27050240bb80236673307ee3b40d4b064066d9350f4d64bfd544d",
)
# omniASR CTC 300M, by Meta Research, converted by the authors of sherpa-onnx;
# Apache-2.0
WORDS = ModelFile(
    "omnilingual_ctc_300m_int8.onnx",
    f"{_WORDS}/model.int8.onnx",
    365_352_120,
    "e7c4e54ee4c4c47829cc6667d5d00ed8ea7bef1dcfeef0fce766f77752a2726c",
)
TOKENS = ModelFile(
    "omnilingual_ctc_300m_tokens.txt",
    f"{_WORDS}/tokens.txt",
    86_423,
    "a7a044c52cb29cbe8b0dc1953e92cefd4ca16b0ed968177b6beab21f9a7d0b31",
)

# megabytes there and to come
Told = Callable[[int, int], None]


class ModelError(Exception):
    """A model cannot be fetched or is not what it should be."""


class ModelStore:
    """The files of the models in their folder."""

    def __init__(self, folder: Path, http: httpx.Client, mirror: str = "") -> None:
        self._folder = folder
        self._http = http
        self._mirror = mirror.rstrip("/")

    def path(self, file: ModelFile, told: Told = lambda _there, _all: None) -> Path:
        """The file, fetched if it is not there yet (blocking).

        Raises:
            ModelError: it is not to be had.
        """
        target = self._folder / file.name
        # its checksum was right when it got this name
        if target.is_file() and target.stat().st_size == file.size:
            return target
        url = f"{self._mirror}/{file.name}" if self._mirror else file.url
        for attempt in range(1, _ATTEMPTS + 1):
            try:
                self._fetch(url, target, file, told)
                return target
            except (httpx.HTTPError, OSError, ModelError) as error:
                reason = f"{file.name}: {error or type(error).__name__}"
                logger.warning("attempt %d of %d: %s", attempt, _ATTEMPTS, reason)
                if attempt < _ATTEMPTS:
                    time.sleep(_PAUSE)
        raise ModelError(reason)

    def _fetch(self, url: str, target: Path, file: ModelFile, told: Told) -> None:
        logger.info("fetching %s (%d MB)", file.name, file.size // 10**6)
        part = target.with_name(f"{target.name}.part")
        digest, there = hashlib.sha256(), 0
        try:
            with (
                self._http.stream("GET", url, follow_redirects=True) as answer,
                part.open("wb") as out,
            ):
                answer.raise_for_status()
                for piece in answer.iter_bytes(_PIECE):
                    there += len(piece)
                    if there > file.size:
                        break
                    out.write(piece)
                    digest.update(piece)
                    told(there // 10**6, file.size // 10**6)
            if there != file.size or digest.hexdigest() != file.sha256:
                raise ModelError("not the file it should be")
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)


def load(path: Path, threads: int) -> Any:
    """A model ready to compute.

    Without folded constants and without an arena the voice model needs
    1.5 GB instead of 6 to 8, and is as fast.
    """
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = threads
    options.inter_op_num_threads = 1
    options.enable_cpu_mem_arena = False
    return onnxruntime.InferenceSession(
        str(path),
        options,
        providers=["CPUExecutionProvider"],
        disabled_optimizers=["ConstantFolding"],
    )
