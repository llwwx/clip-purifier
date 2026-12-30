# Changelog

## Unreleased

- Add a read-only cell view for generated Markdown and CSV tables. Keep copying the full output text and clear stale cells after manual edits or input errors.
- Move format selectors next to their editors, update character counts while editing and make settings scrollable in smaller windows.

- Document and test field-start quoting in CSV and TSV. Keep literal quotes in unquoted fields and report an unclosed quoted field.
- Choose CSV or TSV input in the live preview or with `--cli --table-input`. Parse quoted multiline records before text cleanup. Invalid selections clear the preview and disable copying until corrected.
- Preserve escaped pipes and adjacent backslashes when reading generated Markdown tables.
