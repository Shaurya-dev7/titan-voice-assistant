import os
import sys
import zipfile
import urllib.request

MODEL_URL = "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
MODEL_ZIP = "model.zip"
MODEL_DIR = "model"

def download_and_extract():
    if os.path.exists(MODEL_DIR):
        print("Model directory already exists. Skipping download.")
        return

    print(f"Downloading model from {MODEL_URL}...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_ZIP)
    
    print("Extracting model...")
    with zipfile.ZipFile(MODEL_ZIP, 'r') as zip_ref:
        zip_ref.extractall(".")
        
    # Rename extracted folder to 'model'
    for item in os.listdir("."):
        if item.startswith("vosk-model"):
            os.rename(item, MODEL_DIR)
            break
            
    # Cleanup
    if os.path.exists(MODEL_ZIP):
        os.remove(MODEL_ZIP)
        
    print("Model setup complete.")

if __name__ == "__main__":
    download_and_extract()
