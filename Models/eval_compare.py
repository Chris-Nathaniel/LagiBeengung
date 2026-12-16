from __future__ import annotations

import json
import pickle
import re
import sys
import time
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import tensorflow as tf
import torch
from nltk.tokenize import ToktokTokenizer
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from transformers import AutoModelForSequenceClassification, AutoTokenizer


# ============================================================
# 1. PROJECT PATHS AND PREPROCESSING HELPERS
# ============================================================
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "Models"
ARTIFACT_DIR = MODELS_DIR / "artifacts"
DATASET_PATH = PROJECT_ROOT / "Datasets" / "binus_cs_dataset.csv"

# Latest MLP from Member 1: TF-IDF word + char features.
MLP_MODEL_PATH = ARTIFACT_DIR / "mlp_intent_tuned.keras"
MLP_PREPROCESSING_PATH = ARTIFACT_DIR / "mlp_preprocessing.json"

# LSTM SD02 artifacts.
LSTM_MODEL_PATH = ARTIFACT_DIR / "lstm_intent_sd02.keras"
LSTM_PREPROCESSING_PATH = ARTIFACT_DIR / "text_preprocessing.pkl"

# Fine-tuned IndoBERT artifacts.
INDOBERT_DIR = MODELS_DIR / "indobert_intent_model"

BATCH_SIZE = 32
MAX_BERT_LENGTH = 128

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from helper import clean_text, stem_text  # noqa: E402

TOKENIZER = ToktokTokenizer()


def preprocess_embedding_text(text: object) -> str:
    """Preprocessing shared by the MLP TF-IDF and LSTM pipelines."""
    cleaned = clean_text(str(text))
    stemmed = stem_text(cleaned)
    return " ".join(TOKENIZER.tokenize(stemmed))


# ============================================================
# 2. RECONSTRUCT MLP WORD + CHAR TF-IDF FEATURES FROM JSON
#    This mirrors Member 1's transform_tfidf_from_json() function.
# ============================================================
_WORD_RE = re.compile(r"(?u)\b\w\w+\b")
_WS_RE = re.compile(r"\s\s+")


def transform_tfidf_from_json(
    texts: list[str], metadata: dict
) -> np.ndarray:
    word_cfg = metadata["word_tfidf"]
    char_cfg = metadata["char_tfidf"]

    word_vocab = word_cfg["vocabulary"]
    word_idf = np.asarray(word_cfg["idf"], dtype=np.float32)
    char_vocab = char_cfg["vocabulary"]
    char_idf = np.asarray(char_cfg["idf"], dtype=np.float32)

    if len(word_vocab) != len(word_idf):
        raise ValueError("Word TF-IDF vocabulary and IDF lengths do not match.")
    if len(char_vocab) != len(char_idf):
        raise ValueError("Character TF-IDF vocabulary and IDF lengths do not match.")

    # Confirm the vocabulary indices are a contiguous [0, n_features) range.
    if set(word_vocab.values()) != set(range(len(word_vocab))):
        raise ValueError("Word TF-IDF vocabulary indices are not contiguous.")
    if set(char_vocab.values()) != set(range(len(char_vocab))):
        raise ValueError("Character TF-IDF vocabulary indices are not contiguous.")

    x_word = np.zeros((len(texts), len(word_vocab)), dtype=np.float32)
    x_char = np.zeros((len(texts), len(char_vocab)), dtype=np.float32)

    word_min_n, word_max_n = word_cfg["ngram_range"]
    char_min_n, char_max_n = char_cfg["ngram_range"]

    for row_idx, raw_text in enumerate(texts):
        doc = str(raw_text).lower()

        # Word n-grams, e.g. (1, 2).
        tokens = _WORD_RE.findall(doc)
        word_counts: dict[int, int] = {}
        for n in range(word_min_n, word_max_n + 1):
            for i in range(len(tokens) - n + 1):
                ngram = " ".join(tokens[i : i + n])
                feature_idx = word_vocab.get(ngram)
                if feature_idx is not None:
                    word_counts[feature_idx] = word_counts.get(feature_idx, 0) + 1

        for feature_idx, count in word_counts.items():
            tf_value = (
                1.0 + np.log(count)
                if word_cfg["sublinear_tf"]
                else float(count)
            )
            x_word[row_idx, feature_idx] = tf_value * word_idf[feature_idx]

        word_norm = np.linalg.norm(x_word[row_idx])
        if word_norm > 0:
            x_word[row_idx] /= word_norm

        # Character n-grams with analyzer="char_wb".
        normalized_doc = _WS_RE.sub(" ", doc)
        char_counts: dict[int, int] = {}
        for word in normalized_doc.split():
            padded_word = f" {word} "
            padded_length = len(padded_word)
            upper_n = min(char_max_n + 1, padded_length + 1)
            for n in range(char_min_n, upper_n):
                for i in range(padded_length - n + 1):
                    ngram = padded_word[i : i + n]
                    feature_idx = char_vocab.get(ngram)
                    if feature_idx is not None:
                        char_counts[feature_idx] = char_counts.get(feature_idx, 0) + 1

        for feature_idx, count in char_counts.items():
            tf_value = (
                1.0 + np.log(count)
                if char_cfg["sublinear_tf"]
                else float(count)
            )
            x_char[row_idx, feature_idx] = tf_value * char_idf[feature_idx]

        char_norm = np.linalg.norm(x_char[row_idx])
        if char_norm > 0:
            x_char[row_idx] /= char_norm

    return np.hstack([x_word, x_char]).astype(np.float32, copy=False)


