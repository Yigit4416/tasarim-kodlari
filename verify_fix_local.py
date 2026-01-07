
from dna_donusturucu_skip_start_stop import determine_mode_and_root

def test_roots():
    print("--- Verifying Root Logic Change ---")
    
    # Test 1: Glycine Window (GGG)
    # Old mapping: G -> C. New mapping: G -> G.
    gly_window = "GGGGGGGGGGGG" 
    mode, root = determine_mode_and_root(gly_window, "EXON")
    print(f"Glycine Window (EXON): Root={root} (Expected 'G')")
    
    # Test 2: Serine Window (TCT)
    # Old mapping: S -> C. New mapping: S -> D.
    ser_window = "TCTTCTTCTTCT"
    mode, root = determine_mode_and_root(ser_window, "EXON")
    print(f"Serine Window (EXON):  Root={root} (Expected 'D')")
    
    # Test 3: Start Codon
    start_window = "ATGGGGGGGGGG"
    mode, root = determine_mode_and_root(start_window, "EXON")
    print(f"Start Window (EXON):   Root={root} (Expected 'C')")
    
    # Test 4: Intron with Glycine (GGG)
    # Old Intron logic: Always C. New Intron logic: Should be G.
    gly_intron = "GGGGGGGGGGGG"
    mode, root = determine_mode_and_root(gly_intron, "INTRON")
    print(f"Glycine Window (INTRON): Root={root} Mode={mode} (Expected 'G', 'WholeTone')")

    # Test 5: Intron with Serine (TCT)
    # Old Intron logic: Always C. New Intron logic: Should be D.
    ser_intron = "TCTTCTTCTTCT"
    mode, root = determine_mode_and_root(ser_intron, "INTRON")
    print(f"Serine Window (INTRON):  Root={root} Mode={mode} (Expected 'D', 'WholeTone')")

if __name__ == "__main__":
    test_roots()
