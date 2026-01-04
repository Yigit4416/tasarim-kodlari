# Implementation Plan - DNA to MIDI Transformer

The goal is to train a Transformer model that learns to translate **Real DNA** sequences into MIDI files, capturing the specific biological-to-musical rules defined in your code (e.g., Hydrophobicity -> Pitch, Hydrogen Bonds -> Velocity).

## User Review Required
> [!IMPORTANT]
> - **MidiTok**: We will use the `miditok` library (specifically **REMI** or **TSD** tokenizer) to convert your MIDI output into "words" the AI can understand.
> - **Refined DNA Tokenization**: Instead of single letters (A, T, G, C), we will tokenize by **CODONS** (e.g., `ATG`, `GGC`) because your music logic is fundamentally based on Codons -> Amino Acids.
> - **Architecture**: I have vastly expanded the explanation of *how* the Transformer thinks below.

## Proposed Changes

### 1. Data Collection (Real DNA)
#### [NEW] [fetch_learning_data.py](file:///home/yigitozdemir/Downloads/dna/fetch_learning_data.py)
- **Objective**: Create the "Textbook" for the AI.
- **Workflow**:
    1.  **Fetch**: Download real gene sequences from NCBI (using your `import_dna`).
    2.  **Translate**: Run them through `dna_donusturucu_deneme1.py` to generate the "Golden Standard" MIDI.
    3.  **Pair**: Save the raw DNA string and the generated MIDI file path together in `dataset.json`.

### 2. Tokenization (The Vocabulary)
#### [NEW] [tokenizers.py](file:///home/yigitozdemir/Downloads/dna/tokenizers.py)

**A. Refined DNA Tokenizer (Codon-Aware + Context)**
Your code's logic relies on Amino Acid properties, so the **CODON** is the correct base unit. However, we can improve it by adding **Biological Context** and **Ambiguity Handling**:

1.  **Core Vocabulary (~64 Codons)**: Standard triplet logic (`ATG` -> Methionine).
2.  **Extended Vocabulary (IUPAC Ambiguity)**:
    *   Real sequencing data has errors or consensus codes like `N` (Any), `R` (Purine: A/G), `Y` (Pyrimidine: C/T).
    *   Instead of blindly `[UNK]`-ing them, we add tokens like `NNN`, `ARN`. This preserves "uncertainty" information for the model.
3.  **Structural Context Tokens (The "Better" Part)**:
    *   DNA isn't just a flat string; it has regions.
    *   We add special tokens: `[PROMOTER]`, `[EXON]`, `[INTRON]`.
    *   *Usage*: `[PROMOTER] TATAAT [EXON] ATGCGT...`
    *   This tells the Transformer *where* in the biological structure it is, improving its musical decision-making (e.g., "Intro music" for Promoters).
4.  **Vocabulary Size**: ~100 tokens (64 Codons + 15 Ambiguity Codes + Special Markers).

    > [!NOTE]
    > **Implementation Phases**
    > - **Phase 1**: Only Codons + `[PROMOTER]/[EXON]`. No ambiguity tokens yet (keeps it stable).
    > - **Phase 2**: Add `NNN`, `ARN` and other ambiguity codes once the model learns the basics.

**B. MIDI Tokenizer (Smarter & Layer-Aware)**
We will upgrade from standard REMI to **Multitrack TSD (Time-Shift Duration)**.

1.  **Why TSD?**: Unlike REMI which snaps to a grid, TSD handles accurate time-shifts. This is crucial for capturing the "Flow" of your music.
2.  **Multitrack Support (Critical)**:
    *   Your code creates separate parts: `Hydrophobic_Core`, `Hydrophilic_Shell`, `Bass`.
    *   A basic tokenizer flattens this. We will use `Program` tokens to keep these layers distinct.
    *   *Result*: The AI learns that "Hydrophobic notes" usually go to the Piano, while "Bass notes" go to the Bass.
3.  **Scientific Velocity Bins**:
    *   Your code calculates specific velocities (e.g., `60 + 20x`).
    *   Standard tokenizers smudge this into "loud/soft".
    *   We will configure specific **Velocity Bins** (e.g., `[0, 60, 80, 100, 120]`) so the AI sees the *exact* Hydrogen Bond strength you calculated.