# ============================================================
# 3. LOAD AND VALIDATE DATASET + ARTIFACTS
# ============================================================
required_paths = [
    DATASET_PATH,
    MLP_MODEL_PATH,
    MLP_PREPROCESSING_PATH,
    LSTM_MODEL_PATH,
    LSTM_PREPROCESSING_PATH,
    INDOBERT_DIR / "config.json",
    INDOBERT_DIR / "tokenizer_config.json",
]
missing_paths = [str(path) for path in required_paths if not path.exists()]
if missing_paths:
    raise FileNotFoundError(
        "Required project files are missing:\n" + "\n".join(missing_paths)
    )

print("Loading validation dataset...")
df = pd.read_csv(DATASET_PATH)
if not {"text", "intent", "split"}.issubset(df.columns):
    raise ValueError("Dataset must contain columns: text, intent, split.")

val_df = df.loc[df["split"].astype(str) == "val"].copy().reset_index(drop=True)
if val_df.empty:
    raise ValueError("Validation split is empty.")

raw_texts = val_df["text"].astype(str).tolist()
y_true = val_df["intent"].astype(str).to_numpy()
print("Validation samples:", len(val_df))

with open(MLP_PREPROCESSING_PATH, "r", encoding="utf-8") as file:
    mlp_metadata = json.load(file)

mlp_classes = list(mlp_metadata["classes"])
expected_mapping = {label: index for index, label in enumerate(mlp_classes)}
if mlp_metadata.get("label_mapping") != expected_mapping:
    raise ValueError("MLP JSON label_mapping does not match its classes list.")
if mlp_metadata.get("model_type") != "tfidf_word_char_mlp":
    raise ValueError(
        f"Unexpected MLP model_type: {mlp_metadata.get('model_type')!r}"
    )

# The class names in the MLP JSON define the shared evaluation order.
class_names = mlp_classes
unknown_labels = sorted(set(y_true) - set(class_names))
if unknown_labels:
    raise ValueError(f"Validation labels missing from model classes: {unknown_labels}")

print("Loading latest MLP...")
mlp_model = tf.keras.models.load_model(MLP_MODEL_PATH, compile=False)
mlp_input_width = int(mlp_model.input_shape[-1])
expected_mlp_width = (
    len(mlp_metadata["word_tfidf"]["vocabulary"])
    + len(mlp_metadata["char_tfidf"]["vocabulary"])
)
if mlp_input_width != expected_mlp_width:
    raise ValueError(
        f"MLP input width mismatch: model expects {mlp_input_width}, "
        f"JSON creates {expected_mlp_width} features."
    )
if int(mlp_model.output_shape[-1]) != len(class_names):
    raise ValueError("MLP output class count does not match JSON classes.")

print("Loading LSTM SD02...")
lstm_model = tf.keras.models.load_model(LSTM_MODEL_PATH, compile=False)
with open(LSTM_PREPROCESSING_PATH, "rb") as file:
    lstm_preprocessing = pickle.load(file)

if not isinstance(lstm_preprocessing, dict):
    raise TypeError("LSTM preprocessing artifact must be a dictionary.")
if not {"vectorizer", "label_encoder"}.issubset(lstm_preprocessing):
    raise ValueError("LSTM preprocessing must contain vectorizer and label_encoder.")

