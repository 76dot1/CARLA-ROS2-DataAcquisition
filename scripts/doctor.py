"""경로/실행기/패키지 발견 여부만 점검. 설치, 서버 접속, 전체 디스크 검색 없음."""

from datetime import datetime
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def probe() -> dict:
    try:
        with tempfile.TemporaryFile(dir=ROOT) as stream:
            stream.write(b"M0 probe")
            stream.seek(0)
            writable = stream.read() == b"M0 probe"
    except OSError:
        writable = False
    commands = {name: shutil.which(name) for name in ("python", "py", "git", "docker", "ros2", "nvidia-smi")}
    # 현재 bundled Python과 같은 runtime의 Git만 제한적으로 확인.
    bundled_git = Path(sys.executable).parent.parent / "native/git/cmd/git.exe"
    git = commands["git"] or (str(bundled_git) if bundled_git.is_file() else None)
    git_info = {"executable": git, "status": "NOT_FOUND_IN_CHECKED_PATHS"}
    if git:
        try:
            # 사용자가 연결한 루트만 명령 단위로 신뢰. 전역 설정/작성자 변경 없음.
            result = subprocess.run([git, "-c", f"safe.directory={ROOT.as_posix()}",
                                     "status", "--short", "--branch"], cwd=ROOT,
                                    capture_output=True, text=True, encoding="utf-8", timeout=10)
            git_info.update(exit_code=result.returncode, status=result.stdout.strip() or result.stderr.strip())
        except (OSError, subprocess.TimeoutExpired) as exc:
            git_info["status"] = str(exc)
    packages = {name: importlib.util.find_spec(name) is not None
                for name in ("carla", "rclpy", "srunner")}
    disk = shutil.disk_usage(ROOT)
    return {
        "checked_at": datetime.now().astimezone().isoformat(),
        "root": str(ROOT), "platform": platform.platform(), "architecture": platform.machine(),
        "python": {"version": platform.python_version(), "executable": sys.executable},
        "root_read_write": writable, "commands_on_path": commands, "git": git_info,
        "packages_in_this_python": packages, "disk_free_bytes": disk.free,
        "ram_gpu": "See docs/ENVIRONMENT.md; not collected by this portable script",
        "carla_server": "UNKNOWN: no supplied server path; no connection attempted",
        "ros2_docker_scenario_runner": "Discovery only; absence here does not prove absence on host",
    }


def main() -> int:
    report = probe()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["root_read_write"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
