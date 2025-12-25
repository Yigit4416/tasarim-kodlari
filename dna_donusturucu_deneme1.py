import math
from typing import Counter
import itertools
from Bio.Seq import Seq
from Bio import Entrez, SeqIO
from music21 import stream, note, instrument, tempo, scale, pitch, articulations
import logging
from Bio.SeqUtils import ProtParam
import random

# --- CONFIGURATION ---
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

# --- NEW CONSTANTS (From new_todo.md) ---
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


def import_dna(dna_term: str, email: str = DEFAULT_EMAIL) -> str:
    """
    Fetch DNA data from NCBI.

    Args:
        dna_term (str): The search term for the DNA sequence.
        email (str, optional): The email address for NCBI Entrez. Defaults to DEFAULT_EMAIL.

    Returns:
        str: The fetched DNA sequence or a fallback sequence in case of failure.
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
            return "ATGCGTACGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGC"  # Example fallback DNA

        logging.info(f"ID: {id_list[0]} indiriliyor...")
        handle = Entrez.efetch(
            db="nuccore", id=id_list[0], rettype="gb", retmode="text"
        )
        genom_kaydi = SeqIO.read(handle, "genbank")
        handle.close()
        return genom_kaydi.seq[:DNA_FETCH_LENGTH]
    except Exception as e:
        logging.error(f"Hata: {e}")
        return "ATGCGTACGTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGC"  # Example fallback DNA





# --- LAYERED ARCHITECTURE FUNCTIONS (2.1.1 - 2.1.6) ---


def create_parts() -> tuple[stream.Part, stream.Part, stream.Part, stream.Part, stream.Part]:
    """
    Create and return the melodic parts (Hydrophobic, Hydrophilic, Neutral), bass, and arpeggio parts.

    Returns:
        tuple: (part_hydrophobic, part_hydrophilic, part_neutral, bass_part, arpeggio_part)
    """
    # 1. Hydrophobic (Core/Basement) -> Cello
    part_hydrophobic = stream.Part()
    part_hydrophobic.id = "Hydrophobic_Core"
    part_hydrophobic.insert(0, instrument.Violoncello())

    # 2. Hydrophilic (Exterior/Active) -> Flute
    part_hydrophilic = stream.Part()
    part_hydrophilic.id = "Hydrophilic_Shell"
    part_hydrophilic.insert(0, instrument.Flute())

    # 3. Neutral (Bridge) -> Viola or Clarinet
    part_neutral = stream.Part()
    part_neutral.id = "Neutral_Bridge"
    part_neutral.insert(0, instrument.Viola())

    bass_part = stream.Part()
    bass_part.id = "Bass"
    bass_part.insert(0, instrument.Contrabass())

    arpeggio_part = stream.Part()
    arpeggio_part.id = "Arpeggio"
    arpeggio_part.insert(0, instrument.Marimba())

    return part_hydrophobic, part_hydrophilic, part_neutral, bass_part, arpeggio_part

def layer_basic_mapping(codon: str) -> note.GeneralNote:
    """
    2.1.1 Temel Katman: Amino Asit haritasına göre temel notayı belirler.
    Referans: new_todo.md - ADIM 1: Kural Seti
    """
    aa = CODON_TABLE.get(codon, 'X')
    
    # Stop kodonları için temel dönüşümde Rest (Es) döndürülür
    # Ancak asıl işlem Structural katmanda netleşir.
    if aa == '*':
        r = note.Rest()
        r.duration.quarterLength = 1.0
        return r
        
    props = AA_MUSIC_MAP.get(aa, AA_MUSIC_MAP['X'])
    n = note.Note(props['base_note'])
    n.duration.quarterLength = props['duration']
    
    # Analiz için etiketle (Eğitim verisi için önemli)
    n.addLyric(f"{codon}-{aa}")
    return n

def layer_structural_events(codon: str, note_obj: note.GeneralNote) -> note.GeneralNote:
    """
    2.1.2 Yapısal Katman: Start/Stop olayları ve özel vurgular.
    Referans: new_todo.md - Yapısal Kural
    """
    # START KODONU (ATG): Güçlü Vurgu
    if codon in START_CODONS:
        # Mevcut notayı modifiye et
        if not note_obj.isRest:
            note_obj.volume.velocity = 120 # Crash etkisi
            note_obj.addLyric("START_THEME")
            note_obj.style.color = 'red'
            # Start süresi new_todo.md'de M=2.0 olarak belirtilmişti, map'ten gelir.
            
    # STOP KODONU: Kadans (Zaten Basic layer Rest döndürdü ama burada teyit edilir)
    elif codon in STOP_CODONS:
        if not note_obj.isRest:
            return note.Rest(quarterLength=1.0) # Güvenlik ağı
        note_obj.addLyric("STOP_CADENCE")
        
    return note_obj

def layer_scientific_properties(codon: str, note_obj: note.GeneralNote) -> None:
    """
    2.1.3 Bilimsel Katman: Fizikokimyasal özelliklerin ince ayarı.
    Burada Velocity (Tuşe) GC oranına göre dinamikleştirilir.
    Referans: new_todo.md - Dinamik Kuralı
    """
    if note_obj.isRest:
        return

    # Eğer Start kodonu ise (Velocity 120), dokunma.
    if note_obj.volume.velocity is not None and note_obj.volume.velocity >= 120:
        return

    # GC Oranı Hesabı
    gc_count = codon.count('G') + codon.count('C')
    # Dinamik Harita: 0->60 (mp), 1->75 (mf), 2->90 (f), 3->105 (ff)
    velocity = 60 + (gc_count * 15)
    
    note_obj.volume.velocity = velocity

def layer_aesthetic_polish(note_obj: note.GeneralNote) -> None:
    """
    2.1.6 Estetik Katman: 'Dinlenebilirlik' iyileştirmeleri.
    Humanization (zamanlama ve tuşe varyasyonu).
    """
    if note_obj.isRest:
        return

    # 1. Velocity Humanization (±5 random)
    if note_obj.volume.velocity is not None:
        noise = random.randint(-5, 5)
        # 127 limitini ve 0 limitini koru
        new_velocity = max(10, min(127, note_obj.volume.velocity + noise))
        note_obj.volume.velocity = new_velocity

    # 2. Timing/Duration Polish (Micro-adjustments)
    # Burada notasyonel süreyi (quarterLength) değiştirmek yerine,
    # performans süresini etkileyecek parametrelerle oynayabiliriz.
    # Ancak Music21 MIDI export'ta 'offset' kaydırması yapmak complex olabilir.
    # Şimdilik sadece 'articulation' ekleyelim.
    if note_obj.duration.quarterLength < 0.5:
        note_obj.articulations.append(articulations.Staccato())
    elif note_obj.duration.quarterLength >= 1.0:
        note_obj.articulations.append(articulations.Tenuto())



def process_bass_line(dna_seq: str, bass_part: stream.Part, step_duration: float) -> None:
    """
    Bas hattını oluşturur. Re Dorian gamına sadık kalır.
    """
    current_offset = 0.0
    for i in range(0, len(dna_seq) - 2, 3):
        chunk = dna_seq[i : i+3]
        
        # Temel notayı al (layer_basic)
        root_note_obj = layer_basic_mapping(chunk)
        
        if root_note_obj.isRest:
            bass_part.insert(current_offset, note.Rest(quarterLength=step_duration))
        else:
            # Bas oktavına taşı (Genellikle C2-C3 arası)
            # Basic map C3-C5 arası veriyor. -1 veya -2 oktav.
            # Basitçe: Pitch ismini al, oktavı zorla 2 yap.
            p = root_note_obj.pitch
            p.octave = 2 
            
            b_note = note.Note(p)
            b_note.quarterLength = step_duration
            b_note.volume.velocity = BASS_VELOCITY
            bass_part.insert(current_offset, b_note)
            
        current_offset += step_duration

def process_arpeggios(dna_seq: str, arpeggio_part: stream.Part, step_duration: float) -> None:
    """
    Tekrarlayan diziler (Repeats) için Arpej üretir.
    Re Dorian gamı içinde kalarak 3'lü akor (Triad) kurar.
    """
    current_offset = 0.0
    recent_chunks = []
    HISTORY_LEN = 4

    for i in range(0, len(dna_seq) - 2, 3):
        chunk = str(dna_seq[i : i + 3])
        
        # Repeats Check
        if chunk in recent_chunks:
            # Temel notayı bul
            root_obj = layer_basic_mapping(chunk)
            
            if not root_obj.isRest:
                # 1. Kök Ses (Root)
                p1 = root_obj.pitch
                
                # 2. Gam içinde 3. derece ve 5. dereceyi bul
                # music21 scale.next() kullanarak
                try:
                    p2 = DORIAN_SCALE.next(p1, direction='ascending', stepSize=2) # 3rd
                    p3 = DORIAN_SCALE.next(p2, direction='ascending', stepSize=2) # 5th
                except:
                    # Fallback if scale logic fails (should not happen in D-Dorian range)
                    p2 = p1.transpose(3) # Minor 3rd approx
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

def process_dna_sequence(
    dna_seq: str,
    part_hydrophobic: stream.Part,
    part_hydrophilic: stream.Part,
    part_neutral: stream.Part
) -> None:
    """
    YENİ PİPELİNE: Katmanlı Mimariyi Çalıştırır ve uygun enstrümana dağıtır.
    """
    current_offset = 0.0

    for i in range(0, len(dna_seq) - 2, 3):
        codon = str(dna_seq[i : i + 3])
        
        # --- PIPELINE START ---
        
        # 1. TEMEL KATMAN (Basic Mapping)
        note_obj = layer_basic_mapping(codon)
        
        # Hangi gruba ait olduğunu bul
        aa = CODON_TABLE.get(codon, 'X')
        props = AA_MUSIC_MAP.get(aa, AA_MUSIC_MAP['X'])
        group = props.get('group', 'neutral')

        # 2. YAPISAL KATMAN (Structural Events)
        note_obj = layer_structural_events(codon, note_obj)
        
        # 3. BİLİMSEL KATMAN (Scientific Properties)
        layer_scientific_properties(codon, note_obj)
        
        # 4. ESTETİK KATMAN (Aesthetic Polish)
        layer_aesthetic_polish(note_obj)
        
        # --- PIPELINE END ---
        
        # Partisyona Ekleme (Routing)
        # Hangi parta eklersek ekleyelim, offset aynı olmalı.
        # Diğer partlar için bu zaman dilimi "boş" (Rest) kalmalı mı?
        # Music21'de 'insert' absolute time ile çalışır.
        # Eşzamanlılık sağlamak için sadece ilgili parta eklemek yeterlidir,
        # diğerleri susar.
        
        if group == 'hydrophobic':
            part_hydrophobic.insert(current_offset, note_obj)
        elif group == 'hydrophilic':
            part_hydrophilic.insert(current_offset, note_obj)
        else:
            part_neutral.insert(current_offset, note_obj)
        
        # Zamanı İlerlet
        current_offset += note_obj.duration.quarterLength


def dna_to_midi_drone(dna_seq: str, filename: str = "dna_continuous_flow.midi") -> None:
    """
    Convert a DNA sequence to a MIDI file.

    Args:
        dna_seq (str): The DNA sequence to convert.
        filename (str, optional): The name of the output MIDI file. Defaults to "dna_continuous_flow.midi".
    """
    logging.info(f"\nİşlenen DNA Uzunluğu: {len(dna_seq)} baz")
    logging.info("Mod: Kesintisiz Akış (Drone Effect)")

    score = stream.Score()
    # BPM için başka bir şey deneyebiliriz
    score.insert(0, tempo.MetronomeMark(number=TEMPO_BPM))

    p_hydrophobic, p_hydrophilic, p_neutral, bass_part, arpeggio_part = create_parts()
    
    process_dna_sequence(dna_seq, p_hydrophobic, p_hydrophilic, p_neutral)
    process_bass_line(dna_seq, bass_part, PIANO_STEP_DURATION)
    process_arpeggios(dna_seq, arpeggio_part, PIANO_STEP_DURATION)
    
    print(f"Entropi: {calculate_entropy(dna_seq)}")

    score.insert(0, p_hydrophobic)
    score.insert(0, p_hydrophilic)
    score.insert(0, p_neutral)
    score.insert(0, bass_part)
    score.insert(0, arpeggio_part)

    try:
        score.write("midi", fp=filename)
        logging.info(f"\nDosya '{filename}' oluşturuldu.")
    except Exception as e:
        logging.error(f"Hata: {e}")


if __name__ == "__main__":

    dna_seq = import_dna("U49845")

    dna_to_midi_drone(dna_seq)

