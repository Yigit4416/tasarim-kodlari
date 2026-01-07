import math
import logging
import ssl
# Fix for SSL Certificate Verify Failed error (common in some envs)
ssl._create_default_https_context = ssl._create_unverified_context

from Bio import Entrez, SeqIO
from music21 import stream, note, instrument, tempo, scale, pitch, articulations
from typing import Counter

# --- CONFIGURATION & CONSTANTS ---
DEFAULT_EMAIL = "buraya kendi mailini koy"
DNA_FETCH_LENGTH = 600
TEMPO_BPM = 100

# v4.1 Specification Constants
MIN_OCTAVE = 4 # Treble Clef Start
MAX_OCTAVE = 6
WINDOW_SIZE = 12  # For Mode Calculation

# --- B. Scale Library Definitions (Intervals from Root) ---
# Note: music21 scales handle intervals, but we define our custom logic mapping below.
# This dict maps GC ratios to Mode Names.
MODE_THRESHOLDS = [
    (0.65, 'Lydian'),    # > 65%
    (0.50, 'Ionian'),    # 50 - 65%
    (0.35, 'Dorian'),    # 35 - 50%
    (0.20, 'Aeolian'),   # 20 - 35%
    (0.00, 'Phrygian')   # < 20%
]

# --- C. Root Note Mapping (Chemical Group -> Circle of Fifths) ---
AA_ROOT_MAP = {
    'G': 'C', 'S': 'C',   # Neutrals -> Center
    'A': 'G', 'T': 'G',   # Neutral/Polar -> 1 Sharp
    'V': 'D', 'L': 'D',   # Hydrophobic -> 2 Sharps
    'I': 'A', 'M': 'A',   # Hydrophobic -> 3 Sharps
    'K': 'E', 'R': 'E',   # Positive -> 4 Sharps
    'D': 'F', 'E': 'F',   # Negative -> 1 Flat
    'N': 'B-', 'Q': 'B-', # Amide -> 2 Flats (Bb)
    'F': 'E-', 'Y': 'E-', # Aromatic -> 3 Flats (Eb)
    'W': 'A-', 'C': 'A-', # Sulfur -> 4 Flats (Ab)
    'H': 'B',             # Weak Pos -> B
}

# --- D. Duration Mapping (Molecular Weight) ---
DURATION_MAP = {
    'W': 2.0, 'Y': 2.0, 'R': 2.0,                  # Largo
    'F': 1.0, 'H': 1.0, 'M': 1.0, 'L': 1.0, 'I': 1.0, 'K': 1.0, # Adagio
    'V': 0.5, 'P': 0.5, 'T': 0.5,                  # Moderato - Modified based on spec prompt (Val, Pro, Thr ~90-115 -> 0.5)
    'S': 0.25, 'A': 0.25, 'G': 0.25,               # Presto
    'D': 1.0, 'E': 1.0, 'N': 1.0, 'Q': 1.0, 'C': 0.5  # Assumed derived from weights for others
}

# Values for unknown AAs
DEFAULT_DURATION = 0.5

# --- F. Octave & Degree Mapping (Kyte-Doolittle) ---
# Specification Octave: C3 - B5
KYTE_DOOLITTLE = {
    'I': 4.5, 'V': 4.2, 'L': 3.8, 'F': 2.8, # Very Hydrophobic -> Octave 3 (Bass)
    'C': 2.5, 'M': 1.9, 'A': 1.8,           # Hydrophobic -> Octave 3
    'G': -0.4, 'T': -0.7, 'S': -0.8, 'W': -0.9, # Neutral -> Octave 4 (Middle)
    'Y': -1.3, 'P': -1.6,                   # Polar -> Octave 4
    'H': -3.2, 'E': -3.5, 'D': -3.5, 'Q': -3.5, 'N': -3.5, # Charged -> Octave 5 (Treble)
    'K': -3.9, 'R': -4.5                    # Hydrophilic -> Octave 5
}

