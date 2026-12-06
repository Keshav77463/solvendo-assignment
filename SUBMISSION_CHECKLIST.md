# Combined submission checklist

- [x] Both problem folders are present in one repository.
- [x] Problem A includes `matches.csv`, `claims.json`, `run.sh`, setup instructions,
  source, saved model, saved threshold, and offline runtime dependencies.
- [x] Problem A output has two columns, no header, and no duplicate pairs.
- [x] Problem A model and output agree with the frozen holdout/benchmark hashes.
- [x] Problem A's full offline Linux run met the 90-second limit on the reported
  single-core test machine; the packaged copy reproduced the output.
- [x] Problem B includes `answers.json` and `claims_check.json`.
- [x] Every supplied Problem B claim is answered exactly once.
- [x] Both organizer format checkers pass.
- [x] Both expected-score files include their measurement/estimation method.
- [x] Problem B's expected Brier arithmetic is independently checked.
- [x] Actual Problem B accuracy and Brier are clearly distinguished from forecasts.
- [x] Primary-source citations and research limitations are included.
- [x] Reconstructed AI-assisted work logs for both problems are included in
  `prompt_history/`, with their scope and limitations stated explicitly.
- [x] `run.sh` has LF line endings and is tracked as executable in Git.
- [x] Saved artifacts and native dependencies preserve their bytes on checkout.
- [x] The combined ZIP contains both problem folders and the root documentation.

Before sharing the GitHub link, push this repository and confirm reviewers can
access it. The local verification command is `python3 verify_repo.py`.
