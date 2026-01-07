import math
from typing import Counter
import itertools
from Bio.Seq import Seq
from Bio import Entrez, SeqIO
from music21 import stream, note, instrument, tempo, scale, pitch, articulations
import logging
from Bio.SeqUtils import ProtParam

# --- CONFIGURATION & CONSTANTS ---
DEFAULT_EMAIL = "buraya kendi mailini koy"
DNA_FETCH_LENGTH = 600
TEMPO_BPM = 100
PIANO_STEP_DURATION = 1.0
ALERT_DURATION = 8.0
PIANO_VELOCITY = 70
BASS_VELOCITY = 60
ALERT_START_VELOCITY = 85
ALERT_STOP_VELOCITY = 90
ARPEGGIO_VELOCITY = 65
ARPEGGIO_DURATION = 0.25  # 16th notes
OCTAVES = [3, 4, 5]
NOTE_NAMES = ["C", "D", "E", "F", "G", "A", "B"]
BASS_MAP = {"A": "A1", "T": "G1", "C": "C2", "G": "D2"}
START_CODONS = ["ATG"]
STOP_CODONS = ["TAG", "TAA", "TGA"]
WINDOW_SIZE = 12  # Base pairs for Mode calculation window

# Re Dorian: D, E, F, G, A, B, C
DORIAN_SCALE = scale.DorianScale('D')

# Rapor Bölüm 1.3.1: Fizikokimyasal özelliklere dayalı eşleştirme
AA_MUSIC_MAP = {
    # GRUP 1: HİDROFOBİK (İçerde saklananlar) -> KALIN OKTAV (3)
    'F': {'base_note': 'D3', 'duration': 0.5, 'group': 'hydrophobic'},  # Phe
    'L': {'base_note': 'E3', 'duration': 0.5, 'group': 'hydrophobic'},  # Leu
    'I': {'base_note': 'F3', 'duration': 0.5, 'group': 'hydrophobic'},  # Ile
    'V': {'base_note': 'G3', 'duration': 0.5, 'group': 'hydrophobic'},  # Val
    'W': {'base_note': 'A2', 'duration': 1.0, 'group': 'hydrophobic'},  # Trp (Büyük, Nadir)
    'Y': {'base_note': 'B2', 'duration': 0.75,'group': 'hydrophobic'},  # Tyr
    'M': {'base_note': 'D4', 'duration': 2.0, 'group': 'hydrophobic'},  # Met (Start - Özel)
    
    # GRUP 2: HİDROFİLİK (Dışarıda, suyu sevenler) -> TİZ OKTAV (5)
    'K': {'base_note': 'E5', 'duration': 0.25, 'group': 'hydrophilic'}, # Lys (Hızlı/Enerjik)
    'R': {'base_note': 'F5', 'duration': 0.25, 'group': 'hydrophilic'}, # Arg
    'H': {'base_note': 'G5', 'duration': 0.5, 'group': 'hydrophilic'},  # His
    'D': {'base_note': 'A5', 'duration': 1.0, 'group': 'hydrophilic'},  # Asp (Uzun)
    'E': {'base_note': 'B5', 'duration': 1.0, 'group': 'hydrophilic'},  # Glu
 
    # GRUP 3: POLAR / NÖTR (Dengeleyiciler) -> ORTA OKTAV (4)
    'S': {'base_note': 'A3', 'duration': 0.5,  'group': 'neutral'},    # Ser
    'P': {'base_note': 'B3', 'duration': 0.25, 'group': 'neutral'},    # Pro
    'T': {'base_note': 'C4', 'duration': 0.5,  'group': 'neutral'},    # Thr
    'A': {'base_note': 'D4', 'duration': 0.5,  'group': 'neutral'},    # Ala
    'G': {'base_note': 'E4', 'duration': 0.25, 'group': 'neutral'},    # Gly
    'N': {'base_note': 'F4', 'duration': 0.5,  'group': 'neutral'},    # Asn
    'Q': {'base_note': 'G4', 'duration': 0.75, 'group': 'neutral'},    # Gln
    'C': {'base_note': 'A4', 'duration': 0.5,  'group': 'neutral'},    # Cys
    
    # BİLİNMEYENLER İÇİN DEFAULT
    'X': {'base_note': 'D4', 'duration': 0.5, 'group': 'neutral'} 
}

