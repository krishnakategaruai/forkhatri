"""Local server for recording: serves the repository and saves the recorded video next to this file.

Run `python serve.py`, then open the printed address in Chrome and keep that tab in front until its title says "saved" (add &v=genz for the second video).
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        (HERE / ("milavn-genz.mp4" if "v=genz" in self.path else "milavn-family-story.mp4")).write_bytes(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(204)
        self.end_headers()


print("http://localhost:8766/marketing/milavn-video/family-story.html?record=1")
ThreadingHTTPServer(("127.0.0.1", 8766), partial(Handler, directory=str(HERE.parents[1]))).serve_forever()