CODON_TABLE = {
    'TTT': 'F', 'TTC': 'F', 'TTA': 'L', 'TTG': 'L',
    'CTT': 'L', 'CTC': 'L', 'CTA': 'L', 'CTG': 'L',
    'ATT': 'I', 'ATC': 'I', 'ATA': 'I', 'ATG': 'M',
    'GTT': 'V', 'GTC': 'V', 'GTA': 'V', 'GTG': 'V',
    'TCT': 'S', 'TCC': 'S', 'TCA': 'S', 'TCG': 'S',
    'CCU': 'P', 'CCC': 'P', 'CCA': 'P', 'CCG': 'P',
    'ACT': 'T', 'ACC': 'T', 'ACA': 'T', 'ACG': 'T',
    'GCT': 'A', 'GCC': 'A', 'GCA': 'A', 'GCG': 'A',
    'TAT': 'Y', 'TAC': 'Y', 'TAA': '*', 'TAG': '*',
    'CAT': 'H', 'CAC': 'H', 'CAA': 'Q', 'CAG': 'Q',
    'AAT': 'N', 'AAC': 'N', 'AAA': 'K', 'AAG': 'K',
    'GAT': 'D', 'GAC': 'D', 'GAA': 'E', 'GAG': 'E',
    'TGT': 'C', 'TGC': 'C', 'TGA': '*', 'TGG': 'W',
    'CGT': 'R', 'CGC': 'R', 'CGA': 'R', 'CGG': 'R',
    'AGT': 'S', 'AGC': 'S', 'AGA': 'R', 'AGG': 'R',
    'GGT': 'G', 'GGC': 'G', 'GGA': 'G', 'GGG': 'G'
}

START_CODONS = ['ATG']
STOP_CODONS = ['TAG', 'TAA', 'TGA']

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