# --- 1. MUSICAL MODES (Scales) ---
# Offsets from Root: Major Scale Pattern W-W-H-W-W-W-H
# We will construct these dynamically based on Root, but here are the interval patterns.
SCALE_INTERVALS = {
    'Lydian':     ['P1', 'M2', 'M3', 'A4', 'P5', 'M6', 'M7'],      # #4
    'Ionian':     ['P1', 'M2', 'M3', 'P4', 'P5', 'M6', 'M7'],      # Major
    'Mixolydian': ['P1', 'M2', 'M3', 'P4', 'P5', 'M6', 'm7'],      # b7
    'Dorian':     ['P1', 'M2', 'm3', 'P4', 'P5', 'M6', 'm7'],      # b3, b7
    'Aeolian':    ['P1', 'M2', 'm3', 'P4', 'P5', 'm6', 'm7'],      # Minor (b3, b6, b7)
    'Phrygian':   ['P1', 'm2', 'm3', 'P4', 'P5', 'm6', 'm7'],      # b2, b3, b6, b7
    'Locrian':    ['P1', 'm2', 'm3', 'P4', 'd5', 'm6', 'm7'],      # b2, b3, b5, b6, b7
    'WholeTone':  ['P1', 'M2', 'M3', 'A4', 'A5', 'A6']             # 6 notes only
}

# --- 2. ROOT NOTE MAPPING (Chemical Groups -> Circle of Fifths) ---
AA_ROOT_MAP = {
    # Neutral/Center -> C
    'G': 'C', 'S': 'C',
    # 1 Sharp -> G
    'A': 'G', 'T': 'G',
    # 2 Sharps -> D (Hydrophobic)
    'V': 'D', 'L': 'D',
    # 3 Sharps -> A (Hydrophobic)
    'I': 'A', 'M': 'A',
    # 4 Sharps -> E (Positively Charged)
    'K': 'E', 'R': 'E',
    # 1 Flat -> F (Negatively Charged)
    'D': 'F', 'E': 'F',
    # 2 Flats -> Bb (Amide)
    'N': 'B-', 'Q': 'B-', # music21 uses B- for Bb
    # 3 Flats -> Eb (Aromatic)
    'F': 'E-', 'Y': 'E-',
    # 4 Flats -> Ab (Heavy/Sulfur)
    'W': 'A-', 'C': 'A-',
    # Weak Positive -> B
    'H': 'B',
    # Start -> C
    'START': 'C'
}

# --- 3. RHYTHM MAPPING (Molecular Weight -> Duration) ---
# Weights in Daltons approx.
AA_WEIGHTS = {
    'W': 204, 'Y': 181, 'R': 174, # Heavy -> Half Note (2.0)
    'F': 165, 'H': 155, 'M': 149, # Heavy/Medium -> Quarter (1.0)
    'L': 131, 'I': 131, 'K': 146, 'E': 147, 'Q': 146, # Medium -> Quarter (1.0)
    'D': 133, 'N': 132, 'C': 121, 'T': 119, 'P': 115, 'V': 117, # Medium/Light -> Eighth (0.5)
    'S': 105, 'A': 89,  'G': 75   # Light -> Sixteenth (0.25)
}

def get_duration_from_weight(amino_acid):
    weight = AA_WEIGHTS.get(amino_acid, 110)
    if weight > 170: return 2.0
    if weight >= 130: return 1.0
    if weight >= 90: return 0.5
    return 0.25

