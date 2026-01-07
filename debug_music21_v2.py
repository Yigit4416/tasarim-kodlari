from music21 import scale, pitch, note

def test_scale_method(sc, p, method_name):
    print(f"Testing {method_name} with scale {sc.name} and pitch {p}")
    try:
        if method_name == 'nextPitch':
            res = sc.nextPitch(p)
        elif method_name == 'next':
            res = sc.next(p)
        print(f"  Result: {res}")
    except Exception as e:
        print(f"  Error: {e}")

try:
    c_major = scale.MajorScale('C')
    p_c4 = pitch.Pitch('C4')
    p_c_sharp4 = pitch.Pitch('C#4') # Not in C Major

    print("--- C Major Scale ---")
    test_scale_method(c_major, p_c4, 'nextPitch')
    test_scale_method(c_major, p_c4, 'next')
    
    test_scale_method(c_major, p_c_sharp4, 'nextPitch')
    test_scale_method(c_major, p_c_sharp4, 'next')

    locrian = scale.LocrianScale('C')
    print("\n--- Locrian Scale ---")
    test_scale_method(locrian, p_c4, 'nextPitch')

except ImportError:
    print("music21 not installed.")
except Exception as e:
    print(f"General setup error: {e}")
