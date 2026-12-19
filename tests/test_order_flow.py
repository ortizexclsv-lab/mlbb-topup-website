"""Regression tests for the staging DITO order flow. Run: python -m unittest discover -s tests"""
import os
import re
import unittest

os.environ["SECRET_KEY"] = "test-only-secret"
os.environ["ADMIN_PASSWORD"] = "test-admin-password"
os.environ["SELLER_DITO"] = "09900000000"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SESSION_COOKIE_SECURE"] = "false"

import app as app_module


class OrderFlowTests(unittest.TestCase):
    def setUp(self):
        self.app = app_module.app
        self.app.config.update(TESTING=True)
        with self.app.app_context():
            app_module.db.drop_all()
            app_module.db.create_all()
        self.client = self.app.test_client()

    def csrf(self, path="/"):
        response = self.client.get(path)
        match = re.search(rb'name="_csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match, f"CSRF token missing from {path}")
        return match.group(1).decode()

    def submit_order(self, ref="DITO-REF-001", package="Weekly Diamond Pass", amount="1"):
        token = self.csrf("/")
        return self.client.post("/", data={
            "_csrf_token": token, "player_id": "123456789",
            "server_id": "1234", "package": package,
            "amount": amount, "payment_ref": ref,
        }, follow_redirects=True)

    def test_server_controls_price_even_if_customer_tampers_amount(self):
        response = self.submit_order(amount="1")
        self.assertIn(b"PHP 100", response.data)
        with self.app.app_context():
            self.assertEqual(app_module.Order.query.one().amount, "100")

    def test_unknown_package_is_rejected(self):
        self.submit_order(package="Fake package")
        with self.app.app_context():
            self.assertEqual(app_module.Order.query.count(), 0)

    def test_duplicate_reference_is_rejected(self):
        self.submit_order(ref="SAME-REF")
        self.submit_order(ref="SAME-REF")
        with self.app.app_context():
            self.assertEqual(app_module.Order.query.count(), 1)

    def test_database_unique_index_rejects_duplicate_reference(self):
        from sqlalchemy.exc import IntegrityError
        self.submit_order(ref="DB-UNIQUE-REF")
        with self.app.app_context():
            original = app_module.Order.query.one()
            duplicate = app_module.Order(
                code="MLDUPLICATE", player_id="123456789", server_id="1234",
                package="Weekly Diamond Pass", amount="100",
                payment_ref=original.payment_ref, status="Pending"
            )
            app_module.db.session.add(duplicate)
            with self.assertRaises(IntegrityError):
                app_module.db.session.commit()
            app_module.db.session.rollback()
            self.assertEqual(app_module.Order.query.count(), 1)

    def test_missing_csrf_is_rejected(self):
        response = self.client.post("/", data={
            "player_id": "123456789", "server_id": "1234",
            "package": "Weekly Diamond Pass", "payment_ref": "NO-CSRF"
        }, follow_redirects=True)
        self.assertIn("Nag-expire".encode(), response.data)
        with self.app.app_context():
            self.assertEqual(app_module.Order.query.count(), 0)

    def test_invalid_status_transition_is_rejected(self):
        self.submit_order()
        with self.app.app_context():
            order_id = app_module.Order.query.one().id
        token = self.csrf("/admin/login")
        self.client.post("/admin/login", data={
            "_csrf_token": token, "password": "test-admin-password"
        }, follow_redirects=True)
        dashboard = self.client.get("/admin")
        match = re.search(rb'name="_csrf_token" value="([^"]+)"', dashboard.data)
        self.assertIsNotNone(match)
        response = self.client.post(f"/admin/status/{order_id}", data={
            "_csrf_token": match.group(1).decode(), "status": "Completed"
        }, follow_redirects=True)
        self.assertIn("Hindi pinapayagan".encode(), response.data)
        with self.app.app_context():
            self.assertEqual(app_module.Order.query.one().status, "Pending")


if __name__ == "__main__":
    unittest.main()
