from music21 import scale, pitch

try:
    sc = scale.MajorScale('C')
    p = pitch.Pitch('C4')
    print(f"Scale: {sc}")
    print(f"Pitch: {p}")
    
    # Check nextPitch
    try:
        next_p = sc.nextPitch(p)
        print(f"nextPitch(p) result: {next_p}")
    except AttributeError:
        print("nextPitch method NOT FOUND on scale object.")
    except Exception as e:
        print(f"nextPitch failed with error: {e}")

    # Check correct method (likely next())
    try:
        next_p = sc.next(p)
        print(f"next(p) result: {next_p}")
    except Exception as e:
        print(f"next(p) failed with error: {e}")

except ImportError:
    print("music21 not installed.")
except Exception as e:
    print(f"General error: {e}")
