import itertools
from Bio.Seq import Seq
from Bio import Entrez, SeqIO
from music21 import stream, note, instrument, tempo
import logging

# --- CONFIGURATION ---
DEFAULT_EMAIL = "y.ozdemir44@hotmail.com"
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


def nota_eslestirici():
    """Nota haritasını oluşturur"""
    bases = ["A", "C", "G", "T"]
    combinations = ["".join(p) for p in itertools.product(bases, repeat=4)]

    dna_codon_map = {}
    for i, seq in enumerate(combinations):
        note_val = NOTE_NAMES[i % len(NOTE_NAMES)] + str(OCTAVES[i % len(OCTAVES)])
        dna_codon_map[seq] = note_val
    return dna_codon_map


def create_parts() -> tuple[stream.Part, stream.Part, stream.Part, stream.Part]:
    """
    Create and return the piano, bass, and alert parts.

    Returns:
        tuple[stream.Part, stream.Part, stream.Part, stream.Part]: The piano, bass, alert, and arpeggio parts.
    """
    piano_part = stream.Part()
    piano_part.id = "Piano"
    piano_part.insert(0, instrument.Piano())

    bass_part = stream.Part()
    bass_part.id = "Bass"
    bass_part.insert(0, instrument.Contrabass())

    alert_part = stream.Part()
    alert_part.id = "Alert Pad"
    alert_part.insert(0, instrument.StringInstrument())

    arpeggio_part = stream.Part()
    arpeggio_part.id = "Arpeggio"
    arpeggio_part.insert(0, instrument.Marimba())

    return piano_part, bass_part, alert_part, arpeggio_part


def add_piano_note(piano_part: stream.Part, mapping: dict[str, str], chunk: str, offset: float, step_duration: float) -> None:
    """
    Add a piano note to the piano part.

    Args:
        piano_part (stream.Part): The piano part to add the note to.
        mapping (dict[str, str]): The mapping of DNA chunks to notes.
        chunk (str): The DNA chunk to process.
        offset (float): The offset to insert the note at.
        step_duration (float): The duration of the note.
    """
    n_val = mapping.get(chunk, "C4")
    p_note = note.Note(n_val)
    p_note.quarterLength = step_duration
    p_note.volume.velocity = PIANO_VELOCITY
    piano_part.insert(offset, p_note)


def add_bass_note(bass_part: stream.Part, chunk: str, offset: float, step_duration: float) -> None:
    """
    Add a bass note to the bass part.

    Args:
        bass_part (stream.Part): The bass part to add the note to.
        chunk (str): The DNA chunk to process.
        offset (float): The offset to insert the note at.
        step_duration (float): The duration of the note.
    """
    b_root = BASS_MAP.get(chunk[0], "C2")
    b_note = note.Note(b_root)
    b_note.quarterLength = step_duration
    b_note.volume.velocity = BASS_VELOCITY
    bass_part.insert(offset, b_note)


def add_alert_note(alert_part: stream.Part, triplet: str, offset: float, alert_duration: float) -> str | None:
    """
    Add an alert note to the alert part if the triplet is a start/stop codon.

    Args:
        alert_part (stream.Part): The alert part to add the note to.
        triplet (str): The DNA triplet to process.
        offset (float): The offset to insert the note at.
        alert_duration (float): The duration of the alert note.

    Returns:
        str | None: The type of signal ("START" or "STOP") or None if no signal.
    """
    if triplet in START_CODONS:
        alert_note = note.Note("C6")
        alert_note.quarterLength = alert_duration
        alert_note.volume.velocity = ALERT_START_VELOCITY
        alert_part.insert(offset, alert_note)
        return "START"
    elif triplet in STOP_CODONS:
        alert_note = note.Note("C3")
        alert_note.quarterLength = alert_duration
        alert_note.volume.velocity = ALERT_STOP_VELOCITY
        alert_part.insert(offset, alert_note)
        return "STOP"
    return None


