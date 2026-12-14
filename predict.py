
import tensorflow as tf
import torch
import pickle
import json
from pathlib import Path
from helper import clean_text, stem_text
from transformers import AutoModelForSequenceClassification, AutoTokenizer


# ============================================================
# CONFIGURATION
# ============================================================
print("\n\nStarting Chatbot....\n")
MENU_TEXT = (
    "Menu Choice:\n"
    "  1. mlp\n"
    "  2. lstm\n"
    "  3. transformer"
)
print(MENU_TEXT)
MODEL_TYPE = input("Enter Model: ")
while MODEL_TYPE not in ['lstm', 'transformer', 'mlp']:
    MODEL_TYPE = input("Enter Model: ")

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "Models"


# ============================================================
# LOAD MODEL
# ============================================================

if MODEL_TYPE == "transformer":

    # Load IndoBERT
    INDOBERT_DIR = MODEL_DIR / "indobert_intent_model"

    tokenizer = AutoTokenizer.from_pretrained(INDOBERT_DIR)

    model = AutoModelForSequenceClassification.from_pretrained(
        INDOBERT_DIR
    )

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    model.to(device)
    model.eval()

elif MODEL_TYPE == "lstm":

    # Load LSTM
    model = tf.keras.models.load_model(
        MODEL_DIR / "text_classification_model_lstm.keras"
    )

    # Load preprocessing objects
    with open(MODEL_DIR / "text_preprocessing.pkl", "rb") as f:
        preprocessing = pickle.load(f)

    vectorizer = preprocessing["vectorizer"]
    label_encoder = preprocessing["label_encoder"]

elif MODEL_TYPE == "mlp":

    # Load LSTM
    model = tf.keras.models.load_model(
        MODEL_DIR / "text_classification_model_mlp.keras"
    )

    # Load preprocessing objects
    with open(MODEL_DIR / "text_preprocessing.pkl", "rb") as f:
        preprocessing = pickle.load(f)

    vectorizer = preprocessing["vectorizer"]
    label_encoder = preprocessing["label_encoder"]

else:
    raise ValueError(
        f"Unsupported model type: {MODEL_TYPE}"
    )


# ============================================================
# PREDICTION
# ============================================================

def predict_intent(text: str) -> tuple[str, float]:

    # --------------------------------------------------------
    # IndoBERT Prediction
    # --------------------------------------------------------

    if MODEL_TYPE == "transformer":

        cleaned_text = clean_text(text)

        inputs = tokenizer(
            cleaned_text,
            return_tensors="pt",
            truncation=True,
            max_length=128,
        )

        inputs = {
            key: value.to(device)
            for key, value in inputs.items()
        }

        with torch.inference_mode():

            logits = model(**inputs).logits

            probabilities = torch.softmax(
                logits, dim=1
            )[0]

        predicted_class = int(
            probabilities.argmax().item()
        )

        predicted_intent = model.config.id2label[
            predicted_class
        ]

        confidence = float(
            probabilities[predicted_class].item()
        )


    # --------------------------------------------------------
    # LSTM Prediction
    # --------------------------------------------------------

    elif MODEL_TYPE == "lstm" or MODEL_TYPE == "mlp": 

        # Clean input
        cleaned_text = clean_text(text)

        # Stemming
        cleaned_text = stem_text(cleaned_text)

        # Numerical encoding
        encoded_text = vectorizer(
            tf.constant([cleaned_text])
        )

        # Predict
        prediction = model.predict(
            encoded_text,
            verbose=0
        )

        # Get predicted class
        predicted_class = prediction.argmax(axis=1)[0]

        # Convert class back to intent
        predicted_intent = label_encoder.inverse_transform(
            [predicted_class]
        )[0]

        confidence = float(
            prediction[0][predicted_class]
        )

    return predicted_intent, confidence


# ============================================================
# LOAD RESPONSE and Generate Response
# ============================================================
# Load response database
RESPONSE_FILE = BASE_DIR / "Datasets/binus_cs_responses.json"

with open(RESPONSE_FILE, "r", encoding="utf-8") as f:
    responses = json.load(f)

def generate_response(intent: str) -> str:

    # Check whether intent exists
    if intent not in responses:
        return responses["di_luar_topik"]["respons"]

    # Retrieve response
    response = responses[intent]["respons"]

    return response


# ============================================================
# TEST
# ============================================================

def chat_bot(text):
    intent, confidence = predict_intent(text)
    response = generate_response(intent)

    print("Model:", MODEL_TYPE)
    print("Input:", text)
    print("Predicted Intent:", intent)
    print("Confidence:", f"{confidence:.2%}")
    print("Response", response)

    return intent


if __name__ == "__main__":
    start_chat_bot = 1
    while start_chat_bot == 1:
        text = input("Enter prompt: ")
        intent = chat_bot(text)
        
        if intent == "perpisahan":
            start_chat_bot = 0

        
