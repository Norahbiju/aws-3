import unittest

from app import app, lambda_handler


class StorefrontTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")

    def test_products(self):
        response = self.client.get("/api/products")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["count"], 4)

    def test_lambda_http_api_event(self):
        event = {
            "version": "2.0",
            "rawPath": "/health",
            "rawQueryString": "",
            "headers": {"host": "example.execute-api.ap-south-1.amazonaws.com"},
            "requestContext": {"http": {"method": "GET", "sourceIp": "127.0.0.1"}},
        }
        response = lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 200)
        self.assertIn('"status":"ok"', response["body"])


if __name__ == "__main__":
    unittest.main()
