#!/usr/bin/env python
"""
Simple HTTP server that serves the frontend and handles API requests.
Handles both static HTML and JSON API endpoints.
"""
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path
from backend.agent.orchestrator import Orchestrator
from backend.tools.market_data import fetch_historical_prices

orch = Orchestrator()

class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        
        if path == "/" or path == "/frontend.html":
            # Serve the frontend with UTF-8 encoding
            try:
                with open("frontend.html", "r", encoding="utf-8") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(content.encode("utf-8"))
            except FileNotFoundError:
                self.send_response(404)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Frontend not found"}).encode())
        else:
            self.send_response(404)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": f"GET {path} not found"}).encode())

    def do_POST(self):
        path = urlparse(self.path).path
        
        if path == "/analyze":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                data = json.loads(body)
                query = data.get("query", "").strip()
                if not query:
                    self.send_response(400)
                    self.send_header("Content-type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Query is required"}).encode())
                    return
                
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
        elif path == "/historical":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                data = json.loads(body)
                tickers = data.get("tickers", [])
                period = data.get("period", "1y")
                interval = data.get("interval", "1d")

                if not isinstance(tickers, list) or not tickers:
                    self.send_response(400)
                    self.send_header("Content-type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "tickers (non-empty list) required"}).encode())
                    return

                out = {t: fetch_historical_prices(t, period=period, interval=interval) for t in tickers}

                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"series": out}, default=str).encode())
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
        else:
            self.send_response(404)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": f"POST {path} not found"}).encode())

    def log_message(self, format, *args):
        # Suppress default logging, print custom message
        print(f"[{self.client_address[0]}] {format % args}")

if __name__ == "__main__":
    server_address = ("127.0.0.1", 8000)
    server = HTTPServer(server_address, RequestHandler)
    print("=" * 70)
    print("Investment Research Agent - Web Frontend")
    print("=" * 70)
    print(f"🌐 Open browser: http://127.0.0.1:8000")
    print(f"📊 Data sources: Yahoo Finance (live) + RSS Feeds (live)")
    print("Press Ctrl+C to stop")
    print("=" * 70)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        server.shutdown()
