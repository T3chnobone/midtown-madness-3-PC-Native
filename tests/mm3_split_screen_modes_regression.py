"""Split screen's mode list gains System Link's four other modes.

The synthetic graphs follow the retail shape the menu report recorded
(rows that only set variables/varGameMode, a help list per row); with the
retail Data_hd.zip installed the real screens are checked as well."""
from pathlib import Path
import struct
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/native-menu"))
from native_menu import Object, Reference, Resource, named_references, row_button, rows, sid  # noqa: E402
from generate import (MP_HELP, MP_TYPE, SPLIT_HELP, SPLIT_NETWORK_MODES, SPLIT_RETAIL_MODES,  # noqa: E402
                      SPLIT_TYPE, generate_resources, split_screen_type)

LABELS = {"constants/gameMode/01Cruise": "strings/choiceModeCruise",
          "constants/gameMode/03Checkpoint": "strings/choiceModeCheckpoint",
          "constants/gameMode/04CaptureTheGold": "strings/choiceModeGold",
          "constants/gameMode/05YoureIt": "strings/choiceModeIt",
          "constants/gameMode/06TheHunter": "strings/choiceModeHunter",
          "constants/gameMode/07CatchTheRabbit": "strings/choiceRabbit"}


def mode_screen(modes, help_name, height):
    """A mode list screen: frame(rows), help list, rows of 30 pixels."""
    next_row = Reference()
    for index, mode in reversed(list(enumerate(modes))):
        label = LABELS[mode]
        button = Object("MmxSimpleButtonNode", [
            Reference(), Reference(label, sid("SID_" + mode.rsplit("/", 1)[1].upper())),
            Reference("styles/styleButton", Object("Style", [b"\x01"]) if index == 0 else None),
            Reference(object=Object("SetVariableAction", [Reference("variables/varGameMode"), Reference(mode)])),
            Reference()])
        row = Object("TransformNode", [next_row, struct.pack("<4f", 0, index * 30, 520, 30),
                                       Reference(object=Object("TabstopNode", [Reference(object=button)]))])
        next_row = Reference(object=row)
    frame = Object("TransformNode", [Reference(), struct.pack("<4f", 50, 90, 520, height), next_row])
    help_data = Object("DataListData", [Reference(object=sid("SID_OFT_" + str(i))) for i in range(len(modes))]
                       + [Reference()])
    root = Object("GroupNode", [Reference(object=frame), Reference(help_name, help_data)])
    return Resource(["MemeFile 2.0"], root)


class SplitScreenModeTests(unittest.TestCase):
    def check(self, split, network):
        result = Resource.decode(split_screen_type(split, network).encode())
        found = rows(result)
        modes = [row_button(row).parts[3].object.references()[1].name for _, _, row in found]
        self.assertEqual(modes, SPLIT_RETAIL_MODES + SPLIT_NETWORK_MODES)
        self.assertEqual([rect[1] for _, rect, _ in found], [0, 30, 60, 90, 120, 150])
        self.assertEqual(len({rect[2:] for _, rect, _ in found}), 1)
        help_data = [ref.object for ref in named_references(result, SPLIT_HELP) if ref.object][0]
        entries = [part for part in help_data.parts if isinstance(part, Reference) and part.object]
        self.assertEqual(len(entries), 6)
        self.assertEqual(help_data.parts[-1], Reference())
        return result

    def test_synthetic_retail_shape(self):
        split = mode_screen(SPLIT_RETAIL_MODES, SPLIT_HELP, 60)
        network = mode_screen(SPLIT_RETAIL_MODES + SPLIT_NETWORK_MODES, MP_HELP, 180)
        result = self.check(split, network)
        frames = [struct.unpack("<4f", obj.parts[1]) for obj in result.root.walk()
                  if obj.kind == "TransformNode" and row_button(obj) is None]
        self.assertEqual(frames, [(50, 90, 520, 180)])
        # The retail inputs are untouched.
        self.assertEqual(len(rows(split)), 2)

    def test_refuses_changed_retail_rows(self):
        split = mode_screen(SPLIT_RETAIL_MODES[:1], SPLIT_HELP, 30)
        network = mode_screen(SPLIT_RETAIL_MODES + SPLIT_NETWORK_MODES, MP_HELP, 180)
        with self.assertRaises(ValueError):
            split_screen_type(split, network)

    def test_retail_archive(self):
        archive = ROOT / "game_files/Data/Data_hd.zip"
        if not archive.is_file():
            self.skipTest("Retail Data_hd.zip is not installed")
        with zipfile.ZipFile(archive) as files:
            split = Resource.decode(files.read("Menu/Frontend/" + SPLIT_TYPE))
            network = Resource.decode(files.read("Menu/Frontend/" + MP_TYPE))
        self.check(split, network)
        self.assertIn(SPLIT_TYPE, generate_resources(archive))


if __name__ == "__main__":
    unittest.main()
