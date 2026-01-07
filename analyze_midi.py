from symusic import Score
import os

def analyze_midi(file_path):
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    try:
        # Load MIDI using symusic (fast parsing)
        score = Score(file_path)
        
        print(f"--- MIDI Analysis: {file_path} ---")
        print(f"Duration (ticks): {score.end()}")
        print(f"TPQ (Ticks Per Quarter): {score.ticks_per_quarter}")
        print(f"Number of Tracks: {len(score.tracks)}")
        
        total_notes = 0
        all_pitches = []
        
        for i, track in enumerate(score.tracks):
            print(f"\nTrack {i}: Program {track.program} ({'Drums' if track.is_drum else 'Melodic'})")
            print(f"  Note Count: {len(track.notes)}")
            
            if len(track.notes) > 0:
                pitches = [n.pitch for n in track.notes]
                all_pitches.extend(pitches)
                avg_pitch = sum(pitches) / len(pitches)
                min_p = min(pitches)
                max_p = max(pitches)
                print(f"  Pitch Range: {min_p} - {max_p}")
                print(f"  Avg Pitch: {avg_pitch:.1f}")
                
                # Rhythm stats
                durations = [n.duration for n in track.notes]
                avg_dur = sum(durations) / len(durations)
                print(f"  Avg Duration (ticks): {avg_dur:.1f}")
            else:
                print("  (Empty Track)")
                
            total_notes += len(track.notes)

        print("-" * 30)
        print(f"Total Notes in File: {total_notes}")
        
        if total_notes < 10:
            print("\n[VERDICT] The file is nearly empty. Something might be wrong.")
        elif len(set(all_pitches)) < 5:
             print("\n[VERDICT] Very low pitch variety (monotonic).")
        else:
             print("\n[VERDICT] File seems structurally valid and populated.")

    except Exception as e:
        print(f"Failed to analyze: {e}")

if __name__ == "__main__":
    analyze_midi("generated_NM_004048.midi")
