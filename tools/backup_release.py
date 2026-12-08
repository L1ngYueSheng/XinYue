# -*- coding: utf-8 -*-
"""心悦（XinYue）发布打包与双盘备份脚本。

参照 771Toolbox / 771VideoDL 的版本留档习惯，按版本号归档至：
  1. 主目录：E:\\QQYGJX\\心悦\\v<version>\\
       - 心悦.apk
       - 使用说明.txt
       - 心悦_安卓版_v<version>.zip
       - 源码包.zip
       - 发布说明.txt
  2. 镜像目录：D:\\WENJIAN\\ZX\\RJGJX\\
       - 心悦_安卓版_v<version>.zip
       - 心悦_源码包_v<version>.zip
     （目标若已存在则跳过，绝不覆盖旧版本。）

用法：
    py tools\\backup_release.py                  # 自动从 GitHub Releases latest 下载 APK 后备份
    py tools\\backup_release.py <本地APK路径>    # 使用已下载并校验好的本地 APK 执行备份
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

PROJ = r"D:\WENJIAN\AI\FZL"
GRADLE = os.path.join(PROJ, "android", "app", "build.gradle")
DOC = os.path.join(PROJ, "使用说明.txt")
BASE = r"E:\QQYGJX\心悦"
MIRROR = r"D:\WENJIAN\ZX\RJGJX"
PKG_NAME = "心悦"
REPO = "L1ngYueSheng/XinYue"
GH_EXE = r"D:\WENJIAN\RJ\tools\gh\bin\gh.exe"
RELEASE_ASSET = "XinYue-latest.apk"
RELEASE_URL = f"https://github.com/{REPO}/releases/download/latest/{RELEASE_ASSET}"

EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".gradle", "build", "CacheCleaner"}
EXCLUDE_FILES = {"p1.jpg", "local.properties"}
EXCLUDE_EXTS = {".apk", ".jks", ".keystore", ".log"}


def sha256(path: str) -> str:
    """Compute hex SHA-256 digest for a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_gradle_version() -> tuple[str, str]:
    """Read versionName and versionCode from android/app/build.gradle."""
    content = open(GRADLE, encoding="utf-8").read()
    m_name = re.search(r'versionName\s+"([^"]+)"', content)
    m_code = re.search(r'versionCode\s+(\d+)', content)
    if not m_name or not m_code:
        raise SystemExit(f"!! 无法从 {GRADLE} 读取 versionName 或 versionCode")
    return m_name.group(1).strip(), m_code.group(1).strip()


def validate_apk(apk_path: str) -> None:
    """Verify the APK file exists, is non-trivial in size, and contains AndroidManifest.xml."""
    if not os.path.isfile(apk_path):
        raise SystemExit(f"!! 找不到 APK 文件：{apk_path}")
    size = os.path.getsize(apk_path)
    if size <= 1024 * 1024:
        raise SystemExit(f"!! APK 文件过小（{size} 字节），可能下载不完整：{apk_path}")
    try:
        with zipfile.ZipFile(apk_path, "r") as z:
            if "AndroidManifest.xml" not in z.namelist():
                raise SystemExit(f"!! APK 缺少 AndroidManifest.xml：{apk_path}")
    except zipfile.BadZipFile as exc:
        raise SystemExit(f"!! 无效的 APK 压缩包（{exc}）：{apk_path}")


def download_latest_apk(dest_path: str) -> str:
    """Download XinYue-latest.apk from GitHub Releases into dest_path."""
    env = os.environ.copy()
    env["GH_PROMPT_DISABLED"] = "1"

    if os.path.isfile(GH_EXE):
        print(f"正在通过 gh 下载最新 Release APK：{RELEASE_ASSET} ...")
        res = subprocess.run(
            [
                GH_EXE, "release", "download", "latest",
                "-R", REPO,
                "-p", RELEASE_ASSET,
                "-O", dest_path,
                "--clobber",
            ],
            env=env,
        )
        if res.returncode == 0 and os.path.isfile(dest_path) and os.path.getsize(dest_path) > 1024 * 1024:
            return dest_path
        print("!! gh release download 未成功，尝试使用 curl 回退下载...")

    print(f"正在通过 curl 下载：{RELEASE_URL} ...")
    res = subprocess.run(
        ["curl.exe", "-fL", "--retry", "3", "--retry-delay", "2", "-o", dest_path, RELEASE_URL],
        env=env,
    )
    if res.returncode != 0 or not os.path.isfile(dest_path):
        raise SystemExit("!! 无法从 GitHub Releases 下载 APK，请先手动下载后作为参数传入本脚本。")
    return dest_path


