from dna_tokenizers import create_midi_tokenizer
import logging

def inspect():
    midi_tok = create_midi_tokenizer()
    # Create dummy tokens (just a start/end or few randoms within range)
    tokens = [2, 10, 50, 60, 3] 
    
    try:
        midi = midi_tok.decode(tokens)
        print(f"Object type: {type(midi)}")
        print(f"Attributes: {dir(midi)}")
    except Exception as e:
        print(f"Error decoding: {e}")

if __name__ == "__main__":
    inspect()
