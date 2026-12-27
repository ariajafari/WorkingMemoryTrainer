# Working Memory Trainer

An open-source Python application for practicing working memory through Persian auditory and verbal recall exercises.

## Features

- Persian graphical interface (GUI) and English command-line interface (CLI).
- Offline Persian speech recognition using Nava-ct2.
- Session scoring and optional Persian PDF reports saved to a user-selected location.
- Temporary audio recordings normally deleted after each transcription attempt.

## Windows Installation (GUI)

### System Requirements

- Target platform: Windows 10 version 1809 or later, or Windows 11, on x64 (Intel/AMD). Compatibility across clean Windows systems has not yet been established.
- At least 6 GB of available disk space recommended for downloads and installation (including temporary files)
- Internet connection during installation
- Microphone and speakers or headphones

### Installation

1. Visit the [Releases](https://github.com/ariajafari/WorkingMemoryTrainer/releases) page.
2. Download `WorkingMemoryTrainer-GUI-Setup.exe`.
3. Run the installer.
4. Select your preferred writable installation directory. The default is `%LOCALAPPDATA%\Programs\WorkingMemoryTrainer`.
5. Follow the installation wizard. Python, required libraries, and the speech recognition model are downloaded automatically. If the required Microsoft Visual C++ runtime is missing or outdated, Windows may request administrator permission to install it. A restart may be required before continuing setup.
6. Launch Working Memory Trainer from the Start menu or the optional desktop shortcut.

Installation requires approximately 2 GB of downloads.

No separate Python installation is required. After installation,
the application operates offline, including speech recognition
and PDF report generation.

### Uninstallation

Open Windows Settings > Apps, locate Working Memory Trainer,
and select Uninstall.

### Important Notes

- Version 0.1.0 is an experimental pre-release intended for testing.
- The installer uses Python 3.12.10, which lacks subsequent security fixes. See [BUILD.md](BUILD.md) for details.
- The application is not a clinical diagnostic tool.

## Run from source

Requires 64-bit Python 3.12 (tested with Python 3.12.6 and the private 3.12.10 runtime), a microphone, speakers or headphones, and the application resources. The current target platform is Windows x64. An appropriate Microsoft Visual C++ runtime may also be required.

From the project root, with Python 3.12 available as `python`:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-lock.txt
& .\.venv\Scripts\python.exe installer/download_model.py
```

The model downloader retrieves the pinned Nava-ct2 revision `f13b8604be2e0776b5015a4b8ccb3b6ea1dfa99c` into `models/Nava-ct2/`.

The GUI and PDF reports use the bundled Vazirmatn Regular and Bold fonts in `assets/fonts/`. No separate font installation is required. Internet access is required for initial dependency and model downloads, but not for normal operation after setup.

GUI:

```powershell
& .\.venv\Scripts\python.exe -m src.gui.main
```

CLI:

```powershell
& .\.venv\Scripts\python.exe -m src.cli.main
```

## Building the installer and other documentation

- [Build instructions](BUILD.md)
- [Privacy policy](PRIVACY.md)
- [Disclaimer](DISCLAIMER.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

## License

The application's original code is licensed under GPL-3.0-only. See [LICENSE](LICENSE). Third-party libraries, models and assets retain their respective licenses. Vazirmatn is licensed under the SIL Open Font License 1.1; see [OFL.txt](assets/fonts/OFL.txt).

This application is intended for working memory practice and research, not medical diagnosis or treatment. Improvements in cognitive capacity are not guaranteed.

## Contact

Developer: Aria Jafari
Email: ariajafari1994@gmail.com

For bug reports and feature requests, please use the [GitHub Issues page](https://github.com/ariajafari/WorkingMemoryTrainer/issues).
