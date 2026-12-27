# Third-Party Notices

WorkingMemoryTrainer is licensed under GPL-3.0-only. Third-party components remain subject to their own licenses and copyright notices. Their inclusion does not imply endorsement by their authors.

## Python dependencies

The following table identifies the primary dependencies and summarizes their upstream license terms. It is not an exhaustive inventory of transitive dependencies or of native libraries included in downloaded wheels. Consult the notices and licenses accompanying the specific installed versions for applicable terms. Exact package versions are listed in `requirements-lock.txt`.

| Component | Upstream license | Project |
|---|---|---|
| pygame | LGPL-2.1 | https://pypi.org/project/pygame/ |
| sounddevice | MIT | https://pypi.org/project/sounddevice/ |
| NumPy | BSD-3-Clause | https://pypi.org/project/numpy/ |
| faster-whisper | MIT | https://github.com/SYSTRAN/faster-whisper |
| PyAV | BSD-3-Clause (source code; bundled binaries have additional terms) | https://github.com/PyAV-Org/PyAV |
| RapidFuzz | MIT | https://github.com/rapidfuzz/RapidFuzz |
| PySide6 Essentials / Qt for Python | LGPLv3 / GPLv3 or other applicable Qt licensing terms | https://pypi.org/project/PySide6-Essentials/ |
| ReportLab | BSD | https://pypi.org/project/reportlab/ |
| arabic-reshaper | MIT | https://pypi.org/project/arabic-reshaper/ |
| python-bidi | LGPL (see installed version's license) | https://pypi.org/project/python-bidi/ |
| jdatetime | PSF-2.0 | https://pypi.org/project/jdatetime/ |

## Speech recognition

- **Nava-ct2**, by Nimruz: MIT as declared by the publisher. https://huggingface.co/Nimruz/Nava-ct2. The installer downloads revision `f13b8604be2e0776b5015a4b8ccb3b6ea1dfa99c`.
- **Nava**, the original model: MIT as declared by the publisher. See https://huggingface.co/Nimruz/Nava for training-data provenance and commercial-use considerations.
- **CTranslate2**: MIT. https://github.com/OpenNMT/CTranslate2

## Installer and runtime

- **Inno Setup 6.7.3** — installer and uninstaller engine by Jordan Russell and Martijn Laan. Copyright (C) 1997-2026 Jordan Russell; portions Copyright (C) 2000-2026 Martijn Laan. The generated installer includes Inno Setup components under their separate applicable terms. See the [version-specific Inno Setup license](https://github.com/jrsoftware/issrc/blob/is-6_7_3/license.txt). The compiler used for this experimental release is the non-commercial-use edition.
- **CPython 3.12.10** — official Python x64 NuGet package, subject to the Python Software Foundation license and accompanying third-party notices. See https://www.python.org/psf/license/ and https://www.nuget.org/packages/python/3.12.10. The runtime is downloaded during installation, not embedded in the distributed setup executable.
- **Microsoft Visual C++ Redistributable (x64)** — Microsoft runtime, downloaded from Microsoft if the required version is not already installed; subject to Microsoft's applicable license terms. See https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist.

## Fonts

**Vazirmatn Regular and Bold** — Copyright 2015 The Vazirmatn Project Authors. SIL Open Font License 1.1. The original font license is kept at `assets/fonts/OFL.txt`. Upstream: https://github.com/rastikerdar/vazirmatn

## Audio and Image Assets

- Audio recordings: Original recordings created by the developer and licensed under GPL-3.0-only.

- Application image (`assets/img/working_brain.png`) and its Windows icon derivative (`assets/img/working_brain.ico`):
  Generated using OpenAI's ChatGPT. Redistribution is permitted to the extent allowed by applicable law and OpenAI's Terms of Use.
  https://openai.com/policies/terms-of-use/

## Distribution notes

WorkingMemoryTrainer is distributed as Python application source code under GPL-3.0-only.

The online installer contains the application source, assets, documentation, setup scripts and Inno Setup engine. It obtains Python, third-party dependencies, the Microsoft runtime if needed, and the speech recognition model during installation from NuGet.org, PyPI, Microsoft and Hugging Face, respectively.

Python dependency versions are recorded in `requirements-lock.txt`.

Third-party components remain subject to their respective licenses and copyright notices. Applicable license compatibility and redistribution requirements must be respected. Downloading components directly from upstream does not by itself establish license compatibility or resolve all third-party rights questions.

Internet access is required during installation. After successful installation, training, speech recognition, and report generation operate locally without requiring an internet connection.