# --- 4. OCTAVE & MELODY MAPPING (Hydrophobicity -> Kyte-Doolittle) ---
KYTE_DOOLITTLE = {
    'I': 4.5, 'V': 4.2, 'L': 3.8, 'F': 2.8, 'C': 2.5,
    'M': 1.9, 'A': 1.8, 'G': -0.4, 'T': -0.7, 'S': -0.8,
    'W': -0.9, 'Y': -1.3, 'P': -1.6, 'H': -3.2, 'E': -3.5,
    'Q': -3.5, 'D': -3.5, 'N': -3.5, 'K': -3.9, 'R': -4.5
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


# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# --- SCIENTIFIC LOGIC FUNCTIONS ---

def calculate_velocity_hbonds(codon: str) -> int:
    """
    Calculates dynamic velocity based on Hydrogen Bonds.
    G-C = 3 bonds, A-T = 2 bonds.
    Formula: Base(60) + (TotalBonds - 6) * 20
    """
    if codon == 'ATG': return 127 # Accent for Start
    
    gc = codon.count('G') + codon.count('C')
    at = codon.count('A') + codon.count('T')
    total_bonds = (gc * 3) + (at * 2)
    
    # Min 6 bonds (AAA) -> 60
    # Max 9 bonds (GGG) -> 120
    velocity = 60 + ((total_bonds - 6) * 20)
    return max(0, min(127, velocity))

def determine_mode_and_root(dna_window: str, region_type: str = "EXON") -> tuple[str, str]:
    """
    Determines the Musical Mode and Root Note for a DNA window based on Priority Layers.
    
    Returns:
        (mode_name, root_note_name)
    """
    # Layer 1: Critical Events (Check first codon of window)
    first_codon = dna_window[:3]
    if first_codon == "ATG":
        return "Ionian", "C" # Start -> C Major
    if first_codon in STOP_CODONS:
        return "Aeolian", "C" # Stop -> C Minor
        
    # Layer 2: Mutation/Locrian check handled implicitly if 'N' exists
    if 'N' in dna_window:
        return "Locrian", "B" # Mutation

    # Layer 3: Regional Function
    if region_type == "INTRON":
        # Root is ambiguous in Whole Tone, let's pick C for consistency or first AA
        return "WholeTone", "C" 
    if region_type == "PROMOTER":
         # Root could be determined by first AA
         aa_char = CODON_TABLE.get(first_codon, 'X')
         root = AA_ROOT_MAP.get(aa_char, 'C')
         return "Mixolydian", root

    # Layer 4: Thermodynamic / GC Content (Default Exon)
    gc_count = dna_window.count('G') + dna_window.count('C')
    gc_ratio = gc_count / len(dna_window) if len(dna_window) > 0 else 0
    
    # Determine Root from First AA
    aa_char = CODON_TABLE.get(first_codon, 'X')
    root = AA_ROOT_MAP.get(aa_char, 'C') # Default center C

    if gc_ratio > 0.65:
        mode = "Lydian"
    elif gc_ratio >= 0.50:
        mode = "Ionian"
    elif gc_ratio >= 0.35:
        mode = "Dorian"
    elif gc_ratio >= 0.20:
        mode = "Aeolian"
    else:
        mode = "Phrygian"
        
    return mode, root

def get_melody_note_and_octave(amino_acid: str, root_note_str: str, mode_name: str) -> note.Note:
    """
    Selects the specific melody note pitch based on Hydrophobicity and Scale Degree.
    """
    # 1. Get Hydrophobicity
    hydro_val = KYTE_DOOLITTLE.get(amino_acid, 0.0)
    
    # 2. Determine Scale Degree (0-based index in scale: 0=Root, 1=2nd, etc.)
    # High Hydrophobicity (>2.5) -> Root (0) or 5th (4)
    # Neutral -> 3rd (2) or 4th (3)
    # Hydrophilic -> 6th (5), 2nd (1), 7th (6)
    
    if hydro_val > 2.5: degree_idx = 0   # Root (Stable)
    elif hydro_val > 0.0: degree_idx = 4 # 5th (Dominant)
    elif hydro_val > -1.0: degree_idx = 2 # 3rd (Emotional)
    elif hydro_val > -2.0: degree_idx = 3 # 4th (Subdominant)
    elif hydro_val > -3.5: degree_idx = 5 # 6th
    elif hydro_val > -3.8: degree_idx = 1 # 2nd (Tension)
    else: degree_idx = 6 # 7th (Leading Tone/Max Tension)
    
    # 3. Determine Octave
    # +4.5 (Hydrophobic) -> Octave 2
    # -4.5 (Hydrophilic) -> Octave 6
    octave = 4
    if hydro_val > 2.0: octave = 2
    elif hydro_val > 0.0: octave = 3
    elif hydro_val > -2.0: octave = 4
    elif hydro_val > -4.0: octave = 5
    else: octave = 6

    # 4. Construct Scale and Pick Note
    try:
        if mode_name == 'WholeTone':
            sc = scale.WholeToneScale(root_note_str)
        elif mode_name == 'Lydian': sc = scale.LydianScale(root_note_str)
        elif mode_name == 'Ionian': sc = scale.MajorScale(root_note_str)
        elif mode_name == 'Mixolydian': sc = scale.MixolydianScale(root_note_str)
        elif mode_name == 'Dorian': sc = scale.DorianScale(root_note_str)
        elif mode_name == 'Aeolian': sc = scale.MinorScale(root_note_str)
        elif mode_name == 'Phrygian': sc = scale.PhrygianScale(root_note_str)
        elif mode_name == 'Locrian': sc = scale.LocrianScale(root_note_str)
        else: sc = scale.MajorScale(root_note_str) # Fallback
        
        # music21 scale degrees are 1-based (1=Root).
        p = sc.pitchFromDegree(degree_idx + 1)
        
        # Force the calculated octave
        # NOTE: If we just set octave, we might lose the accidentals relative to C4 if not careful,
        # but p.nameWithOctave replacement is safe for pitch class.
        p.octave = octave
        
        curr_note = note.Note(p)
        return curr_note
        
    except Exception as e:
        print(f"Error generating note for {root_note_str} {mode_name}: {e}")
        return note.Note("C4") # Fallback


def import_dna(dna_term: str, email: str = DEFAULT_EMAIL) -> tuple[str, list]:
    """
    Fetch DNA data from NCBI.
    Returns:
        (sequence_string, features_list)
    """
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
        
        # DNA_FETCH_LENGTH limitini uygula
        seq_str = str(genom_kaydi.seq)[:DNA_FETCH_LENGTH]
        features = genom_kaydi.features
        
        return seq_str, features
        
    except Exception as e:
        logging.error(f"Hata: {e}")
        return "ATGCGTACGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGC", []





# --- LAYERED ARCHITECTURE FUNCTIONS (2.1.1 - 2.1.6) ---


def create_parts() -> tuple[stream.Part, stream.Part, stream.Part, stream.Part, stream.Part]:
    """
    Create and return the melodic parts (Hydrophobic, Hydrophilic, Neutral), bass, and arpeggio parts.

    Returns:
        tuple: (part_hydrophobic, part_hydrophilic, part_neutral, bass_part, arpeggio_part)
    """
    # 1. Hydrophobic (Core/Basement) -> Piano
    part_hydrophobic = stream.Part()
    part_hydrophobic.id = "Hydrophobic_Core"
    part_hydrophobic.insert(0, instrument.Piano())

    # 2. Hydrophilic (Exterior/Active) -> Piano
    part_hydrophilic = stream.Part()
    part_hydrophilic.id = "Hydrophilic_Shell"
    part_hydrophilic.insert(0, instrument.Piano())

    # 3. Neutral (Bridge) -> Piano
    part_neutral = stream.Part()
    part_neutral.id = "Neutral_Bridge"
    part_neutral.insert(0, instrument.Piano())

    bass_part = stream.Part()
    bass_part.id = "Bass"
    bass_part.insert(0, instrument.Piano())

    arpeggio_part = stream.Part()
    arpeggio_part.id = "Arpeggio"
    arpeggio_part.insert(0, instrument.Piano())

    return part_hydrophobic, part_hydrophilic, part_neutral, bass_part, arpeggio_part

# NOTE: Old layer functions (layer_basic_mapping, etc.) are superseded by the new integrated logic 
# but kept here if we want to reuse small parts. The main logic moves to process_dna_sequence.


def process_bass_line(dna_seq: str, bass_part: stream.Part, step_duration: float) -> None:
    """
    Bas hattını oluşturur. Re Dorian gamına sadık kalır.
    """
    current_offset = 0.0
    for i in range(0, len(dna_seq) - 2, 3):
        chunk = dna_seq[i : i+3]
        
        # Basit bir mantıkla devam et veya yeni root mantığını buraya da uygula
        # Şimdilik basic mapping korundu ama velocity güncellenebilir.
        
        # Determine Root directly from first AA logic to match melody?
        aa = CODON_TABLE.get(chunk, 'X')
        root_str = AA_ROOT_MAP.get(aa, 'C') # Fallback C
        
        if aa == '*':
             bass_part.insert(current_offset, note.Rest(quarterLength=step_duration))
        else:
            n = note.Note(root_str + "2") # Force octave 2
            n.quarterLength = step_duration
            n.volume.velocity = BASS_VELOCITY
            bass_part.insert(current_offset, n)
            
        current_offset += step_duration

def process_arpeggios(dna_seq: str, arpeggio_part: stream.Part, step_duration: float) -> None:
    """
    Tekrarlayan diziler (Repeats) için Arpej üretir.
    """
    current_offset = 0.0
    recent_chunks = []
    HISTORY_LEN = 4

    for i in range(0, len(dna_seq) - 2, 3):
        chunk = str(dna_seq[i : i + 3])
        
        # Repeats Check
        if chunk in recent_chunks:
            aa = CODON_TABLE.get(chunk, 'X')
            root_str = AA_ROOT_MAP.get(aa, 'C')
            
            p1 = pitch.Pitch(root_str + "4")
            # Simple Triad building
            p2 = p1.transpose(4) # Major 3rd approx
            p3 = p1.transpose(7) # Perfect 5th
            
            arpeggio_pitches = [p1, p2, p3]
            
            local_offset = 0.0
            for p in arpeggio_pitches:
                an = note.Note(p)
                an.quarterLength = ARPEGGIO_DURATION
                an.volume.velocity = ARPEGGIO_VELOCITY
                arpeggio_part.insert(current_offset + local_offset, an)
                local_offset += ARPEGGIO_DURATION
        
        # Update history
        recent_chunks.append(chunk)
        if len(recent_chunks) > HISTORY_LEN:
            recent_chunks.pop(0)
            
        current_offset += step_duration

def calculate_entropy(dna_seq: str) -> float:
    """
    Calculate the Shannon entropy of a DNA sequence.

    **Args**:
        dna_seq (str): The DNA sequence to calculate entropy for.

    **Returns**:
        float: The Shannon entropy of the DNA sequence.
    """
    if not dna_seq:
        return 0.0
    counts = Counter(dna_seq)
    entropy = 0.0
    for count in counts.values():
        p = count / len(dna_seq)
        entropy -= p * math.log2(p)
    return entropy

def get_region_type(index: int, features: list) -> str:
    """
    Start index'e göre gen bölgesini (EXON, INTRON, PROMOTER) bulur.
    Genbank feature'ları genellikle 0-based veya 1-based, BioPython 0-based handle eder.
    """
    if not features:
        return "EXON" # Varsayılan
        
    for f in features:
        # Kodlayan bölge (CDS) -> EXON gibi davran
        if f.type == 'CDS':
            # location start/end check
            if f.location.start <= index < f.location.end:
                return "EXON"
        elif f.type == 'gene':
            if f.location.start <= index < f.location.end:
                return "INTRON" # Gene içinde ama CDS değilse Intron varsayalım (basitleştirme)
        # Promoter genellikle 'promoter' veya 'regulatory' diye etiketlenir
        elif f.type in ['promoter', 'regulatory']:
            if f.location.start <= index < f.location.end:
                return "PROMOTER"
                
    return "EXON" # Bulunamazsa Exon varsayılabilir (veya Intergenic)

def process_dna_sequence(
    dna_seq: str,
    part_hydrophobic: stream.Part,
    part_hydrophilic: stream.Part,
    part_neutral: stream.Part,
    bass_part: stream.Part,
    features: list = None
) -> None:
    """
    YENİ PİPELİNE: Window-Based Scientific Sonification.
    """
    current_offset = 0.0
    
    # Process in Windows
    for w_start in range(0, len(dna_seq), WINDOW_SIZE):
        window_seq = dna_seq[w_start : w_start + WINDOW_SIZE]
        if len(window_seq) < 3: break
        
        # 1. Determine Window Context (Mode & Root)
        region_type = get_region_type(w_start, features if features else [])
        mode_name, root_note_str = determine_mode_and_root(window_seq, region_type)
        
        logging.info(f"Window {w_start}: Mode={mode_name}, Root={root_note_str}, Region={region_type}")
        
        # Capture start time for Drone
        window_start_time = current_offset
        
        # 2. Process Codons in Window
        for i in range(0, len(window_seq) - 2, 3):
            codon = window_seq[i : i+3]
            aa = CODON_TABLE.get(codon, 'X')
            
            # --- NOTE GENERATION ---
            
            # A. Pitch (Melody from Hydrophobicity)
            note_obj = get_melody_note_and_octave(aa, root_note_str, mode_name)
            
            # B. Duration (Rhythm from Molecular Weight)
            dur = get_duration_from_weight(aa)
            note_obj.duration.quarterLength = dur
            
            # C. Velocity (Dynamics from H-Bonds)
            vel = calculate_velocity_hbonds(codon)
            note_obj.volume.velocity = vel
            
            # D. Special Handling (Start/Stop)
            if codon in START_CODONS:
                note_obj.addLyric("START")
                note_obj.style.color = 'red'
            if codon in STOP_CODONS:
                # Stop should create a pause or cadence?
                # Let's make it a Rest for now, or a long note.
                # User prompted "Major/Minor Cadence".
                # For simplicity, keeping it as a Rest or resolved note.
                # If we convert to Rest, we lose the pitch.
                # Let's keep the pitch but make it long?
                # "Do Minör (Stop) kadansı uygula".
                # note_obj = note.Chord(['C4', 'E-4', 'G4']) ?
                # Keeping simple note for now.
                note_obj = note.Rest(quarterLength=1.0)
                note_obj.addLyric("STOP")

            # E. Aesthetic/Structural Polish (Simple articulation)
            if not note_obj.isRest:
                if dur < 0.5:
                    note_obj.articulations.append(articulations.Staccato())
                elif dur >= 2.0:
                    note_obj.articulations.append(articulations.Tenuto())

            # --- ROUTING ---
            # Route to instruments based on Hydrophobic Group
            props = AA_MUSIC_MAP.get(aa, AA_MUSIC_MAP['X'])
            group = props.get('group', 'neutral')
            
            if group == 'hydrophobic':
                part_hydrophobic.insert(current_offset, note_obj)
            elif group == 'hydrophilic':
                part_hydrophilic.insert(current_offset, note_obj)
            else:
                part_neutral.insert(current_offset, note_obj)
            
            # Advance Time
            current_offset += dur
            
        # 3. Add Drone Bass for the Window
        window_duration = current_offset - window_start_time
        if window_duration > 0:
            # Root note in lower octave (e.g. 2 or 1)
            drone_pitch = root_note_str + "2"
            drone_note = note.Note(drone_pitch)
            drone_note.duration.quarterLength = window_duration
            drone_note.volume.velocity = BASS_VELOCITY
            drone_note.addLyric(f"Mode:{mode_name}")
            
            bass_part.insert(window_start_time, drone_note)


def dna_to_midi_drone(dna_seq: str, features: list, filename: str = "dna_continuous_flow.midi") -> None:
    """
    Convert a DNA sequence to a MIDI file.

    Args:
        dna_seq (str): The DNA sequence to convert.
        features (list): Genbank features list.
        filename (str, optional): The name of the output MIDI file. Defaults to "dna_continuous_flow.midi".
    """
    logging.info(f"\nİşlenen DNA Uzunluğu: {len(dna_seq)} baz")
    logging.info("Mod: Bilimsel Sonifikasyon (Scientific Sonification v2)")

    score = stream.Score()
    # BPM için başka bir şey deneyebiliriz
    score.insert(0, tempo.MetronomeMark(number=TEMPO_BPM))

    p_hydrophobic, p_hydrophilic, p_neutral, bass_part, arpeggio_part = create_parts()
    
    process_dna_sequence(dna_seq, p_hydrophobic, p_hydrophilic, p_neutral, bass_part, features)
    
    print(f"Entropi: {calculate_entropy(dna_seq)}")

    score.insert(0, p_hydrophobic)
    score.insert(0, p_hydrophilic)
    score.insert(0, p_neutral)
    score.insert(0, bass_part)
    # score.insert(0, arpeggio_part) # Arpeggio currently unused/unsynced

    try:
        score.write("midi", fp=filename)
        logging.info(f"\nDosya '{filename}' oluşturuldu.")
    except Exception as e:
        logging.error(f"Hata: {e}")


if __name__ == "__main__":

    dna_seq, features = import_dna("NM_201282.2")

    dna_to_midi_drone(dna_seq, features)
