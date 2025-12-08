from music21 import *
from music21.corpus.manager import search
from music21.meter import TimeSignature  # type: ignore
from music21 import serial

n = note.Note("C4")
# Bu şekilde notanın bilgilerini alabilrisin
print(n.octave)
print(n.pitch.frequency)
# Bu şekilde notanın uzunluğunu da belirleyebilirsin
n.quarterLength = 2
# Notaları bir notasyon uygulamasında görüntülemek istiyorsan alttaki komutu kullanabilrisin ama bende bu uygulama yok olsa bile bir şey analmam :D
# n.show()

# Buna birden çok nota atayabilirsin uygulmamızın temeli bundan olacak
# Bunun içerisine nota falan müzikle ilgili her şeyi atabilirsin
s = stream.Stream()
s.append(TimeSignature("3/4"))
s.append(note.Note("C4"))
s.append(note.Note("D4"))
s.append(note.Note("E4"))

# Önce kaydet, sonra çal
# s.write("midi", fp="output.mid")

"""
Hiyerarşi şöyle işler:
    - Note: En küçük birim (Mesela Do notası)
    - Mesure: Notaların içine konduğu kutucuklar (Mesela 3/4, 4/4'lükler)
    - Part (Parti / Enstrüman): Ölçülerin birleşimi (Mesela sadece keman çalan kişinin önündeki notalar)
    - Score (Eser / Partisyon): Partların birleşimi (Keman, piyano vs. bunların hepsinin bulunduğu kağıt)
"""

"""
Score şunlar için işe yarayabilir:
    - Çoklu Enstrüman: DNA'nın bir zincirini Piyano, diğer zincirini Keman olarak aynı anda çaldırmak istersen.
    - Sağ El / Sol El: Piyanoda sağ el melodiyi çalarken, sol el akor bassın istersen.
    - Metadata: Şarkının adı, bestecisi (Sen), yılı gibi bilgileri "resmi" olarak dosyaya gömmek istersen.
"""
score = stream.Score()
# Bu bir enstrümanı temsil eder.
part = stream.Part()
# Bu da bass partını temsil edecek
bass_line = stream.Part()

# Burada da bir tane melodi bir tane de harmoni için 2 farklı ses oluşturtucaz.
voice1 = stream.Voice()
voice2 = stream.Voice()

# C major listesinde bulunan notaları koyuyoruz bu listeye
notes = ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"]

for note_name in notes:
    melody_note = note.Note(note_name)
    voice1.append(melody_note)

    # Bu da voice1'in transpozesi olacak
    harmony_note = melody_note.transpose(-8)
    voice2.append(harmony_note)

    # Burada da bass sesi oluşturucaz
    bass_note = note.Note(note_name)
    bass_note.octave -= 2  # type: ignore
    bass_line.append(bass_note)

# Sesleri ilgili partlara atıyoruz.
part.append([voice1, voice2])

"""
Şu şekilde ortaya çıkar
Zaman (sn):  0---------1---------2---------3---------4-------------
Part:        [ -- Voice 1 (Melodi) -- ] [ -- Voice 2 (Harmoni) -- ]
Bass Line:   [ -- Bass (Bas) -------- ]
"""

# Part objelerini Score'a atıyoruz
score.insert(0, part)
score.insert(0, bass_line)

# score.write("midi", "output.midi")

"""
Bir nota 2 yarım o da 4 çeyrek diyerek ilerler ve music21 de bunu adapte etmiştir.
"""

# Burada 1.5 çeyreklik duration yapılıyor
dur = duration.Duration(1.5)
# Dörtlük 1.0 eder. Nokta, değerin yarısını ekler (+0.5). Toplam süre 1.5'tir.
durv2 = duration.Duration(type="quarter", dots=1)

s = stream.Stream()
s.insert(TimeSignature("4/4"))
n = note.Note("C4")

# Kısacası bir notaya ne kadar süre basacağına karar veriyorsun
n.duration = duration.Duration(5.25)
# Bunu burada commentlememin sebebi bunu bir kere insert edip sonrasında modifiye edip sonrasında tekrar insert etmeye çalıştığımızda buna müsade etmiyor
# s.insert(n)

# split_note = n.splitAtQuarterLength(2)

# for i in split_note:
#     s.append(i)

# şu şkeilde bir şey de yapabiliriz:
s_v2 = stream.Stream()
n_v2 = note.Note("C4")
# Burada hata var o yüzden uğraşmayacağım...
# split_note_v2 = n_v2.splitByQuarterLengths([3, 1, 0.5, 0.75])

# for i in split_note_v2:
# s_v2.append(i)


# Şu da yapılabilir:

s_v3 = stream.Stream()
n_v3 = note.Note("C4")

# Ritmik sekanstaki notaların duration listeleri
note_values = [1.5, 0.5, 0.5, 0.25, 0.25, 1]

for note_values in note_values:
    s_v3.append(note.Note("C4", duration=duration.Duration(note_values)))

# 3. vuruşta yeni notalar insert edicez
note_1 = note.Note("C4", duration=duration.Duration(0.75))
note_2 = note.Note("C4", duration=duration.Duration(0.25))

# Bu kısımda hata çıkabilir ama olay şu bu durationlar arasına bu şekilde notaları insert edebiliyoruz
s_v3.insertAndShift([2, note_1, 2.75, note_2])

s_v3.write("midi", "output.midi")


"""
Burada music21'in corpus kütüphanesini kullanıcaz
Vorpusun yaptığı şey db'sinde bulunan eserleri kodun içine çekebilir
"""

# Bach'ın bütün eserlerini buraya çek
s = corpus.getComposer("bach")

# Daha distinct olayları çekmek istiyorsan şunu da kullanabilirsin
# Mesela burada 3/4'lük time signaturelık eserlerini çekecektir:

works = corpus.manager.search("bach")

# Bir streame çeviriyoruz burada
work = works[0].parse("bu şekilde isim de koyabilirsin")
work.write("midi", fp="bach_work_1.midi")

# Schönberg'in String Trio Op.45'inden bir row
trio_row = serial.ToneRow(
    ["C", "G#", "C#", "G", "D", "B", "A", "F#", "E", "F", "E-", "B-"]
)
# # sembolü sharp'a denk gelir
#  - sembolü flat'e denk gelir.

# sayısal olarak da bunları belirtebilirsin üsttekilerin sayısal karşılığı şudur:
trio_row = serial.ToneRow([0, 8, 1, 7, 2, 11, 9, 6, 4, 5, 3, 10])
# trio_row.show() ile görebilrisin ama bende gerekli uygulamalar yok malesef
