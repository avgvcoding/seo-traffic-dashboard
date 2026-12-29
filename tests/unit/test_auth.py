from gsc.auth import check_password


def test_password() -> None:
    assert check_password("s3cret-test", "s3cret-test")
    assert not check_password("wrong", "s3cret-test")
    assert not check_password("", "")


def test_non_ascii_password() -> None:
    assert check_password("pässwörd-पासवर्ड", "pässwörd-पासवर्ड")
    assert not check_password("password", "pässwörd")
