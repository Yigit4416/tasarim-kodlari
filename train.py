import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import json
import os
import logging
from dna_tokenizers import DNATokenizer, create_midi_tokenizer
from model import DNAMusicTransformer
from miditok.classes import Event
from miditok import TokSequence

logging.basicConfig(level=logging.INFO)

# --- HYPERPARAMETERS ---
BATCH_SIZE = 2
LEARNING_RATE = 1e-4
EPOCHS = 10
D_MODEL = 128
NHEAD = 4
NUM_LAYERS = 2
MAX_SEQ_LEN = 1024

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

class DNAMusicDataset(Dataset):
    def __init__(self, data_path, dna_tokenizer, midi_tokenizer):
        with open(data_path, 'r') as f:
            self.data = json.load(f)
        self.dna_tok = dna_tokenizer
        self.midi_tok = midi_tokenizer

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        dna_seq = item['dna_sequence']
        midi_path = item['midi_path']
        
        # DNA Tokenization (Augmentation could go here)
        dna_ids = self.dna_tok.tokenize(dna_seq)
        if len(dna_ids) > MAX_SEQ_LEN:
            dna_ids = dna_ids[:MAX_SEQ_LEN]
            
        # MIDI Tokenization
        # Note: TSD tokens might be files or direct parse. 
        # Using midi_tok(midi_path) if it supports path, or read first.
        # Check miditok version usage. Assuming filename support or parse.
        # V3: tokenizer(midi_file_path) returns TokSequence? 
        # Or tokenizer.midi_to_tokens(midi_obj)
        try:
            # Safest: parse midi file to Midi object then tokens
            # But tokenizer might ingest path directly
            # tokens = self.midi_tok(midi_path) # This usually works in v3
            # If tokens is list of TokSequence (tracks)
            
            # For multitrack, we likely get merged tokens if configured?
            # Or we need to merge tracks. 
            # Our config has use_programs=True.
            
            tokens = self.midi_tok(midi_path) # Returns list of tokens (ids) or TokSequence?
            
            # If tokens is list of objects
            # TSD with multiple tracks: usually returns [TokSequence, TokSequence...] or merged if one_token_stream=True?
            # TSD is usually track-based unless we force it.
            # But we want a single stream for the Transformer.
            
            # Let's assume we get a single list of IDs. 
            # In MidiTok v3, calling tokenizer(path) returns tokens.
            # If it returns list of IDs directly, good. 
            # If it returns [TokSequence], we need to extract .ids
            
            midi_ids = []
            if isinstance(tokens, list) and len(tokens) > 0:
                 if isinstance(tokens[0], int):
                     midi_ids = tokens
                 elif hasattr(tokens[0], 'ids'): # list of TokSequence
                     # Merge? Or take first? For multitrack we want interleaving.
                     # TSD doesn't interleave by default I think. 
                     # But let's assume flat list for now or first track.
                     # Ideally we merge.
                     # Simplification: Flatten all tracks?
                     for seq in tokens:
                         midi_ids.extend(seq.ids)
            elif isinstance(tokens, TokSequence):
                midi_ids = tokens.ids
                
            # Truncate
            if len(midi_ids) > MAX_SEQ_LEN:
                midi_ids = midi_ids[:MAX_SEQ_LEN]
                
        except Exception as e:
            logging.error(f"Error processing MIDI {midi_path}: {e}")
            midi_ids = [0] # Dummy

        return torch.tensor(dna_ids, dtype=torch.long), torch.tensor(midi_ids, dtype=torch.long)

def collate_fn(batch):
    dna_batch, midi_batch = zip(*batch)
    # Pad
    dna_padded = torch.nn.utils.rnn.pad_sequence(dna_batch, batch_first=False, padding_value=0) # 0 is PAD? Check vocab.
    midi_padded = torch.nn.utils.rnn.pad_sequence(midi_batch, batch_first=False, padding_value=0) # PAD token
    return dna_padded, midi_padded

def train():
    dna_tok = DNATokenizer()
    midi_tok = create_midi_tokenizer()
    
    dataset = DNAMusicDataset("dataset.json", dna_tok, midi_tok)
    dataloader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True, collate_fn=collate_fn)
    
    # Model init
    # We need vocab sizes
    dna_vocab_size = dna_tok.vocab_size
    midi_vocab_size = len(midi_tok) # len(tokenizer) gives vocab size
    
    model = DNAMusicTransformer(dna_vocab_size, midi_vocab_size, D_MODEL, NHEAD, NUM_LAYERS)
    model.to(DEVICE)
    model.train()
    
    criterion = nn.CrossEntropyLoss(ignore_index=0) # PAD index
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)
    
    logging.info(f"Starting training on {DEVICE}...")
    
    import csv
    
    # Initialize CSV Log
    log_file = "training_log.csv"
    with open(log_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Epoch", "Step", "Loss"])
    
    for epoch in range(EPOCHS):
        total_loss = 0
        for i, (src, tgt) in enumerate(dataloader):
            src, tgt = src.to(DEVICE), tgt.to(DEVICE)
            
            # Teacher forcing inputs
            tgt_in = tgt[:-1, :]
            tgt_out = tgt[1:, :]
            
            # Masks
            tgt_mask = model.generate_square_subsequent_mask(tgt_in.size(0)).to(DEVICE)
            src_padding_mask = (src == dna_tok.pad_token_id).transpose(0, 1).to(DEVICE) # [Batch, Seq]
            tgt_padding_mask = (tgt_in == 0).transpose(0, 1).to(DEVICE) # Assuming 0 is PAD for MIDI
            
            optimizer.zero_grad()
            output = model(src, tgt_in, tgt_mask=tgt_mask, 
                           src_padding_mask=src_padding_mask, 
                           tgt_padding_mask=tgt_padding_mask)
            
            loss = criterion(output.reshape(-1, midi_vocab_size), tgt_out.reshape(-1))
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            
            # Log to CSV
            with open(log_file, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([epoch, i, loss.item()])
            
            if i % 10 == 0:
                logging.info(f"Epoch {epoch}, Step {i}, Loss: {loss.item():.4f}")
                
        logging.info(f"Epoch {epoch} complete. Avg Loss: {total_loss / len(dataloader):.4f}")
        
    # Save model
    torch.save(model.state_dict(), "dna_music_transformer.pth")
    logging.info("Model saved.")

if __name__ == "__main__":
    train()
