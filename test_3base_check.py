
from dna_donusturucu_deneme1 import process_dna_sequence, create_parts, nota_eslestirici
from music21 import stream

def test_logic():
    # Test DNA: 9 bases (3 codons)
    dna_seq = "AAACCCGGG" 
    piano, bass, alert, _ = create_parts()
    mapping = nota_eslestirici()
    
    process_dna_sequence(
        dna_seq, 
        piano, 
        bass, 
        alert, 
        mapping, 
        step_duration=1.0, 
        alert_duration=8.0
    )
    
    with open("test_result.txt", "w") as f:
        f.write(f"Piano notes: {len(piano.flat.notes)}\n")
        f.write(f"Bass notes: {len(bass.flat.notes)}\n")
        if len(piano.flat.notes) == 3 and len(bass.flat.notes) == 3:
            f.write("SUCCESS: Correct number of notes for 3-base chunks.\n")
        else:
            f.write(f"FAILURE: Expected 3 notes, got {len(piano.flat.notes)}\n")

if __name__ == "__main__":
    test_logic()