class DNASonifier:
    def __init__(self):
        self.stream = stream.Score()
        self.piano_part = stream.Part()
        self.piano_part.insert(0, instrument.Piano())
        self.stream.insert(0, tempo.MetronomeMark(number=TEMPO_BPM))
        self.recent_AAs = []
        self.last_hydro_val = 0.0
        self.last_octave = 5
        self.last_pitch_obj = None

    def calculate_velocity(self, codon: str) -> int:
        """Rule E: Velocity based on Hydrogen Bonds."""
        gc = codon.count('G') + codon.count('C')
        at = codon.count('A') + codon.count('T')
        total_bonds = (gc * 3) + (at * 2)
        # Formula: 60 + [(Total - 6) * 20]
        # Min (6) -> 60, Max (9) -> 120
        velocity = 60 + ((total_bonds - 6) * 20)
        return int(max(0, min(127, velocity)))

    def get_region_type(self, index: int, features: list) -> str:
        """Rule A.3: determine region (INTRON, PROMOTER, EXON)."""
        if not features: return "EXON"
        for f in features:
            if f.type == 'CDS':
                # Biopython locations are ExactPosition or similar. 
                # Simplest check: start <= index < end
                if f.location.start <= index < f.location.end: return "EXON"
            elif f.type == 'gene' and 'intron' in str(f): # Simplified intron check if labelled
                if f.location.start <= index < f.location.end: return "INTRON"
            elif f.type in ['promoter', 'regulatory']:
                if f.location.start <= index < f.location.end: return "PROMOTER"
        return "EXON"

    def get_duration(self, aa: str) -> float:
        """Rule D: Rhythm based on Molecular Weight."""
        return DURATION_MAP.get(aa, DEFAULT_DURATION)

    def determine_mode(self, window_seq: str, region_type: str = "EXON") -> str:
        """Rule B: Scale Selection based on GC Content / Region."""
        # Layer 3: Regional Override
        if region_type == "INTRON":
            return "WholeTone"
        if region_type == "PROMOTER":
            return "Mixolydian"
            
        # Layer 2: Mutation (Locrian) checked in loop if 'N' exists in codon, 
        # but window check ensures consistency if needed. 
        if 'N' in window_seq:
             return "Locrian"

        # Layer 4: Thermodynamic
        gc = window_seq.count('G') + window_seq.count('C')
        ratio = gc / len(window_seq) if len(window_seq) > 0 else 0
        
        for thresh, mode in MODE_THRESHOLDS:
            if ratio > thresh: # Using > for Lydian (0.65), others typically >=
                return mode
        
        return "Phrygian" # Fallback

    def get_root_note(self, leader_aa: str, second_aa: str, prev_root: str) -> str:
        """Rule C: Root Note Assignment + Repetition Breaker."""
        # 1. Chemical Group Mapping
        root = AA_ROOT_MAP.get(leader_aa, 'C') # Default center
        
        # 2. Repetition Breaker
        # Only triggers if we are STUCK on C (i.e. prev_root was also C)
        if root == 'C' and leader_aa in ['G', 'S']:
            if prev_root == 'C': 
                # Check second AA
                second_root = AA_ROOT_MAP.get(second_aa, 'C')
                if second_root != 'C':
                    root = second_root
                else:
                    # Still C, modulate to Dominant (G) or Mediant (E)
                    root = 'G' # Simple toggle to Dominant
        
        return root

    def get_scale_object(self, root: str, mode: str):
        try:
            if mode == 'Lydian': return scale.LydianScale(root)
            if mode == 'Ionian': return scale.MajorScale(root)
            if mode == 'Mixolydian': return scale.MixolydianScale(root)
            if mode == 'Dorian': return scale.DorianScale(root)
            if mode == 'Aeolian': return scale.MinorScale(root)
            if mode == 'Phrygian': return scale.PhrygianScale(root)
            if mode == 'Locrian': return scale.LocrianScale(root)
            if mode == 'WholeTone': return scale.WholeToneScale(root)
            return scale.MajorScale(root)
        except:
            return scale.MajorScale('C')

    def get_octave(self, hydro_val: float) -> int:
        """Rule F.1: Octave Mapping (Treble Clef Only: C4+)."""
        # Shifted +1 from original spec to avoid Bass Clef
        if hydro_val >= 1.8: return 4 # Was 3
        if hydro_val >= -1.6: return 5 # Was 4
        return 6 # Was 5

    def get_degree_index(self, hydro_val: float) -> int:
        """Rule F.2: Scale Degree Mapping."""
        # Returns 0-based degree index (0=Root, 6=7th)
        if hydro_val >= 2.8: return 0  # 1. Degree (Root)
        if hydro_val >= 1.8: return 4  # 5. Degree
        if hydro_val >= -0.9: return 2 # 3. Degree
        if hydro_val >= -1.6: return 3 # 4. Degree
        if hydro_val >= -3.5: return 5 # 6. Degree
        if hydro_val >= -3.9: return 1 # 2. Degree
        return 6                       # 7. Degree

    def process_sequence(self, dna_seq, features=None) -> stream.Score:
        current_offset = 0.0
        prev_root = None
        
        # We need lookahead for window processing, but we iterate codon by codon?
        # Specification says: "Algorithm decides for each codon".
        # Mode is determined by 12-window. Root by leader AA (2nd in window).
        
        i = 0
        while i < len(dna_seq) - 2:
            codon = dna_seq[i:i+3]
            window = dna_seq[i:i+WINDOW_SIZE]
            
            # --- Layer 1: Structural Filters ---
            
            # 1. Skip Start
            if codon in START_CODONS:
                logging.info(f"Codon {i//3}: {codon} (START) -> SKIP")
                # Action: No sound, time does not advance, skip to next codon
                i += 3
                continue

            # 2. Stop Silence
            if codon in STOP_CODONS:
                logging.info(f"Codon {i//3}: {codon} (STOP) -> SILENCE")
                # Action: Silence until end of measure.
                # Assuming 4/4 measure = 4.0 beats. 
                # Be simplest: Insert a Rest of default duration (e.g., 1.0)
                r = note.Rest(quarterLength=1.0)
                self.piano_part.insert(current_offset, r)
                current_offset += 1.0
                i += 3
                continue

            # --- Layer 2: Mutation Control ---
            is_mutation = 'N' in codon
            
            # --- Layer 3: Regional Function ---
            region_type = self.get_region_type(i, features)

            # --- Layer 4: Thermodynamic ---
            if is_mutation:
                mode_name = "Locrian"
                root = "C" # Default broken root
            else:
                mode_name = self.determine_mode(window, region_type)
                
                # Determine Leader AA for Root.
                # Spec: "Start skipped, so reference is 2nd codon".
                # Actually, simply taking the current codon as "Leader of the moment"
                # or strictly following window logic.
                # Let's use current codon's AA as the determinant for the root of this moment.
                current_aa = CODON_TABLE.get(codon, 'X')
                
                # Lookahead for 2nd AA relative to this position (for repetition breaker)
                next_codon = dna_seq[i+3:i+6] if i+3 < len(dna_seq) else 'GGG'
                next_aa = CODON_TABLE.get(next_codon, 'X')
                
                root = self.get_root_note(current_aa, next_aa, prev_root)
                prev_root = root

            # --- Musical Generation ---
            aa = CODON_TABLE.get(codon, 'X')
            hydro_val = KYTE_DOOLITTLE.get(aa, 0.0)
            
            # 1. Select Scale
            sc_obj = self.get_scale_object(root, mode_name)
            
            # 2. Select Degree & Octave
            degree_idx = self.get_degree_index(hydro_val)
            raw_octave = self.get_octave(hydro_val)
            
            # --- Rule F.3: Voice Leading & Smart Variation ---
            delta = abs(hydro_val - self.last_hydro_val)
            
            # Initialize temp_p with standard mapping first as fallback/base
            # Also track current_degree (1-based)
            current_degree = degree_idx + 1
            temp_p = sc_obj.pitchFromDegree(current_degree)
            temp_p.octave = raw_octave

            if self.last_pitch_obj and delta < 2.0:
                # CLOSE: Stepwise Motion (Voice Leading)
                target_ps = self.last_pitch_obj.ps
                
                # Search candidates: degrees 1-7 in ranges around last octave
                # Store (pitch, degree) tuples
                candidates = []
                # Search range: last_octave -1 to +1
                search_octaves = [self.last_octave - 1, self.last_octave, self.last_octave + 1]
                
                for o in search_octaves:
                    for d in range(1, 8): # Degrees 1 to 7
                         try:
                             cand = sc_obj.pitchFromDegree(d)
                             cand.octave = o
                             candidates.append((cand, d))
                         except:
                             pass
                
                if candidates:
                    # Find candidate with min distance to target_ps
                    # cand_tuple is (pitch, degree)
                    best_cand_tuple = min(candidates, key=lambda t: abs(t[0].ps - target_ps))
                    
                    temp_p = best_cand_tuple[0]
                    current_degree = best_cand_tuple[1]
            
            elif delta > 4.0:
                # FAR: Leap (Standard Mapping)
                pass
            
            # B. Smart Variation (Repetition Breaker II)
            # Only apply if we haven't just forced a specific voice leading choice?
            # Or apply on top?
            if self.last_pitch_obj and self.last_pitch_obj.nameWithOctave == temp_p.nameWithOctave:
                 # Pitch Collision! Shift Up (Diatonic Step)
                 # We want the handy "Next Diatonic Step" = 2nd Interval (Stepwise)
                 # Shift Degree by +1
                 # Use Degree Arithmetic since we have current_degree!
                 try:
                    new_degree = current_degree + 1
                    # Handle Octave Wrap for degree?
                    # Generally music21 pitchFromDegree handles d>7? NO, strictly it might just go up?
                    # But usually scale degrees are 1..7.
                    # If we go 7->8, it implies Octave Up.
                    # Let's use scale.pitchFromDegree(new_degree) ?
                    # If assume 1-7 cycle:
                    # d=7 -> d=1 (Next Octave)
                    
                    # Simpler: just use nextPitch which is robust for this specific "nudge"
                    skipped_p = sc_obj.nextPitch(temp_p, stepSize=1) 
                    if skipped_p:
                        temp_p = skipped_p
                        # Attempt to update current_degree?
                        # Hard to know new degree easily without reverse lookups.
                        # But Repetition Breaker is rare. Let's assume degree remains "close enough" or valid enough?
                        # Actually for Proline below we NEED current_degree.
                        # If we bumped temp_p, current_degree is invalid?
                        # Yes.
                        # Let's try to update current_degree if possible?
                        # If we moved +1 step, current_degree += 1
                        current_degree = (current_degree % 7) + 1 # simplistic
                 except:
                     pass

            self.last_hydro_val = hydro_val



            # 4. Duration & Velocity
            dur = self.get_duration(aa)
            vel = self.calculate_velocity(codon)
            
            # --- ORNAMENTATION (Rule G) ---
            
            # G.1 PROLINE TURN
            if aa == 'P':
                # Split duration into 4 fast notes: Main - Upper - Main - Lower (?) 
                # Or standard Turn: Upper - Main - Lower - Main
                # Total Duration = dur.
                # Let's do: [Main(long), Upper, Main, Lower, Main] ?
                # Simple Turn: Main (short), Upper (short), Main (short), Lower (short), Main (long)
                # Let's divide equally 4 parts: [Upper, Main, Lower, Main]
                
                # Get Neighbors (DIATONIC ROBUST using Degree Arithmetic)
                # We interpret this as pitches to create new notes from.
                # current_degree has the degree of temp_p (1-7).
                
                n_main_pitch = temp_p
                
                # Upper Neighbor: Degree + 1
                try:
                    # Handle Octave if degree > 7?
                    # music21 pitchFromDegree(8) gives next octave usually?
                    # But we also have manual octave control.
                    # Let's assume standard behavior:
                    u_deg = current_degree + 1
                    u_p = sc_obj.pitchFromDegree(u_deg)
                    # Adjust octave to match main note? 
                    # If main is B4 (deg 7), Upper is C5 (deg 8/1)?
                    # pitchFromDegree might return default octave.
                    # We need to sync octaves.
                    
                    # Better: Use nextPitch if it works? No, it failed.
                    # Revert to simple logic: 
                    # If we use pitchFromDegree(u_deg), we might get wrong octave.
                    # Let's start with matching octave and shifting if needed?
                    
                    # Logic: Generate pitch. Compare pitch PS. If > 12 semitones away, shift.
                    # Actually, if we use degree, we implicitly trust scale structure.
                    # But we need to supply the octave to pitchFromDegree? No, sc_obj has no octave implied?
                    # sc_obj usually is just classes.
                    
                    # Let's trust sc_obj.nextPitch() BUT try one more specific fix:
                    # Maybe sc_obj was "ConcreteScale" issue?
                    # What if we use 'getNext' logic manually?
                    
                    # MANUAL FALLBACK:
                    # Just Transpose Diatonically?
                    # n_upper_pitch = temp_p.transpose("M2") or "m2"? Depends on scale.
                    
                    # FINAL ATTEMPT WITH DEGREE LOOKUP + OCTAVE MATCHING:
                    u_deg = (current_degree % 7) + 1 # Cyclic 1-7
                    # Find this degree in the SAME octave
                    cand_u = sc_obj.pitchFromDegree(u_deg)
                    cand_u.octave = temp_p.octave
                    # Check connection. If we went 7->1, we need octave+1
                    if current_degree == 7 and u_deg == 1:
                        cand_u.octave += 1
                        
                    n_upper_pitch = cand_u
                    
                except:
                     n_upper_pitch = n_main_pitch.transpose(1)

                # Lower Neighbor
                try:
                    l_deg = (current_degree - 2) % 7 + 1 # (d-1) logic
                    # 1 -> 0 -> 7
                    # 4 -> 2(index) -> 3(deg)? No.
                    # math: (d-1 - 1) % 7 + 1 = (d-2)%7 + 1.
                    # d=4 -> 2%7+1 = 3. Correct.
                    # d=1 -> -1%7+1 = 6+1=7. Correct.
                    
                    cand_l = sc_obj.pitchFromDegree(l_deg)
                    cand_l.octave = temp_p.octave
                    # Check connection. If we went 1->7, we need octave-1
                    if current_degree == 1 and l_deg == 7:
                        cand_l.octave -= 1
                        
                    n_lower_pitch = cand_l
                except:
                    n_lower_pitch = n_main_pitch.transpose(-1)

                n_upper = note.Note(n_upper_pitch)
                n_lower = note.Note(n_lower_pitch)
                n_main = note.Note(n_main_pitch)
                
                # Simply creating a list of prototypes won't work if we reuse them.
                # We need to create FRESH instances for each step.
                
                sub_dur = dur / 4.0
                # Turn Pattern: Upper -> Main -> Lower -> Main
                # We interpret this as pitches to create new notes from.
                turn_pitches = [n_upper.pitch, n_main.pitch, n_lower.pitch, n_main.pitch]
                
                for tp in turn_pitches:
                    tn = note.Note(tp) # New instance
                    tn.duration.quarterLength = sub_dur
                    tn.volume.velocity = vel
                    self.piano_part.insert(current_offset, tn)
                    current_offset += sub_dur
                    
            else:
                # STANDARD NOTE
                n = note.Note(temp_p)
                n.duration.quarterLength = dur
                n.volume.velocity = vel
                
                self.piano_part.insert(current_offset, n)
                current_offset += dur

            # Update State
            self.last_pitch_obj = temp_p # Update pitch object for next iteration
            self.recent_AAs.append({'aa': aa, 'pitch': temp_p.nameWithOctave})
            i += 3
            continue # Skip default increment since we handled offset above
        
        self.stream.insert(0, self.piano_part)
        return self.stream

