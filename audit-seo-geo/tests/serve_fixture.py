"""Serve the skill's local fixture site on a fixed port until killed (for end-to-end evals)."""
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixture_site import Handler  # noqa: E402

port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
httpd.cfg = {}
print(f"http://127.0.0.1:{port}", flush=True)
httpd.serve_forever()
