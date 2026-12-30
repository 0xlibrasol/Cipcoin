import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server


class AmountTests(unittest.TestCase):
    def test_parse_amount_accepts_up_to_eight_decimal_places(self):
        self.assertEqual(server.parse_amount("1.23456789"), 1.23456789)

    def test_parse_amount_rejects_zero_and_invalid_precision(self):
        for value in ("0", "1.000000001", "-1", "1e2", "1,5", "NaN"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                server.parse_amount(value)


class RpcClientTests(unittest.TestCase):
    def test_rpc_uses_cookie_credentials_and_wallet_endpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            cookie_file = Path(directory) / ".cookie"
            cookie_file.write_text("__cookie__:secret\n", encoding="utf-8")
            response = type(
                "Response",
                (),
                {
                    "status": 200,
                    "read": lambda self: b'{"result":"ok","error":null}',
                    "__enter__": lambda self: self,
                    "__exit__": lambda self, *args: None,
                },
            )()

            with patch.object(server, "urlopen", return_value=response) as urlopen:
                client = server.RpcClient(cookie_file)
                self.assertEqual(client.call("getbalances", wallet="main wallet"), "ok")

            request = urlopen.call_args.args[0]
            self.assertEqual(
                request.full_url, "http://127.0.0.1:8332/wallet/main%20wallet"
            )
            self.assertEqual(
                request.get_header("Authorization"),
                "Basic " + base64.b64encode(b"__cookie__:secret").decode("ascii"),
            )
            self.assertEqual(
                json.loads(request.data)["method"],
                "getbalances",
            )

    def test_rpc_reports_missing_cookie_without_requesting_node(self):
        client = server.RpcClient("/path/that/does/not/exist")
        with patch.object(server, "urlopen") as urlopen:
            with self.assertRaises(server.RpcError):
                client.call("getblockchaininfo")
        urlopen.assert_not_called()


class WalletSelectionTests(unittest.TestCase):
    def test_wallet_must_be_loaded(self):
        class FakeRpc:
            def call(self, method, params=None, wallet=None):
                self.assertion = (method, params, wallet)
                return ["loaded"] if method == "listwallets" else None

        with self.assertRaises(ValueError):
            server.choose_wallet(FakeRpc(), "not-loaded")

    def test_single_loaded_wallet_is_selected_automatically(self):
        class FakeRpc:
            def call(self, method, params=None, wallet=None):
                return ["main"] if method == "listwallets" else None

        self.assertEqual(server.choose_wallet(FakeRpc(), None), ("main", ["main"]))


class DashboardTests(unittest.TestCase):
    def test_dashboard_reads_chain_balances_address_and_recent_transactions(self):
        class FakeRpc:
            def __init__(self):
                self.calls = []

            def call(self, method, params=None, wallet=None):
                self.calls.append((method, params, wallet))
                responses = {
                    "getblockchaininfo": {"chain": "main", "blocks": 42},
                    "listwallets": ["main"],
                    "getbalances": {"mine": {"trusted": 12.5, "immature": 2}},
                    "listreceivedbyaddress": [
                        {"address": "cip1qexampleaddress"}
                    ],
                    "listtransactions": [{"category": "receive", "amount": 1}],
                }
                return responses[method]

        rpc = FakeRpc()
        result = server.dashboard(rpc)

        self.assertEqual(result["blockchain"]["blocks"], 42)
        self.assertEqual(result["balances"]["mine"]["trusted"], 12.5)
        self.assertEqual(result["balances"]["mine"]["immature"], 2)
        self.assertEqual(result["address"], "cip1qexampleaddress")
        self.assertEqual(len(result["transactions"]), 1)
        self.assertEqual(
            [call[0] for call in rpc.calls],
            [
                "getblockchaininfo",
                "listwallets",
                "getbalances",
                "listreceivedbyaddress",
                "listtransactions",
            ],
        )
        self.assertTrue(all(call[2] == "main" for call in rpc.calls[2:]))


if __name__ == "__main__":
    unittest.main()
