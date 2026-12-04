"""VERSION styr taggningen (.github/workflows/tagga.yml): höjs den i main skapas taggen vX.Y.Z och en release."""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_version_ar_x_y_z():
    v = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+", v), v


def test_tagg_flodet_taggar_bara_en_ny_version():
    wf = open(os.path.join(ROOT, ".github/workflows/tagga.yml"), encoding="utf-8").read()
    assert "paths: [VERSION]" in wf and "finns redan" in wf and "contents: write" in wf
