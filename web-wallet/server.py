#!/usr/bin/env python3
"""Local-only Cipcoin wallet web interface."""

import base64
import json
import logging
import os
import re
import threading
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlsplit
from urllib.request import Request, urlopen


HOST = "127.0.0.1"
PORT = 5000
RPC_URL = "http://127.0.0.1:8332"
COOKIE_FILE = Path(
    os.environ.get("CIPCOIN_COOKIE_FILE", Path.home() / ".bitcoin" / ".cookie")
)
WEB_ROOT = Path(__file__).resolve().parent
ALLOWED_HOSTS = {"127.0.0.1:5000", "localhost:5000"}
ALLOWED_ORIGINS = {"http://127.0.0.1:5000", "http://localhost:5000"}
MAX_BODY_SIZE = 16 * 1024
AMOUNT_PATTERN = re.compile(r"^(?:0|[1-9][0-9]*)(?:\.[0-9]{1,8})?$")
LOG = logging.getLogger("cipcoin-web-wallet")


class RpcError(Exception):
    """An error returned by or while contacting the local node RPC."""


class RpcClient:
    def __init__(self, cookie_file=COOKIE_FILE):
        self.cookie_file = Path(cookie_file)

    def call(self, method, params=None, wallet=None):
        try:
            cookie = self.cookie_file.read_text(encoding="utf-8").strip()
        except OSError as error:
            raise RpcError(
                f"RPC cookie tidak dapat dibaca di {self.cookie_file}."
            ) from error

        if ":" not in cookie:
            raise RpcError("Format file RPC cookie tidak valid.")

        credentials = base64.b64encode(cookie.encode("utf-8")).decode("ascii")
        endpoint = RPC_URL
        if wallet is not None:
            endpoint += "/wallet/" + quote(wallet, safe="")

        body = json.dumps(
            {
                "jsonrpc": "1.0",
                "id": "cipcoin-web-wallet",
                "method": method,
                "params": params or [],
            }
        ).encode("utf-8")
        request = Request(
            endpoint,
            data=body,
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=5) as response:
                status = response.status
                response_body = response.read()
        except HTTPError as error:
            status = error.code
            response_body = error.read()
        except (URLError, TimeoutError, OSError) as error:
            raise RpcError(
                "Tidak dapat terhubung ke RPC Cipcoin di 127.0.0.1:8332."
            ) from error

        try:
            result = json.loads(response_body)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            if status >= 400:
                raise RpcError(f"RPC menolak permintaan (HTTP {status}).") from error
            raise RpcError("Node mengirim respons RPC yang tidak valid.") from error

        rpc_error = result.get("error") if isinstance(result, dict) else None
        if rpc_error:
            message = rpc_error.get("message", "Kesalahan RPC.")
            raise RpcError(str(message))
        if status >= 400:
            raise RpcError(f"RPC menolak permintaan (HTTP {status}).")
        if not isinstance(result, dict) or "result" not in result:
            raise RpcError("Respons RPC node tidak memiliki hasil.")
        return result["result"]


RPC = RpcClient()


def parse_amount(value):
    if not isinstance(value, str) or not AMOUNT_PATTERN.fullmatch(value):
        raise ValueError("Jumlah harus angka positif dengan maksimal 8 angka desimal.")
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("Jumlah CIP tidak valid.") from error
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Jumlah CIP harus lebih besar dari nol.")
    return float(amount)


def loaded_wallets(rpc=RPC):
    wallets = rpc.call("listwallets")
    if not isinstance(wallets, list) or not all(
        isinstance(wallet, str) for wallet in wallets
    ):
        raise RpcError("Node mengirim daftar wallet yang tidak valid.")
    return wallets


def choose_wallet(rpc, requested_wallet):
    wallets = loaded_wallets(rpc)
    if requested_wallet:
        if requested_wallet not in wallets:
            raise ValueError("Wallet yang dipilih tidak sedang dimuat di node.")
        return requested_wallet, wallets
    if len(wallets) == 1:
        return wallets[0], wallets
    return None, wallets


def primary_address(rpc, wallet):
    addresses = rpc.call("listreceivedbyaddress", [0, True, True], wallet)
    if not isinstance(addresses, list):
        raise RpcError("Node mengirim daftar alamat yang tidak valid.")
    for entry in addresses:
        address = entry.get("address") if isinstance(entry, dict) else None
        if isinstance(address, str) and address.lower().startswith("cip1"):
            return address
    return None


def dashboard(rpc, requested_wallet=None):
    blockchain = rpc.call("getblockchaininfo")
    wallet, wallets = choose_wallet(rpc, requested_wallet)
    response = {
        "blockchain": blockchain,
        "wallets": wallets,
        "selected_wallet": wallet,
        "wallet_available": False,
        "wallet_error": None,
        "balances": None,
        "address": None,
        "transactions": [],
    }

    if not wallets:
        response["wallet_error"] = "Tidak ada wallet yang sedang dimuat di node."
        return response
    if wallet is None:
        response["wallet_error"] = "Pilih wallet yang akan digunakan."
        return response

    response["wallet_available"] = True
    try:
        response["balances"] = rpc.call("getbalances", wallet=wallet)
        response["address"] = primary_address(rpc, wallet)
        transactions = rpc.call(
            "listtransactions", ["*", 10, 0, True], wallet
        )
        if not isinstance(transactions, list):
            raise RpcError("Node mengirim daftar transaksi yang tidak valid.")
        response["transactions"] = transactions
    except RpcError as error:
        response["wallet_error"] = str(error)
    return response


