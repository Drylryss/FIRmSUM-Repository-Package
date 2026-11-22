# Reproduction scope

This package reproduces the current inference implementation and retrieves the exact included demonstration outputs. It includes the trained LegalBERT adapter and the associated 570-record annotation snapshot. It does not promise bit-identical retraining or regenerate all historical thesis metric/human-evaluation results.

Training metadata records 400 training sentences from nine cases and 112 validation sentences from two cases. Another 58 sentences from two cases are test-designated. Historical provisional/pending review fields are preserved; later attorney approval is not inferred from these fields. Reference digests, participant questionnaires, recruitment/contact records and attorney evaluation forms are not included.

The snapshot and training metadata document the original dataset hash. Source provenance fields may contain historical machine paths; those are provenance pointers, not runtime dependencies. They may be redacted in this release; the release manifest records the distributed file's hash separately.

The automatic v7 development run for G.R. 154630 regenerated claims and FIR summaries using saved PDF extraction/classification and passed implemented checks. It is not an untouched evaluation or independent factual verification. Automated reviewers can miss errors or flag correct wording. Unsupported sections are withheld instead of being represented as accepted summaries.

No external GPU or model weights are bundled except the small project-specific LegalBERT adapter. The bootstrap downloads pinned base weights and a CPU runtime. Hardware and software differences can affect speed and output. Perform a complete upload rehearsal on the demonstration laptop.
