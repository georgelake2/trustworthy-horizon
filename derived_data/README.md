# Derived data

Small files derived from NPPAD, kept in the project folder so that any machine can run the notebooks.
The raw dataset itself stays outside Nextcloud at `~/data/NuclearPowerPlantAccidentData` (commit `a8d54ed`).

## variable_power_csv/

The `PlotData` table of each `Variable_Power_Data/<scenario>/case1.mdb`, exported to CSV with mdbtools
(`mdb-export case1.mdb PlotData`), with the columns put in the README Table 2 order (TIME plus 96 variables).

- **Conversion check:** exporting `NPPAD/LOCA/50.mdb` the same way matches `Operation_csv_data/LOCA/50.csv`
  to within 5e-8.
- **One change from the raw export:** in scenarios that start from an initial condition other than IC #1,
  the first row is a placeholder (TIME 0, 100% power) followed by a time jump. That row is dropped whenever
  the first time gap is not 10 s. `conversion_log.csv` records which scenarios were affected.
- **Produced by:** `Proposal/Normal_Operation.ipynb`, Section 2 (first written 2026-10-27 on the Linux
  machine). Rerunning that section on a machine with mdbtools regenerates these files.