class WalletRequestHandler(BaseHTTPRequestHandler):
    server_version = "CipcoinWallet/1.0"

    def log_message(self, format_string, *args):
        LOG.info("%s - %s", self.address_string(), format_string % args)

    def _set_security_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; "
            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        )

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._set_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status, message):
        self._send_json(status, {"error": message})

    def _valid_host(self):
        return self.headers.get("Host", "") in ALLOWED_HOSTS

    def _valid_origin(self):
        origin = self.headers.get("Origin")
        return origin is None or origin in ALLOWED_ORIGINS

    def _read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Content-Type harus application/json.")
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError as error:
            raise ValueError("Content-Length tidak valid.") from error
        if length < 0 or length > MAX_BODY_SIZE:
            raise ValueError("Ukuran permintaan tidak valid.")
        try:
            payload = json.loads(self.rfile.read(length))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("Isi permintaan JSON tidak valid.") from error
        if not isinstance(payload, dict):
            raise ValueError("Isi permintaan harus berupa objek JSON.")
        return payload

    def _wallet_from_payload(self, payload):
        wallet = payload.get("wallet")
        if not isinstance(wallet, str) or not wallet:
            raise ValueError("Pilih wallet terlebih dahulu.")
        selected_wallet, _ = choose_wallet(RPC, wallet)
        return selected_wallet

    def do_GET(self):
        if not self._valid_host():
            self._send_error_json(403, "Host tidak diizinkan.")
            return

        path = urlsplit(self.path).path
        if path == "/api/dashboard":
            query = parse_qs(urlsplit(self.path).query)
            requested_wallet = query.get("wallet", [None])[0]
            try:
                self._send_json(200, dashboard(RPC, requested_wallet))
            except ValueError as error:
                self._send_error_json(400, str(error))
            except RpcError as error:
                self._send_error_json(502, str(error))
            return

        static_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
        }
        if path not in static_files:
            self._send_error_json(404, "Halaman tidak ditemukan.")
            return

        filename, content_type = static_files[path]
        try:
            body = (WEB_ROOT / filename).read_bytes()
        except OSError:
            LOG.exception("Unable to read web-wallet asset %s", filename)
            self._send_error_json(500, "Aset web wallet tidak dapat dibaca.")
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self._set_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not self._valid_host():
            self._send_error_json(403, "Host tidak diizinkan.")
            return
        if not self._valid_origin():
            self._send_error_json(403, "Origin permintaan tidak diizinkan.")
            return

        path = urlsplit(self.path).path
        if path not in {"/api/address", "/api/send"}:
            self._send_error_json(404, "Endpoint tidak ditemukan.")
            return

        try:
            payload = self._read_json()
            wallet = self._wallet_from_payload(payload)

            if path == "/api/address":
                address = RPC.call("getnewaddress", ["", "bech32"], wallet)
                if not isinstance(address, str) or not address.lower().startswith(
                    "cip1"
                ):
                    raise RpcError(
                        "Node tidak menghasilkan alamat cip1. "
                        "Pastikan jaringan Cipcoin utama aktif."
                    )
                self._send_json(200, {"address": address})
                return

            address = payload.get("address")
            if not isinstance(address, str) or not address.strip():
                raise ValueError("Alamat tujuan wajib diisi.")
            address = address.strip()
            amount = parse_amount(payload.get("amount"))
            validation = RPC.call("validateaddress", [address], wallet)
            if not isinstance(validation, dict) or not validation.get("isvalid"):
                raise ValueError("Alamat tujuan tidak valid untuk jaringan ini.")

            txid = RPC.call("sendtoaddress", [address, amount], wallet)
            self._send_json(200, {"txid": txid})
        except ValueError as error:
            self._send_error_json(400, str(error))
        except RpcError as error:
            self._send_error_json(502, str(error))
        except Exception:
            LOG.exception("Unexpected web-wallet request failure")
            self._send_error_json(500, "Terjadi kesalahan internal.")


class LocalWalletServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        with LocalWalletServer((HOST, PORT), WalletRequestHandler) as server:
            print(f"Web wallet Cipcoin tersedia di http://{HOST}:{PORT}")
            server.serve_forever()
    except OSError as error:
        LOG.error("Tidak dapat menjalankan server di %s:%s: %s", HOST, PORT, error)
        raise SystemExit(1) from error
    except KeyboardInterrupt:
        print("\nWeb wallet Cipcoin dihentikan.")


if __name__ == "__main__":
    main()
