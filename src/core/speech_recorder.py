# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

import threading
from tempfile import TemporaryDirectory
from uuid import uuid4
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd


_temporary_recordings = TemporaryDirectory(prefix="WorkingMemoryTrainer-")
RECORDINGS_FOLDER = Path(_temporary_recordings.name)

MAX_RECORDING_DURATION = 20

_stream = None
_timer = None
_audio_chunks = []
_recording_path = None
_sample_rate = None

_lock = threading.Lock()
_stop_lock = threading.Lock()


def get_microphone_settings():
    """Find a suitable microphone and supported sample rate."""

    devices = sd.query_devices()
    default_input = sd.default.device[0]

    excluded_names = (
        "stereo mix",
        "loopback",
        "what u hear",
    )

    candidates = []

    for device in devices:
        if device["max_input_channels"] < 1:
            continue

        if any(
            name in device["name"].lower()
            for name in excluded_names
        ):
            continue

        candidates.append(device)

    if not candidates:
        raise RuntimeError(
            "No suitable microphone was found."
        )

    candidates.sort(
        key=lambda device: device["index"] != default_input
    )

    for device in candidates:
        device_id = device["index"]

        rates = list(dict.fromkeys([
            int(device["default_samplerate"]),
            48000,
            44100,
            32000,
            22050,
            16000,
        ]))

        for rate in rates:
            try:
                sd.check_input_settings(
                    device=device_id,
                    channels=1,
                    dtype="int16",
                    samplerate=rate,
                )

                return device_id, rate

            except sd.PortAudioError:
                continue

    raise RuntimeError(
        "No compatible microphone and sample rate were found."
    )


def _audio_callback(indata, frames, time_info, status):
    """Collect incoming audio."""

    if status:
        print(f"Audio recording status: {status}")

    with _lock:
        _audio_chunks.append(indata.copy())


def start_recording(
    filename=None,
    auto_stop=True,
):
    """
    Start background recording.

    auto_stop=True:
        Automatically stop after 20 seconds.

    auto_stop=False:
        Let the calling application control stopping.
    """

    global _stream, _timer, _audio_chunks
    global _recording_path, _sample_rate

    with _stop_lock:

        with _lock:

            if _stream is not None:
                raise RuntimeError(
                    "Recording is already in progress."
                )

            device_id, sample_rate = (
                get_microphone_settings()
            )

            _audio_chunks = []
            _sample_rate = sample_rate

            # Use a unique temporary filename for each recording.
            name = Path(filename).name if filename else "recording.wav"
            _recording_path = RECORDINGS_FOLDER / f"{uuid4().hex}_{name}"

            stream = sd.InputStream(
                device=device_id,
                samplerate=sample_rate,
                channels=1,
                dtype="int16",
                callback=_audio_callback,
            )

            _stream = stream

        try:
            stream.start()

        except BaseException:
            try:
                stream.close()
            finally:
                with _lock:
                    _stream = None
                    _audio_chunks.clear()
            raise

        if auto_stop:

            timer = threading.Timer(
                MAX_RECORDING_DURATION,
                _auto_stop_recording,
            )

            timer.daemon = True

            with _lock:
                _timer = timer

            timer.start()


def _auto_stop_recording():
    """Automatically stop recording without an unhandled exception."""

    try:
        stop_recording()

    except RuntimeError:
        # Recording may already have been stopped manually.
        pass

    except Exception as error:
        print(f"Automatic recording stop failed: {error}")


def stop_recording():
    """
    Stop recording, save the WAV file,
    and return its path.
    """

    global _stream, _timer, _audio_chunks
    global _recording_path, _sample_rate

    with _stop_lock:

        with _lock:

            if _stream is None:
                raise RuntimeError(
                    "No recording is in progress."
                )

            stream = _stream
            timer = _timer

            recording_path = _recording_path
            sample_rate = _sample_rate

            _stream = None
            _timer = None

        if timer is not None:
            timer.cancel()

        try:
            stream.stop()

        finally:
            stream.close()

        with _lock:
            audio_chunks = _audio_chunks.copy()
            _audio_chunks.clear()

        if not audio_chunks:
            raise RuntimeError(
                "No audio was received from the microphone."
            )

        audio = np.concatenate(
            audio_chunks,
            axis=0,
        )

        try:
            with wave.open(
                str(recording_path),
                "wb",
            ) as wav_file:

                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)

                wav_file.writeframes(
                    audio.tobytes()
                )
        except BaseException:
            recording_path.unlink(missing_ok=True)
            raise

        return recording_path
