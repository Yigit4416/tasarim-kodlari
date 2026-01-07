
import sys
import logging
# Mock Bio and music21 imports if needed (but we have them in environment so just import)
from music21 import pitch, note
from dna_sonification_v4_1 import DNASonifier, CODON_TABLE, KYTE_DOOLITTLE

# Setup logging to stdout
logging.basicConfig(stream=sys.stdout, level=logging.INFO)

def test_voice_leading():
    print("--- TESTING VOICE LEADING ---")
    sonifier = DNASonifier()
    
    # 1. Leu -> Ile (Small Delta)
    # Leu (CTT) -> 3.8
    # Ile (ATT) -> 4.5
    # Delta = 0.7. 
    # Should be Stepwise.
    
    seq = "CTTATT" # Leu - Ile
    print(f"\nProcessing Sequence: {seq}")
    score = sonifier.process_sequence(seq)
    
    events = []
    for el in sonifier.piano_part.recurse().notesAndRests:
        if not el.isRest:
            events.append(el)
            
    if len(events) >= 2:
        n1 = events[0]
        n2 = events[1]
        print(f"Note 1: {n1.nameWithOctave} (Leu)")
        print(f"Note 2: {n2.nameWithOctave} (Ile)")
        
        p1 = n1.pitch
        p2 = n2.pitch
        interval = p2.ps - p1.ps
        print(f"Interval (semitones): {interval}")
        
        if abs(interval) <= 2: 
            print("PASS: Small Interval check (Stepwise)")
        else:
            print("FAIL: Interval too large for small delta!")
    else:
        print("FAIL: Not enough notes generated.")

    # 2. Leu -> Arg (Large Delta)
    # Leu (CTT) -> 3.8
    # Arg (CGT) -> -4.5
    # Delta = 8.3
    # Should be Leap.
    
    sonifier = DNASonifier() # Reset
    seq = "CTTCGT" # Leu - Arg
    print(f"\nProcessing Sequence: {seq}")
    score = sonifier.process_sequence(seq)
    
    events = []
    for el in sonifier.piano_part.recurse().notesAndRests:
        if not el.isRest:
            events.append(el)
            
    if len(events) >= 2:
        n1 = events[0]
        n2 = events[1]
        print(f"Note 1: {n1.nameWithOctave} (Leu)")
        print(f"Note 2: {n2.nameWithOctave} (Arg)")
        
        p1 = n1.pitch
        p2 = n2.pitch
        interval = p2.ps - p1.ps
        print(f"Interval (semitones): {interval}")
        
        if abs(interval) > 4: 
            print("PASS: Large Interval check (Leap)")
        else:
            print("FAIL: Interval too small for large delta!")
            
def test_proline_harmony():
    print("\n--- TESTING PROLINE HARMONY ---")
    sonifier = DNASonifier()
    # Proline (CCU)
    seq = "CCU"
    print(f"Processing Sequence: {seq}")
    score = sonifier.process_sequence(seq)
    
    events = []
    for el in sonifier.piano_part.recurse().notesAndRests:
        if not el.isRest:
            events.append(el)
            
    print(f"Generated {len(events)} notes for Proline (Expect 4 for Turn):")
    for n in events:
        print(f"Note: {n.nameWithOctave}")
        
    # Check if they look like neighbors
    # For a diatonic turn, they should be close.
    # We can check if they preserve the key signature implied (or just that they are not chromatic if scale allows)
    # Since we don't know the exact scale chosen easily without introspection (it depends on GC), 
    # we'll manually inspect the printed notes.
    # CCU -> Pro -> GC 100% (CCU... window?) -> likely Lydian or Ionian?
    
if __name__ == "__main__":
    try:
        test_voice_leading()
        test_proline_harmony()
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
