import json
import os
import time
import urllib.parse
import urllib.request
import urllib.error
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from socketserver import ThreadingMixIn
from pathlib import Path
from typing import Optional, Tuple


APP_DIR = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    token_cache = {"token": "", "expire_at": 0.0}
    last_error = {"ts": 0.0, "where": "", "error": "", "detail": None}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def _send_json(self, code: int, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS, GET")
        self.end_headers()
        self.wfile.write(data)

    def _send_text(self, code: int, text: str):
        data = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS, GET")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS, GET")
        self.end_headers()

    def do_GET(self):
        if self.path.startswith("/baidu/health"):
            api_key, secret_key = self._get_keys()
            now = time.time()
            token_cached = bool(self.token_cache.get("token")) and now < float(self.token_cache.get("expire_at") or 0)
            expires_in_sec = 0
            try:
                expires_in_sec = max(0, int(float(self.token_cache.get("expire_at") or 0) - now))
            except Exception:
                expires_in_sec = 0
            return self._send_json(
                200,
                {
                    "ok": True,
                    "endpoint": OCR_ENDPOINT,
                    "hasKeys": bool(api_key) and bool(secret_key),
                    "tokenCached": token_cached,
                    "tokenExpiresInSec": expires_in_sec,
                    "lastError": self.last_error,
                },
            )
        return super().do_GET()

    def _read_body_json(self):
        n = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(n) if n > 0 else b""
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _get_keys(self) -> Tuple[str, str]:
        api_key = os.environ.get("BAIDU_OCR_API_KEY", "").strip()
        secret_key = os.environ.get("BAIDU_OCR_SECRET_KEY", "").strip()
        if api_key and secret_key:
            return api_key, secret_key
        p = Path(__file__).with_name("baidu_ocr_keys.json")
        if p.exists():
            try:
                cfg = json.loads(p.read_text(encoding="utf-8"))
                api_key = str(cfg.get("apiKey", "")).strip()
                secret_key = str(cfg.get("secretKey", "")).strip()
                return api_key, secret_key
            except Exception:
                return "", ""
        return "", ""

    def _get_access_token(self) -> str:
        now = time.time()
        if self.token_cache["token"] and now < (self.token_cache["expire_at"] - 60):
            return self.token_cache["token"]
        api_key, secret_key = self._get_keys()
        if not api_key or not secret_key:
            raise RuntimeError("missing_baidu_keys")
        token_url = "https://aip.baidubce.com/oauth/2.0/token"
        body = urllib.parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": api_key,
                "client_secret": secret_key,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            token_url, data=body, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace")
            try:
                data = json.loads(raw)
            except Exception:
                data = {"error": "token_http_error", "http_status": getattr(e, "code", None), "raw": raw}
        except Exception as e:
            raise RuntimeError(f"token_request_failed:{type(e).__name__}:{e}")
        token = str(data.get("access_token", "")).strip()
        expires_in = float(data.get("expires_in", 0) or 0)
        if not token:
            err = str(data.get("error_description") or data.get("error") or "token_failed")
            raise RuntimeError(err)
        self.token_cache["token"] = token
        self.token_cache["expire_at"] = now + max(1.0, expires_in)
        return token

    def _post_accurate(self, image_base64: str) -> dict:
        token = self._get_access_token()
        url = f"{OCR_ENDPOINT}?access_token={urllib.parse.quote(token)}"
        s = str(image_base64 or "")
        if "base64," in s:
            s = s.split("base64,", 1)[1]
        body = urllib.parse.urlencode(
            {
                "image": s,
                "language_type": "CHN_ENG",
                "detect_direction": "true",
                "vertexes_location": "true",
                "paragraph": "true",
                "probability": "true",
                "recognize_granularity": "big",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace")
            try:
                data = json.loads(raw)
            except Exception:
                data = {"error_code": "http_error", "error_msg": raw}
            if isinstance(data, dict) and "http_status" not in data:
                data["http_status"] = getattr(e, "code", None)
            return data
        except Exception as e:
            return {"error_code": "request_failed", "error_msg": f"{type(e).__name__}:{e}"}

    def do_POST(self):
        if self.path.startswith("/baidu/ocr"):
            payload = self._read_body_json()
            image = payload.get("image") or payload.get("imageBase64") or ""
            if not image:
                return self._send_json(400, {"error": "missing_image"})
            try:
                raw = self._post_accurate(image)
                if isinstance(raw, dict) and (raw.get("error_msg") or raw.get("error_code")):
                    code = raw.get("error_code")
                    msg = raw.get("error_msg")
                    http_status = raw.get("http_status")
                    err = f"baidu_error_{code}:{msg}" if code or msg else "baidu_error"
                    print("Baidu OCR error:", err, "http_status=", http_status)
                    self.last_error = {"ts": time.time(), "where": "baidu_ocr", "error": err, "detail": raw}
                    return self._send_json(
                        502,
                        {
                            "error": err,
                            "baiduErrorCode": code,
                            "baiduErrorMsg": msg,
                            "httpStatus": http_status,
                            "raw": raw,
                        },
                    )
                words = raw.get("words_result") or []
                lines = []
                for w in words:
                    if isinstance(w, dict):
                        t = str(w.get("words", "")).strip()
                        if t:
                            lines.append(t)
                text = "\n".join(lines)
                return self._send_json(
                    200,
                    {
                        "data": {
                            "text": text,
                            "rawResponse": raw,
                            "wordsResult": words,
                            "ocrEndpoint": OCR_ENDPOINT,
                        }
                    },
                )
            except Exception as e:
                msg = str(e)
                code = 400 if msg == "missing_baidu_keys" else 502
                print("Baidu OCR proxy error:", msg)
                self.last_error = {"ts": time.time(), "where": "proxy", "error": msg, "detail": None}
                return self._send_json(code, {"error": msg})
        return self._send_json(404, {"error": "not_found"})


OCR_ENDPOINT = "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate"


def main():
    port = int(os.environ.get("PORT", "9040"))
    print("Baidu OCR endpoint:", OCR_ENDPOINT)
    print("Serving directory:", APP_DIR)
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
