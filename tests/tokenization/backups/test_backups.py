from fractions import Fraction
from io import StringIO
import xml.etree.ElementTree as ET
from ..lmx_decode_part import lmx_decode_part


def _backup_durations(part: ET.Element) -> list[Fraction]:
    """Returns fractional durations of all <backup> elements in the part"""
    return [
        Fraction(backup.find("duration").text)
        for backup in part.iterfind("measure/backup")
    ]


class TestBackups:
    """Tests decoding of LMX backups, especially of malformed ones,
    which rewind the onset before the start of the measure. Such
    backups are often produced by models in measures with tuplets."""

    # Three-beat measure with two voices. The first voice fills the
    # measure fully (3 quarters) and the backup should return exactly
    # to the beginning of the measure, but is too long.
    VOICE_1 = "time beats:3 beat-type:4 clef:G2 " \
        "C5 voice:1 quarter stem:up " \
        "C5 voice:1 quarter stem:up " \
        "C5 voice:1 quarter stem:up "
    VOICE_2 = "E4 voice:2 half dot stem:down"

    def test_valid_backup_is_kept(self):
        part = lmx_decode_part(
            "measure " + self.VOICE_1 + "backup half backup quarter " + self.VOICE_2,
            keep_fractional_durations=True,
        )
        assert _backup_durations(part) == [Fraction(3)]

    def test_single_backup_longer_than_measure_is_shortened(self):
        part = lmx_decode_part(
            "measure " + self.VOICE_1 + "backup whole " + self.VOICE_2,
            keep_fractional_durations=True,
        )
        assert _backup_durations(part) == [Fraction(3)]

    def test_split_backup_longer_than_measure_is_shortened(self):
        # LMX may split one backup into multiple hops, which get merged
        # into one <backup> element, which is then shortened
        part = lmx_decode_part(
            "measure " + self.VOICE_1 + "backup half backup half " + self.VOICE_2,
            keep_fractional_durations=True,
        )
        assert _backup_durations(part) == [Fraction(3)]

    def test_shortened_backup_works_with_actual_durations(self):
        part = lmx_decode_part(
            "measure " + self.VOICE_1 + "backup whole " + self.VOICE_2,
        )
        assert part.find("measure/backup/duration").text == "3"
        assert part.find("measure/attributes/divisions").text == "1"

    def test_rest_measure_backup_is_merged_and_removed(self):
        # "rest:measure" is invalid as a backup, it has zero duration
        errors = StringIO()
        part = lmx_decode_part(
            "measure " + self.VOICE_1 +
            "backup rest:measure backup half backup quarter " + self.VOICE_2,
            error_tape=errors,
            keep_fractional_durations=True,
        )
        assert _backup_durations(part) == [Fraction(3)]
        assert "Rest measure cannot be the root" in errors.getvalue()

    def test_lone_rest_measure_forward_and_backup_are_removed(self):
        errors = StringIO()
        part = lmx_decode_part(
            "measure " + self.VOICE_1 + "backup rest:measure " +
            "forward rest:measure",
            error_tape=errors,
        )
        assert part.find("measure/backup") is None
        assert part.find("measure/forward") is None
