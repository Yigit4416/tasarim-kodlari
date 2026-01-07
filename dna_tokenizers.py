from typing import List, Dict, Union
import json
import logging
from miditok import TSD, TokenizerConfig
from miditok.classes import Event

# Configure logging
logging.basicConfig(level=logging.INFO)

# --- CONSTANTS ---
CODONS = [
    'TTT', 'TTC', 'TTA', 'TTG',
    'CTT', 'CTC', 'CTA', 'CTG',
    'ATT', 'ATC', 'ATA', 'ATG',
    'GTT', 'GTC', 'GTA', 'GTG',
    'TCT', 'TCC', 'TCA', 'TCG',
    'CCU', 'CCC', 'CCA', 'CCG', # Note: Your code had 'CCU' in doc but likely 'CCT' in DNA. Bio translates T->U. We'll stick to DNA 'T'.
    'CCT', # Added this just in case
    'ACT', 'ACC', 'ACA', 'ACG',
    'GCT', 'GCC', 'GCA', 'GCG',
    'TAT', 'TAC', 'TAA', 'TAG',
    'CAT', 'CAC', 'CAA', 'CAG',
    'AAT', 'AAC', 'AAA', 'AAG',
    'GAT', 'GAC', 'GAA', 'GAG',
    'TGT', 'TGC', 'TGA', 'TGG',
    'CGT', 'CGC', 'CGA', 'CGG',
    'AGT', 'AGC', 'AGA', 'AGG',
    'GGT', 'GGC', 'GGA', 'GGG'
]

SPECIAL_TOKENS = ["[PAD]", "[UNK]", "[BOS]", "[EOS]", "[MASK]", "[PROMOTER]", "[EXON]", "[INTRON]"]
AMBIGUITY_TOKENS = ["NNN", "ARN", "YRN", "RRN"] # Simplified ambiguity for now

class DNATokenizer:
    def __init__(self):
        self.vocab: Dict[str, int] = {}
        self.id_to_token: Dict[int, str] = {}
        self._build_vocab()
        
    def _build_vocab(self):
        """Constructs the vocabulary from Special Tokens + Codons."""
        tokens = SPECIAL_TOKENS + AMBIGUITY_TOKENS + sorted(list(set(CODONS)))
        for idx, token in enumerate(tokens):
            self.vocab[token] = idx
            self.id_to_token[idx] = token
            
    @property
    def vocab_size(self):
        return len(self.vocab)
    
    @property
    def pad_token_id(self):
        return self.vocab["[PAD]"]
    
    @property
    def unk_token_id(self):
        return self.vocab["[UNK]"]

    def tokenize(self, dna_sequence: str, features: List[Dict] = None) -> List[int]:
        """
        Converts a DNA string into a list of token IDs.
        Handles padding to ensure triplet grouping.
        Inserts region tokens ([PROMOTER], [EXON], [INTRON]) if features are provided.
        """
        # Ensure sequence is divisible by 3 (pad with 'N')
        remainder = len(dna_sequence) % 3
        if remainder != 0:
            dna_sequence += "N" * (3 - remainder)
            
        tids = [self.vocab["[BOS]"]]
        
        current_region = None
        
        # Simple sliding window for codons
        for i in range(0, len(dna_sequence), 3):
            # Determine Region
            new_region = "EXON" # Default
            if features:
                # Simple check (similar to v4.1 logic)
                # We check the start of the codon (i)
                for f in features:
                    # Handle different object structures (Biopython SeqFeature vs Dict)
                    # Assuming Dict from JSON or Object with .location
                    start = 0
                    end = 0
                    ftype = ""
                    
                    if isinstance(f, dict):
                        start = f.get('start', 0)
                        end = f.get('end', 0)
                        ftype = f.get('type', '')
                    elif hasattr(f, 'location'): # BioPython
                        start = f.location.start
                        end = f.location.end
                        ftype = f.type
                        
                    if start <= i < end:
                        if ftype in ['promoter', 'regulatory']:
                            new_region = "PROMOTER"
                            break
                        elif ftype == 'gene' and 'intron' in str(f):
                             new_region = "INTRON"
                             break
                        # CDS usually means Exon in this context
            
            # If region changed, insert token
            if new_region != current_region:
                if new_region == "PROMOTER":
                    tids.append(self.vocab["[PROMOTER]"])
                elif new_region == "INTRON":
                    tids.append(self.vocab["[INTRON]"])
                elif new_region == "EXON":
                    tids.append(self.vocab["[EXON]"])
                current_region = new_region

            codon = dna_sequence[i:i+3]
            # Normalize T/U just in case
            token = self.vocab.get(codon, self.vocab["[UNK]"])
            tids.append(token)
            
        tids.append(self.vocab["[EOS]"])
        return tids

    def decode(self, token_ids: List[int]) -> str:
        """Decodes token IDs back to a DNA string."""
        tokens = []
        for tid in token_ids:
            if tid in [self.vocab["[BOS]"], self.vocab["[EOS]"], self.vocab["[PAD]"]]:
                continue
            token = self.id_to_token.get(tid, "")
            tokens.append(token)
        return "".join(tokens)

    def save_vocab(self, filepath: str):
        with open(filepath, 'w') as f:
            json.dump(self.vocab, f, indent=4)
            
    def load_vocab(self, filepath: str):
        with open(filepath, 'r') as f:
            self.vocab = json.load(f)
        self.id_to_token = {v: k for k, v in self.vocab.items()}


def create_midi_tokenizer() -> TSD:
    """
    Creates and returns a configured MidiTok TSD tokenizer.
    """
    # Pitch range: standard piano 21-108
    # Velocities: Specific bins as per plan [0, 60, 80, 100, 120] + some margin
    # but TSD uses num_velocities or specific range. 
    # v3 of miditok might differ slightly, checking simplest config.
    
    config = TokenizerConfig(
        pitch_range=(21, 109),
        beat_res={(0, 4): 8, (4, 12): 4}, # Resolution
        num_velocities=32, # Standard quantization
        special_tokens=["PAD", "BOS", "EOS", "MASK"],
        use_chords=False,
        use_rests=True,
        use_tempos=True,
        use_time_signatures=False,
        use_programs=True, # Critical for Multitrack (Piano vs Bass)
    )
    
    # Note: For TSD, it handles time-shifts.
    tokenizer = TSD(config)
    return tokenizer

if __name__ == "__main__":
    # Test DNA Tokenizer
    dna_tok = DNATokenizer()
    print(f"DNA Vocab Size: {dna_tok.vocab_size}")
    
    seq = "ATGTTTGGCTAA"
    ids = dna_tok.tokenize(seq)
    print(f"Tokenized {seq}: {ids}")
    decoded = dna_tok.decode(ids)
    print(f"Decoded: {decoded}")
    
    # Test MIDI Tokenizer setup
    try:
        midi_tok = create_midi_tokenizer()
        print("MIDI Tokenizer created successfully.")
    except Exception as e:
        print(f"Error creating MIDI tokenizer: {e}")
