"""Pipeline IndoBERT milik Chris. Semua file model berasal dari komputer pengguna."""
import json
import math
import os
import re
import threading
from collections.abc import Mapping
from pathlib import Path

def read_json(path):
    return path.read_text(encoding="utf-8-sig")

def clean_text(text):
    # Sama dengan train-transformer.ipynb, tanpa stemming Sastrawi.
    text = re.sub(r"<[^>]+>", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()

def display_answer(text):
    # Jangan mengarang alamat atau menawarkan eskalasi yang belum terintegrasi.
    text = text.replace("Aku juga bisa meneruskan percakapan ini ke petugas jika tersedia.", "").strip()
    if "[" not in text:
        return text
    text = re.sub(r":\s*\[KONTAK_[A-Z_]+\]", "", text)
    text = text.replace("pada jam layanan [JAM_LAYANAN]", "pada jam layanan kampus")
    text = text.replace("[BATAS_WAKTU_VERIFIKASI]", "batas waktu verifikasi")
    text = text.replace("[ESTIMASI_PROSES]", "yang tertera di tiket")
    text = text.replace("[PROSEDUR_BANDING_NILAI]", "prosedur banding nilai kampus")
    text = text.replace("[FORMULIR_REFUND]", "formulir pengembalian dana kampus")
    text = re.sub(r"\[KONTAK_[A-Z_]+\]", "kanal resmi kampus", text)
    text = re.sub(r"\[LINK_[A-Z_]+\]", "portal resmi kampus", text)
    return re.sub(r"\[[A-Z_0-9]+\]", "layanan resmi kampus", text)

def load_metadata(root):
    folder = root / "Models" / "indobert_intent_model"
    kb_path = root / "Datasets" / "binus_cs_responses.json"
    paths = [kb_path] + [folder / name for name in (
        "model.safetensors", "config.json", "tokenizer.json", "tokenizer_config.json",
        "label_mapping.json")]
    for path in paths:
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(f"File hilang atau kosong: {path}")
    kb = json.loads(read_json(kb_path))
    labels = json.loads(read_json(folder / "label_mapping.json"))
    if (len(kb) != 21 or set(labels) != set(kb) or set(labels.values()) != set(range(21))
            or "di_luar_topik" not in kb):
        raise ValueError("Label IndoBERT tidak cocok dengan 21 intent Knowledge Base.")
    for key, item in kb.items():
        for field in ("kategori", "respons"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"Knowledge Base tidak lengkap: {key} / {field}")
    return folder, kb, labels

class ChatEngine:
    def __init__(self, root: Path):
        folder, self.kb, labels = load_metadata(root)
        self.threshold = float(os.getenv("INDOBERT_THRESHOLD", "0.50"))
        if not 0 <= self.threshold <= 1:
            raise ValueError("INDOBERT_THRESHOLD harus antara 0 dan 1.")
        self.ids = {idx: label for label, idx in labels.items()}
        self.lock = threading.Lock()
        os.environ["HF_HUB_OFFLINE"] = "1"
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(str(folder), local_files_only=True)
        self.model, info = AutoModelForSequenceClassification.from_pretrained(
            str(folder), use_safetensors=True, local_files_only=True, output_loading_info=True)
        for key in ("missing_keys", "mismatched_keys", "error_msgs"):
            issues = info.get(key) if isinstance(info, Mapping) else getattr(info, key, None)
            if issues:
                raise ValueError(f"Periksa bobot IndoBERT. {key}: {issues}")
        config = self.model.config
        if (config.num_labels != 21 or self.model.classifier.out_features != 21
                or config.label2id != labels
                or {int(i): k for i, k in config.id2label.items()} != self.ids):
            raise ValueError("Konfigurasi dan pemetaan label IndoBERT berbeda.")
        self.model.to("cpu")
        self.model.eval()
        # Satu uji nyata sebelum server menyatakan siap. Tidak menguji akurasi.
        self.predict("halo")

    def predict(self, cleaned):
        torch = self.torch
        with self.lock, torch.inference_mode():
            inputs = self.tokenizer(cleaned, return_tensors="pt", truncation=True, max_length=128)
            logits = self.model(**inputs).logits
            if tuple(logits.shape) != (1, 21):
                raise RuntimeError(f"Ukuran logits tidak valid: {tuple(logits.shape)}")
            probs = torch.softmax(logits, dim=-1)[0]
            if not torch.isfinite(probs).all().item() or not math.isclose(probs.sum().item(), 1, abs_tol=1e-5):
                raise RuntimeError("Probabilitas tidak valid.")
            idx = int(probs.argmax().item())
            return self.ids[idx], float(probs[idx].item())

    def answer(self, cleaned):
        intent, confidence = self.predict(cleaned)
        entry = self.kb[intent]
        reason = None
        if confidence < self.threshold:
            reason = "low_confidence"
            answer = ("Aku belum yakin dengan maksud pertanyaanmu. Bisa sebutkan layanan "
                      "yang kamu butuhkan, misalnya jadwal, KRS, atau pembayaran?")
        else:
            reason = "out_of_scope" if intent == "di_luar_topik" else None
            answer = display_answer(entry["respons"])
        return {"model": "transformer", "intent": intent, "kategori": entry["kategori"],
                "confidence": confidence, "respons": answer, "fallback": bool(reason),
                "reason": reason, "threshold": self.threshold}
