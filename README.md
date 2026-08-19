# SynAssayQuantify

Apply LOD/LOQ thresholds and CV-based QC to an immunoassay or RT-QuIC plate
export (ELISA, MSD, Luminex, or ThT-kinetic peak values) and emit a per-sample
biomarker table useful for Parkinson's-disease research pipelines.

**Research tool, not a clinical diagnostic.**

## Input (CSV)

Comma-separated file with a header row. Expected columns (customizable via
parameters): `sample`, `concentration`, optional `cv`.

Example:

```
sample,concentration,cv
PD_001,1842,8.1
PD_002,2110,12.3
CTRL_001,72,6.4
```

## Parameters (`parameters.synassay.txt`, tab-delimited)

| Key | Required | Default | Meaning |
|---|---|---|---|
| `input` | yes | — | Path to CSV (relative to pipeline `Prefix`) |
| `lod` | no | `0` | Limit of detection in the assay's native units |
| `loq` | no | `0` | Limit of quantification |
| `units` | no | `pg/mL` | Label carried into output; never baked into values |
| `matrix` | no | `CSF` | Biofluid label (`CSF`, `serum`, `plasma`, `EV`) |
| `cv_cutoff` | no | `20` | Samples with CV above this are flagged `HIGH_CV` |
| `sample_column` | no | `sample` | Column name for sample identifier |
| `conc_column` | no | `concentration` | Column name for concentration |
| `cv_column` | no | `cv` | Column name for coefficient of variation |

## Output (TSV)

```
sample  detected  concentration  units  matrix  qc_flag
PD_001  1         1842.0         pg/mL  CSF     PASS
PD_002  1         2110.0         pg/mL  CSF     PASS
CTRL_001 1        72.0           pg/mL  CSF     BELOW_LOQ
```

`qc_flag` ∈ {`PASS`, `BELOW_LOD`, `BELOW_LOQ`, `HIGH_CV`, `NA`}.

`detected` reflects only the LOD comparison (`concentration >= lod`); it is set independently
of `qc_flag`, so a sample can be `detected = 1` while still carrying a `BELOW_LOQ`,
`HIGH_CV`, or even `PASS`-adjacent flag from the LOQ/CV checks.
