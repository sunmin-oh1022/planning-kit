from pathlib import Path
import runpy
import tempfile
import unittest
MODULE=runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools/kit-install'))

class SlotTest(unittest.TestCase):
    def test_same_pack_in_two_slots(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'CLAUDE.md'
            p.write_text('<!-- PACK-SLOT:rule-index -->\n## Skills\n<!-- PACK-SLOT:skills -->\n')
            MODULE['_inject_slot'](p,'rule-index',['rule'],'designspec')
            MODULE['_inject_slot'](p,'skills',['skill'],'designspec')
            self.assertEqual(p.read_text().count('<!-- pack:designspec begin -->'),2)
    def test_existing_custom_slot_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'CLAUDE.md'
            p.write_text('<!-- PACK-SLOT:skills -->\n<!-- pack:designspec begin -->\ncustom\n<!-- pack:designspec end -->\n')
            before=p.read_bytes()
            MODULE['_inject_slot'](p,'skills',['replacement'],'designspec')
            self.assertEqual(p.read_bytes(),before)

if __name__=='__main__':unittest.main()