### 3. Model Architecture (The "Bio-Conductor")
#### [NEW] [model.py](file:///home/yigitozdemir/Downloads/dna/model.py)

We are building a **Context-Aware Multitrack Transformer**.

**Part 1: The Encoder (The Interpreting Biologist)**
- **Input**: Sequence of Codons + **Context Tags**.
    - *Example*: `[PROMOTER]`, `TTA`, `GGC`, `[EXON]`, `ATG`...
- **Mechanism**:
    - **Context Attention**: The model learns to attend to the `[PROMOTER]` tag to set the "mood" (e.g., lower average pitch, slower rhythm).
    - **Ambiguity robustness**: It learns that `NNN` (Unknown Codon) adds uncertainty/tension to the embedding vector.
- **Output**: A rich "Biological State Sequence" that encodes both the chemical properties (Hydrophobicity) and the structural context (Gene Region).

**Part 2: The Decoder (The Orchestra Conductor)**
- **Input**: Multitrack MIDI stream (Interleaved).
    - *Example*: `[Program_Piano]`, `[Pitch_60]`, `[Program_Bass]`, `[Pitch_36]`...
- **Cross-Attention**:
    - The Conductor looks at the Biologist's notes.
    - *Query*: "I am currently writing for the **Bass** track. What is the DNA doing?"
    - *Context*: "We are in an `[INTRON]` (Non-coding). Keep the bass steady and repetitive."
- **Multitrack Management**: The Decoder doesn't just predict notes; it predicts **Instrument Switches** (`Program` tokens). It learns to distribute the "Hydrophobic" notes to the Piano and "Structural" notes to the Bass.

**Part 3: The Generator**
- **Output Layer**: Predicts probability over the massive Multitrack MIDI vocabulary.
- **Constraint**: The Tokenizer ensures valid structure (Velocity follows Pitch). We will rely on the model learning this pattern rather than hard-coding it, treating illegal sequences as "Tokenizer Bugs".

### 4. Training Loop (Refined)
#### [NEW] [train.py](file:///home/yigitozdemir/Downloads/dna/train.py)
- **Overfitting Risk Mitigation (Crucial)**:
    - Since `Biology -> Base Music` is deterministic in your code, the model might just memorize the rules.
    - **Noise Injection**: We will add slight velocity jitter (+/- 5) and micro-timing shifts to the target MIDI during training. This forces the model to generalize the *concept*, not just the exact values.
- **Data Augmentation**:
    - **Codon Masking (BERT-style)**: Randomly replace codons with `[MASK]` or `NNN`. This teaches the model to infer context (e.g., "This looks like a Hydrophobic region, so the missing token is likely Hydrophobic").
    - **Region Swapping**: Artificially putting a `[PROMOTER]` tag on an Exon sequence.
    - *Removed*: Frame Shifting (too dangerous biologically).
- **Teacher Forcing**: Standard technique.
- **Loss Function**: `CrossEntropyLoss`.

### 5. Inference (The Creative Mode)
#### [NEW] [generate_music.py](file:///home/yigitozdemir/Downloads/dna/generate_music.py)
- **Controllable Generation**:
    1.  **Pure Translation**: Feed real DNA, get the result.
    2.  **Hybrid Composition**: Feed real DNA, but *force* a `[PROMOTER]` tag to see how the model "re-imagines" that gene as an Intro.
- **Decoding Strategy**: Use **Nucleus Sampling (Top-p)** instead of Beam Search to allow for more "artistic" (less repetitive) biological interpretations.

### 6. Verification Plan
1.  **Structural Consistency Check**:
    - **Input**: A pure `[PROMOTER]` sequence.
    - **Expected Output**: Music that mimics the statistical profile of Promoters (e.g., lower note density, specific motifs) even if the sequence is random.
2.  **Multitrack Cohesion**:
    - Check if the `Bass` track effectively anchors the `Hydrophobic` melody.
    - *Fail Metric*: If the Bass track plays 16th notes randomly while the melody is slow (rhythmic disconnect).
3.  **Velocity Accuracy**:
    - Input a High-GC token (Strong Bonds).
    - Check if the generated MIDI token falls into the High-Velocity bin (`100-120`).
    - This proves the "Scientific" link is preserved.
