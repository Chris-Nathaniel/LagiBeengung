import sys
from pathlib import Path
import pytest

# Pastikan root repositori masuk ke sys.path agar helper.py dapat diimpor
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from helper import clean_text, stem_text


class TestCleanText:
    def test_lowercase_and_strip(self):
        assert clean_text("  Halo BINUS University  ") == "halo binus university"

    def test_normalize_multiple_whitespace_and_newlines(self):
        raw = "Cara   daftar\t\tbeasiswa\n\nBINUS"
        assert clean_text(raw) == "cara daftar beasiswa binus"

    def test_remove_html_tags(self):
        raw = "<p>Info <b>Cuti Akademik</b><br/>Semester 3</p>"
        assert clean_text(raw) == "info cuti akademik semester 3"

    def test_empty_and_whitespace_only_strings(self):
        assert clean_text("") == ""
        assert clean_text("     \t\n  ") == ""

    def test_punctuation_preserved_in_clean_text(self):
        # Catatan audit: clean_text saat ini mempertahankan tanda baca
        # Penghapusan tanda baca baru terjadi pada tahap stem_text (Sastrawi)
        raw = "Bagaimana cara bayar UKT?!"
        assert clean_text(raw) == "bagaimana cara bayar ukt?!"

    def test_non_string_input_raises_error(self):
        # Edge case untuk dilaporkan ke Anggota 2 jika butuh handling defensif
        with pytest.raises(AttributeError):
            clean_text(None)


class TestStemText:
    def test_indonesian_morphological_stemming(self):
        assert stem_text("pembayaran pendaftaran") == "bayar daftar"

    def test_stemming_strips_punctuation_and_lowercases(self):
        raw = "Bagaimana, cara pendaftaran?"
        assert stem_text(raw) == "bagaimana cara daftar"

    def test_empty_string_returns_empty(self):
        assert stem_text("") == ""


class TestPreprocessingPipeline:
    def test_clean_then_stem_end_to_end(self):
        raw = "  <div>Bagaimana CARA   pembayaran   SPP?</div>  "
        cleaned = clean_text(raw)
        stemmed = stem_text(cleaned)
        assert stemmed == "bagaimana cara bayar spp"