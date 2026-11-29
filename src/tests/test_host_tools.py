"""Host tool discovery and Linux/Windows executable selection."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from packager import original
from packager.core import BuildError
from packager.host_tools import resolve_toolchain


class HostToolTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def touch(self, relative, executable=False):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'x')
        if executable:
            path.chmod(0o755)
        return path

    def test_linux_layout_uses_native_tool_names(self):
        self.touch('sdk/build-tools/35.0.0/zipalign', executable=True)
        self.touch('sdk/build-tools/35.0.0/apksigner', executable=True)
        self.touch('jdk/temurin-17/bin/java', executable=True)
        self.touch('gradle/gradle-8.9/bin/gradle', executable=True)
        self.touch('python311/bin/python3.11', executable=True)

        tools = resolve_toolchain(self.root, {'gradle_offline': False}, windows=False, environ={})

        self.assertEqual(tools['java'], (self.root / 'jdk/temurin-17/bin/java').resolve())
        self.assertEqual(tools['java_home'], (self.root / 'jdk/temurin-17').resolve())
        self.assertEqual(tools['gradle'], (self.root / 'gradle/gradle-8.9/bin/gradle').resolve())
        self.assertEqual(tools['zipalign'], (self.root / 'sdk/build-tools/35.0.0/zipalign').resolve())
        self.assertEqual(tools['apksigner'], (self.root / 'sdk/build-tools/35.0.0/apksigner').resolve())
        self.assertEqual(tools['build_python'], (self.root / 'python311/bin/python3.11').resolve())
        self.assertFalse(tools['gradle_offline'])

    def test_windows_layout_keeps_exe_and_batch_tools(self):
        self.touch('sdk/build-tools/35.0.0/zipalign.exe')
        self.touch('sdk/build-tools/35.0.0/apksigner.bat')
        self.touch('jdk/temurin-17/bin/java.exe')
        self.touch('gradle/gradle-8.9/bin/gradle.bat')
        self.touch('python311/tools/python.exe')

        tools = resolve_toolchain(self.root, {}, windows=True, environ={})

        self.assertEqual(tools['gradle'], (self.root / 'gradle/gradle-8.9/bin/gradle.bat').resolve())
        self.assertEqual(tools['zipalign'], (self.root / 'sdk/build-tools/35.0.0/zipalign.exe').resolve())
        self.assertEqual(tools['apksigner'], (self.root / 'sdk/build-tools/35.0.0/apksigner.bat').resolve())
        self.assertTrue(tools['gradle_offline'])

    def test_explicit_paths_override_standard_layout(self):
        android_sdk = self.root / 'custom-sdk'
        java = self.touch('custom-jdk/bin/java', executable=True)
        gradle = self.touch('custom-gradle/bin/gradle', executable=True)
        base_python = self.touch('python/bin/python3.11', executable=True)
        python = self.root / 'venv/bin/python'
        python.parent.mkdir(parents=True)
        python.symlink_to(base_python)
        zipalign = self.touch('custom-tools/zipalign', executable=True)
        apksigner = self.touch('custom-tools/apksigner', executable=True)
        (android_sdk / 'build-tools/35.0.0').mkdir(parents=True)

        tools = resolve_toolchain(self.root, {
            'android_sdk': android_sdk,
            'java': java,
            'gradle': gradle,
            'build_python': python,
            'zipalign': zipalign,
            'apksigner': apksigner,
        }, windows=False, environ={})

        self.assertEqual(tools['android_sdk'], android_sdk.resolve())
        self.assertEqual(tools['java'], java.resolve())
        self.assertEqual(tools['gradle'], gradle.resolve())
        self.assertEqual(tools['build_python'], Path(os.path.abspath(python)))
        self.assertEqual(tools['zipalign'], zipalign.resolve())
        self.assertEqual(tools['apksigner'], apksigner.resolve())

    def test_non_executable_linux_tool_is_rejected(self):
        self.touch('sdk/build-tools/35.0.0/zipalign')
        self.touch('sdk/build-tools/35.0.0/apksigner', executable=True)
        self.touch('jdk/temurin-17/bin/java', executable=True)
        self.touch('gradle/gradle-8.9/bin/gradle', executable=True)
        self.touch('python311/bin/python3.11', executable=True)

        with self.assertRaisesRegex(BuildError, 'not executable'):
            resolve_toolchain(self.root, {}, windows=False, environ={})

    def test_original_config_accepts_linux_host_overrides(self):
        config_path = self.root / 'config.json'
        config_path.write_text(json.dumps({
            'schema': 1,
            'mode': 'original-inputs',
            'client19': 'client19.apk',
            'client24': 'client24.apk',
            'resources7x': 'resources',
            'supplements': 'supplements.zip',
            'tools_root': 'tools/android',
            'android_sdk': 'android-sdk',
            'java': 'jdk/bin/java',
            'gradle': 'gradle/bin/gradle',
            'build_python': 'python/bin/python3.11',
            'zipalign': 'android-sdk/build-tools/35.0.0/zipalign',
            'apksigner': 'android-sdk/build-tools/35.0.0/apksigner',
            'gradle_offline': False,
            'zig': 'tools/zig',
            'ffmpeg': 'tools/ffmpeg',
            'voice_decoder': 'tools/vgmstream-cli',
            'keystore': 'keys/builder.jks',
            'key_alias': 'builder',
            'work_dir': 'output/work',
        }), encoding='utf-8')

        with patch.dict(os.environ, {'BH3_KEYSTORE_PASSWORD': 'test', 'BH3_KEY_PASSWORD': 'test'}):
            loaded = original.load_config(config_path)

        self.assertEqual(loaded['android_sdk'], (self.root / 'android-sdk').resolve())
        self.assertEqual(loaded['build_python'], (self.root / 'python/bin/python3.11').resolve())
        self.assertEqual(loaded['gradle'], (self.root / 'gradle/bin/gradle').resolve())
        self.assertFalse(loaded['gradle_offline'])


if __name__ == '__main__':
    unittest.main()