lstm_vectorizer = lstm_preprocessing["vectorizer"]
lstm_label_encoder = lstm_preprocessing["label_encoder"]
lstm_classes = lstm_label_encoder.classes_.astype(str).tolist()
if lstm_classes != class_names:
    raise ValueError(
        "LSTM class order does not match latest MLP class order.\n"
        f"MLP:  {class_names}\nLSTM: {lstm_classes}"
    )
if int(lstm_model.output_shape[-1]) != len(class_names):
    raise ValueError("LSTM output class count does not match label encoder.")

print("Loading IndoBERT...")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
bert_tokenizer = AutoTokenizer.from_pretrained(INDOBERT_DIR)
bert_model = AutoModelForSequenceClassification.from_pretrained(INDOBERT_DIR)
bert_model.to(device)
bert_model.eval()

bert_id2label_raw = bert_model.config.id2label
bert_id2label = {
    int(key): value for key, value in bert_id2label_raw.items()
}
bert_classes = [bert_id2label.get(i) for i in range(len(class_names))]
if bert_classes != class_names:
    raise ValueError(
        "IndoBERT label order does not match latest MLP class order.\n"
        f"MLP:      {class_names}\nIndoBERT: {bert_classes}"
    )
if int(bert_model.config.num_labels) != len(class_names):
    raise ValueError("IndoBERT output class count does not match label order.")

print("All three models and their preprocessing artifacts loaded successfully.")
print("Shared intent classes:", len(class_names))
print("IndoBERT device:", device)
print("MLP recommended threshold (not applied to argmax metrics):", mlp_metadata.get("recommended_threshold"))


# ============================================================
# 4. MODEL-SPECIFIC END-TO-END INFERENCE FUNCTIONS
#    Latency includes each model's own preprocessing + inference.
# ============================================================
def infer_mlp(texts: list[str]) -> tuple[np.ndarray, np.ndarray]:
    processed = [preprocess_embedding_text(text) for text in texts]
    features = transform_tfidf_from_json(processed, mlp_metadata)
    probabilities = mlp_model.predict(
        features, batch_size=BATCH_SIZE, verbose=0
    )
    predicted_ids = np.argmax(probabilities, axis=1)
    confidence = np.max(probabilities, axis=1)
    return np.asarray(class_names, dtype=object)[predicted_ids], confidence


def infer_lstm(texts: list[str]) -> tuple[np.ndarray, np.ndarray]:
    processed = [preprocess_embedding_text(text) for text in texts]
    encoded = lstm_vectorizer(tf.constant(processed))
    probabilities = lstm_model.predict(
        encoded, batch_size=BATCH_SIZE, verbose=0
    )
    predicted_ids = np.argmax(probabilities, axis=1)
    confidence = np.max(probabilities, axis=1)
    predictions = lstm_label_encoder.inverse_transform(predicted_ids)
    return predictions.astype(str), confidence


def infer_indobert(texts: list[str]) -> tuple[np.ndarray, np.ndarray]:
    predictions: list[str] = []
    confidences: list[float] = []
    cleaned_texts = [clean_text(str(text)) for text in texts]

    with torch.inference_mode():
        for start in range(0, len(cleaned_texts), BATCH_SIZE):
            batch_texts = cleaned_texts[start : start + BATCH_SIZE]
            encoded = bert_tokenizer(
                batch_texts,
                padding=True,
                truncation=True,
                max_length=MAX_BERT_LENGTH,
                return_tensors="pt",
            ).to(device)
            logits = bert_model(**encoded).logits
            probabilities = torch.softmax(logits, dim=-1)
            batch_confidence, batch_ids = torch.max(probabilities, dim=-1)

            ids = batch_ids.cpu().tolist()
            confs = batch_confidence.cpu().tolist()
            predictions.extend(bert_id2label[int(idx)] for idx in ids)
            confidences.extend(float(value) for value in confs)

    return np.asarray(predictions, dtype=object), np.asarray(confidences, dtype=float)


def timed_inference(
    model_name: str,
    inference_fn: Callable[[list[str]], tuple[np.ndarray, np.ndarray]],
    texts: list[str],
) -> tuple[np.ndarray, np.ndarray, float]:
    # Warm-up is excluded from the measured time.
    warmup_texts = texts[: min(2, len(texts))]
    inference_fn(warmup_texts)

    start = time.perf_counter()
    predictions, confidences = inference_fn(texts)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    latency_ms_per_sample = elapsed_ms / len(texts)

    if len(predictions) != len(texts) or len(confidences) != len(texts):
        raise RuntimeError(f"{model_name} returned an unexpected prediction count.")
    unknown_predictions = sorted(set(predictions.astype(str)) - set(class_names))
    if unknown_predictions:
        raise ValueError(f"{model_name} returned unknown labels: {unknown_predictions}")

    print(
        f"{model_name} inference complete: "
        f"{latency_ms_per_sample:.4f} ms/sample (preprocessing + inference)."
    )
    return predictions, confidences, latency_ms_per_sample


