import zipfile
import os

FILES_TO_ZIP = [
    'dna_donusturucu_deneme1.py',
    'fetch_learning_data.py',
    'dna_tokenizers.py',
    'model.py',
    'train.py',
    'generate_music.py',
    'visualize_training.py',
    'music_cheatsheet.py',
    'protein_locations_on_dna.py',
    'midi_to_note.py'
]

OUTPUT_ZIP = "dna_project_colab.zip"

def create_zip():
    print(f"Creating {OUTPUT_ZIP}...")
    with zipfile.ZipFile(OUTPUT_ZIP, 'w') as zf:
        for file in FILES_TO_ZIP:
            if os.path.exists(file):
                print(f"Adding {file}")
                zf.write(file)
            else:
                print(f"Warning: {file} not found, skipping.")
    
    print("Done. Upload this file to Google Colab and unzip it.")

if __name__ == "__main__":
    create_zip()
