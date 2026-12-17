# Canadian Infrastructure Datasets: Kitchener-Waterloo and Guelph Pilot

Principal investigator: Dr. John Akinyemi, University of Guelph.

This repository houses the datasets and metadata registers for the Canadian infrastructure knowledge graph pilot, with instructions to obtain, use, and cite them. Manuscripts and other work in progress are not published here.

## Contents

- `raw/` immutable dataset snapshots as acquired, with licence text and acquisition record per dataset. Populated only with pass and satisfied-conditional datasets.
- `metadata/` dataset descriptions and schema comparison registers.
- `processed/` mapped outputs traceable to raw snapshots and mapping versions.
- `graph/` versioned knowledge graph releases with generated attribution.
- `code/` acquisition, mapping, validation, and evaluation scripts.

Share-alike measurement data is not included. Metadata-only sources are catalogued, never copied. Detailed network geometry and restricted operational detail are excluded.

## How to obtain the data

Each dataset in `metadata/dataset-descriptions.csv` records its custodian, source address, licence, formats, and access method. Download from the custodian source recorded there, or use the snapshots in `raw/` where present, checking the licence text captured with each snapshot.

## How to use

Start with `metadata/dataset-descriptions.csv` for what each dataset is, its fields, identifiers, and licence, and `metadata/schema-comparison.csv` for how schemas differ across jurisdictions. Respect access tiers: public data may be redistributed with attribution; conditional data only under its recorded conditions.

## How to cite

Cite this repository and the frozen Borealis deposit version with its Digital Object Identifier once issued. Each dataset also retains its custodian attribution as recorded in `metadata/`.
