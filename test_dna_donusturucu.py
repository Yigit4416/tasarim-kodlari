import unittest
from dna_donusturucu_deneme1 import nota_eslestirici, create_parts, add_piano_note, add_bass_note, add_alert_note
from music21 import stream, note

class TestDnaDonusturucu(unittest.TestCase):

    def test_nota_eslestirici(self):
        mapping = nota_eslestirici()
        self.assertEqual(mapping["AAAA"], "C3")
        self.assertEqual(mapping["TTTT"], "B5")
        self.assertEqual(len(mapping), 256)

    def test_create_parts(self):
        piano_part, bass_part, alert_part = create_parts()
        self.assertEqual(piano_part.id, "Piano")
        self.assertEqual(bass_part.id, "Bass")
        self.assertEqual(alert_part.id, "Alert Pad")

    def test_add_piano_note(self):
        piano_part = stream.Part()
        mapping = {"AAAA": "C4"}
        add_piano_note(piano_part, mapping, "AAAA", 0.0, 1.0)
        self.assertEqual(len(piano_part.notes), 1)
        self.assertEqual(piano_part.notes[0].name, "C")

    def test_add_bass_note(self):
        bass_part = stream.Part()
        add_bass_note(bass_part, "A", 0.0, 1.0)
        self.assertEqual(len(bass_part.notes), 1)
        self.assertEqual(bass_part.notes[0].name, "A")

    def test_add_alert_note(self):
        alert_part = stream.Part()
        result = add_alert_note(alert_part, "ATG", 0.0, 8.0)
        self.assertEqual(result, "START")
        self.assertEqual(len(alert_part.notes), 1)
        self.assertEqual(alert_part.notes[0].name, "C")

if __name__ == "__main__":
    unittest.main()