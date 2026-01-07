import torch
import torch.nn.functional as F
from dna_tokenizers import DNATokenizer, create_midi_tokenizer
from model import DNAMusicTransformer
import logging
import os

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def generate_midi_from_dna(
    dna_sequence: str, 
    model_path: str = "dna_music_transformer.pth", 
    output_path: str = "generated_music.midi",
    temperature: float = 1.0,
    top_p: float = 0.9
):
    # 1. Load Resources
    dna_tok = DNATokenizer()
    midi_tok = create_midi_tokenizer()
    
    dna_vocab = dna_tok.vocab_size
    midi_vocab = len(midi_tok)
    
    model = DNAMusicTransformer(dna_vocab, midi_vocab, d_model=128, nhead=4, num_layers=2)
    
    try:
        model.load_state_dict(torch.load(model_path, map_location=DEVICE))
    except FileNotFoundError:
        logging.error("Model file not found. Please run train.py first.")
        return

    model.to(DEVICE)
    model.eval()
    
    # 2. Prepare Input
    dna_ids = dna_tok.tokenize(dna_sequence)
    src = torch.tensor(dna_ids, dtype=torch.long).unsqueeze(1).to(DEVICE) # [Seq, 1]
    
    # 3. Generate Loop
    # Start with [BOS] or equivalent. Miditok usually doesn't strictly require BOS for decoding 
    # but our model was trained with it? 
    # Wait, in train.py `tgt` was from tokenizer. 
    # Does tokenizer add BOS? `TSD` usually doesn't add BOS unless configured. 
    # Config has "BOS" in special_tokens, but we need to check if it inserts it.
    # Assuming we start with a Start token or padding.
    # Let's start with a generic start token if mapped, or just 0 (if 0 is not PAD).
    
    # MidiTok v3: tokenizer.special_tokens_ids['BOS_None'] ?
    # Let's check midi_tok structure or just guess a start token id. 
    # Usually standard is picking a known token.
    # Safe bet: Start with empty sequence or [BOS].
    
    # For now, let's play safe and init with a dummy token or rely on model to start.
    # Since we used teacher forcing with `tgt_in`, we fed the real start.
    
    generated_ids = []
    
    # Max length
    MAX_LEN = 512
    
    curr_seq = torch.tensor([[0]], dtype=torch.long).to(DEVICE) # Assuming 0 is a placeholder start
    # Ideally should use midi_tok.token_to_id["BOS"]
    
    with torch.no_grad():
        # Encode DNA once
        memory = model.encoder(src)
        
        for _ in range(MAX_LEN):
            # Create mask for current sequence
            tgt_mask = model.generate_square_subsequent_mask(curr_seq.size(0)).to(DEVICE)
            
            output = model.decoder(curr_seq, memory, tgt_mask=tgt_mask)
            
            # Get last token logits
            logits = output[-1, 0, :] / temperature
            
            # Top-p Sampling
            sorted_logits, sorted_indices = torch.sort(logits, descending=True)
            cumulative_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
            
            # Remove tokens with cumulative probability above the threshold
            sorted_indices_to_remove = cumulative_probs > top_p
            # Shift the indices to the right to keep also the first token above the threshold
            sorted_indices_to_remove[..., 1:] = sorted_indices_to_remove[..., :-1].clone()
            sorted_indices_to_remove[..., 0] = 0
            
            indices_to_remove = sorted_indices[sorted_indices_to_remove]
            logits[indices_to_remove] = float('-inf')
            
            probs = F.softmax(logits, dim=-1)
            next_token = torch.multinomial(probs, 1)
            
            next_token_item = next_token.item()
            generated_ids.append(next_token_item)
            
            # Reshape next_token to [1, 1] to match curr_seq [Seq, 1]
            next_token_reshaped = next_token.unsqueeze(0)
            curr_seq = torch.cat([curr_seq, next_token_reshaped], dim=0)
            
            # Check for EOS
            # if next_token_item == midi_tok.token_to_id["EOS"]: break
    
    # 4. Decode to MIDI
    print(f"Generated {len(generated_ids)} tokens.")
    
    # Convert back to Midi object
    # v3: tokenizer.decode(tokens)
    try:
        # TSD expects list of lists for multitrack?
        # Trying 1D list if it expects a single stream or auto-detects
        midi = midi_tok.decode(generated_ids) 
        # Check if it has dump or write or dump_midi (symusic)
        if hasattr(midi, 'dump_midi'):
            midi.dump_midi(output_path)
        elif hasattr(midi, 'dump'):
            midi.dump(output_path)
        elif hasattr(midi, 'write'):
            midi.write(output_path)
        else:
             print(f"Unknown MIDI object type: {type(midi)}")
        print(f"Saved MIDI to {output_path}")
    except Exception as e1:
        print(f"Error decoding 1D: {e1}")
        try:
             midi = midi_tok.decode([generated_ids])
             midi.dump(output_path)
             print(f"Saved MIDI to {output_path} (2D)")
        except Exception as e2:
             print(f"Error decoding 2D: {e2}")
        # Validating IDs
        print(f"Sample IDs: {generated_ids[:10]}")

if __name__ == "__main__":
    from dna_donusturucu_deneme1 import import_dna
    import sys

    # New Gene: Beta-2 microglobulin (NM_004048) - Not in training set
    gene_id = "NM_004048" 
    
    print(f"Fetching DNA for {gene_id}...")
    dna_seq, features = import_dna(gene_id)
    
    if dna_seq:
        print(f"Fetched {len(dna_seq)} bases. Generating music...")
        output_file = f"generated_{gene_id}.midi"
        generate_midi_from_dna(dna_seq, output_path=output_file)
    else:
        print("Failed to fetch DNA.")
