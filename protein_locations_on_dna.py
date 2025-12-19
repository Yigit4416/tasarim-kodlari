from Bio import Entrez, SeqIO
from Bio.SeqFeature import CompoundLocation
from Bio.SeqUtils.ProtParam import ProteinAnalysis
from collections import Counter
import math

# E-posta adresinizi girin (NCBI kuralları gereği zorunludur)
Entrez.email = "mailiniz@example.com"

def calculate_entropy(dna_seq):
    """DNA Entropisini Hesaplar"""
    if not dna_seq: return 0
    counts = Counter(dna_seq)
    entropy = 0
    total = len(dna_seq)
    for count in counts.values():
        p = count / total
        entropy -= p * math.log2(p)
    return entropy

def analyze_genbank_with_coordinates(accession_id):
    # ... (Dosya indirme kısıımları aynı) ...
    handle = Entrez.efetch(db="nucleotide", id=accession_id, rettype="gb", retmode="text")
    record = SeqIO.read(handle, "genbank")
    
    print(f"{'Gen Adı':<10} {'Konum (X-Y)':<20} {'Yön':<5} {'Protein ID':<15}")
    print("-" * 60)

    for feature in record.features:
        if feature.type == "CDS":
            # 1. Koordinatları Alma (X ve Y Değerleri)
            # Biopython'da start ve end değerleri "ExactPosition" türündedir, int'e çeviririz.
            start_pos = int(feature.location.start)
            end_pos = int(feature.location.end)
            
            # 2. Yönü (Strand) Alma
            # 1: İleri (+), -1: Geri (-)
            strand_symbol = "(+)" if feature.location.strand == 1 else "(-)"
            
            # 3. Gen Adı ve Protein ID
            gene_name = feature.qualifiers.get("gene", ["Bilinmiyor"])[0]
            protein_id = feature.qualifiers.get("protein_id", ["?"])[0]
            
            print(f"{gene_name:<10} {start_pos} - {end_pos:<12} {strand_symbol:<5} {protein_id:<15}")
            
            # DNA Dizisi ve Entropisi
            gene_seq = feature.extract(record.seq)
            dna_entropy = calculate_entropy(str(gene_seq))
            print(f"   -> DNA Entropisi: {dna_entropy:.4f}")

            # Protein Analizi (Hidrofobiklik ve Polarite)
            protein_seq = feature.qualifiers.get("translation", [""])[0]
            if protein_seq:
                try:
                    analysed_seq = ProteinAnalysis(protein_seq)
                    gravy = analysed_seq.gravy() # Grand Average of Hydropathicity (Hidrofobiklik)
                    
                    # Polarite Hesabı (Polar Amino Asitlerin Oranı)
                    # Polar: (D, E, H, K, R, N, Q, S, T, Y) + C, W bazen dahil edilir, burada temel olanları alalım.
                    # Genellikle yüklü ve polar yüksüzler.
                    polar_aas = set("DEHKR NQSTY") 
                    polar_count = sum(1 for aa in protein_seq if aa in polar_aas)
                    polarity_ratio = polar_count / len(protein_seq)
                    
                    print(f"   -> Protein Analizi:")
                    print(f"      Hidrofobiklik (GRAVY): {gravy:.4f}")
                    print(f"      Polarite Oranı: {polarity_ratio:.2%}")
                except Exception as e:
                    print(f"      Protein Analizi Hatası: {e}")

            # 4. İleri Düzey Detay: Parçalı Genler (Splicing)
            # Eğer gen intron içeriyorsa (Ökaryotlarda), location aslında parçalıdır.
            # Örneğin: join(100..200, 400..500) gibi.
            if isinstance(feature.location, CompoundLocation):
                print(f"   -> Parçalı Yapı! Eksonlar: {feature.location}")
                # Sadece eksonların (kodlayan parçaların) koordinatlarını listelemek istersek:
                for part in feature.location.parts:
                    print(f"      Ekson Parçası: {part.start} - {part.end}")
            
            print("-" * 60)

# Örnek: Basit bir plazmid veya bakteri parçası
try:
    # U49845 (Maya geni) üzerinden deneyelim
    analyze_genbank_with_coordinates("U49845")
except Exception as e:
    print(f"Hata: {e}")


"""
Example output:

Gen Adı    Konum (X-Y)          Yön   Protein ID     
------------------------------------------------------------
Bilinmiyor 0 - 206          (+)   AAA98665.1     
   -> DNA Entropisi: 1.9739
   -> Protein Analizi:
      Hidrofobiklik (GRAVY): -0.2254
      Polarite Oranı: 53.73%
------------------------------------------------------------
AXL2       686 - 3158         (+)   AAA98666.1     
   -> DNA Entropisi: 1.9707
   -> Protein Analizi:
      Hidrofobiklik (GRAVY): -0.4129
      Polarite Oranı: 57.11%
------------------------------------------------------------
REV7       3299 - 4037         (-)   AAA98667.1     
   -> DNA Entropisi: 1.9235
   -> Protein Analizi:
      Hidrofobiklik (GRAVY): -0.3204
      Polarite Oranı: 54.69%
------------------------------------------------------------
"""