# Third-party dependency

RapidFuzz 3.14.5 is distributed under its MIT license. Its full license is
included at `vendor/rapidfuzz-3.14.5.dist-info/licenses/LICENSE` and in every
original wheel in `wheels/`.

The included wheels were obtained from the Python Package Index using pip's
binary-only download option. They target CPython 3.10 through 3.14, Linux
x86-64, and manylinux glibc 2.27/2.28 compatibility tags. They are unpacked
unchanged into the bundled vendor directory; common Python files and metadata
are shared, while each Python ABI has its own native extension filenames.

NumPy and scikit-learn are used only by the development scripts and are not
bundled or imported by the submission runtime.