def process_arpeggios(dna_seq: str, arpeggio_part: stream.Part, mapping: dict[str, str], step_duration: float) -> None:
    """
    Process the DNA sequence and add arpeggio notes for repeating patterns.

    Args:
        dna_seq (str): The DNA sequence.
        arpeggio_part (stream.Part): The arpeggio part.
        mapping (dict[str, str]): DNA to Note mapping.
        step_duration (float): Step duration (for offset calculation).
    """
    current_offset = 0.0
    recent_chunks = []
    HISTORY_LEN = 4  # Look back N chunks

    for i in range(0, len(dna_seq) - 3, 4):
        chunk = str(dna_seq[i : i + 4])
        
        # Check for repeats
        if chunk in recent_chunks:
            # Add Arpeggio Pattern
            base_note_name = mapping.get(chunk, "C4")
            n = note.Note(base_note_name)
            # Major triad arpeggio (Root, 3rd, 5th)
            pitches = [n.pitch.nameWithOctave, n.pitch.transpose(4).nameWithOctave, n.pitch.transpose(7).nameWithOctave]
            
            local_offset = 0.0
            for p_name in pitches:
                arp_note = note.Note(p_name)
                arp_note.quarterLength = ARPEGGIO_DURATION
                arp_note.volume.velocity = ARPEGGIO_VELOCITY
                arpeggio_part.insert(current_offset + local_offset, arp_note)
                local_offset += ARPEGGIO_DURATION
        
        # Update history
        recent_chunks.append(chunk)
        if len(recent_chunks) > HISTORY_LEN:
            recent_chunks.pop(0)
            
        current_offset += step_duration


def process_dna_sequence(
    dna_seq: str,
    piano_part: stream.Part,
    bass_part: stream.Part,
    alert_part: stream.Part,
    mapping: dict[str, str],
    step_duration: float,
    alert_duration: float,
) -> None:
    """
    Process the DNA sequence and add notes to the parts.

    Args:
        dna_seq (str): The DNA sequence to process.
        piano_part (stream.Part): The piano part to add notes to.
        bass_part (stream.Part): The bass part to add notes to.
        alert_part (stream.Part): The alert part to add notes to.
        mapping (dict[str, str]): The mapping of DNA chunks to notes.
        step_duration (float): The duration of each step.
        alert_duration (float): The duration of alert notes.
    """
    current_offset = 0.0
    recent_chunks = []
    HISTORY_LEN = 4

    for i in range(0, len(dna_seq) - 3, 4):
        chunk = str(dna_seq[i : i + 4])
        triplet = chunk[:3]

        # Check for repeats (Arpeggio Condition)
        if chunk in recent_chunks:
            # Arpeggio aktifken piyano (blok akor) ÇALINMAZ.
            pass
        else:
            add_piano_note(piano_part, mapping, chunk, current_offset, step_duration)

        add_bass_note(bass_part, chunk, current_offset, step_duration)
        add_alert_note(alert_part, triplet, current_offset, alert_duration)

        # Update history to match process_arpeggios logic
        recent_chunks.append(chunk)
        if len(recent_chunks) > HISTORY_LEN:
            recent_chunks.pop(0)

        current_offset += step_duration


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

    piano_part, bass_part, alert_part, arpeggio_part = create_parts()
    mapping = nota_eslestirici()

    process_dna_sequence(dna_seq, piano_part, bass_part, alert_part, mapping, step_duration=PIANO_STEP_DURATION, alert_duration=ALERT_DURATION)
    process_arpeggios(dna_seq, arpeggio_part, mapping, step_duration=PIANO_STEP_DURATION)

    score.insert(0, piano_part)
    score.insert(0, bass_part)
    score.insert(0, alert_part)
    score.insert(0, arpeggio_part)

    try:
        score.write("midi", fp=filename)
        logging.info(f"\nDosya '{filename}' oluşturuldu.")
    except Exception as e:
        logging.error(f"Hata: {e}")


if __name__ == "__main__":

    dna_seq = import_dna("SARS CoV")

    dna_to_midi_drone(dna_seq)

