"""Offline checks for the optional Genome Gazing source audit."""

import hashlib
from io import BytesIO
from zipfile import ZipFile

import pytest

from scripts.conjectures import check_sources as audit


def test_only_article_counts_and_no_ambiguous_matches():
    page = b'7 vs. 1<article lang="en">\n<b>2,345</b> vs.&nbsp;11</article>'
    body = audit.article(page)
    pattern = r"([\d,]+) vs\. (\d+)"
    assert audit.pair(body, pattern) == (2345, 11)
    for changed in ("", body + " " + body):
        with pytest.raises(ValueError, match="Expected one match"):
            audit.pair(changed, pattern)
    with pytest.raises(ValueError, match="Expected one catalogue article"):
        audit.article(page + page)


def archive_with(name, data):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr(name, data)
    return stream.getvalue()


def supplement(header):
    rows = [
        [""] * 5 + header,
        ["1.snp", "", "", "", "", "3", "97", "1", "99", "", "1.m001"],
        ["2.snp", "", "", "", "", "4", "96", "2", "98", "", "1.m001"],
    ]
    table = "".join("<tr>" + "".join(f"<tc>{c}</tc>" for c in row) + "</tr>" for row in rows)
    doc = archive_with("word/document.xml", f"<tbl>{table}</tbl>")
    return archive_with("Supplementary_Table_S6.docx", doc)


def test_pin_and_orientation_before_grouping_sites(monkeypatch):
    header = ["m_ZB107", "p_ZB306", "m_ZB306", "p_ZB107"]
    archive = supplement(header)
    with pytest.raises(ValueError, match="supplement changed"):
        audit.controls(archive, 6)
    monkeypatch.setattr(audit, "SHA256", hashlib.sha256(archive).hexdigest())
    assert audit.controls(archive, 6) == {"1.m001": [(3, 97, 1, 99), (4, 96, 2, 98)]}
    flipped = supplement(header[:2] + header[2:][::-1])
    monkeypatch.setattr(audit, "SHA256", hashlib.sha256(flipped).hexdigest())
    with pytest.raises(ValueError, match="Unrecognized S6 row"):
        audit.controls(flipped, 6)
