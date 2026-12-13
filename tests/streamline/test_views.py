# -*- coding: utf-8 -*-
"""Kozie 2.1: the browse screen's View button lists only the views that suit the folder."""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import views  # noqa: E402


class SuitableTests(unittest.TestCase):
    def ids(self, content):
        return [view for view, _ in views.suitable(content)]

    def test_films_get_every_picture_view_but_faces_and_squares(self):
        self.assertEqual(self.ids("movies"), [50, 51, 54, 55, 56, 57, 58])

    def test_people_get_faces(self):
        self.assertEqual(self.ids("actors"), [50, 53, 57])

    def test_folders_get_squares(self):
        self.assertEqual(self.ids(""), [50, 52, 57])
        self.assertEqual(self.ids("addons"), [50, 52, 57])

    def test_every_folder_has_posters_and_list(self):
        for content in ("movies", "episodes", "actors", "files", "something new"):
            self.assertIn(50, self.ids(content))
            self.assertIn(57, self.ids(content))


class FilesTests(unittest.TestCase):
    """2.8: Files (drives, shares) offers Theater and its own list, nothing else."""

    def test_drives_and_their_folders(self):
        for path in ("sources://video/", "/storage/1A2B-3C4D/Movies/", "smb://nas/films/"):
            self.assertEqual([v for v, _ in views.suitable("", path)], [59, 49])
            self.assertEqual([v for v, _ in views.suitable("files", path)], [59, 49])

    def test_library_add_ons_and_titles_keep_their_views(self):
        self.assertEqual([v for v, _ in views.suitable("", "plugin://plugin.video.x/")], [50, 52, 57])
        self.assertEqual([v for v, _ in views.suitable("", "videodb://movies/genres/")], [50, 52, 57])
        self.assertEqual([v for v, _ in views.suitable("movies", "/storage/x/")],
                         [50, 51, 54, 55, 56, 57, 58])
        self.assertEqual([v for v, _ in views.suitable("", "")], [50, 52, 57])


class ChooseTests(unittest.TestCase):
    def run_choice(self, content, current, pick):
        labels = {"Container.Content": content, "Container.ViewMode": current}

        def info(label):
            if label.startswith("$LOCALIZE["):
                return "view%s" % label[10:-1]
            return labels.get(label, "")
        dialog = mock.Mock()
        dialog.select.return_value = pick
        with mock.patch.object(views.xbmc, "getInfoLabel", side_effect=info), \
                mock.patch.object(views.xbmcgui, "Dialog", return_value=dialog), \
                mock.patch.object(views.xbmc, "executebuiltin") as run:
            result = views.choose()
        return result, dialog.select.call_args, run

    def test_current_view_is_picked_first(self):
        _, call, _ = self.run_choice("actors", "view31424", -1)
        self.assertEqual(call[0][1], ["view31417", "view31420", "view31424"])
        self.assertEqual(call[1]["preselect"], 2)

    def test_picking_switches_view(self):
        result, _, run = self.run_choice("actors", "view31424", 1)
        self.assertTrue(result)
        run.assert_called_once_with("Container.SetViewMode(53)")

    def test_cancel_or_same_view_does_nothing(self):
        for pick in (-1, 2):
            result, _, run = self.run_choice("actors", "view31424", pick)
            self.assertFalse(result)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()


def homerows_pages():
    from resources.lib import homerows
    return homerows.ROW_PAGES


class SettleTests(unittest.TestCase):
    """homerows.settle: focus back on the rows once they arrive, never taking the menu away."""

    def settle(self, true):
        from resources.lib import homerows
        with mock.patch.object(homerows.kodi, "cond", side_effect=lambda expr: expr in true), \
                mock.patch.object(homerows.kodi, "builtin") as run:
            moved = homerows.settle()
        return moved, run

    def test_rows_with_focus_are_scrolled_back_into_view(self):
        moved, run = self.settle({homerows_pages(),
                                  "ControlGroup(5000).HasFocus"})
        self.assertTrue(moved)
        run.assert_called_once_with("SetFocus(5000)")

    def test_menu_left_alone_once_someone_pressed_a_key(self):
        moved, run = self.settle({homerows_pages(),
                                  "Control.HasFocus(9000)"})
        self.assertFalse(moved)
        run.assert_not_called()

    def test_menu_from_page_opening_moves_to_rows(self):
        moved, run = self.settle({homerows_pages(),
                                  "Control.HasFocus(9000)", "System.IdleTime(2)"})
        self.assertTrue(moved)

    def test_nothing_under_a_popup_or_on_other_pages(self):
        for true in ({"ControlGroup(5000).HasFocus"},
                     {homerows_pages(),
                      "System.HasActiveModalDialog | System.HasVisibleModalDialog", "ControlGroup(5000).HasFocus"}):
            moved, run = self.settle(true)
            self.assertFalse(moved)
            run.assert_not_called()
