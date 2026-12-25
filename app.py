"""Bangla speech-to-text.

python app.py                      web page with microphone and file upload
python app.py talk.mp3             print the text
python app.py talk.mp3 --srt a.srt also save subtitles
"""

import argparse
import io
import json
import sys
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from stt.engine import DEFAULT_MODEL, MODELS, AudioError, Transcriber
from stt.output import to_srt

ROOT = Path(__file__).parent
MAX_UPLOAD_BYTES = 25 * 1024 * 1024


def make_handler(transcriber: Transcriber, page: bytes) -> type[BaseHTTPRequestHandler]:
    busy = threading.Lock()  # one job at a time keeps a small laptop usable

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, data: dict) -> None:
            body = json.dumps(data, ensure_ascii=False).encode()
            self._send(status, body, "application/json")

        def do_GET(self) -> None:
            if self.path != "/":
                return self._send_json(404, {"error": "Not found"})
            self._send(200, page, "text/html")

        def do_POST(self) -> None:
            if self.path != "/transcribe":
                return self._send_json(404, {"error": "Not found"})
            origin = self.headers.get("Origin")
            port = self.server.server_port
            if origin and origin not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
                return self._send_json(403, {"error": "Other websites may not use this server"})
            try:
                size = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self._send_json(411, {"error": "Content-Length required"})
            if not 0 < size <= MAX_UPLOAD_BYTES:
                self.close_connection = True
                return self._send_json(413, {"error": "ফাইল খালি অথবা ২৫ MB-এর বেশি।"})
            audio = io.BytesIO(self.rfile.read(size))
            if not busy.acquire(blocking=False):
                return self._send_json(429, {"error": "আগের অডিওর কাজ চলছে। একটু পরে চেষ্টা করুন।"})
            try:
                result = transcriber.transcribe(audio)
            except AudioError:
                return self._send_json(400, {"error": "এই ফাইলটি অডিও হিসেবে পড়া যাচ্ছে না।"})
            finally:
                busy.release()
            self._send_json(200, {
                "text": result.text,
                "srt": to_srt(result.segments),
                "segments": [asdict(segment) for segment in result.segments],
            })

        def log_message(self, *_args) -> None:
            """Stay quiet: recordings and transcripts are private."""

    return Handler


def serve(transcriber: Transcriber, port: int) -> None:
    page = (ROOT / "web" / "index.html").read_bytes()
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(transcriber, page))
    print(f"Open http://127.0.0.1:{port} (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("audio", nargs="?", help="audio or video file")
    parser.add_argument("--srt", type=Path, help="save subtitles to this file")
    parser.add_argument("--model", choices=MODELS, default=DEFAULT_MODEL)
    parser.add_argument("--port", type=int, default=8002)
    args = parser.parse_args()
    if args.srt and not args.audio:
        parser.error("--srt needs an audio file")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        print("Loading model ...", file=sys.stderr)
        transcriber = Transcriber(args.model)
        if not args.audio:
            return serve(transcriber, args.port)
        result = transcriber.transcribe(args.audio)
    except AudioError as error:
        sys.exit(f"Error: {error}")
    print(result.text or "(no speech found)")
    if args.srt:
        args.srt.write_text(to_srt(result.segments), encoding="utf-8")
        print(f"Saved {args.srt}", file=sys.stderr)


if __name__ == "__main__":
    main()
