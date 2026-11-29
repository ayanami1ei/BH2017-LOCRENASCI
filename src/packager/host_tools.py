"""Resolve host-side build tools without assuming Windows executable names."""
import os
from pathlib import Path
import shutil

from .core import BuildError

BUILD_TOOLS_VERSION = '35.0.0'
GRADLE_VERSION = '8.9'

PATH_KEYS = ('android_sdk', 'android_user', 'gradle_user', 'java', 'gradle',
             'build_python', 'zipalign', 'apksigner')


def _configured_path(config, key):
    value = config.get(key)
    return Path(value).expanduser() if value else None


def _require_file(path, label, executable, windows, follow_symlinks=True):
    if not path.is_file():
        raise BuildError(label + ' is missing: ' + str(path))
    if executable and not windows and not os.access(path, os.X_OK):
        raise BuildError(label + ' is not executable: ' + str(path))
    return path.resolve() if follow_symlinks else Path(os.path.abspath(path))


def _first_file(candidates, label, executable, windows):
    checked = []
    for candidate in candidates:
        if not candidate:
            continue
        checked.append(str(candidate))
        if candidate.is_file():
            return _require_file(candidate, label, executable, windows)
    detail = '\n'.join(checked) if checked else 'no configured or standard paths'
    raise BuildError(label + ' was not found. Checked:\n' + detail)


def _single_jdk(tools_root, executable, windows):
    pattern = '*/bin/' + executable
    matches = sorted(path.resolve() for path in (tools_root / 'jdk').glob(pattern) if path.is_file())
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise BuildError('Expected one JDK under tools_root/jdk, found:\n' + '\n'.join(map(str, matches)))
    return None


def _resolve_java(tools_root, config, windows, environ):
    configured = _configured_path(config, 'java')
    if configured:
        return _require_file(configured, 'java', True, windows)
    java = _single_jdk(tools_root, 'java.exe' if windows else 'java', windows)
    if java:
        return java
    java_home = environ.get('JAVA_HOME')
    if java_home:
        candidate = Path(java_home) / 'bin' / ('java.exe' if windows else 'java')
        if candidate.is_file():
            return _require_file(candidate, 'java', True, windows)
    found = shutil.which('java', path=environ.get('PATH'))
    if found:
        return _require_file(Path(found), 'java', True, windows)
    raise BuildError('JDK was not found. Set java in the build config or JAVA_HOME to a JDK 17 installation.')


def _resolve_gradle(tools_root, config, windows, environ):
    configured = _configured_path(config, 'gradle')
    if configured:
        return _require_file(configured, 'gradle', True, windows)
    override = environ.get('BH3_GRADLE')
    if override:
        return _require_file(Path(override).expanduser(), 'gradle', True, windows)
    executable = 'gradle.bat' if windows else 'gradle'
    candidate = tools_root / 'gradle' / ('gradle-' + GRADLE_VERSION) / 'bin' / executable
    if candidate.is_file():
        return _require_file(candidate, 'gradle', True, windows)
    found = shutil.which('gradle', path=environ.get('PATH'))
    if found:
        return _require_file(Path(found), 'gradle', True, windows)
    raise BuildError('Gradle ' + GRADLE_VERSION + ' was not found. Set gradle in the build config.')


def _resolve_build_python(tools_root, config, windows, environ):
    configured = _configured_path(config, 'build_python')
    if configured:
        return _require_file(configured, 'build Python 3.11', True, windows, follow_symlinks=False)
    for name in ('BH3_BUILD_PYTHON', 'SERVER19_BUILD_PYTHON'):
        if environ.get(name):
            return _require_file(Path(environ[name]).expanduser(), name, True, windows, follow_symlinks=False)
    candidates = (
        (tools_root / 'python311/tools/python.exe', tools_root / 'python311/python.exe',
         tools_root / 'python311/bin/python3.11') if windows else
        (tools_root / 'python311/bin/python3.11', tools_root / 'python311/tools/python.exe',
         tools_root / 'python311/python.exe')
    )
    candidate = next((path for path in candidates if path.is_file()), None)
    if candidate:
        return _require_file(candidate, 'build Python 3.11', True, windows, follow_symlinks=False)
    found = shutil.which('python3.11', path=environ.get('PATH'))
    if found:
        return _require_file(Path(found), 'build Python 3.11', True, windows, follow_symlinks=False)
    raise BuildError('Python 3.11 for Chaquopy was not found. Set build_python in the build config.')


def _resolve_android_sdk(tools_root, config, environ):
    configured = _configured_path(config, 'android_sdk')
    candidates = [
        configured,
        Path(environ['ANDROID_HOME']).expanduser() if environ.get('ANDROID_HOME') else None,
        Path(environ['ANDROID_SDK_ROOT']).expanduser() if environ.get('ANDROID_SDK_ROOT') else None,
        tools_root / 'sdk',
    ]
    for candidate in candidates:
        if candidate and candidate.is_dir():
            return candidate.resolve()
    checked = '\n'.join(str(path) for path in candidates if path)
    raise BuildError('Android SDK was not found. Set android_sdk in the build config.\nChecked:\n' + checked)


def _resolve_build_tool(build_tools, config, key, windows, environ):
    configured = _configured_path(config, key)
    if configured:
        return _require_file(configured, key, True, windows)
    env_name = 'BH3_' + key.upper()
    if environ.get(env_name):
        return _require_file(Path(environ[env_name]).expanduser(), key, True, windows)
    suffix = '.exe' if key == 'zipalign' and windows else '.bat' if key == 'apksigner' and windows else ''
    return _first_file((build_tools / (key + suffix),), key, True, windows)


def _resolve_user_dir(tools_root, config, key, environ_name, environ):
    configured = _configured_path(config, key)
    if configured:
        return configured.resolve()
    if environ.get(environ_name):
        return Path(environ[environ_name]).expanduser().resolve()
    return (tools_root / key.replace('_', '-')).resolve()


def resolve_toolchain(tools_root, config=None, *, windows=None, environ=None):
    """Return the host, Android and signing tools used by the APK build."""
    tools_root = Path(tools_root).resolve()
    config = config or {}
    windows = os.name == 'nt' if windows is None else windows
    environ = os.environ if environ is None else environ

    java = _resolve_java(tools_root, config, windows, environ)
    android_sdk = _resolve_android_sdk(tools_root, config, environ)
    build_tools = android_sdk / 'build-tools' / BUILD_TOOLS_VERSION
    return {
        'android_sdk': android_sdk,
        'android_build_tools': build_tools,
        'android_user': _resolve_user_dir(tools_root, config, 'android_user', 'ANDROID_USER_HOME', environ),
        'gradle_user': _resolve_user_dir(tools_root, config, 'gradle_user', 'GRADLE_USER_HOME', environ),
        'java': java,
        'java_home': java.parent.parent.resolve(),
        'gradle': _resolve_gradle(tools_root, config, windows, environ),
        'build_python': _resolve_build_python(tools_root, config, windows, environ),
        'zipalign': _resolve_build_tool(build_tools, config, 'zipalign', windows, environ),
        'apksigner': _resolve_build_tool(build_tools, config, 'apksigner', windows, environ),
        'gradle_offline': bool(config.get('gradle_offline', windows)),
    }
