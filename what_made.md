# Proje Raporu: DNA'dan Müziğe Katmanlı Dönüşüm Sistemi (What Made & Why)

Bu rapor, oluşturulan DNA Sonifikasyon (Veri-Müzik Dönüştürme) yazılımının iç mimarisini, kullanılan bilimsel yöntemleri ve müzikal kararların gerekçelerini açıklar.

## 1. Proje Amacı ve Felsefesi
Bu proje, genetik veriyi (DNA) sadece rastgele notalara çevirmek yerine, biyolojik gerçekliği müzikal estetikle birleştirmeyi hedefler. Bunu yaparken "Rastgelelikten Uzak, Anlamlı Müzik" ilkesi benimsenmiştir. Bu amaçla, **Re Dorian (D Dorian)** gamı seçilmiş ve kod modüler bir **Katmanlı Mimari (Layered Architecture)** üzerine inşa edilmiştir.

## 2. Mimari Yapı: "The Pipeline"

Sistem, bir DNA kodonunu (3'lü baz dizisi, örn. `ATG`) alıp onu nihai bir müzik notasına dönüştürürken 4 farklı işlem basamağından (katmandan) geçirir.

### 2.1. Temel Katman (Basic Layer - 2.1.1)
*   **Görevi:** "Ne çalacağız?" sorusuna cevap verir.
*   **Mantık:** DNA önce Amino Asitlere çevrilir. Her Amino Asit, fizikokimyasal özelliğine göre bir perdeye (Pitch) ve süreye (Duration) atanır.
*   **Neden?** Doğrudan nükleotid (A-T-G-C) yerine Amino Asit kullanmak, proteinin "kimyasal karakterini" müziğe yansıtır.
    *   *Hidrofobik AA'lar (Sudan kaçanlar):* Düşük/Bas oktav (İçe kapanık).
    *   *Hidrofilik AA'lar (Suyu sevenler):* Yüksek/Tiz oktav (Dışa dönük, parlak).

### 2.2. Yapısal Katman (Structural Layer - 2.1.2)
*   **Görevi:** "Müzik ne zaman başlıyor/bitiyor?" sorusuna cevap verir.
*   **Mantık:** Start ve Stop kodonlarını tespit eder.
    *   **ATG (Start):** Yüksek sesli (Velocity 120), belirgin bir vurgu ("Crash" etkisi). Temayı başlatır.
    *   **TAG/TAA (Stop):** Notayı susturur (Rest). Müzikal bir nefes/es (Cadence) yaratır.

### 2.3. Bilimsel Katman (Scientific Layer - 2.1.3)
*   **Görevi:** "Nasıl çalacağız?" (İfade/Dinamik) sorusuna cevap verir.
*   **Mantık:** Kodondaki **GC Oranı** (Guanin ve Sitozin bağı sayısı), notanın vuruş şiddetini (Velocity) belirler.
    *   GC bağı 3 hidrojen bağı içerir (daha güçlüdür) -> Daha sert tuşe.
    *   AT bağı 2 hidrojen bağı içerir (daha zayıftır) -> Daha yumuşak tuşe.
*   **Sonuç:** Müzikteki dinamizm (Soft/Loud) tamamen moleküler bağ enerjisine dayanır. Yapay bir rastgelelik yoktur.
*   **Enstrümantasyon (Polariteye Dayalı):**
    *   **Hidrofobik (Cello):** Çekirdek yapıyı temsil eder.
    *   **Hidrofilik (Flute):** Dış yüzeyi, aktif yapıyı temsil eder.
    *   **Nötr (Viola):** Bağlayıcı köprüleri temsil eder.

### 2.4. Estetik Katman (Aesthetic Layer - 2.1.6)
*   **Görevi:** Müziği insan kulağına hoş gelecek şekilde cilalamak.
*   **Görevi:** Müziği insan kulağına hoş gelecek şekilde cilalamak.
*   **Uygulama (Humanization):**
    *   **Velocity:** Bilgisayarın "robotik" vuruşlarını kırmak için ±5 rastgele sapma eklenir.
    *   **Artikülasyon:** Hızlı notalar (Duration < 0.5) *Staccato* (kesik), uzun notalar *Tenuto* (yayık) çalınır.

## 3. Yan Enstrümanlar ve Armoni

Sadece melodi yetmez; bir atmosfer gerekir. Bunun için iki yan sistem geliştirilmiştir:

### 3.1. Bas (Bass) Hattı
*   **Kural:** Bas hattı, ana melodinin kök seslerini takip eder ancak **Re Dorian** gamına sadık kalarak kendini bas oktavına (C2) sabitler. Bu, müziğin "zeminini" oluşturur.

### 3.2. Arpej (Arpeggiator)
*   **Kural:** DNA'da tekrar eden desenler (Repeats) bulunduğunda devreye girer.
*   **Armoni:** Rastgele akorlar yerine, Re Dorian gamının o anki notaya uygun **Triad**'larını (Üçlü Akor) kurar.
    *   *Örnek:* Eğer nota Re (D) ise, sistem Dorian gamındaki D-F-A (Re Minör) akorunu arpejler.

## 4. Neden Re Dorian (D Dorian)?
Simetri. Dorian modu, müzik teorisinde " simetrik" kabul edilen (Aralıkları: Tam-Yarım-Tam-Tam-Tam-Yarım-Tam) ve hem hüzünlü (Minör hissi) hem de umutlu (Major 6. derece) tınlayabilen bir gamdır. Bilimsel verinin nötr ama derin yapısını yansıtmak için en uygun mod olarak seçilmiştir.

---
---
*Bu rapor, kodun 19.12.2025 tarihindeki "v3 - Polarity & Aesthetics" sürümünü açıklar.*
