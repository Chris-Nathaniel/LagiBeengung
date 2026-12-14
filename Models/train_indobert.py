import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report, f1_score
from torch.utils.data import DataLoader, Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "Datasets/binus_cs_dataset.csv"
MODEL_DIR = Path(__file__).resolve().parent / "indobert_intent_model"
MODEL_NAME = "indobenchmark/indobert-base-p1"
MAX_LENGTH = 128
BATCH_SIZE = 8
EPOCHS = 3
LEARNING_RATE = 2e-5


def clean_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class IntentDataset(Dataset):
    def __init__(self, texts, labels, tokenizer):
        self.encodings = tokenizer(
            texts,
            truncation=True,
            max_length=MAX_LENGTH,
        )
        self.labels = labels

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        item = {
            key: torch.tensor(value[index])
            for key, value in self.encodings.items()
        }
        item["labels"] = torch.tensor(self.labels[index], dtype=torch.long)
        return item


def predict_loader(model, loader, device):
    model.eval()
    predictions = []
    targets = []

    with torch.inference_mode():
        for batch in loader:
            labels = batch.pop("labels")
            batch = {key: value.to(device) for key, value in batch.items()}
            logits = model(**batch).logits
            predictions.extend(logits.argmax(dim=1).cpu().tolist())
            targets.extend(labels.tolist())

    return np.asarray(targets), np.asarray(predictions)


def main():
    torch.manual_seed(42)
    np.random.seed(42)

    df = pd.read_csv(DATA_PATH)
    required_splits = {"train", "val", "test"}
    actual_splits = set(df["split"].unique())
    if not required_splits.issubset(actual_splits):
        raise ValueError(
            f"Dataset must contain {sorted(required_splits)} splits; "
            f"found {sorted(actual_splits)}."
        )

    df["text_clean"] = df["text"].astype(str).map(clean_text)
    train_df = df[df["split"] == "train"].copy()
    val_df = df[df["split"] == "val"].copy()
    test_df = df[df["split"] == "test"].copy()

    label_names = sorted(train_df["intent"].unique())
    label2id = {label: index for index, label in enumerate(label_names)}
    unknown_labels = set(df["intent"].unique()) - set(label2id)
    if unknown_labels:
        raise ValueError(f"Labels not present in the training split: {unknown_labels}")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(label_names),
        id2label={index: label for label, index in label2id.items()},
        label2id=label2id,
    )
    collator = DataCollatorWithPadding(tokenizer=tokenizer, return_tensors="pt")

    def make_loader(frame, shuffle=False):
        labels = [label2id[label] for label in frame["intent"]]
        dataset = IntentDataset(frame["text_clean"].tolist(), labels, tokenizer)
        return DataLoader(
            dataset,
            batch_size=BATCH_SIZE,
            shuffle=shuffle,
            collate_fn=collator,
        )

    train_loader = make_loader(train_df, shuffle=True)
    val_loader = make_loader(val_df)
    test_loader = make_loader(test_df)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE)
    best_val_f1 = -1.0
    print(f"Training on {device}; {len(label_names)} intent classes.")

    for epoch in range(EPOCHS):
        model.train()
        total_loss = 0.0
        total_examples = 0

        for batch in train_loader:
            labels = batch.pop("labels").to(device)
            batch = {key: value.to(device) for key, value in batch.items()}

            optimizer.zero_grad(set_to_none=True)
            outputs = model(**batch, labels=labels)
            outputs.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

            batch_size = labels.size(0)
            total_loss += outputs.loss.item() * batch_size
            total_examples += batch_size

        val_targets, val_predictions = predict_loader(model, val_loader, device)
        val_f1 = f1_score(
            val_targets,
            val_predictions,
            average="macro",
            zero_division=0,
        )
        mean_loss = total_loss / total_examples
        print(
            f"Epoch {epoch + 1}/{EPOCHS} - "
            f"train_loss: {mean_loss:.4f} - val_macro_f1: {val_f1:.4f}"
        )

        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            model.save_pretrained(MODEL_DIR)
            tokenizer.save_pretrained(MODEL_DIR)

    model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR).to(device)
    test_targets, test_predictions = predict_loader(model, test_loader, device)
    print(f"\nTest accuracy: {accuracy_score(test_targets, test_predictions):.4f}")
    print(
        classification_report(
            test_targets,
            test_predictions,
            labels=list(range(len(label_names))),
            target_names=label_names,
            zero_division=0,
        )
    )

    with (MODEL_DIR / "label_mapping.json").open("w", encoding="utf-8") as file:
        json.dump(label2id, file, ensure_ascii=False, indent=2)
    print(f"Saved best IndoBERT model and tokenizer to: {MODEL_DIR}")


if __name__ == "__main__":
    main()
