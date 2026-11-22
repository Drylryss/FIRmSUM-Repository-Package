# FIRmSUM

Automatic Facts–Issues–Ruling summarization of Philippine Supreme Court decisions on Obligations and Contracts.

## Automatic workflow

Upload a readable full-decision PDF → text preparation → LoRA-adapted LegalBERT rhetorical classification → source evidence selection → Qwen source-linked claim preparation → FIR output and source checks.

The workspace displays sentence labels, extractive passages, and abstractive summaries. The automatic Ruling attempts a source-supported Yes/No answer and explanation for each checked Issue. Unsupported sections remain withheld, with diagnostic reasons available. Passing automated checks does not independently establish legal accuracy.

## Windows setup

Use Python 3.11 x64 and PowerShell. Clone this repository, open its folder, and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\.venv\Scripts\python.exe download_models.py
.\.venv\Scripts\python.exe verify_package.py --smoke
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Open http://127.0.0.1:8003/. For a new automatic generation, select **Automatic** in the generation selector before uploading. See [workspace modes](docs/WORKSPACE_MODES.md) for the complete selector behavior.

The trained LegalBERT adapter is included; retraining is unnecessary for inference. Setup downloads the pinned LegalBERT base checkpoint, Qwen GGUF and Windows llama.cpp CPU runtime. Allow several GB of disk space for model downloads and additional space for Python/PyTorch. Generation speed and memory requirements depend on document length and hardware. No paid inference API is required. Downloads require internet; after successful setup, inference can run locally.

## Model configuration

| Component | Configuration |
|---|---|
| Classifier | `nlpaueb/legal-bert-base-uncased` plus included LoRA adapter |
| Generator | Qwen3-4B-Instruct-2507, Q4_K_M GGUF |
| Runtime | llama.cpp b12063, Windows CPU build |
| Automatic context | 8,192 tokens |
| Automatic decoding | Temperature 0, seed 42, normally 1,700 response tokens per call |
| Output checks | Source identifiers, claims, attribution, material details and Issue–Ruling alignment |

Pinned revisions and SHA-256 identifiers are recorded in `reproducibility.json`. The separate claim-sheet prompt path allows 3,000 response tokens. Reproducibility depends on the complete code, model files, tokenizer, runtime, prompts, input and execution settings; fixed decoding settings do not guarantee identical results across hardware/runtime changes.

## Verification

```powershell
.\.venv\Scripts\python.exe verify_package.py --smoke
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

File verification checks the committed manifest. Smoke verification imports the application and checks bundled resources; it does not run a complete neural generation. The included tests use deterministic fixtures and mocks where appropriate. The documented development check regenerated all three FIR sections for G.R. 154630 from saved extraction/classification; this is not a generalization claim for new decisions.

## Dataset and training

The classifier snapshot contains 570 annotated records: 400 training, 112 validation and 58 test-designated. The included checkpoint used the training partition and validation-based checkpoint selection. The test-designated partition was not evaluated in its training metadata. Historical review-status fields remain unchanged. See [reproduction scope](docs/REPRODUCTION_SCOPE.md) for data provenance and limits.

## Repository contents

- `inference.py`, `web/`: local upload workspace.
- `workspace_qwen.py`, `automatic_*.py`: automatic generation and checking.
- `models/legalbert_balanced_v2/`: trained adapter and tokenizer.
- `data/`: annotation snapshot and runtime resources.
- `tests/`: packaged regression tests.
- `download_models.py`: pinned external model setup.
- `package_manifest.json`: file checksums.

Upstream software, model checkpoints and source decisions retain their respective terms. See [third-party notices](THIRD_PARTY_NOTICES.md). This repository does not grant additional rights to third-party materials.
