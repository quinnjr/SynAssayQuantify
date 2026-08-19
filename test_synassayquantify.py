from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

PLUMA = Path(__file__).resolve().parent.parent / "PluMA"
sys.path.insert(0, str(PLUMA))

stub = types.ModuleType("PyPluMA")
stub._prefix = ""
stub.prefix = lambda: stub._prefix
sys.modules["PyPluMA"] = stub

from SynAssayQuantifyPlugin import SynAssayQuantifyPlugin  # noqa: E402


def write_params(tmp_path: Path, csv_name: str, extra: dict[str, str] | None = None) -> Path:
    lines = [f"input\t{csv_name}"]
    for key, value in (extra or {}).items():
        lines.append(f"{key}\t{value}")
    params = tmp_path / "params.txt"
    params.write_text("\n".join(lines) + "\n")
    return params


def run(params: Path, tmp_path: Path) -> list[str]:
    stub._prefix = str(tmp_path)
    plugin = SynAssayQuantifyPlugin()
    plugin.input(str(params))
    plugin.run()
    out = tmp_path / "output.tsv"
    plugin.output(str(out))
    return out.read_text().splitlines()


def test_qc_flag_ladder_and_detected_independent_of_qc_flag(tmp_path: Path) -> None:
    # lod=100, loq=1000, cv_cutoff=20
    csv = tmp_path / "assay.csv"
    csv.write_text(
        "sample,concentration,cv\n"
        "NA_001,,5\n"
        "LOD_001,50,5\n"
        "LOQ_001,500,5\n"
        "CV_001,2000,25\n"
        "PASS_001,2000,5\n"
    )
    params = write_params(
        tmp_path, "assay.csv",
        {"lod": "100", "loq": "1000", "cv_cutoff": "20"},
    )
    lines = run(params, tmp_path)
    rows = {line.split("\t")[0]: line.split("\t") for line in lines[1:]}

    # sample  detected  concentration  units  matrix  qc_flag
    assert rows["NA_001"][1] == "0"
    assert rows["NA_001"][5] == "NA"

    assert rows["LOD_001"][1] == "0"
    assert rows["LOD_001"][5] == "BELOW_LOD"

    # detected reflects LOD only: >= lod but < loq is still detected=1,
    # even though qc_flag is BELOW_LOQ.
    assert rows["LOQ_001"][1] == "1"
    assert rows["LOQ_001"][5] == "BELOW_LOQ"

    assert rows["CV_001"][1] == "1"
    assert rows["CV_001"][5] == "HIGH_CV"

    assert rows["PASS_001"][1] == "1"
    assert rows["PASS_001"][5] == "PASS"


def test_unparseable_concentration_is_na(tmp_path: Path) -> None:
    csv = tmp_path / "assay.csv"
    csv.write_text(
        "sample,concentration,cv\n"
        "BAD_001,not-a-number,5\n"
    )
    params = write_params(tmp_path, "assay.csv")
    lines = run(params, tmp_path)
    fields = lines[1].split("\t")
    assert fields[0] == "BAD_001"
    assert fields[1] == "0"
    assert fields[2] == "NA"
    assert fields[5] == "NA"


def test_case_insensitive_column_override_params(tmp_path: Path) -> None:
    csv = tmp_path / "assay.csv"
    csv.write_text(
        "Sample_ID,Conc_pgml,CV_pct\n"
        "PD_001,150,5\n"
    )
    params = write_params(
        tmp_path, "assay.csv",
        {
            "sample_column": "Sample_ID",
            "conc_column": "CONC_PGML",
            "cv_column": "cv_pct",
            "lod": "100",
            "loq": "1000",
        },
    )
    lines = run(params, tmp_path)
    fields = lines[1].split("\t")
    assert fields[0] == "PD_001"
    assert fields[1] == "1"
    assert fields[5] == "BELOW_LOQ"


def test_missing_required_column_raises_value_error(tmp_path: Path) -> None:
    csv = tmp_path / "assay.csv"
    csv.write_text("sample,concentration\nPD_001,150\n")
    params = write_params(tmp_path, "assay.csv", {"conc_column": "nonexistent"})
    stub._prefix = str(tmp_path)
    plugin = SynAssayQuantifyPlugin()
    plugin.input(str(params))
    with pytest.raises(ValueError, match="nonexistent"):
        plugin.run()


def test_output_tsv_header_and_format(tmp_path: Path) -> None:
    csv = tmp_path / "assay.csv"
    csv.write_text("sample,concentration,cv\nPD_001,1842,8.1\n")
    params = write_params(
        tmp_path, "assay.csv",
        {"lod": "0", "loq": "0", "units": "pg/mL", "matrix": "CSF"},
    )
    lines = run(params, tmp_path)
    assert lines[0] == "sample\tdetected\tconcentration\tunits\tmatrix\tqc_flag"
    assert lines[1] == "PD_001\t1\t1842.0\tpg/mL\tCSF\tPASS"
