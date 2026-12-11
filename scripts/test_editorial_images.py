import argparse
import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import editorial_images as e


def png(color, size=(24, 24)):
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    return b.getvalue()


class Drafts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_protected_pixels_exact_and_size_preserved(self):
        source, mask = self.dir / "source.png", self.dir / "mask.png"
        source.write_bytes(png((10, 20, 30)))
        m = Image.new("L", (24, 24), 0)
        m.paste(255, (0, 0, 12, 24))
        m.save(mask)
        result = e.composite(source, mask, Image.new("RGB", (50, 50), "red"))
        self.assertEqual(result.size, (24, 24))
        self.assertEqual(result.getpixel((5, 5)), (10, 20, 30))
        self.assertEqual(result.getpixel((20, 5)), (255, 0, 0))

    def test_invalid_mask_fails_before_provider(self):
        source, mask = self.dir / "source.png", self.dir / "mask.png"
        source.write_bytes(png("black"))
        Image.new("L", (24, 24), 127).save(mask)
        with patch.object(e, "provider") as call:
            with self.assertRaises(ValueError):
                e.run(e.args(["background", "--slug", "test", "--out", str(self.dir),
                              "--source", str(source), "--protect-mask", str(mask), "--allow-paid"]))
            call.assert_not_called()

    def test_no_paid_call_by_default_and_no_files_written(self):
        with patch.object(e, "provider") as call:
            msg = e.run(e.args(["cover", "--slug", "test", "--out", str(self.dir), "--brief", "swatches"]))
            self.assertIn("dry_run", msg)
            self.assertEqual(list(self.dir.iterdir()), [])
            call.assert_not_called()

    def test_import_is_draft_and_will_not_overwrite(self):
        path = self.dir / "runway-result.png"
        path.write_bytes(png("teal"))
        cmd = e.args(["cover", "--slug", "test", "--out", str(self.dir), "--brief", "swatches",
                      "--provider-file", str(path)])
        with patch.object(e, "provider") as call:
            e.run(cmd)
            with self.assertRaises(FileExistsError):
                e.run(cmd)
            call.assert_not_called()
        meta = json.loads((self.dir / "test.draft" / "manifest.json").read_text())
        self.assertEqual(meta["state"], "draft")
        self.assertFalse(meta["publish"])
        self.assertEqual(meta["model"], "gemini-nano-banana-3")
        self.assertTrue((self.dir / "test.draft" / "draft.png").is_file())

    def test_output_in_git_checkout_is_refused(self):
        (self.dir / ".git").mkdir()
        (self.dir / ".git" / "HEAD").write_text("ref: refs/heads/main")
        with self.assertRaises(ValueError):
            e.output_root(self.dir / "anything")

    def test_revision_and_response_format(self):
        p = e.request_body("swatches")
        self.assertEqual(p["model"], "gemini-nano-banana-3")
        self.assertFalse(p["store"])
        self.assertEqual(p["response_format"]["mime_type"], "image/png")
        self.assertEqual(len(p["input"]), 1)
        self.assertEqual(p["input"][0]["type"], "text")

    def test_provider_response_errors_and_decoding(self):
        encoded = base64.b64encode(png("green")).decode()
        self.assertEqual(e.response_image({"steps":[{"type":"model_output",
            "content":[{"type":"image","mime_type":"image/png","data":encoded}]}]}).size, (24,24))
        for data in ({}, {"status":"failed"}, {"steps":[{"type":"thought","content":[]}]}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                e.response_image(data)


if __name__ == "__main__":
    unittest.main()
