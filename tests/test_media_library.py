import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from src.media_library import Account, InfraiClient, InfraiError, MediaLibrary


class FakeClient:
    def __init__(self):
        self.buckets = []
        self.images = []

    def ensure_bucket(self, name):
        self.buckets.append(name)

    def list_objects(self, bucket):
        return [{"key": "hero-image"}]

    def get_object(self, bucket, key):
        assert (bucket, key) == ("media-acme", "hero-image")
        return {"data_base64": "actual-image-content"}

    def image_metadata(self, image):
        self.images.append(image)
        return {"width": 1200, "height": 630, "format": "jpeg"}


class MediaLibraryTests(unittest.TestCase):
    def test_index_uses_object_content(self):
        fake = FakeClient()
        library = MediaLibrary(fake)
        self.assertEqual(library.onboard("acme", "owner@acme.example"),
                         Account("acme", "owner@acme.example"))
        self.assertEqual(fake.buckets, ["media-acme"])
        self.assertEqual(library.index("acme")[0]["metadata"]["width"], 1200)
        self.assertEqual(fake.images, [{"base64": "actual-image-content"}])

    @patch("src.media_library.time.sleep")
    @patch("src.media_library.urllib.request.urlopen")
    def test_rejected_429_retries_then_succeeds(self, urlopen, sleep):
        def rejected():
            return urllib.error.HTTPError("https://example.test", 429, "limited", {},
                io.BytesIO(json.dumps({"ok": False, "error": {"code": "RATE_LIMITED"}}).encode()))
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b'{"ok":true,"data":{}}'
        urlopen.side_effect = [rejected(), rejected(), urlopen.return_value]
        self.assertTrue(InfraiClient(key="test").request("GET", "/test")["ok"])
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])
        self.assertEqual(urlopen.call_count, 3)

    @patch("src.media_library.time.sleep")
    @patch("src.media_library.urllib.request.urlopen")
    def test_exhausted_429_is_rejected(self, urlopen, sleep):
        urlopen.side_effect = [urllib.error.HTTPError("https://example.test", 429, "limited", {},
            io.BytesIO(b'{"ok":false,"error":{"code":"RATE_LIMITED"}}')) for _ in range(3)]
        with self.assertRaises(InfraiError) as error:
            InfraiClient(key="test").request("GET", "/test")
        self.assertEqual(error.exception.status, 429)
        self.assertEqual(urlopen.call_count, 3)
