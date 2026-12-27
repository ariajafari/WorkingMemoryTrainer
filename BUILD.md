# Building the Windows GUI Installer

## Build Requirements

- Windows x64
- [Inno Setup 6.7.3](https://github.com/jrsoftware/issrc/releases/tag/is-6_7_3) (the version used for this build)
- Complete WorkingMemoryTrainer source code and assets, including `assets/img/working_brain.ico`, `installer/WorkingMemoryTrainerGUI.iss`, and `installer/download_model.py`

Use the source revision corresponding to the release you want to build. Follow the applicable [Inno Setup license](https://github.com/jrsoftware/issrc/blob/is-6_7_3/license.txt) and compiler edition terms.

## Runtime

- Python 3.12.10 (x64, official NuGet package): https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg
- The 38 pinned packages in `requirements-lock.txt` target Windows x64 with Python 3.12.
- Microsoft Visual C++ Redistributable x64: https://aka.ms/vc14/vc_redist.x64.exe (downloaded only if the required runtime is not detected).
- Nimruz/Nava-ct2 speech recognition model
- Model revision: f13b8604be2e0776b5015a4b8ccb3b6ea1dfa99c

## SHA-256 Checksums

The following expected SHA-256 values are passed to the compiler and used by the installer to verify downloads. They were obtained from the previously tested runtime archive and local model file.

Python runtime archive:

0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8

Nava model.bin:

ced47a50241dbec7eef02464aa9a3acb525d197d95f2961bc22974f9f2ba93f9

## Compilation

Run from the project root using PowerShell:

```powershell
$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"

& $iscc "/DPythonSHA256=0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8" `
    "/DModelSHA256=ced47a50241dbec7eef02464aa9a3acb525d197d95f2961bc22974f9f2ba93f9" `
    "installer\WorkingMemoryTrainerGUI.iss"
```

If Inno Setup is installed elsewhere, adjust the compiler path. The dependency and model downloads are performed at installation time, so a local Python runtime archive or model copy is not required to compile using the checksums above.

## Output

`release/WorkingMemoryTrainer-GUI-Setup.exe`

## Distribution

The installer contains the application source code, assets, documentation, setup scripts and Inno Setup engine. Python, the Microsoft runtime if needed, Python libraries and the speech recognition model are downloaded during installation. The setup engine is subject to its own license; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The initial release is version 0.1.0. Build the installer again after changing any files it embeds. Publish the executable together with the matching Git source revision and its build instructions.

## Known Limitations

- Internet access is required during installation.
- Python 3.12.10 lacks subsequent security fixes.
- The initial release is experimental.
- Clean-system compatibility testing remains outstanding, including the Microsoft runtime installation branch.
- The build instructions reproduce the compilation inputs, not a guaranteed byte-identical executable.
