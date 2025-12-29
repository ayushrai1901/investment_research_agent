#!/usr/bin/env python
"""Simple HTTP server using http.server (no subprocess issues on Windows)."""
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from backend.agent.orchestrator import Orchestrator

orch = Orchestrator()

class AnalyzeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            response = {
                "message": "Investment Research Agent API",
                "status": "running",
                "endpoints": [
                    "POST /analyze with {'query': '...'}"
                ]
            }
            self.wfile.write(json.dumps(response).encode())
        else:
            self.send_response(404)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Not found"}).encode())

    def do_POST(self):
        if self.path == "/analyze":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                data = json.loads(body)
                query = data.get("query", "")
                result = orch.run(query)
                
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(result, default=str).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
        else:
            self.send_response(404)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode())

    def log_message(self, format, *args):
        print(f"[HTTP] {format % args}")

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), AnalyzeHandler)
    print("Investment Research Agent API running on http://127.0.0.1:8000")
    print("POST /analyze with {'query': '...'}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()