# --- COPY OF IMPORT FUNCTION ---
def import_dna(dna_term: str, email: str = DEFAULT_EMAIL) -> tuple[str, list]:
    Entrez.email = email
    logging.info(f"'{dna_term}' için Entrez araması yapılıyor...")
    try:
        handle = Entrez.esearch(db="nuccore", term=dna_term, retmax=1)
        results = Entrez.read(handle)
        handle.close()

        id_list = results["IdList"]
        if not id_list:
            logging.warning("Veri bulunamadı, test verisi kullanılacak.")
            return "ATGCGTACGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGC", []

        logging.info(f"ID: {id_list[0]} indiriliyor...")
        handle = Entrez.efetch(
            db="nuccore", id=id_list[0], rettype="gb", retmode="text"
        )
        genom_kaydi = SeqIO.read(handle, "genbank")
        handle.close()
        
        seq_str = str(genom_kaydi.seq)[:DNA_FETCH_LENGTH]
        features = genom_kaydi.features
        return seq_str, features
        
    except Exception as e:
        logging.error(f"Hata: {e}")
        return "ATGCGTACGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGC", []

# --- VERIFICATION & MAIN ---

def verify_scenario():
    with open("verification.txt", "w") as f:
        f.write("--- RUNNING VERIFICATION SCENARIO (Section H) ---\n")
        dna_seq = "ATGGGCTTTTAA" 
        
        sonifier = DNASonifier()
        score = sonifier.process_sequence(dna_seq)
        
        f.write("\nGenerated Events:\n")
        for el in sonifier.piano_part.recurse().notesAndRests:
            offset = el.offset
            if el.isRest:
                f.write(f"Time {offset}: REST (Stop)\n")
            else:
                f.write(f"Time {offset}: Note {el.nameWithOctave}, Dur: {el.duration.quarterLength}, Vel: {el.volume.velocity}\n")

    # Expected:
    # ATG -> Skipped (Nothing at Time 0.0)
    # GGC -> Time 0.0. Gly -> C Root, Ionian (GC 100% in window?), E4.
    #        Window for GGC is GGC... (short). GC=1.0 -> Lydian actually?
    #        Wait, integration scenario says: "Say GC is 55% -> Ionian".
    #        "Leader Gly (Neutral) -> C Root".
    #        "Gly (Neutral) -> Octave 4, 3rd Degree" -> C Ionian 3rd is E. Correct.
    #        Our code calculates window dynamically. GGC... 
    #        Velocity: GGC (9 bonds) -> 120.
    #        Duration: Gly -> 0.25 (Presto).
    
    # TTT -> Phe -> GC 0% -> Phrygian.
    #        Phe (Aromatic) -> Eb Root.
    #        Phe (Hydrophobic +2.8) -> Octave 3 (Bass).
    #        Degree: Hydrophobic -> Root (1st).
    #        Eb Phrygian Root -> Eb.
    #        Result: Eb3.
    #        Velocity: TTT (6 bonds) -> 60.
    #        Duration: Phe -> 1.0.

    # TAA -> Stop -> Rest.

if __name__ == "__main__":
    import sys
    
    # 1. Run Verification Scenario
    # verify_scenario()
    
    # 2. Run Real Usage if requested
    dna_seq, features = import_dna("NM_201282.2")
    sonifier = DNASonifier()
    s = sonifier.process_sequence(dna_seq, features)
    s.write('midi', fp='dna_sonification_v4_output.mid')
    print("\nFull output written to dna_sonification_v4_output.mid")
