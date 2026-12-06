# Offline runtime setup

The submission includes its runtime dependency. No download, pip installation,
model training, or access to sample_key.csv is needed to generate predictions.

## Supported runtime

- Linux x86-64 with glibc 2.27 or newer and the standard C++ runtime library.
- Standard CPython 3.10, 3.11, 3.12, 3.13, or 3.14, available as `python3`.
- About 250 MB of free RAM for the supplied 50,000-row input files.

The `vendor/` directory contains RapidFuzz 3.14.5, including native Linux
extensions for all five supported Python versions. Corresponding unmodified
wheels and their license files are also included. NumPy and scikit-learn are
development dependencies only; inference uses neither.

## Run

From this directory:

```sh
chmod +x run.sh
./run.sh /path/to/register_a.csv /path/to/register_b.csv /path/to/matches.csv
python3 check_format.py /path/to/matches.csv
```

All arguments may contain spaces. Paths are resolved from the caller's working
directory. The script writes only the requested output and prints timings to
standard error. Output has two columns, no header, and no duplicate pairs.
No one-to-one constraint is imposed.

The launcher selects the bundled dependency, disables user-site packages,
sets library thread counts to one, and fixes Python's hash seed. On Linux the
matcher pins itself to one allowed CPU. The model and threshold are already
saved in `models/model.json`.

## Optional dependency restoration

If `vendor/` was deliberately removed but the bundled wheels are retained,
restore it using the Python standard library, without pip or internet:

```sh
python3 development/prepare_vendor.py
```

On an unsupported architecture or Python version, supply a compatible
RapidFuzz 3.14.5 wheel before going offline. Pure-Python fallback is not the
performance-tested configuration.

## Reproduce development

Training requires the original register files and sample key, which are not
included in this archive. Install `development/requirements.txt` in an online
development environment; this step is separate from submission inference.
Development was performed with CPython 3.14, NumPy 2.4.0, scikit-learn 1.8.0,
and RapidFuzz 3.14.5.

Run a fresh experiment directory so the delivered model and final holdout
results are preserved:

```sh
python3 development/train.py cache --data /path/to/data --limit 12 --output-dir /tmp/solvendo-reproduce
python3 development/train.py fit --data /path/to/data --output-dir /tmp/solvendo-reproduce
python3 development/train.py holdout --data /path/to/data --output-dir /tmp/solvendo-reproduce
```

The supplied experiment fixes its train/validation/holdout assignment with a
SHA-256 group hash. A records sharing a known B match or the same normalized
core name and jurisdiction are grouped together. Initially inspected key rows
and their groups are restricted to training. The saved split manifest records
every assignment. Candidate retrieval uses unlabeled input records; model and
threshold selection use training and validation labels only.

Once a run's final holdout is evaluated, the development script refuses further
training in that experiment directory. It also refuses to evaluate that holdout
again. Start another experiment only for reproduction, not for tuning against
the published holdout.

## Checks

```sh
PYTHONPATH=vendor python3 development/test_pipeline.py
```

For a complete benchmark on one CPU with networking disabled, where Linux
allows unprivileged user/network namespaces:

```sh
unshare --user --map-root-user --net python3 development/benchmark.py /path/to/data
```

The benchmark launches `run.sh` from `/tmp`, measures wall time including Python
startup, records CPU affinity and memory, and hashes both output and model.
