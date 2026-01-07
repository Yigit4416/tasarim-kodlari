import json
import os
import logging
from dna_donusturucu_deneme1 import import_dna, dna_to_midi_drone

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# List of gene accessions/terms to fetch
GENE_LIST = [
    "NM_000518", # Hemoglobin Beta
    "NM_000207", # Insulin
    "NM_000546", # TP53
    "NM_001101", # Actin Beta
    "U49845",    # Yeast example
    "NC_000001", # Chromosome 1 (might be too big, maybe limit length)
    "NM_007294", # BRCA1
    "NM_000059"  # BRCA2
]

DATASET_FILE = "dataset.json"
MIDI_OUTPUT_DIR = "training_data_midi"

def main():
    if not os.path.exists(MIDI_OUTPUT_DIR):
        os.makedirs(MIDI_OUTPUT_DIR)

    dataset = []

    for gene_id in GENE_LIST:
        logging.info(f"Processing {gene_id}...")
        try:
            # 1. Fetch DNA
            # Note: import_dna limits to DNA_FETCH_LENGTH (600) by default in config,
            # but we might want longer for training.
            # Assuming import_dna works as is for now.
            dna_seq, features = import_dna(gene_id)
            
            if not dna_seq or len(dna_seq) < 10:
                logging.warning(f"Skipping {gene_id} due to empty/short sequence.")
                continue

            # 2. Generate MIDI
            midi_filename = os.path.join(MIDI_OUTPUT_DIR, f"{gene_id}.midi")
            dna_to_midi_drone(dna_seq, features, filename=midi_filename)

            # 3. Add to Dataset
            dataset.append({
                "gene_id": gene_id,
                "dna_sequence": dna_seq,
                "midi_path": os.path.abspath(midi_filename)
            })
            
        except Exception as e:
            logging.error(f"Failed to process {gene_id}: {e}")

    # Save dataset.json
    with open(DATASET_FILE, "w") as f:
        json.dump(dataset, f, indent=4)
    
    logging.info(f"Dataset creation complete. Saved {len(dataset)} items to {DATASET_FILE}")

if __name__ == "__main__":
    main()
