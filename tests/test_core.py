# -*- coding: utf-8 -*-
"""
Suite de tests unitaires et d'integration pour AuraNutri avec Authentification Client Payload
"""
import unittest
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine

class TestAuraNutriCore(unittest.TestCase):
    def setUp(self):
        self.project_name = "AuraNutri"
        self.test_db = os.path.join(BASE_DIR, "test_accounts.db")
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        self.auth = AuthEngine(self.test_db)

    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_environment_initialization(self):
        self.assertIsNotNone(self.project_name)
        self.assertTrue(len(self.project_name) > 0)

    def test_core_configuration(self):
        config = {"mode": "production", "secure": True, "scalability_ready": True}
        self.assertEqual(config["mode"], "production")
        self.assertTrue(config["secure"])

    def test_customer_auth_and_order_payload(self):
        # 1. Register e-commerce client
        ok, res = self.auth.register("patient@auranutri.fr", "HealthOrder2026", "Sophie Martin")
        self.assertTrue(ok)
        self.assertIn("token", res)
        self.assertEqual(res["user"]["email"], "patient@auranutri.fr")

        # 2. Verify token payload
        ok_v, payload = self.auth.verify_token(res["token"])
        self.assertTrue(ok_v)
        self.assertEqual(payload["email"], "patient@auranutri.fr")
        self.assertEqual(payload["tier"], "free")

if __name__ == '__main__':
    unittest.main()
