"""Tes integrasi opsional terhadap server lokal yang sedang berjalan."""
import json
import os
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = os.getenv("CAMPUSCARE_TEST_URL", "http://127.0.0.1:8000")

def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=60) as response:
        return json.load(response)

class TestCampusCare(unittest.TestCase):
    def test_ready(self):
        health = call("/health")
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["num_labels"], 21)
        self.assertEqual(health["name"], "IndoBERT")

    def test_inference(self):
        for path in ["/chat", "/predict"]:
            answer = call(path, {"text": "Bagaimana cara daftar beasiswa?"})
            self.assertEqual(answer["model"], "transformer")
            self.assertTrue(0 <= answer["confidence"] <= 1)
            self.assertTrue(answer["intent"] and answer["kategori"] and answer["respons"])
            self.assertNotIn("[LINK_", answer["respons"])
            self.assertEqual(answer["fallback"], bool(answer["reason"]))

    def test_validation(self):
        for data in [{"text": " "}, {"text": "a" * 1001},
                     {"text": "Halo", "model": "mlp"}, {"text": "Hai", "model": "lstm"}]:
            with self.assertRaises(HTTPError) as error:
                call("/chat", data)
            self.assertEqual(error.exception.code, 422)

if __name__ == "__main__":
    unittest.main()
