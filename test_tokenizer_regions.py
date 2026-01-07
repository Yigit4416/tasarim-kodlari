from dna_tokenizers import DNATokenizer

def test_tokenizer():
    tok = DNATokenizer()
    print("Vocab size:", tok.vocab_size)
    
    # Dummy DNA
    dna = "ATGGGC" * 3 # 18 bases
    
    # Dummy Features
    # 0-6: Promoter
    # 6-12: Exon (Default)
    # 12-18: Intron
    features = [
        {'type': 'promoter', 'start': 0, 'end': 6},
        {'type': 'gene', 'start': 12, 'end': 18, 'note': 'intron'} # simplified check key
    ]
    # Note: my code checked 'intron' in str(f). str(dict) contains values.
    # So 'note': 'intron' should work.

    ids = tok.tokenize(dna, features)
    tokens = [tok.id_to_token[i] for i in ids]
    
    print("\nTokens:", tokens)
    
    # Expected: [BOS], [PROMOTER], ATG, GGC, [EXON], ATG, GGC, [INTRON], ATG, GGC, [EOS]
    # Let's see.
    
    assert "[PROMOTER]" in tokens
    assert "[INTRON]" in tokens
    # [EXON] might appear if it transitions from Promoter back to default.
    
if __name__ == "__main__":
    test_tokenizer()
