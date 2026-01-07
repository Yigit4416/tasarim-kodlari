from dna_tokenizers import create_midi_tokenizer

def inspect():
    tokenizer = create_midi_tokenizer()
    # Sample IDs from the log or representative ones
    # [128, 157, 379, 379, 9, 496, 89, 28, 190, 196]
    sample_ids = [128, 157, 379, 379, 9, 496, 89, 28, 190, 196]
    
    print(f"Vocab Size: {len(tokenizer)}")
    
    # In miditok v3, we can often access the vocabulary mapping via tokenizer.id_to_token or similar
    # tokenizer[id] might give the token string repr
    
    print("\n--- Token Interpretation ---")
    for tid in sample_ids:
        try:
            # v3 might use tokenizer.vocab[tid] (reverse) or id_to_token
            # Let's try getting the event
            # tokenizer.tokens_to_events([tid]) ?
            # Or simplified: checks what token this ID maps to in the vocab
            if hasattr(tokenizer, 'id_to_token'):
                 token_str = tokenizer.id_to_token.get(tid, "Unknown")
            elif hasattr(tokenizer, 'vocab'):
                 # vocab is usually token -> id
                 # we need id -> token
                 id_to_token = {v: k for k, v in tokenizer.vocab.items()}
                 token_str = id_to_token.get(tid, "Unknown")
            else:
                 token_str = f"ID[{tid}]"
            
            print(f"ID {tid}: {token_str}")
        except Exception as e:
            print(f"ID {tid}: Error {e}")
            
    # Also verify what a simple note looks like
    try:
        print("\n--- Expected Note Tokens ---")
        # Pitch 60, Vel 60, Duration ?
        # This part depends on how we can query the tokenizer.
        pass
    except:
        pass

if __name__ == "__main__":
    inspect()
