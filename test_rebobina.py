# SPDX-FileCopyrightText: 2026 Hugo Haroldo
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import unittest

from rebobina import (folder_playlist, format_time, load_last_folder, position_to_speed,
                    save_last_folder, speed_to_position)


class SpeedScaleTest(unittest.TestCase):
    def test_limits_and_middle(self):
        self.assertEqual(position_to_speed(-1), 0.1)
        self.assertEqual(position_to_speed(0), 1.0)
        self.assertEqual(position_to_speed(1), 10.0)

    def test_clamps_outside_range(self):
        self.assertEqual(position_to_speed(-5), 0.1)
        self.assertEqual(position_to_speed(5), 10.0)

    def test_round_trip(self):
        for speed in (0.1, 0.25, 0.5, 1, 1.5, 2, 4, 10):
            self.assertAlmostEqual(position_to_speed(speed_to_position(speed)), speed)


class LastFolderTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name
        self.store = os.path.join(self.root, "config", "ultima-pasta")

    def make(self, folder, name):
        os.makedirs(os.path.join(self.root, folder), exist_ok=True)
        path = os.path.join(self.root, folder, name)
        open(path, "w").close()
        return path

    def test_remembers_last_audio_folder(self):
        self.assertIsNone(load_last_folder(self.store))
        save_last_folder(self.make("a", "um.mp3"), self.store)
        save_last_folder(self.make("Músicas novas", "dois.flac"), self.store)
        self.assertEqual(load_last_folder(self.store), os.path.join(self.root, "Músicas novas"))

    def test_video_does_not_change_it(self):
        save_last_folder(self.make("a", "um.mp3"), self.store)
        save_last_folder(self.make("v", "filme.mp4"), self.store)
        self.assertEqual(load_last_folder(self.store), os.path.join(self.root, "a"))

    def test_missing_folder_is_ignored(self):
        path = self.make("some", "um.mp3")
        save_last_folder(path, self.store)
        os.remove(path)
        os.rmdir(os.path.dirname(path))
        self.assertIsNone(load_last_folder(self.store))


class FolderPlaylistTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name

    def make(self, name):
        path = os.path.join(self.root, name)
        open(path, "w").close()
        return path

    def test_media_of_folder_in_natural_order(self):
        for name in ("faixa 10.mp3", "Faixa 2.mp3", "faixa 1.flac", "clipe.mp4",
                     "capa.jpg", "notas.txt", "lista.m3u", ".oculto.mp3"):
            self.make(name)
        os.mkdir(os.path.join(self.root, "pasta.mp3"))
        paths, index = folder_playlist(os.path.join(self.root, "Faixa 2.mp3"))
        self.assertEqual([os.path.basename(p) for p in paths],
                         ["clipe.mp4", "faixa 1.flac", "Faixa 2.mp3", "faixa 10.mp3"])
        self.assertEqual(index, 2)

    def test_non_utf8_name(self):
        self.make("a.mp3")
        path = self.make(os.fsdecode(b"Can\xe7\xe3o.mp3"))
        paths, index = folder_playlist(path)
        self.assertEqual(len(paths), 2)
        self.assertEqual(paths[index], path)

    def test_single_item_when_not_local_media(self):
        self.make("a.mp3")
        for path in (self.make("notas.txt"), "http://exemplo.invalid/a.mp3",
                     os.path.join(self.root, "nao-existe.mp3")):
            self.assertEqual(folder_playlist(path), ([path], 0))


class FormatTimeTest(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_time(None), "00:00")
        self.assertEqual(format_time(-0.02), "00:00")
        self.assertEqual(format_time(-1.5), "00:00")
        self.assertEqual(format_time(65.9), "01:05")
        self.assertEqual(format_time(3661), "1:01:01")


if __name__ == "__main__":
    unittest.main()
