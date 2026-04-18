import math
import os

import PyIO
import PyPluMA


QC_PASS = "PASS"
QC_BELOW_LOD = "BELOW_LOD"
QC_BELOW_LOQ = "BELOW_LOQ"
QC_HIGH_CV = "HIGH_CV"
QC_NA = "NA"


class SynAssayQuantifyPlugin:

    def input(self, filename):
        self.parameters = PyIO.readParameters(filename)
        prefix = PyPluMA.prefix()
        self.inputpath = os.path.join(prefix, self.parameters["input"])
        self.lod = float(self.parameters.get("lod", "0"))
        self.loq = float(self.parameters.get("loq", "0"))
        self.units = self.parameters.get("units", "pg/mL").strip()
        self.matrix = self.parameters.get("matrix", "CSF").strip()
        self.cv_cutoff = float(self.parameters.get("cv_cutoff", "20"))
        self.conc_column = self.parameters.get("conc_column", "concentration").strip().lower()
        self.cv_column = self.parameters.get("cv_column", "cv").strip().lower()
        self.sample_column = self.parameters.get("sample_column", "sample").strip().lower()

    def run(self):
        with open(self.inputpath) as fh:
            header = [h.strip().lower() for h in fh.readline().strip().split(",")]
            s_idx = _require_column(header, self.sample_column)
            c_idx = _require_column(header, self.conc_column)
            cv_idx = header.index(self.cv_column) if self.cv_column in header else None

            self.rows = []
            for line in fh:
                cols = [c.strip() for c in line.strip().split(",")]
                if len(cols) <= max(s_idx, c_idx):
                    continue
                sample = cols[s_idx]
                try:
                    conc = float(cols[c_idx]) if cols[c_idx] else float("nan")
                except ValueError:
                    conc = float("nan")
                cv = None
                if cv_idx is not None and cv_idx < len(cols) and cols[cv_idx]:
                    try:
                        cv = float(cols[cv_idx])
                    except ValueError:
                        cv = None

                flag = self._qc_flag(conc, cv)
                detected = 1 if (not math.isnan(conc) and conc >= self.lod) else 0
                self.rows.append((sample, detected, conc, flag))

    def output(self, filename):
        with open(filename, "w") as out:
            out.write("sample\tdetected\tconcentration\tunits\tmatrix\tqc_flag\n")
            for sample, detected, conc, flag in self.rows:
                conc_str = "NA" if math.isnan(conc) else repr(conc)
                out.write(
                    sample + "\t" + str(detected) + "\t" + conc_str + "\t"
                    + self.units + "\t" + self.matrix + "\t" + flag + "\n"
                )

    def _qc_flag(self, conc, cv):
        if math.isnan(conc):
            return QC_NA
        if conc < self.lod:
            return QC_BELOW_LOD
        if conc < self.loq:
            return QC_BELOW_LOQ
        if cv is not None and cv > self.cv_cutoff:
            return QC_HIGH_CV
        return QC_PASS


def _require_column(header, name):
    if name not in header:
        raise ValueError(
            "SynAssayQuantify: column '" + name
            + "' not found (case-insensitive). Available: " + ", ".join(header)
        )
    return header.index(name)
