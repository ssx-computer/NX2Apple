"""The launcher keeps everything it downloads in one portable folder next to itself.

The Windows front end used to write its toolchain, venv, logs and temporary build files into
`%LOCALAPPDATA%\\NS Port Builder` (C: on every default Windows install), which filled a small
system drive. `nspb_qt/app_paths.py` now puts them under `<install>/data`, and
`NSPB_DATA_DIR` moves that whole folder.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

QT = Path(__file__).resolve().parents[1]
if str(QT) not in sys.path:
    sys.path.insert(0, str(QT))

from nspb_qt import app_paths  # noqa: E402


class PortableDataRootTest(unittest.TestCase):
    def test_a_source_run_keeps_data_beside_the_checkout(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('NSPB_DATA_DIR', None)
            self.assertEqual(app_paths.data_root(), QT.parent / 'data')
            self.assertEqual(app_paths.tools_dir(), QT.parent / 'data' / 'tools')

    def test_a_frozen_build_puts_data_beside_the_executable(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False), \
                mock.patch.object(sys, 'frozen', True, create=True), \
                mock.patch.object(sys, 'executable', r'D:\Apps\NX2Apple\NX2Apple.exe'):
            os.environ.pop('NSPB_DATA_DIR', None)
            self.assertEqual(app_paths.data_root(), Path(r'D:\Apps\NX2Apple\data'))

    def test_a_frozen_onedir_meipass_is_the_app_folder_not_the_data_folder(self) -> None:
        """PyInstaller 6 sets _MEIPASS to `<app>/_internal`; data must not land inside it."""
        with mock.patch.dict(os.environ, {}, clear=False), \
                mock.patch.object(sys, 'frozen', True, create=True), \
                mock.patch.object(sys, 'executable', r'D:\Apps\NX2Apple\NX2Apple.exe'), \
                mock.patch.object(sys, '_MEIPASS', r'D:\Apps\NX2Apple\_internal', create=True):
            os.environ.pop('NSPB_DATA_DIR', None)
            self.assertEqual(app_paths.data_root(), Path(r'D:\Apps\NX2Apple\data'))

    def test_nspb_data_dir_overrides_the_root(self) -> None:
        with mock.patch.dict(os.environ, {'NSPB_DATA_DIR': r'E:\nx2apple'}):
            self.assertEqual(app_paths.data_root(), Path(r'E:\nx2apple'))
            self.assertEqual(app_paths.sdk_cache_dir(), Path(r'E:\nx2apple') / 'sdks')
            self.assertEqual(app_paths.venv_dir(), Path(r'E:\nx2apple') / 'venv')
            self.assertEqual(app_paths.logs_dir(), Path(r'E:\nx2apple') / 'logs')
            self.assertEqual(app_paths.tmp_dir(), Path(r'E:\nx2apple') / 'tmp')
            self.assertEqual(app_paths.shim_dir(), Path(r'E:\nx2apple') / 'shim')
            self.assertEqual(app_paths.git_dir(), Path(r'E:\nx2apple') / 'git')
            self.assertEqual(app_paths.toolchain_config_path(), Path(r'E:\nx2apple') / 'toolchain.json')

    def test_nothing_points_at_localappdata_any_more(self) -> None:
        with mock.patch.dict(os.environ, {'LOCALAPPDATA': r'C:\Users\x\AppData\Local'}, clear=False):
            os.environ.pop('NSPB_DATA_DIR', None)
            for p in (app_paths.data_root(), app_paths.tools_dir(), app_paths.venv_dir(),
                      app_paths.logs_dir(), app_paths.tmp_dir(), app_paths.shim_dir()):
                self.assertNotIn('AppData', str(p))

    def test_child_env_exports_the_portable_temp(self) -> None:
        from nspb_qt import platform_util as pu
        with mock.patch.dict(os.environ, {'NSPB_DATA_DIR': str(QT / 'tests' / '_nspb_tmp_probe')}):
            try:
                env = pu.child_env()
            finally:
                import shutil
                shutil.rmtree(QT / 'tests' / '_nspb_tmp_probe', ignore_errors=True)
        for key in ('TEMP', 'TMP'):
            self.assertEqual(Path(env[key]), Path(QT / 'tests' / '_nspb_tmp_probe') / 'tmp')


if __name__ == '__main__':
    unittest.main()
