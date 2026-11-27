# Workspace modes and output provenance

The packaged workspace defaults to **Saved summaries for recognized cases; automatic for other cases**, as requested for demonstration. Recognition uses PDF content matching, not a filename alone.

- **Hybrid:** a recognized PDF loads its saved revised summary. Other PDFs use the current automatic pipeline.
- **Automatic:** every upload uses fresh automatic processing; saved summaries are not substituted.
- **Prepared:** recognized PDFs load saved outputs; other documents may use the supported prepared-claim path.

The eight recognized docket numbers are 106063, 114950, 127206, 174012, 176697, 202989, 211972 and 212038. The saved wording is in `outputs/all_eight_rubric_revision_20261106/revised_summaries.json`.

These saved outputs involved prepared source-linked claims and editorial revision. Retrieval is not fresh automatic generation. The response records `generated_this_request: false`, assisted output status and source provenance. The interface identifies the output source after processing. The current automatic pipeline is a separate, later implementation; prior computational and human assessments must not be attributed to a new automatic run without reevaluation.

The generation selector is hidden in the simplified white/maroon workspace. The upload defaults to Hybrid. To explicitly generate automatically, use:

```powershell
curl.exe -F "file=@C:/path/case.pdf" -F "sheet_mode=automatic" http://127.0.0.1:8003/api/summarize -o automatic_result.json
```