def create_source_zip(src_zip: str) -> int:
    """Pack repository source files into src_zip excluding secrets, build artifacts, and P1.jpg."""
    count = 0
    with zipfile.ZipFile(src_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(PROJ):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
            for fname in sorted(files):
                lower_name = fname.lower()
                _, ext = os.path.splitext(lower_name)
                if lower_name in EXCLUDE_FILES or ext in EXCLUDE_EXTS:
                    continue
                full_path = os.path.join(root, fname)
                rel_path = os.path.relpath(full_path, PROJ).replace("\\", "/")
                z.write(full_path, rel_path)
                count += 1
    return count


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not os.path.isfile(DOC):
        raise SystemExit(f"!! 找不到使用说明：{DOC}")

    ver, code = read_gradle_version()
    out_dir = os.path.join(BASE, f"v{ver}")
    os.makedirs(out_dir, exist_ok=True)

    temp_dir = None
    try:
        if argv:
            apk_src = os.path.abspath(argv[0])
        else:
            temp_dir = tempfile.mkdtemp(prefix="xinyue_dl_")
            apk_src = os.path.join(temp_dir, RELEASE_ASSET)
            download_latest_apk(apk_src)

        validate_apk(apk_src)

        apk_name = f"{PKG_NAME}.apk"
        apk_dst = os.path.join(out_dir, apk_name)
        shutil.copy2(apk_src, apk_dst)
        apk_size = os.path.getsize(apk_dst)
        apk_sha = sha256(apk_dst)
        print(f"APK   {apk_name:<30} {apk_size / 1048576:8.2f} MB  sha256 {apk_sha[:16]}…")

        doc_dst = os.path.join(out_dir, "使用说明.txt")
        shutil.copy2(DOC, doc_dst)
        print(f"说明  {'使用说明.txt':<30}（取自 {DOC}）")

        pkg_zip_name = f"{PKG_NAME}_安卓版_v{ver}.zip"
        pkg_zip = os.path.join(out_dir, pkg_zip_name)
        with zipfile.ZipFile(pkg_zip, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(apk_dst, apk_name)
            z.write(doc_dst, "使用说明.txt")
        pkg_size = os.path.getsize(pkg_zip)
        pkg_sha = sha256(pkg_zip)
        print(f"整包  {pkg_zip_name:<30} {pkg_size / 1048576:8.2f} MB  （内含 APK 与使用说明）")

        src_zip_name = "源码包.zip"
        src_zip = os.path.join(out_dir, src_zip_name)
        src_count = create_source_zip(src_zip)
        src_size = os.path.getsize(src_zip)
        src_sha = sha256(src_zip)
        print(f"源码  {src_zip_name:<30} {src_count} 个文件  {src_size / 1048576:.2f} MB")

        note_path = os.path.join(out_dir, "发布说明.txt")
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        lines = [
            f"心悦（XinYue）· 安卓版 v{ver}（versionCode {code}）",
            f"备份时间：{now_str}",
            f"GitHub 仓库：https://github.com/{REPO}",
            f"Releases 发布页：https://github.com/{REPO}/releases/tag/latest",
            "",
            "目录文件清单：",
            f"  {apk_name}",
            f"    大小：{apk_size} 字节（{apk_size / 1048576:.2f} MB）",
            f"    SHA-256：{apk_sha}",
            f"  {pkg_zip_name}",
            f"    内含 {apk_name} + 使用说明.txt（整包分发用）",
            f"    大小：{pkg_size} 字节（{pkg_size / 1048576:.2f} MB）",
            f"    SHA-256：{pkg_sha}",
            f"  {src_zip_name}",
            f"    共 {src_count} 个工程文件（已排除 .git / node_modules / 构建产物 / .apk / 本地无关图片）",
            f"    大小：{src_size} 字节（{src_size / 1048576:.2f} MB）",
            f"    SHA-256：{src_sha}",
            "  使用说明.txt",
            "    与工程根目录 使用说明.txt 一致",
            "",
            "安装与升级说明：",
            "  1. 直接安装 心悦.apk 即可（Android 8.0+ / targetSdk 35）。",
            "  2. 从 v1.0.5 起已启用固定发布签名，后续升级可直接覆盖安装并保留打卡与复测数据（从 v1.0.4 及更早版本升级需最后卸载一次旧版）。",
            "  3. 电脑端可直接解压 源码包.zip 后双击 index.html 离线使用。",
            "",
        ]
        with open(note_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines))
        print(f"清单  {'发布说明.txt':<30} 已写入")

        if os.path.isdir(MIRROR):
            mirror_src_name = f"{PKG_NAME}_源码包_v{ver}.zip"
            print(f"\n镜像备份到 {MIRROR}：")
            for src_file, dst_name in ((pkg_zip, pkg_zip_name), (src_zip, mirror_src_name)):
                dst_file = os.path.join(MIRROR, dst_name)
                if os.path.exists(dst_file):
                    print(f"  [跳过·已存在] {dst_name}")
                    continue
                shutil.copy2(src_file, dst_file)
                if sha256(src_file) != sha256(dst_file):
                    raise SystemExit(f"!! 镜像复制校验失败：{dst_file}")
                print(f"  {dst_name:<36} {os.path.getsize(dst_file) / 1048576:7.2f} MB  哈希校验：True")
        else:
            print(f"\n（跳过镜像备份：目录不存在 {MIRROR}）")

        print(f"\n备份完成！主目录：{out_dir}")
        return 0
    finally:
        if temp_dir and os.path.isdir(temp_dir):
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
