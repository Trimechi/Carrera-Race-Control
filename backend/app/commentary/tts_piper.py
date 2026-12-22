"""Local text-to-speech with Piper: free, offline, no API key.

``piper-tts`` is an optional package (GPL-3.0, imported only when it is installed). Voices are
the ``<name>.onnx`` + ``<name>.onnx.json`` pairs found in ``DATA_DIR/piper``; the one whose name
starts with the commentary language ("de_DE-thorsten-medium" for "de") is used, so a text is
never read by a voice of another language. New voices are picked up without a restart.

Same contract as `ElevenLabsTTS`: nothing raises into the caller.
"""

from __future__ import annotations

import asyncio
import importlib.util
import io
import logging
import threading
import wave
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_CHUNK = 16 * 1024


def _load_voice(path: Path) -> Any:
    from piper import PiperVoice

    return PiperVoice.load(str(path))


def _piper_installed() -> bool:
    return importlib.util.find_spec("piper") is not None


class PiperTTS:
    free = True  # local synthesis: the character budget does not apply
    media_type = "audio/wav"

    def __init__(
        self,
        voices_dir: str | Path,
        language_code: str,
        loader: Callable[[Path], Any] | None = None,
    ) -> None:
        self.voices_dir = Path(voices_dir)
        self._language = language_code
        self._installed = loader is not None or _piper_installed()
        self._loader = loader or _load_voice
        self._lock = threading.Lock()  # one synthesis at a time; also guards _loaded
        self._loaded: tuple[Path, Any] | None = None
        self._broken: set[Path] = set()
        self._logged: set[str] = set()
        # 16 bit mono; the real rate is known after the first line (medium voices: 22050 Hz).
        self.bytes_per_second = 2 * 22_050

    # ------------------------------------------------------------------ voices

    @property
    def language_code(self) -> str:
        return self._language

    @language_code.setter
    def language_code(self, value: str) -> None:
        if value != self._language:
            self._language = value
            self.warm_up()

    def _voices(self) -> list[Path]:
        try:
            found = sorted(self.voices_dir.glob(f"{self._language}_*.onnx"))
        except OSError:
            return []
        return [
            p for p in found if p not in self._broken and p.with_name(p.name + ".json").is_file()
        ]

    def _voice_path(self, voice_id: str | None) -> Path | None:
        """The voice named in the settings if it is installed, else the first one."""
        voices = self._voices()
        return next((p for p in voices if p.stem == voice_id), voices[0] if voices else None)

    @property
    def available(self) -> bool:
        if not self._installed:
            self._log_once("package", "Piper: package piper-tts not installed, text only")
            return False
        if not self._voices():
            self._log_once(
                f"voice:{self._language}",
                f"Piper: no '{self._language}' voice in {self.voices_dir}, text only",
            )
            return False
        return True

    def _log_once(self, key: str, message: str) -> None:
        if key not in self._logged:
            self._logged.add(key)
            log.warning(message)

    def warm_up(self) -> None:
        """Load the voice in the background, so that the first line is not late."""
        if self.available:
            threading.Thread(target=self._warm_up, name="piper-warm-up", daemon=True).start()

    def _warm_up(self) -> None:
        path = self._voice_path(None)
        if path is None:
            return
        try:
            with self._lock:
                self._voice(path)
        except Exception as exc:  # noqa: BLE001
            self._mark_broken(path, exc)

    # ------------------------------------------------------------------ synthesis

    def _voice(self, path: Path) -> Any:
        if self._loaded is None or self._loaded[0] != path:
            self._loaded = (path, self._loader(path))
            log.info("Piper voice loaded: %s", path.stem)
        return self._loaded[1]

    def _mark_broken(self, path: Path, exc: Exception) -> None:
        self._broken.add(path)
        self._log_once(f"broken:{path}", f"Piper: voice {path.stem} failed ({exc!r}), not used")

    def _synthesize(self, text: str, path: Path) -> bytes:
        out = io.BytesIO()
        with self._lock:
            voice = self._voice(path)
            with wave.open(out, "wb") as wav:
                voice.synthesize_wav(text, wav)
                self.bytes_per_second = wav.getframerate() * wav.getsampwidth() * wav.getnchannels()
        return out.getvalue()

    def is_cached(self, text: str, *, voice_id: str | None = None) -> bool:
        return False

    async def stream(
        self, text: str, *, cacheable: bool = False, voice_id: str | None = None
    ) -> AsyncIterator[bytes]:
        if not self.available:
            return
        path = self._voice_path(voice_id)
        if path is None:
            return
        try:
            data = await asyncio.to_thread(self._synthesize, text, path)
        except Exception as exc:  # noqa: BLE001 - TTS must never break the director
            self._mark_broken(path, exc)
            return
        for i in range(0, len(data), _CHUNK):
            yield data[i : i + _CHUNK]
