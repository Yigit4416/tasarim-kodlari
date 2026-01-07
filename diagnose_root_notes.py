
from dna_donusturucu_skip_start_stop import import_dna, determine_mode_and_root, get_region_type, CODON_TABLE, AA_ROOT_MAP
from collections import Counter

# Fetch DNA
dna_seq, features = import_dna("NM_201282.2")
print(f"DNA Length: {len(dna_seq)}")

# Analyze Windows
root_counter = Counter()
mode_counter = Counter()
reason_log = []

for w_start in range(0, len(dna_seq), 12):
    window_seq = dna_seq[w_start : w_start + 12]
    if len(window_seq) < 3: break
    
    region_type = get_region_type(w_start, features if features else [])
    mode, root = determine_mode_and_root(window_seq, region_type)
    
    root_counter[root] += 1
    mode_counter[mode] += 1
    
    # Log specific reasons for first few entries
    if w_start < 120:
        first_codon = window_seq[:3]
        if first_codon == "ATG": reason = "Start Codon"
        elif first_codon in ["TAG", "TAA", "TGA"]: reason = "Stop Codon"
        elif 'N' in window_seq: reason = "Mutation N"
        elif region_type == "INTRON": reason = "Intron Region"
        elif region_type == "PROMOTER": reason = "Promoter Region"
        else:
             aa = CODON_TABLE.get(first_codon, 'X')
             mapped_root = AA_ROOT_MAP.get(aa, 'Unknown')
             reason = f"Metric (FirstAA={aa} -> {mapped_root})"
             
        reason_log.append(f"Window {w_start}: Root={root} Mode={mode} Reason={reason}")

print("\n--- ROOT DISTRIBUTION ---")
for r, c in root_counter.most_common():
    print(f"{r}: {c}")

print("\n--- MODE DISTRIBUTION ---")
for m, c in mode_counter.most_common():
    print(f"{m}: {c}")

print("\n--- DETAILED LOG (First 10 Windows) ---")
for log in reason_log:
    print(log)

# Check AA distribution in the first 300 bases
print("\n--- FIRST 20 AMINO ACIDS ---")
aas = []
for i in range(0, 60, 3):
    c = dna_seq[i:i+3]
    aas.append(CODON_TABLE.get(c, 'X'))
print(aas)
