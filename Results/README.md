# Generated results

This folder receives tabular and spatial outputs produced by the analytical scripts. Large generated files are excluded from version control by default.

The checked files in `revision_checks/` document:

- percentile-normalisation robustness;
- geometric-mean aggregation robustness;
- Destination Demand Index internal-weight sensitivity;
- spatial coverage and redundancy of the 22-, 14- and 10-site sets;
- illustrative charging-bay operational-capacity scenarios; and
- the confirmed duplicate-resolution log.

The final spatial-data audit can be regenerated with `13G_Spatial_Data_Quality_Audit.py`. Its post-correction result is 232 unique fuel-station records, with no duplicate identifiers, exact coordinate duplicates or near-duplicate fuel-station pairs remaining.
