"""Fast tests with a fake model. evaluate.py checks the real one."""

import http.client
import io
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from types import SimpleNamespace
from unittest import mock

from app import MAX_UPLOAD_BYTES, make_handler
from stt import engine
from stt.engine import AudioError, Segment, Transcriber, Transcript
from stt.metrics import character_errors, clean, word_errors
from stt.output import srt_time, to_srt

CLIP = "samples/01_weather.mp3"


class FormatTests(unittest.TestCase):
    def test_srt_time_rounds_and_carries(self):
        self.assertEqual(srt_time(0), "00:00:00,000")
        self.assertEqual(srt_time(3661.5), "01:01:01,500")
        self.assertEqual(srt_time(59.9999), "00:01:00,000")

    def test_srt_layout(self):
        text = to_srt((Segment(0, 1.5, "এক"), Segment(2, 3, "দুই")))
        self.assertEqual(
            text,
            "1\n00:00:00,000 --> 00:00:01,500\nএক\n\n2\n00:00:02,000 --> 00:00:03,000\nদুই\n",
        )


class MetricTests(unittest.TestCase):
    def test_punctuation_and_unicode_form_do_not_count_as_errors(self):
        self.assertEqual(word_errors("ভাল\u09cb, \u09df।", "ভাল\u09c7\u09be \u09af\u09bc")[0], 0)

    def test_vowel_sign_mistake_counts(self):
        self.assertEqual(clean("ডাল"), "ডাল")
        self.assertEqual(word_errors("এক কেজি ডাল", "এক কেজি দাল"), (1, 3))
        self.assertEqual(character_errors("ডাল", "দাল"), (1, 3))

    def test_missing_and_extra_words(self):
        self.assertEqual(word_errors("এক দুই তিন", "এক তিন"), (1, 3))
        self.assertEqual(word_errors("এক", "এক দুই তিন"), (2, 1))


class TranscriberTests(unittest.TestCase):
    def setUp(self):
        self.model = mock.Mock()
        self.model.transcribe.return_value = (
            iter([SimpleNamespace(start=0, end=2, text=" আজ "),
                  SimpleNamespace(start=2, end=3, text="  ")]), None)
        for target, value in (("WhisperModel", mock.Mock(return_value=self.model)),
                              ("MODELS_DIR", mock.MagicMock())):
            patcher = mock.patch.object(engine, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_real_audio_is_decoded_and_blank_segments_dropped(self):
        result = Transcriber().transcribe(CLIP)
        self.assertEqual(result.text, "আজ")
        self.assertAlmostEqual(result.duration, 4.1, delta=0.2)

    def test_bad_missing_and_too_long_audio(self):
        transcriber = Transcriber()
        for audio in (io.BytesIO(b"not audio"), io.BytesIO(b""), "missing.mp3"):
            with self.subTest(audio=audio), self.assertRaises(AudioError):
                transcriber.transcribe(audio)
        with mock.patch.object(engine, "MAX_MINUTES", 0.01):
            with self.assertRaisesRegex(AudioError, "longer"):
                transcriber.transcribe(CLIP)

    def test_missing_model_says_what_to_run(self):
        engine.MODELS_DIR.__truediv__.return_value.__truediv__.return_value.exists.return_value = False
        with self.assertRaisesRegex(AudioError, "download_model.py"):
            Transcriber()


class WebTests(unittest.TestCase):
    def setUp(self):
        self.transcriber = mock.Mock()
        self.transcriber.transcribe.return_value = Transcript((Segment(0, 1, "আজ"),), 1.0)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.transcriber, b"page"))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, body, headers=None, path="/transcribe"):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        try:
            connection.request("POST", path, body, headers or {})
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_upload_returns_text_and_subtitles(self):
        status, data = self.post(b"audio")
        self.assertEqual((status, data["text"]), (200, "আজ"))
        self.assertIn("-->", data["srt"])

    def test_bad_requests(self):
        self.assertEqual(self.post(b"")[0], 413)
        self.assertEqual(self.post(None, {"Content-Length": str(MAX_UPLOAD_BYTES + 1)})[0], 413)
        self.assertEqual(self.post(b"x", path="/other")[0], 404)
        self.transcriber.transcribe.side_effect = AudioError("bad")
        self.assertEqual(self.post(b"x")[0], 400)

    def test_other_websites_are_refused(self):
        self.assertEqual(self.post(b"x", {"Origin": "https://evil.example"})[0], 403)
        own = f"http://127.0.0.1:{self.server.server_port}"
        self.assertEqual(self.post(b"x", {"Origin": own})[0], 200)

    def test_second_job_is_refused_while_one_runs(self):
        started, finish = threading.Event(), threading.Event()

        def slow(_audio):
            started.set()
            finish.wait(10)
            return Transcript((), 1.0)

        self.transcriber.transcribe.side_effect = slow
        first = threading.Thread(target=self.post, args=(b"one",))
        first.start()
        started.wait(10)
        self.assertEqual(self.post(b"two")[0], 429)
        finish.set()
        first.join()
        self.assertEqual(self.post(b"three")[0], 200)


if __name__ == "__main__":
    unittest.main()
