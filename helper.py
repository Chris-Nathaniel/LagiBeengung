
import re

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

# Initialize stemmer
factory = StemmerFactory()
stemmer = factory.create_stemmer()

def stem_text(text):
    return stemmer.stem(text)

    
def clean_text(text):

    # Convert to lowercase
    text = text.lower()

    # Remove HTML tags, if any
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize multiple whitespace characters
    text = re.sub(r"\s+", " ", text)

    # Remove leading and trailing whitespace
    text = text.strip()

    return text