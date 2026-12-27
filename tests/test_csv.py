import json
from io import StringIO

import pytest
from click.testing import CliRunner

from openindexmaps_py.oimpy import OpenIndexMap, Sheet
from openindexmaps_py.oimpycli import cli


def test_csv_creates_geographic_sheets():
    data = StringIO(
        "label,west,south,east,north,datePub,available,location,note\n"
        '007,-93.5,44,-92,45,1912,false,"St Paul, MN","first\nedition"\n'
        "008,170,-10,-170,10,,true,,\n"
    )

    index = OpenIndexMap.from_csv(data)

    first, second = index.features
    assert isinstance(first, Sheet)
    assert first.label == "007"
    assert first.datePub == "1912"
    assert first.available is False
    assert first.location == ["St Paul, MN"]
    assert first.note == "first\nedition"
    assert OpenIndexMap([first]).compute_bbox() == [-93.5, 44, -92, 45]
    assert second.datePub is None
    assert second.available is True
    assert second.geometry["type"] == "MultiPolygon"
    assert index.is_valid()


def test_csv_bom_before_quoted_header():
    data = StringIO('\ufeff"label",west,south,east,north\n 007 ,0,1,2,3\n')
    index = OpenIndexMap.from_csv(data)
    assert index.features[0].label == " 007 "


def test_csv_header_only():
    data = StringIO("\ufeffwest,south,east,north\n")
    assert OpenIndexMap.from_csv(data).features == []


@pytest.mark.parametrize(
    "header, row, message",
    [
        ("west,south,north", "0,1,2", "east"),
        ("west,south,east,north,west", "0,1,2,3,4", "unique"),
        ("west,south,east,north", "0,1,2", "header"),
        ("west,south,east,north", "0,1,2,3,4", "header"),
        ("west,south,east,north", ",1,2,3", "west"),
        ("west,south,east,north", "0,1,nan,3", "east"),
        ("west,south,east,north", "0,1,2,91", "north"),
        ("west,south,east,north", "0,3,2,1", "south"),
        ("west,south,east,north,geometry", "0,1,2,3,{}", "geometry"),
        ("west,south,east,north,properties", "0,1,2,3,{}", "properties"),
        ("west,south,east,north,available", "0,1,2,3,maybe", "available"),
    ],
)
def test_csv_invalid_input(header, row, message):
    with pytest.raises(ValueError, match=message):
        OpenIndexMap.from_csv(StringIO(f"{header}\n{row}\n"))


def test_csv_to_oim(tmp_path):
    source = tmp_path / "sheets.csv"
    source.write_text(
        "label,west,south,east,north\nA-1,0,1,2,3\n", encoding="utf-8-sig"
    )
    output = tmp_path / "index.geojson"
    runner = CliRunner()

    result = runner.invoke(cli, ["csv-to-oim", str(source)])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["type"] == "FeatureCollection"
    assert data["features"][0]["properties"]["label"] == "A-1"

    result = runner.invoke(
        cli, ["csv-to-oim", str(source), "-f", str(output), "--quiet"]
    )
    assert result.exit_code == 0
    assert "FeatureCollection" not in result.output
    assert json.loads(output.read_text()) == data


def test_csv_to_oim_reports_bad_row_before_writing(tmp_path):
    output = tmp_path / "index.geojson"
    text = "west,south,east,north\n0,1,2,3\n0,1,x,3\n"

    result = CliRunner().invoke(cli, ["csv-to-oim", "-", "-f", str(output)], input=text)

    assert result.exit_code == 1
    assert "line 3" in result.output
    assert "east" in result.output
    assert not output.exists()
