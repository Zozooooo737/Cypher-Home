# Validation des envois POST /upload (fonctions upload_check et upload_trim_jpeg seules : ni base ni HTTP).
import pytest
from upload import MAX_BYTES, upload_check, upload_trim_jpeg

JPEG = b"\xff\xd8\x01\x02\xff\x00\x03\xff\xd9"


@pytest.mark.parametrize("content_length, kind, code", [
    (None, "detection", 411),
    ("abc", "detection", 400),
    ("0", "detection", 400),
    ("-5", "detection", 400),
    (str(MAX_BYTES + 1), "detection", 413),
    ("1000", None, 400),
    ("1000", "photo", 400),
])
def test_check_rejected(content_length, kind, code):
    assert upload_check(content_length, kind)[0] == code


@pytest.mark.parametrize("kind", ["arming", "detection", "test", "manual"])
def test_check_accepted(kind):
    assert upload_check(str(MAX_BYTES), kind) is None


def test_jpeg_kept():
    assert upload_trim_jpeg(JPEG) == JPEG


# Remplissage de la FIFO de la caméra après FF D9 : coupé.
def test_jpeg_padding_trimmed():
    assert upload_trim_jpeg(JPEG + b"\x00" * 19) == JPEG


@pytest.mark.parametrize("body", [JPEG[2:], JPEG[:-2], b""])
def test_jpeg_rejected(body):
    assert upload_trim_jpeg(body) is None
