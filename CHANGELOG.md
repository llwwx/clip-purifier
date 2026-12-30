# Changelog

## Unreleased

- Document and test field-start quoting in CSV and TSV. Keep literal quotes in unquoted fields and report an unclosed quoted field.
- Choose CSV or TSV input in the live preview or with `--cli --table-input`. Parse quoted multiline records before text cleanup. Invalid selections clear the preview and disable copying until corrected.
- Preserve escaped pipes and adjacent backslashes when reading generated Markdown tables.
