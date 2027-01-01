"""Governed constants for the BehavesWell Voice Evidence App (formerly HTBW Voice Evidence)."""

from __future__ import annotations

from typing import Final

APP_VERSION: Final = "0.7.0"
CONTRACT_VERSION: Final = "1.0"

DEFAULT_PORT: Final = 8099
DEFAULT_DATA_DIR: Final = "/data"
# Mounted by `map: share`; Share-usage network storage appears below it (DL-151).
DEFAULT_SHARE_DIR: Final = "/share"
SUPERVISOR_URL: Final = "http://supervisor"

# Discovery domain of the HTBW Home Assistant integration.
DISCOVERY_SERVICE: Final = "htbw"

# Governed enrollment workflow cardinality (not a quality threshold).
ENROLLMENT_RECORDING_COUNT: Final = 10
# Contract A capability: this App accepts Contract B (POST /v1/enrollments).
CAPABILITY_ENROLLMENT: Final = "enrollment"
# ... and saves phrases one at a time, so an enrollment can be finished later (DL-264).
CAPABILITY_ENROLLMENT_RESUME: Final = "enrollment_resume"
# ... and answers Contract C. Reported only once Match Levels are calibrated for the encoder.
CAPABILITY_COMPARISON: Final = "comparison"
# ... and scores commands a known Person reads, for the household accuracy test (DL-270).
CAPABILITY_ACCURACY_TEST: Final = "accuracy_test"
# ... and says how each command matched, and can keep them in the Voiceprint (DL-292).
CAPABILITY_TRAINING: Final = "voiceprint_training"
# ... and adds a request it just compared to the Voiceprint of whoever asked (DL-269).
CAPABILITY_LEARNING: Final = "continued_learning"
# A Voiceprint holds its enrollment phrases and at most this many in all (DL-269).
VOICEPRINT_MAX_ELEMENTS: Final = 40
# How many commands BehavesWell Core has each Person read at each distance.
ACCURACY_COMMAND_COUNT: Final = 20
# An unfinished enrollment and everything it saved is deleted after this many days (DL-264).
DRAFT_MAX_AGE_DAYS: Final = 30
# Ten recordings of at most 20 s of 16 kHz 16-bit mono PCM, as base64 JSON, fit in this.
ENROLLMENT_MAX_REQUEST_BYTES: Final = 16 * 1024 * 1024

# Audio contract: signed 16-bit little-endian PCM, 16 kHz, mono.
AUDIO_CONTRACT_VERSION: Final = "pcm_s16le_16000hz_mono.v1"
AUDIO_SAMPLE_RATE_HZ: Final = 16000
AUDIO_SAMPLE_WIDTH_BYTES: Final = 2
AUDIO_CHANNELS: Final = 1

# Initial governed encoder: WeSpeaker ECAPA-TDNN512-LM (ONNX), pinned by revision and digest.
MODEL_ID: Final = "Wespeaker/wespeaker-ecapa-tdnn512-LM"
MODEL_FILENAME: Final = "voxceleb_ECAPA512_LM.onnx"
MODEL_REVISION: Final = "a2f3dcb1c8702caccc7a55ceb57f5e8d1842112b"
MODEL_SHA256: Final = "d71b85d9b48058ef68004f04f1b78acebefb9dfcf542e19b976a12a5ad1f10b0"
MODEL_SIZE_BYTES: Final = 24861931
MODEL_URL: Final = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/{MODEL_FILENAME}"
# Hard cap for the download, comfortably above the pinned size.
MODEL_MAX_DOWNLOAD_BYTES: Final = 64 * 1024 * 1024
MODEL_LICENSE: Final = "CC-BY-4.0"

ENCODER_FAMILY: Final = "wespeaker_ecapa_tdnn512_lm"
ENCODER_VERSION: Final = f"voxceleb_ECAPA512_LM@{MODEL_REVISION[:12]}"
EMBEDDING_DIM: Final = 192

# Bounded timeouts (seconds) for every outbound call.
SUPERVISOR_TIMEOUT_S: Final = 10.0
MODEL_DOWNLOAD_TIMEOUT_S: Final = 300.0
MODEL_DOWNLOAD_CONNECT_TIMEOUT_S: Final = 15.0
MODEL_DOWNLOAD_READ_TIMEOUT_S: Final = 60.0
OPTIONS_POLL_INTERVAL_S: Final = 30.0
# Re-discovery of the Voice Identity branch (provisioned/removed by HTBW at any time).
EXTERNAL_STORAGE_REFRESH_INTERVAL_S: Final = 30.0

# Contract A reason codes.
REASON_STORAGE_UNAVAILABLE: Final = "storage_unavailable"
REASON_MODEL_MISSING: Final = "model_missing"
REASON_MODEL_DOWNLOADING: Final = "model_downloading"
REASON_MODEL_DOWNLOAD_FAILED: Final = "model_download_failed"
REASON_MODEL_DIGEST_MISMATCH: Final = "model_digest_mismatch"
REASON_ENCODER_LOAD_FAILED: Final = "encoder_load_failed"
REASON_ENCODER_CONTRACT_MISMATCH: Final = "encoder_contract_mismatch"
REASON_STARTING: Final = "starting"
# Contract B enrollment_failed categories (identity-contract.md, Contract B).
REASON_APP_UNAVAILABLE: Final = "app_unavailable"
REASON_VOICEPRINT_EXISTS: Final = "voiceprint_exists"
REASON_ENROLLMENT_ENCODER_FAILED: Final = "encoder_failed"
REASON_ENROLLMENT_STORAGE_ERROR: Final = "storage_error"
# Voice data was deleted for the household and Voice Identity not turned on again since.
REASON_VOICE_DATA_DELETED: Final = "voice_data_deleted"
# Contract C technical outcomes and their reasons (identity-contract.md, Contract C).
OUTCOME_UNAVAILABLE: Final = "unavailable"
OUTCOME_INCOMPATIBLE: Final = "incompatible"
OUTCOME_COMPARISON_FAILED: Final = "comparison_failed"
OUTCOME_NO_USABLE_OBSERVATION: Final = "no_usable_observation"
REASON_NO_CURRENT_VOICEPRINT: Final = "no_current_voiceprint"
REASON_VOICEPRINTS_INCOMPATIBLE: Final = "voiceprints_incompatible"
REASON_UNSUPPORTED_SAMPLE: Final = "unsupported_audio"
MAX_REQUEST_ID_LENGTH: Final = 128
MAX_LANGUAGE_LENGTH: Final = 35
REASON_NOTHING_TO_KEEP: Final = "nothing_to_keep"
REASON_NOT_HEARD: Final = "not_heard"
REASON_NOT_CLEAR: Final = "not_clear"
# Voice Identity branch in HTBW Connected Storage (DL-151 Decision 7, #212).
REASON_EXTERNAL_STORAGE_NOT_PROVISIONED: Final = "external_storage_not_provisioned"
REASON_EXTERNAL_STORAGE_AMBIGUOUS: Final = "external_storage_ambiguous"
REASON_EXTERNAL_STORAGE_UNAVAILABLE: Final = "external_storage_unavailable"