# ============================================================
# 5. RUN INFERENCE ON THE SAME VALIDATION SAMPLES
# ============================================================
model_outputs: list[tuple[str, np.ndarray, np.ndarray, float]] = []

for name, function in [
    ("MLP", infer_mlp),
    ("LSTM", infer_lstm),
    ("IndoBERT", infer_indobert),
]:
    pred, conf, latency = timed_inference(name, function, raw_texts)
    model_outputs.append((name, pred, conf, latency))


# ============================================================
# 6. METRICS
# ============================================================
def evaluate_subset(
    model_name: str,
    y_actual: np.ndarray,
    y_predicted: np.ndarray,
    subset_name: str,
    latency_ms: float | None = None,
) -> dict:
    macro_precision, macro_recall, macro_f1, _ = precision_recall_fscore_support(
        y_actual,
        y_predicted,
        labels=class_names,
        average="macro",
        zero_division=0,
    )
    _, _, weighted_f1, _ = precision_recall_fscore_support(
        y_actual,
        y_predicted,
        labels=class_names,
        average="weighted",
        zero_division=0,
    )

    result = {
        "Model": model_name,
        "Subset": subset_name,
        "Samples": len(y_actual),
        "Accuracy": accuracy_score(y_actual, y_predicted),
        "Macro Precision": macro_precision,
        "Macro Recall": macro_recall,
        "Macro F1": macro_f1,
        "Weighted F1": weighted_f1,
    }
    if latency_ms is not None:
        result["Latency (ms/sample) - E2E"] = latency_ms
    return result


# ============================================================
# 7. OVERALL AND SOURCE-BASED COMPARISON
# ============================================================
overall_results: list[dict] = []
source_results: list[dict] = []

for model_name, predictions, _confidences, latency_ms in model_outputs:
    overall_results.append(
        evaluate_subset(
            model_name,
            y_true,
            predictions,
            subset_name="OVERALL",
            latency_ms=latency_ms,
        )
    )

    if "sumber" in val_df.columns:
        source_values = val_df["sumber"].fillna("unknown").astype(str)
        for source_name in sorted(source_values.unique()):
            mask = (source_values == source_name).to_numpy()
            source_results.append(
                evaluate_subset(
                    model_name,
                    y_true[mask],
                    predictions[mask],
                    subset_name=source_name,
                )
            )

comparison_df = pd.DataFrame(overall_results)
source_df = pd.DataFrame(source_results)

print("\n===== MODEL COMPARISON: VALIDATION SET =====")
print(comparison_df.round(4).to_string(index=False))

if not source_df.empty:
    print("\n===== MODEL COMPARISON BY SOURCE =====")
    print(source_df.round(4).to_string(index=False))
else:
    print("\n[INFO] Column 'sumber' not found; source-based comparison skipped.")


# ============================================================
# 8. SAVE REPORTS AND CONFUSION MATRICES
# ============================================================
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
comparison_path = ARTIFACT_DIR / "model_comparison_validation.csv"
comparison_df.to_csv(comparison_path, index=False)

if not source_df.empty:
    source_path = ARTIFACT_DIR / "model_comparison_by_source_validation.csv"
    source_df.to_csv(source_path, index=False)

for model_name, predictions, _confidences, _latency in model_outputs:
    tag = model_name.lower()

    report = classification_report(
        y_true,
        predictions,
        labels=class_names,
        output_dict=True,
        zero_division=0,
    )
    pd.DataFrame(report).transpose().to_csv(
        ARTIFACT_DIR / f"classification_report_{tag}_validation.csv"
    )

    matrix = confusion_matrix(y_true, predictions, labels=class_names)
    pd.DataFrame(matrix, index=class_names, columns=class_names).to_csv(
        ARTIFACT_DIR / f"confusion_matrix_{tag}_validation.csv"
    )

print("\nEvaluation completed successfully.")
print("Validation samples:", len(val_df))
print("Saved comparison:", comparison_path)
if not source_df.empty:
    print("Saved source comparison:", source_path)
print("Saved reports and confusion matrices to:", ARTIFACT_DIR)
print(
    "Latency definition: end-to-end per-sample average, including each model's "
    "own preprocessing and inference; warm-up excluded, batch size =", BATCH_SIZE
)
