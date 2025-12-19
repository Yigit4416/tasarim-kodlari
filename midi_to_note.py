import sys
from music21 import converter, note, chord, stream, instrument

def midi_to_notes(midi_path):
    """
    Parses a MIDI file and prints its notes in a readable format.
    """
    try:
        print(f"Loading MIDI file: {midi_path}...")
        midi_stream = converter.parse(midi_path)
        
        print(f"{'Part':<15} | {'Offset':<8} | {'Duration':<8} | {'Note/Chord':<20} | {'Velocity'}")
        print("-" * 80)

        # Handle file with multiple parts or single stream
        try:
            parts = instrument.partitionByInstrument(midi_stream)
        except:
            parts = None

        if not parts:
            parts = [midi_stream]
        else:
            parts = parts.parts

        for part in parts:
            part_name = part.partName if part.partName else "Unknown Part"
            
            # Flat the stream to get all notes in linear time
            notes_to_parse = part.flatten().notes

            for element in notes_to_parse:
                offset = element.offset
                duration = element.duration.quarterLength
                velocity = "N/A"
                
                if isinstance(element, note.Note):
                    name = f"{element.pitch.nameWithOctave}"
                    if element.volume.velocity is not None:
                        velocity = element.volume.velocity
                elif isinstance(element, chord.Chord):
                    name = f"Common Name: {element.commonName} ({'.'.join(n.nameWithOctave for n in element.notes)})"
                    if element.volume.velocity is not None:
                        velocity = element.volume.velocity
                elif isinstance(element, note.Rest):
                    name = "Rest"
                else:
                    continue

                print(f"{part_name:<15} | {offset:<8.2f} | {duration:<8.2f} | {name:<20} | {velocity}")

    except Exception as e:
        print(f"Error parsing MIDI file: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 midi_to_note.py <MIDI_FILE>")
        sys.exit(1)
    
    midi_file = sys.argv[1]
    midi_to_notes(midi_file)
