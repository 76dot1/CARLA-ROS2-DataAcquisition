# Resume20 — saved evidence only

- Analysis: `analysis.json`; original image decoding: `images/` (6 original-size PNGs).
- Actual source: `results/m4/m4sr-20261013-town02-follow-19/`; no raw file edited.
- Full interpretation: repository `docs/M4_SYSTEM_INTEGRATION_2026-10-12.md`, 2026-10-14 resume20 top section.
- Reproduce from repository root:

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -X utf8 -B 'results/analysis/2026-10-12-m4-system-integration/resume-20/analyze_saved.py'
& 'D:/CARLA/client-check/Scripts/python.exe' -X utf8 -B 'results/analysis/2026-10-12-m4-system-integration/resume-20/test_saved.py'
```

The backend only returns recorded detection dictionaries; no new model inference. Selection-empty and actuation tests explicitly use doubles. Raw point/bbox calculations do not change production association. No simulator connection.

The first two analysis attempts failed an exact trigonometric floating-point comparison across Linux/Windows. Both original failure logs remain. Decisions and raw values match exactly; recomputed geometry max discrepancy is 1.137e-13. Final analysis exit0 and 7 focused tests PASS. No production criterion was modified.

`rfdetr-detr-readonly-source.txt` is a current installed-source text snapshot for preprocessing review (PowerShell line endings). Linux original SHA256: `8a2f716c52b00af52ad3240903e46fe1eef7316262ad53e1d643c0168453eace`. Original path: `/home/taeho/.venvs/m3-perception-rfdetr/lib/python3.10/site-packages/rfdetr/detr.py`. Historical package source hash was not recorded in resume19, so this does not prove historical byte identity. Read-only WSL access required sandbox escalation; no UAC or system configuration change.

Operational sources, thresholds and all existing actual judgments remain unchanged. `before-documents/` preserves complete pre-task documents; `preservation-final.json` records final preservation checks.
