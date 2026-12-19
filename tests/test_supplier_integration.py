import os
import unittest
from unittest.mock import patch

import supplier_integration as supplier


class SupplierIntegrationTests(unittest.TestCase):
    def test_default_mode_is_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            status = supplier.supplier_status()
        self.assertFalse(status["ready"])
        self.assertEqual(status["mode"], "disabled")

    def test_missing_credentials_never_reports_ready(self):
        with patch.dict(os.environ, {
            "ESON_LIVE_ENABLED": "true",
            "ESON_API_KEY": "",
            "ESON_SIGNING_SECRET": "",
        }, clear=True):
            status = supplier.supplier_status()
        self.assertFalse(status["ready"])
        self.assertEqual(status["mode"], "incomplete")

    def test_credentials_do_not_enable_unverified_adapter(self):
        with patch.dict(os.environ, {
            "ESON_LIVE_ENABLED": "true",
            "ESON_API_KEY": "test-key",
            "ESON_SIGNING_SECRET": "test-secret",
        }, clear=True):
            status = supplier.supplier_status()
        self.assertFalse(status["ready"])
        self.assertEqual(status["mode"], "awaiting_verified_adapter")

    def test_live_submit_is_blocked_when_disabled(self):
        with patch.dict(os.environ, {"ESON_LIVE_ENABLED": "false"}, clear=True):
            with self.assertRaises(RuntimeError):
                supplier.submit_order(
                    player_id="123456789",
                    server_id="1234",
                    catalog_id="test-product",
                    idempotency_key="test-order-1",
                )

    def test_live_submit_still_fails_closed_until_adapter_is_verified(self):
        with patch.dict(os.environ, {
            "ESON_LIVE_ENABLED": "true",
            "ESON_API_KEY": "test-key",
            "ESON_SIGNING_SECRET": "test-secret",
        }, clear=True):
            with self.assertRaises(NotImplementedError):
                supplier.submit_order(
                    player_id="123456789",
                    server_id="1234",
                    catalog_id="test-product",
                    idempotency_key="test-order-2",
                )


if __name__ == "__main__":
    unittest.main()
