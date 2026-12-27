# Privacy

Working Memory Trainer processes session data locally on the user's device.

- **Data:** The application uses the participant name, voice responses, recognized words, and session scores to conduct exercises and prepare reports.
- **Audio:** Microphone recordings are stored temporarily and deleted after each transcription attempt, including failed attempts. Unexpected shutdowns or file deletion errors may leave temporary files behind.
- **Offline processing:** Speech recognition runs locally using Nava-ct2. The application does not intentionally transmit recordings or results to external services or collect analytics. Normal application operation does not require internet access.
- **Installation:** Initial installation requires internet access to obtain Python, required runtimes, dependencies, and the speech recognition model from their respective upstream providers, including NuGet.org (the Python runtime), Microsoft (the Visual C++ runtime, if needed), PyPI (Python libraries), and Hugging Face (the speech recognition model). These providers may receive standard connection information, such as IP addresses and download requests, under their own privacy policies. The installer does not need participant information, recordings, or session results.
- **Reports:** Session data is held in memory during use. PDF reports are saved only when requested, at a location selected by the user. Saved reports may contain personal information and remain until the user deletes them.

Users and institutions are responsible for obtaining appropriate participant consent and protecting any saved reports, including when sharing them or saving them to cloud-synced folders.

## Contact

For questions or concerns regarding privacy and data handling, please contact ariajafari1994@gmail.com.
