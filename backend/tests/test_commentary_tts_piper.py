import io
import wave

import pytest

from app.commentary.tts import TTSClient
from app.commentary.tts_piper import PiperTTS
from app.race.models import CommentarySettings
from tests.test_commentary_fakes import FakeClock

RATE = 16_000


class FakeVoice:
    def __init__(self, path):
        self.name = path.stem
        self.texts = []

    def synthesize_wav(self, text, wav):
        self.texts.append(text)
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(b"\0\0" * RATE)  # one second


def add_voice(folder, name, config=True):
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.onnx").write_bytes(b"model")
    if config:
        (folder / f"{name}.onnx.json").write_text("{}")


@pytest.fixture
def loaded():
    return []


@pytest.fixture
def make(tmp_path, loaded):
    def _make(lang="de"):
        def loader(path):
            loaded.append(path.stem)
            return FakeVoice(path)

        return PiperTTS(tmp_path / "piper", lang, loader=loader)

    return _make


async def collect(tts, text, **kw):
    return b"".join([c async for c in tts.stream(text, **kw)])


async def test_speaks_wav_with_the_voice_of_the_language(tmp_path, make, loaded):
    add_voice(tmp_path / "piper", "de_DE-thorsten-medium")
    add_voice(tmp_path / "piper", "it_IT-paola-medium")
    tts = make()
    assert isinstance(tts, TTSClient) and tts.available
    data = await collect(tts, "Grünes Licht!")
    with wave.open(io.BytesIO(data)) as wav:
        assert wav.getframerate() == RATE and wav.getnframes() == RATE
    await collect(tts, "Noch eine Zeile")
    assert loaded == ["de_DE-thorsten-medium"]  # loaded once
    assert tts.bytes_per_second == 2 * RATE


async def test_voice_id_selects_an_installed_voice(tmp_path, make, loaded):
    add_voice(tmp_path / "piper", "de_DE-eva_k-x_low")
    add_voice(tmp_path / "piper", "de_DE-thorsten-high")
    tts = make()
    await collect(tts, "a", voice_id="de_DE-thorsten-high")
    await collect(tts, "a", voice_id="an-elevenlabs-id")  # unknown: the first voice
    assert loaded == ["de_DE-thorsten-high", "de_DE-eva_k-x_low"]


async def test_unavailable_without_a_matching_voice_until_it_is_added(tmp_path, make):
    add_voice(tmp_path / "piper", "de_DE-thorsten-medium", config=False)  # half a download
    tts = make()
    assert not tts.available and await collect(tts, "a") == b""
    add_voice(tmp_path / "piper", "de_DE-thorsten-medium")
    assert tts.available
    tts.language_code = "en"
    assert not tts.available


async def test_a_broken_voice_never_raises(tmp_path):
    add_voice(tmp_path / "piper", "de_DE-kaputt-low")

    def loader(path):
        raise RuntimeError("bad model")

    tts = PiperTTS(tmp_path / "piper", "de", loader=loader)
    assert await collect(tts, "a") == b""
    assert not tts.available


async def test_director_ignores_the_budget_and_uses_the_wav_length(tmp_path, make):
    from app.commentary.director import CommentaryDirector
    from app.commentary.llm import TemplateWriter
    from tests.test_commentary_events import ev_started, state
    from tests.test_commentary_fakes import CARS, Sink, make_budget

    add_voice(tmp_path / "piper", "de_DE-thorsten-medium")
    tts, sink, clock = make(), Sink(), FakeClock()
    director = CommentaryDirector(
        CommentarySettings(language="de"),
        cars=lambda: CARS,
        writer=TemplateWriter(),
        tts=tts,
        budget=make_budget(session=0, monthly=0),
        on_line=sink.on_line,
        on_stop=sink.on_stop,
        clock=clock,
    )
    await director.submit(ev_started(), state())
    await director.step()
    (line,) = sink.lines
    assert line.audio_url
    audio = b"".join([c async for c in director.audio_stream(line.id)])
    assert audio[:4] == b"RIFF"
    cur = director._current
    assert cur.busy_until - cur.started == pytest.approx(1.0, abs=0.01)
