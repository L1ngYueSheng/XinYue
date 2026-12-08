# -*- coding: utf-8 -*-
"""一键拉起安卓 14 模拟器（qqyj_test）并自动安装、打开「心悦」APK。"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

SDK_ROOT = r"D:\Android\sdk"
EMULATOR_DIR = os.path.join(SDK_ROOT, "emulator")
EMULATOR_EXE = os.path.join(EMULATOR_DIR, "emulator.exe")
ADB_EXE = os.path.join(SDK_ROOT, "platform-tools", "adb.exe")
AVD_NAME = "qqyj_test"
AVD_DIR = os.path.join(os.path.expanduser("~"), ".android", "avd", f"{AVD_NAME}.avd")
PKG_ID = "com.xinyu.mentalhealth"
MAIN_ACTIVITY = f"{PKG_ID}/.MainActivity"
RELEASE_BASE = r"E:\QQYGJX\心悦"
DEFAULT_APK = os.path.join(RELEASE_BASE, "v1.0.1", "心悦.apk")


def parse_version_key(folder_name: str) -> tuple[int, ...]:
    """Extract numeric tuple from a version directory name like v1.0.1."""
    nums = [int(x) for x in re.findall(r"\d+", folder_name)]
    return tuple(nums) if nums else (0,)


def find_latest_apk() -> str:
    """Locate the newest versioned 心悦.apk under E:\\QQYGJX\\心悦\\."""
    if os.path.isdir(RELEASE_BASE):
        candidates = []
        for entry in os.listdir(RELEASE_BASE):
            apk = os.path.join(RELEASE_BASE, entry, "心悦.apk")
            if entry.startswith("v") and os.path.isfile(apk):
                candidates.append((parse_version_key(entry), apk))
        if candidates:
            candidates.sort(key=lambda item: item[0], reverse=True)
            return candidates[0][1]
    if os.path.isfile(DEFAULT_APK):
        return DEFAULT_APK
    raise SystemExit(f"找不到心悦安装包，请检查目录：{RELEASE_BASE}")


def is_qemu_running() -> bool:
    """Check whether qemu-system-x86_64.exe is currently running."""
    res = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq qemu-system-x86_64.exe", "/NH"],
        capture_output=True,
        text=True,
    )
    return "qemu-system-x86_64.exe" in res.stdout


def has_online_emulator() -> bool:
    """Return True if adb sees an online emulator device."""
    res = subprocess.run([ADB_EXE, "devices"], capture_output=True, text=True)
    return bool(re.search(r"^emulator-\d+\s+device\b", res.stdout, re.MULTILINE))


def clear_stale_locks() -> None:
    """Remove leftover AVD lock files when no QEMU instance is running."""
    if is_qemu_running() or not os.path.isdir(AVD_DIR):
        return
    for name in ("hardware-qemu.ini.lock", "multiinstance.lock"):
        target = os.path.join(AVD_DIR, name)
        if os.path.isdir(target):
            shutil.rmtree(target, ignore_errors=True)
        elif os.path.isfile(target):
            try:
                os.remove(target)
            except OSError:
                pass


def launch_emulator() -> None:
    """Launch qqyj_test in its own process group with a visible window."""
    if has_online_emulator():
        print("检测到安卓模拟器已在线，跳过重复启动。")
        return

    if not os.path.isfile(EMULATOR_EXE):
        raise SystemExit(f"找不到模拟器程序：{EMULATOR_EXE}")

    clear_stale_locks()
    env = os.environ.copy()
    env["ANDROID_SDK_ROOT"] = SDK_ROOT
    env["ANDROID_HOME"] = SDK_ROOT

    print(f"正在拉起安卓模拟器（{AVD_NAME}）...")
    subprocess.Popen(
        [EMULATOR_EXE, "-avd", AVD_NAME, "-no-snapshot-load", "-no-boot-anim"],
        cwd=EMULATOR_DIR,
        env=env,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
    )


def wait_for_boot(timeout_sec: int = 120) -> None:
    """Poll adb devices and sys.boot_completed until Android finishes booting."""
    print("等待模拟器启动完成（通常约 20~40 秒）...")
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        if has_online_emulator():
            res = subprocess.run(
                [ADB_EXE, "shell", "getprop", "sys.boot_completed"],
                capture_output=True,
                text=True,
            )
            if res.stdout.strip() == "1":
                print("模拟器系统已就绪。")
                return
        time.sleep(2)
    raise SystemExit("等待模拟器启动超时（120 秒），请检查模拟器窗口提示。")


def install_and_open(apk_path: str) -> None:
    """Copy APK to ASCII temp path, install on emulator, and launch XinYue."""
    tmp_apk = os.path.join(tempfile.gettempdir(), "XinYue-launch.apk")
    shutil.copy2(apk_path, tmp_apk)
    try:
        print(f"正在安装：{apk_path}")
        res = subprocess.run([ADB_EXE, "install", "-r", tmp_apk], capture_output=True, text=True)
        output = (res.stdout or "") + "\n" + (res.stderr or "")
        if "INSTALL_FAILED_UPDATE_INCOMPATIBLE" in output:
            print("检测到签名不一致，先卸载旧版再重新安装...")
            subprocess.run([ADB_EXE, "uninstall", PKG_ID], check=False)
            res = subprocess.run([ADB_EXE, "install", tmp_apk], capture_output=True, text=True)
            output = (res.stdout or "") + "\n" + (res.stderr or "")
        if res.returncode != 0 or "Success" not in output:
            raise SystemExit(f"安装 APK 失败：\n{output.strip()}")
        print("安装成功。")
    finally:
        if os.path.isfile(tmp_apk):
            os.remove(tmp_apk)

    subprocess.run([ADB_EXE, "shell", "wm", "dismiss-keyguard"], check=False)
    subprocess.run([ADB_EXE, "shell", "am", "start", "-n", MAIN_ACTIVITY], check=True)
    print("已在模拟器中打开「心悦」，可以开始测试了！")


def main() -> int:
    if not os.path.isfile(ADB_EXE):
        raise SystemExit(f"找不到 adb：{ADB_EXE}")
    apk_path = find_latest_apk()
    launch_emulator()
    wait_for_boot(120)
    install_and_open(apk_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
