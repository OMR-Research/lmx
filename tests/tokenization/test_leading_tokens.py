from io import StringIO
from .lmx_decode_part import lmx_decode_part


def test_tokens_before_first_measure_are_ignored():
    errors = StringIO()
    part = lmx_decode_part(
        "C4 quarter clef:G2 measure clef:G2 E4 voice:1 whole",
        error_tape=errors,
    )
    assert len(part) == 1
    assert [n.find("pitch/step").text for n in part.iter("note")] == ["E"]
    assert "Ignoring 3 token(s) before the first 'measure' token." \
        in errors.getvalue()


def test_no_measure_token_produces_empty_part():
    errors = StringIO()
    part = lmx_decode_part("C4 quarter", error_tape=errors)
    assert len(part) == 0
    assert "before the first 'measure' token" in errors.getvalue()
