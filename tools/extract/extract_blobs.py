#!/usr/bin/env python3
"""Proprietary blob and firmware extractor and AOSP Soong generator for Xiaomi 15 (dada)."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable

CODEC2_OLD_PAT = re.compile(rb"\x00\x2a\x80\x52..\x00\x94\xe1\x23\x00\x91\xf4\x03\x00\xaa", re.DOTALL)
CODEC2_NEW_PAT = re.compile(rb"\x00\x2c\x80\x52..\x00\x94\xe1\x23\x00\x91\xf4\x03\x00\xaa", re.DOTALL)
DEAD_TOUCH_SERVICES_RE = re.compile(
    r"(?<=\n)\n*service (?:toucheventcheck|panel-info-sh|touch-kmsg-init-sh)\b[^\n]*(?:\n[ \t]+[^\n]*)*\n*"
)
DIAG_VINTF_BP_RE = re.compile(
    r'prebuilt_etc_xml\s*\{\s*name:\s*"vendor\.qti\.diag\.hal\.service\.xml"[\s\S]*?\n\}\s*'
)
NFW_MIUI_RE = re.compile(r"^(NFW_CLIENT_[A-Z0-9_]+\s*=\s*com\.lbe\.security\.miui)\s*$", re.M)
PRIME_MIN_FREQ_RE = re.compile(r"(0x40808200,\s*)800000\b")
BP_MODULE_BLOCK_RE = re.compile(r"^[a-z][a-z0-9_]*\s*\{(?:[^\n]*\}|[\s\S]*?\n\})", re.M)
BP_MODULE_NAME_RE = re.compile(r'\bname:\s*"([^"]+)"')

CN_MODEM_EXPECTED_SHA1 = "2150e489468d7010b4dd3d5c49369da925f00173"
LIBQCCDME_EXPECTED_SHA256 = "a0371c5ba95363f6b665b2c3a96bb2020e00dd02d8d42bdd31ff54e6a32bced9"

CODEC2_BINARIES = (
    "vendor/bin/hw/vendor.qti.media.c2@1.0-service",
    "vendor/bin/hw/vendor.qti.media.c2audio@1.0-service",
)

DISPLAY_CONFIG_FILES = (
    "product/etc/displayconfig/display_id_4630946682710401939.xml",
    "product/etc/displayconfig/display_id_4630947212918452371.xml",
)

REFRESH_RATE_THROTTLING_BLOCK = """        <refreshRateThrottlingMap>
            <refreshRateThrottlingPoint>
                <thermalStatus>severe</thermalStatus>
                <refreshRateRange>
                    <minimum>24</minimum>
                    <maximum>90</maximum>
                </refreshRateRange>
            </refreshRateThrottlingPoint>
            <refreshRateThrottlingPoint>
                <thermalStatus>critical</thermalStatus>
                <refreshRateRange>
                    <minimum>24</minimum>
                    <maximum>60</maximum>
                </refreshRateRange>
            </refreshRateThrottlingPoint>
        </refreshRateThrottlingMap>"""

PARTITION_OUT_MAP = {
    "system": "$(TARGET_COPY_OUT_SYSTEM)",
    "system_ext": "$(TARGET_COPY_OUT_SYSTEM_EXT)",
    "product": "$(TARGET_COPY_OUT_PRODUCT)",
    "vendor": "$(TARGET_COPY_OUT_VENDOR)",
    "odm": "$(TARGET_COPY_OUT_ODM)",
}

PARTITION_SOONG_PROP = {
    "system_ext": "system_ext_specific: true,",
    "product": "product_specific: true,",
    "vendor": "soc_specific: true,",
    "odm": "device_specific: true,",
}

UNPACKABLE_FS_PARTITIONS = ("odm", "vendor", "product", "system", "system_ext", "mi_ext")

# Verified AOSP/CLO/compat external libraries resolvable in Soong (filters broken Hexagon/vendor-private DT_NEEDEDs)
KNOWN_EXTERNAL_SHARED_LIBS = frozenset({
    "android.frameworks.location.altitude-V2-ndk",
    "android.frameworks.sensorservice-V1-ndk",
    "android.frameworks.sensorservice@1.0",
    "android.hardware.biometrics.common-V4-ndk",
    "android.hardware.biometrics.face-V4-ndk",
    "android.hardware.biometrics.fingerprint-V4-ndk",
    "android.hardware.bluetooth-V1-ndk",
    "android.hardware.bluetooth.audio@2.0",
    "android.hardware.bluetooth.audio@2.1",
    "android.hardware.bluetooth.finder-V1-ndk",
    "android.hardware.bluetooth.lmp_event-V1-ndk",
    "android.hardware.bluetooth@1.0",
    "android.hardware.common-V2-ndk",
    "android.hardware.common.fmq-V1-ndk",
    "android.hardware.contexthub-V3-ndk",
    "android.hardware.drm-V1-ndk",
    "android.hardware.gatekeeper-V1-ndk",
    "android.hardware.gnss-V4-ndk",
    "android.hardware.graphics.allocator-V2-ndk",
    "android.hardware.graphics.allocator@4.0",
    "android.hardware.graphics.bufferqueue@1.0",
    "android.hardware.graphics.bufferqueue@2.0",
    "android.hardware.graphics.common-V7-ndk",
    "android.hardware.graphics.common@1.0",
    "android.hardware.graphics.common@1.1",
    "android.hardware.graphics.common@1.2",
    "android.hardware.graphics.mapper@2.0",
    "android.hardware.graphics.mapper@2.1",
    "android.hardware.graphics.mapper@3.0",
    "android.hardware.graphics.mapper@4.0",
    "android.hardware.health-V1-ndk",
    "android.hardware.health@1.0",
    "android.hardware.health@2.0",
    "android.hardware.health@2.1",
    "android.hardware.keymaster-V4-ndk",
    "android.hardware.keymaster@4.0",
    "android.hardware.keymaster@4.1",
    "android.hardware.light-V2-ndk",
    "android.hardware.media.c2-V1-ndk",
    "android.hardware.media.c2@1.0",
    "android.hardware.media.c2@1.1",
    "android.hardware.media.c2@1.2",
    "android.hardware.nfc-V1-ndk",
    "android.hardware.power@1.2",
    "android.hardware.radio-V3-ndk",
    "android.hardware.radio.config-V3-ndk",
    "android.hardware.radio.data-V3-ndk",
    "android.hardware.radio.messaging-V3-ndk",
    "android.hardware.radio.modem-V3-ndk",
    "android.hardware.radio.network-V3-ndk",
    "android.hardware.radio.sap-V1-ndk",
    "android.hardware.radio.sim-V3-ndk",
    "android.hardware.radio.voice-V3-ndk",
    "android.hardware.secure_element-V1-ndk",
    "android.hardware.secure_element@1.0",
    "android.hardware.security.keymint-V3-ndk",
    "android.hardware.security.rkp-V3-ndk",
    "android.hardware.security.secureclock-V1-ndk",
    "android.hardware.security.sharedsecret-V1-ndk",
    "android.hardware.sensors-V3-ndk",
    "android.hardware.sensors@2.0",
    "android.hardware.sensors@2.0-ScopedWakelock",
    "android.hardware.sensors@2.1",
    "android.hardware.soundtrigger3-V1-ndk",
    "android.hardware.thermal-V1-ndk",
    "android.hardware.thermal@2.0",
    "android.hardware.weaver-V2-ndk",
    "android.hardware.wifi.hostapd-V2-ndk",
    "android.hardware.wifi.supplicant-V3-ndk",
    "android.hidl.allocator@1.0",
    "android.hidl.memory@1.0",
    "android.media.audio.common.types-V2-ndk",
    "android.media.audio.common.types-V3-ndk",
    "android.media.audio.common.types-V5-cpp",
    "android.se.omapi-V1-ndk",
    "android.system.net.netd-V1-ndk",
    "audioclient-types-aidl-cpp",
    "com.dsi.ant@1.0",
    "libEGL",
    "libGLESv2",
    "libGLESv3",
    "libaaudio",
    "libaconfig_storage_read_api_cc",
    "libandroid",
    "libandroid_net",
    "libandroid_runtime",
    "libandroid_runtime_lazy",
    "libaudiobase",
    "libaudioclient",
    "libaudiofoundation",
    "libaudioroute",
    "libaudioroute-v34",
    "libaudioutils",
    "libavservices_minijail",
    "libbase",
    "libbinder",
    "libbinder_ndk",
    "libbpf_bcc",
    "libbpf_minimal",
    "libc",
    "libc++",
    "libcamera2ndk_vendor",
    "libcamera_metadata",
    "libclang_rt.ubsan_standalone",
    "libcld80211",
    "libcodec2",
    "libcodec2_aidl",
    "libcodec2_hal_common",
    "libcodec2_hidl@1.0",
    "libcodec2_hidl@1.1",
    "libcodec2_hidl@1.2",
    "libcodec2_soft_common",
    "libcodec2_vndk",
    "libcom.android.tethering.connectivity_native",
    "libcrypto",
    "libcurl",
    "libcutils",
    "libdisplayconfig.qti",
    "libdisplayconfig.system.qti",
    "libdisplaydebug",
    "libdl",
    "libdmabufheap",
    "libdng_sdk",
    "libdrm",
    "libdumpstateutil",
    "libexif",
    "libexpat",
    "libflatbuffers-cpp",
    "libfmq",
    "libgatekeeper",
    "libgralloc.qti",
    "libgralloccore",
    "libgralloctypes",
    "libgrallocutils",
    "libgui",
    "libgui_shim",
    "libhardware",
    "libhardware_legacy",
    "libhidlbase",
    "libhidlmemory",
    "libhidltransport",
    "libhwbinder",
    "libhwui",
    "libimage_io",
    "libinput",
    "libinput_shim",
    "libion",
    "libjpeg",
    "libjson",
    "libjsoncpp",
    "libkeymaster_messages",
    "liblog",
    "libm",
    "libmedia",
    "libmedia_helper",
    "libmediandk",
    "libmemunreachable",
    "libminijail",
    "libmisight",
    "libnativehelper",
    "libnativewindow",
    "libnetutils",
    "libnl",
    "libpalclient",
    "libpiex",
    "libpng",
    "libpower",
    "libprocessgroup",
    "libprocessgroup_shim",
    "libqdMetaData",
    "libqdutils",
    "libqservice",
    "libqti_vndfwk_detect",
    "libqti_vndfwk_detect_vendor",
    "librmnetctl",
    "libsdedrm",
    "libsdmdal",
    "libsdmutils",
    "libselinux",
    "libsensorndkbridge",
    "libsqlite",
    "libssl",
    "libstagefright_foundation",
    "libsync",
    "libtensorflowlite_c",
    "libtinyalsa",
    "libtinyxml2-v34",
    "libui",
    "libui-v34",
    "libui-v34_shim",
    "libutils",
    "libutilscallstack",
    "libvmmem",
    "libvndksupport",
    "libvulkan",
    "libwpa_client",
    "libxlog",
    "libxml2",
    "libyuv",
    "libz",
    "mapper.qti",
    "qti-audio-types-aidl-V1-ndk",
    "server_configurable_flags",
    "vendor.display.config@2.0",
    "vendor.qti.hardware.agm-V1-ndk",
    "vendor.qti.hardware.bluetooth.audio-V1-ndk",
    "vendor.qti.hardware.bluetooth_audio@2.0",
    "vendor.qti.hardware.bluetooth_audio@2.1",
    "vendor.qti.hardware.camera.aon-V2-ndk",
    "vendor.qti.hardware.display.color-V1-ndk",
    "vendor.qti.hardware.display.config-V12-ndk",
    "vendor.qti.hardware.display.config-V16-ndk",
    "vendor.qti.hardware.display.config-V5-ndk",
    "vendor.qti.hardware.display.config-V7-ndk",
    "vendor.qti.hardware.display.mapper@2.0",
    "vendor.qti.hardware.display.mapper@3.0",
    "vendor.qti.hardware.display.mapper@4.0",
    "vendor.qti.hardware.display.mapperextensions@1.0",
    "vendor.qti.hardware.display.mapperextensions@1.1",
    "vendor.qti.hardware.display.postproc-V1-ndk",
    "vendor.qti.hardware.pal-V1-ndk",
    "vendor.qti.hardware.paleventnotifier-V2-ndk",
    "wifi_legacy",
})


def sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def patch_codec2_component_store(binary_path: Path) -> str:
    raw = binary_path.read_bytes()
    old_hits = list(CODEC2_OLD_PAT.finditer(raw))
    new_hits = list(CODEC2_NEW_PAT.finditer(raw))
    if len(new_hits) == 1 and len(old_hits) == 0:
        return "already_patched"
    if len(old_hits) != 1:
        raise RuntimeError(
            f"Unexpected Codec2 ComponentStore pattern count in {binary_path}: old={len(old_hits)}, new={len(new_hits)}"
        )
    off = old_hits[0].start()
    patched = raw[:off] + b"\x00\x2c\x80\x52" + raw[off + 4 :]
    binary_path.write_bytes(patched)
    return f"patched@{hex(off)}"


def strip_dead_touchfeature_services(rc_text: str) -> str:
    cleaned = DEAD_TOUCH_SERVICES_RE.sub("", rc_text)
    for dead in ("toucheventcheck", "panel-info-sh", "touch-kmsg-init-sh", "vendor_touch_init_shell"):
        if dead in cleaned:
            raise RuntimeError(f"Dead touch service token '{dead}' still present after strip")
    return cleaned


def apply_display_thermal_throttling_fixup(xml_text: str) -> str:
    if "<refreshRateThrottlingMap>" in xml_text:
        return xml_text
    closing = "    </thermalThrottling>"
    if closing not in xml_text:
        raise RuntimeError("Missing </thermalThrottling> anchor in displayconfig XML")
    return xml_text.replace(closing, REFRESH_RATE_THROTTLING_BLOCK + "\n" + closing, 1)


def apply_gps_conf_nfw_fixup(conf_text: str) -> str:
    return NFW_MIUI_RE.sub(r"# \1", conf_text)


def apply_perfboosts_prime_freq_fixup(xml_text: str) -> str:
    return PRIME_MIN_FREQ_RE.sub(r"\g<1>1017600", xml_text)


def apply_wcnss_cfg_fixup(ini_text: str) -> str:
    return re.sub(r"^gEnableUnitTestFramework=1\s*$", "gEnableUnitTestFramework=0", ini_text, flags=re.M)


def remove_mk_entries(mk_text: str, forbidden_tokens: tuple[str, ...]) -> str:
    out: list[str] = []
    for ln in mk_text.splitlines():
        if any(tok in ln for tok in forbidden_tokens):
            if not ln.rstrip().endswith("\\") and out and out[-1].rstrip().endswith("\\"):
                out[-1] = out[-1].rstrip()[:-1].rstrip()
            continue
        out.append(ln)
    return "\n".join(out) + "\n"


def _deduplicate_soong_namespaces_mk(mk_text: str) -> str:
    lines = mk_text.splitlines()
    out: list[str] = []
    seen_ns: set[str] = set()
    i = 0
    while i < len(lines):
        if re.match(r"^\s*PRODUCT_SOONG_NAMESPACES\s*\+=", lines[i]):
            block = [lines[i]]
            while block[-1].rstrip().endswith("\\") and i + 1 < len(lines):
                i += 1
                block.append(lines[i])
            block_str = "\n".join(block)
            ns_vals = re.findall(r"\bvendor/[A-Za-z0-9_./-]+\b", block_str)
            fresh = [v for v in ns_vals if v not in seen_ns]
            seen_ns.update(fresh)
            if fresh:
                out.append("PRODUCT_SOONG_NAMESPACES += \\")
                for idx, v in enumerate(fresh):
                    suffix = " \\" if idx + 1 < len(fresh) else ""
                    out.append(f"    {v}{suffix}")
            elif not ns_vals:
                out.extend(block)
        else:
            out.append(lines[i])
        i += 1
    return "\n".join(out) + "\n"


def _merge_extra_bp(bp_text: str, extra_bp: str) -> str:
    if not extra_bp.strip():
        return bp_text
    existing_names = set(BP_MODULE_NAME_RE.findall(bp_text))
    additions: list[str] = []
    for m in BP_MODULE_BLOCK_RE.finditer(extra_bp):
        block = m.group(0).strip()
        nm = BP_MODULE_NAME_RE.search(block)
        if nm and nm.group(1) in existing_names:
            continue
        if nm:
            existing_names.add(nm.group(1))
        additions.append(block)
    if not additions:
        return bp_text
    return bp_text.rstrip() + "\n\n" + "\n\n".join(additions)


def _merge_extra_mk(mk_text: str, extra_mk: str) -> str:
    if not extra_mk.strip():
        return mk_text
    existing_copy_pairs = set(re.findall(r"vendor/xiaomi/dada/proprietary/[^\s\\]+", mk_text))
    existing_pkgs: set[str] = set()
    for m in re.finditer(r"PRODUCT_PACKAGES\s*\+=\s*((?:[^\n]*\\\n)*[^\n]*)", mk_text):
        for tok in re.split(r"[\s\\]+", m.group(1)):
            if tok:
                existing_pkgs.add(tok)

    new_copies: list[str] = []
    new_pkgs: list[str] = []
    other_lines: list[str] = []
    lines = extra_mk.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^\s*PRODUCT_COPY_FILES\s*\+=", ln):
            block = [ln]
            while block[-1].rstrip().endswith("\\") and i + 1 < len(lines):
                i += 1
                block.append(lines[i])
            joined = " ".join(b.rstrip().rstrip("\\") for b in block)
            rhs = joined.split("+=", 1)[1]
            for tok in rhs.split():
                if tok not in existing_copy_pairs:
                    existing_copy_pairs.add(tok)
                    new_copies.append(tok)
        elif re.match(r"^\s*PRODUCT_PACKAGES\s*\+=", ln):
            block = [ln]
            while block[-1].rstrip().endswith("\\") and i + 1 < len(lines):
                i += 1
                block.append(lines[i])
            joined = " ".join(b.rstrip().rstrip("\\") for b in block)
            rhs = joined.split("+=", 1)[1]
            for tok in rhs.split():
                if tok not in existing_pkgs:
                    existing_pkgs.add(tok)
                    new_pkgs.append(tok)
        elif ln.strip() and not ln.strip().startswith("#"):
            if ln.strip() not in mk_text:
                other_lines.append(ln)
        i += 1

    parts = [mk_text.rstrip()]
    if new_copies:
        parts.append("PRODUCT_COPY_FILES += \\\n" + " \\\n".join(f"    {c}" for c in new_copies))
    if new_pkgs:
        parts.append("PRODUCT_PACKAGES += \\\n" + " \\\n".join(f"    {p}" for p in new_pkgs))
    if other_lines:
        parts.append("\n".join(other_lines))
    return "\n\n".join(parts)


def transform_vendor_blueprints(bp_text: str, mk_text: str, extra_bp: str, extra_mk: str) -> tuple[str, str]:
    bp = bp_text
    bp = bp.replace("libprotobuf-cpp-lite-21.12-vendorcompat", "libprotobuf-cpp-lite-21.12")
    bp = bp.replace("libprotobuf-cpp-full-21.12-vendorcompat", "libprotobuf-cpp-full-21.12")
    bp = DIAG_VINTF_BP_RE.sub("", bp)
    bp = _merge_extra_bp(bp.rstrip(), extra_bp) + "\n"

    mk = remove_mk_entries(
        mk_text,
        ("qspa_system.rc", "qspa_default.rc", "MiuiScanner", "vendor.qti.diag.hal.service.xml"),
    )
    mk = _deduplicate_soong_namespaces_mk(mk).rstrip()
    mk = _merge_extra_mk(mk, extra_mk) + "\n"
    return bp, mk


def generate_radio_android_mk(radio_files: list[tuple[str, str]], radio_dir: Path) -> str:
    """Verify SHA1 of every firmware image offline and emit AOSP add-radio-file calls."""
    lines = [
        "# Auto-generated by device/xiaomi/dada/tools/extract/extract_blobs.py",
        "# Radio firmware packaging (SHA1 verified during extraction).",
        "",
        "LOCAL_PATH := $(call my-dir)",
        "",
        "ifeq ($(TARGET_DEVICE),dada)",
    ]
    for img_name, expected_sha1 in radio_files:
        img_path = radio_dir / img_name
        if not img_path.is_file():
            raise FileNotFoundError(f"Missing radio firmware image: {img_path}")
        if expected_sha1:
            actual_sha1 = sha1_file(img_path)
            if actual_sha1 != expected_sha1:
                raise RuntimeError(
                    f"Radio firmware SHA1 mismatch for {img_name}: expected {expected_sha1}, got {actual_sha1}"
                )
        lines.append(f"$(call add-radio-file,radio/{img_name})")
    lines.extend(["endif", ""])
    return "\n".join(lines)


def parse_firmware_list(fw_list_path: Path) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for raw in fw_list_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "|" in line:
            name, sha1 = line.split("|", 1)
            entries.append((name.split(";", 1)[0].strip(), sha1.strip()))
        else:
            entries.append((line.split(";", 1)[0].strip(), ""))
    return entries


def parse_proprietary_entries(prop_list_path: Path) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for raw in prop_list_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        body = line.split("|", 1)[0].strip()
        is_soong = body.startswith("-")
        if is_soong:
            body = body[1:]
        parts = body.split(";")
        path_spec = parts[0]
        flags = parts[1:]
        src_rel, dst_rel = path_spec.split(":", 1) if ":" in path_spec else (path_spec, path_spec)
        entries.append({
            "src": src_rel,
            "dst": dst_rel,
            "soong": is_soong,
            "flags": flags,
        })
    return entries


def _resolve_extracted_file(fs_root: Path, src_rel: str) -> Path | None:
    """Resolve an extracted file path, handling SAR system/system/... and nested partition roots."""
    cand = fs_root / src_rel
    if cand.is_file() or cand.is_symlink():
        return cand
    if "/" in src_rel:
        part, _ = src_rel.split("/", 1)
        if (fs_root / part / part).is_dir():
            nested = fs_root / part / src_rel
            if nested.is_file() or nested.is_symlink():
                return nested
    return None


def _fix_elf_soname(elf_path: Path, expected_soname: str) -> None:
    patchelf = shutil.which("patchelf")
    if not patchelf:
        raise RuntimeError(f"patchelf not found in PATH (needed for FIX_SONAME on {elf_path})")
    subprocess.run([patchelf, "--set-soname", expected_soname, str(elf_path)], check=True)


def apply_vendor_fixups(prop_dst: Path, radio_dst: Path, fw_list: Path, out_vendor: Path) -> None:
    """Apply all deterministic binary/config fixups and verify mandatory invariants."""
    for rel in CODEC2_BINARIES:
        bin_path = prop_dst / rel
        if not bin_path.is_file():
            raise FileNotFoundError(f"Missing required Codec2 service binary: {bin_path}")
        res = patch_codec2_component_store(bin_path)
        print(f"[INFO] Codec2 fixup {rel}: {res}")

    touch_rc = prop_dst / "odm/etc/init/vendor.xiaomi.hw.touchfeature-service.rc"
    if not touch_rc.is_file():
        raise FileNotFoundError(f"Missing touchfeature init rc: {touch_rc}")
    touch_rc.write_text(strip_dead_touchfeature_services(touch_rc.read_text(encoding="utf-8")), encoding="utf-8")
    print("[INFO] Verified touchfeature-service.rc free of dead oneshot services.")

    for rel in DISPLAY_CONFIG_FILES:
        dcfg = prop_dst / rel
        if dcfg.is_file():
            dcfg.write_text(apply_display_thermal_throttling_fixup(dcfg.read_text(encoding="utf-8")), encoding="utf-8")

    gps_conf = prop_dst / "vendor/etc/gps.conf"
    if gps_conf.is_file():
        gps_conf.write_text(apply_gps_conf_nfw_fixup(gps_conf.read_text(encoding="utf-8")), encoding="utf-8")

    perf_xml = prop_dst / "vendor/etc/perf/perfboostsconfig.xml"
    if perf_xml.is_file():
        perf_xml.write_text(apply_perfboosts_prime_freq_fixup(perf_xml.read_text(encoding="utf-8")), encoding="utf-8")

    wcnss_ini = prop_dst / "vendor/etc/wifi/peach_v2/WCNSS_qcom_cfg.ini"
    if wcnss_ini.is_file():
        wcnss_ini.write_text(apply_wcnss_cfg_fixup(wcnss_ini.read_text(encoding="utf-8")), encoding="utf-8")

    qccdme = prop_dst / "system_ext/lib64/libqccdme.so"
    if not qccdme.is_file() or sha256_file(qccdme) != LIBQCCDME_EXPECTED_SHA256:
        raise RuntimeError(f"libqccdme.so missing or checksum mismatch at {qccdme}")
    print(f"[INFO] Verified libqccdme.so SHA256={LIBQCCDME_EXPECTED_SHA256[:16]}...")

    cn_modem = prop_dst / "vendor/firmware/modemfirmware-cn.img"
    if not cn_modem.is_file() or sha1_file(cn_modem) != CN_MODEM_EXPECTED_SHA1:
        raise RuntimeError(f"modemfirmware-cn.img missing or SHA1 mismatch at {cn_modem}")
    print(f"[INFO] Verified modemfirmware-cn.img SHA1={CN_MODEM_EXPECTED_SHA1[:16]}...")

    fw_entries = parse_firmware_list(fw_list)
    ab_parts = " \\\n    ".join(Path(img).stem for img, _ in fw_entries)
    (out_vendor / "BoardConfigVendor.mk").write_text(
        "# Auto-generated by extract_blobs.py\n\n"
        f"AB_OTA_PARTITIONS += \\\n    {ab_parts}\n",
        encoding="utf-8",
    )
    radio_mk = generate_radio_android_mk(fw_entries, radio_dst)
    (out_vendor / "Android.mk").write_text(radio_mk, encoding="utf-8")
    print(f"[INFO] Verified all {len(fw_entries)} radio firmware SHA1s and wrote native AOSP Android.mk.")


def select_stock_ota_order(firmware_cache: Path) -> list[tuple[str, Path]]:
    """Return available HyperOS OTA zips with EEA (*XOCEUXM*) primary for base radio/HAL parity and CN (*XOCCNXM*) for CN-specific assets."""
    ordered: list[tuple[str, Path]] = []
    eea_zips = sorted(firmware_cache.glob("*XOCEUXM*.zip"))
    cn_zips = sorted(firmware_cache.glob("*XOCCNXM*.zip"))
    if eea_zips:
        ordered.append(("eea", eea_zips[-1]))
    if cn_zips:
        ordered.append(("cn", cn_zips[-1]))
    if not ordered:
        raise FileNotFoundError(f"No EEA (*XOCEUXM*.zip) or CN (*XOCCNXM*.zip) HyperOS OTA found in {firmware_cache}")
    return ordered


def _unpack_ota_partitions(
    ota_sources: list[tuple[str, Path]],
    tmp_path: Path,
    partitions: Iterable[str],
) -> tuple[dict[str, Path], dict[str, Path]]:
    dumper = shutil.which("payload-dumper-go")
    if not dumper:
        raise RuntimeError("payload-dumper-go not found in PATH")
    fsck = shutil.which("fsck.erofs")
    if not fsck:
        raise RuntimeError("fsck.erofs not found in PATH")

    part_list = list(partitions)
    unpacked_img_dirs: dict[str, Path] = {}
    fs_roots: dict[str, Path] = {}
    for tag, ota_zip in ota_sources:
        img_dir = tmp_path / f"{tag}_imgs"
        img_dir.mkdir(parents=True, exist_ok=True)
        cmd = [dumper, "-o", str(img_dir)]
        if part_list:
            cmd.extend(["-p", ",".join(part_list)])
        cmd.append(str(ota_zip))
        subprocess.run(cmd, check=True)
        unpacked_img_dirs[tag] = img_dir
        fs_root = tmp_path / f"fs_{tag}"
        for part in UNPACKABLE_FS_PARTITIONS:
            img = img_dir / f"{part}.img"
            if img.is_file():
                part_out = fs_root / part
                part_out.mkdir(parents=True, exist_ok=True)
                subprocess.run([fsck, f"--extract={part_out}", "--no-preserve-owner", str(img)], check=True)
        fs_roots[tag] = fs_root
    return unpacked_img_dirs, fs_roots


def _extract_single_fs_partition(dumper: str, fsck: str, ota_zip: Path, part: str, work_base: Path) -> Path | None:
    """Extract one filesystem partition image, unpack via fsck.erofs, and delete the raw .img immediately."""
    img_dir = work_base / f"img_{part}"
    fs_root = work_base / f"fs_{part}"
    if img_dir.exists():
        shutil.rmtree(img_dir)
    if fs_root.exists():
        shutil.rmtree(fs_root)
    img_dir.mkdir(parents=True)
    subprocess.run([dumper, "-p", part, "-o", str(img_dir), str(ota_zip)], check=True)
    img = img_dir / f"{part}.img"
    if not img.is_file():
        shutil.rmtree(img_dir, ignore_errors=True)
        return None
    part_out = fs_root / part
    part_out.mkdir(parents=True)
    try:
        subprocess.run([fsck, f"--extract={part_out}", "--no-preserve-owner", str(img)], check=True)
    finally:
        shutil.rmtree(img_dir, ignore_errors=True)
    return fs_root


def _extract_missing_from_firmware_cache(
    missing_entries: list[dict[str, object]],
    firmware_cache: Path,
    prop_dst: Path,
    work_dir: Path | None = None,
) -> list[str]:
    if not missing_entries:
        return []
    dumper = shutil.which("payload-dumper-go")
    if not dumper:
        raise RuntimeError("payload-dumper-go not found in PATH")
    fsck = shutil.which("fsck.erofs")
    if not fsck:
        raise RuntimeError("fsck.erofs not found in PATH")

    ota_sources = select_stock_ota_order(firmware_cache)
    work_parent = work_dir if work_dir is not None else prop_dst.parent.parent / ".extract-work"
    work_parent.mkdir(parents=True, exist_ok=True)
    remaining = list(missing_entries)

    with tempfile.TemporaryDirectory(prefix="dada_seed_fill_", dir=str(work_parent)) as tmp:
        tmp_path = Path(tmp)
        for tag, ota_zip in ota_sources:
            if not remaining:
                break
            needed_parts = sorted({
                str(e["src"]).split("/", 1)[0]
                for e in remaining
                if str(e["src"]).split("/", 1)[0] in UNPACKABLE_FS_PARTITIONS
            })
            for part in needed_parts:
                part_entries = [e for e in remaining if str(e["src"]).split("/", 1)[0] == part]
                if not part_entries:
                    continue
                fs_root = _extract_single_fs_partition(dumper, fsck, ota_zip, part, tmp_path / tag)
                if fs_root is None:
                    continue
                try:
                    next_remaining: list[dict[str, object]] = []
                    for entry in remaining:
                        if str(entry["src"]).split("/", 1)[0] != part:
                            next_remaining.append(entry)
                            continue
                        src_rel = str(entry["src"])
                        dst_rel = str(entry["dst"])
                        flags = list(entry["flags"])
                        if dst_rel == "odm/etc/izat_device_cn.conf":
                            if tag != "cn":
                                next_remaining.append(entry)
                                continue
                            src_file = _resolve_extracted_file(fs_root, "odm/etc/izat_device.conf")
                        else:
                            src_file = _resolve_extracted_file(fs_root, src_rel)
                        if src_file is None:
                            next_remaining.append(entry)
                            continue
                        dst_file = prop_dst / dst_rel
                        dst_file.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src_file, dst_file)
                        if "FIX_SONAME" in flags:
                            _fix_elf_soname(dst_file, dst_file.name)
                    remaining = next_remaining
                finally:
                    shutil.rmtree(fs_root, ignore_errors=True)
    return [str(e["dst"]) for e in remaining]


def _read_dt_needed(elf_path: Path) -> list[str]:
    tool = shutil.which("llvm-readelf") or shutil.which("readelf")
    if not tool or not elf_path.is_file():
        return []
    res = subprocess.run([tool, "-d", str(elf_path)], capture_output=True, text=True, check=False)
    deps: list[str] = []
    for line in res.stdout.splitlines():
        m = re.search(r"\(NEEDED\)\s+Shared library:\s+\[([^\]]+)\]", line)
        if m:
            lib = m.group(1)
            if lib.endswith(".so"):
                deps.append(lib[:-3])
    return deps


def _sanitize_module_name(rel_path: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", rel_path)


def _detect_bin_kind(file_path: Path, fname: str) -> str:
    if fname.endswith(".sh"):
        return "sh"
    if file_path.is_file():
        try:
            head = file_path.read_bytes()[:4]
        except OSError:
            head = b""
        if head == b"\x7fELF":
            return "elf"
        if head.startswith(b"#!"):
            return "sh"
    return "elf"


def _parse_flag_values(flags: list[str], prefix: str) -> list[str]:
    vals: list[str] = []
    for fl in flags:
        if fl.startswith(prefix):
            raw = fl[len(prefix) :]
            vals.extend(v for v in raw.split(",") if v)
    return vals


def generate_stock_blueprints(
    prop_list: Path,
    prop_dst: Path,
    extra_bp: str,
    extra_mk: str,
) -> tuple[str, str]:
    """Generate AOSP Android.bp and dada-vendor.mk from proprietary-files.txt and extracted files."""
    entries = parse_proprietary_entries(prop_list)
    extra_defined_srcs = set(re.findall(r'"proprietary/([^"]+)"', extra_bp))
    extra_copy_dsts = set(re.findall(r"vendor/xiaomi/dada/proprietary/([^:\s]+):", extra_mk))
    extra_mod_names = set(BP_MODULE_NAME_RE.findall(extra_bp))

    # Pre-scan all .so module names for DT_NEEDED filtering (including MODULE_SUFFIX overrides)
    generated_so_mods: set[str] = set(extra_mod_names)
    so_suffix_by_part_stem: dict[tuple[str, str], str] = {}
    for entry in entries:
        dst_rel = str(entry["dst"])
        flags = list(entry["flags"])
        if dst_rel in extra_defined_srcs or dst_rel in extra_copy_dsts:
            continue
        if "/lib/rfsa/" in dst_rel or "/lib64/rfsa/" in dst_rel:
            continue
        if dst_rel.endswith(".so"):
            part = dst_rel.split("/", 1)[0]
            stem = Path(dst_rel).name[:-3]
            sfx_vals = _parse_flag_values(flags, "MODULE_SUFFIX=")
            mod_name = stem + sfx_vals[0] if sfx_vals else stem
            generated_so_mods.add(mod_name)
            if sfx_vals:
                so_suffix_by_part_stem[(part, stem)] = mod_name

    resolvable_shared_libs = generated_so_mods | KNOWN_EXTERNAL_SHARED_LIBS

    def filter_deps(raw_deps: list[str], part: str) -> list[str]:
        out_deps: list[str] = []
        seen: set[str] = set()
        for d in raw_deps:
            mapped = so_suffix_by_part_stem.get((part, d), d)
            if mapped in resolvable_shared_libs and mapped not in seen:
                seen.add(mapped)
                out_deps.append(mapped)
        return out_deps

    bp_blocks: list[str] = [
        "// Auto-generated unified Xiaomi 15 (dada) proprietary Android.bp",
    ]
    copy_lines: list[str] = []
    pkg_lines: list[str] = []
    used_mod_names: set[str] = set(extra_mod_names)

    def unique_name(base: str, dst_rel: str) -> str:
        if base not in used_mod_names:
            used_mod_names.add(base)
            return base
        disamb = _sanitize_module_name(dst_rel)
        used_mod_names.add(disamb)
        return disamb

    for entry in entries:
        dst_rel = str(entry["dst"])
        flags = list(entry["flags"])
        if "vendor.qti.diag.hal.service.xml" in dst_rel or "qspa_system.rc" in dst_rel or "qspa_default.rc" in dst_rel:
            continue

        # Always emit SYMLINK= install_symlink modules even if target itself is in extra_bp or copied
        for sym_dst in _parse_flag_values(flags, "SYMLINK="):
            sym_part, sym_rel = sym_dst.split("/", 1)
            sym_part_prop = PARTITION_SOONG_PROP.get(sym_part, "")
            sym_name = unique_name(_sanitize_module_name(sym_dst), sym_dst)
            sym_lines = [
                "install_symlink {",
                f'    name: "{sym_name}",',
                f"    {sym_part_prop}" if sym_part_prop else "",
                f'    installed_location: "{sym_rel}",',
                f'    symlink_target: "/{dst_rel}",',
                "}",
            ]
            bp_blocks.append("\n".join(x for x in sym_lines if x))
            pkg_lines.append(f"    {sym_name}")

        if dst_rel in extra_defined_srcs or dst_rel in extra_copy_dsts:
            continue

        part, rel_in_part = dst_rel.split("/", 1)
        out_var = PARTITION_OUT_MAP.get(part)
        part_prop = PARTITION_SOONG_PROP.get(part, "")
        file_path = prop_dst / dst_rel
        fname = Path(dst_rel).name
        required_vals = _parse_flag_values(flags, "REQUIRED=")
        overrides_vals = _parse_flag_values(flags, "OVERRIDES=")

        if "/lib/rfsa/" in dst_rel or "/lib64/rfsa/" in dst_rel:
            rfsa_sub = rel_in_part.split("rfsa/", 1)[1]
            rfsa_rel_dir = str(Path(rfsa_sub).parent) if "/" in rfsa_sub else ""
            mod_name = unique_name(_sanitize_module_name(dst_rel), dst_rel)
            lines = [
                "prebuilt_rfsa {",
                f'    name: "{mod_name}",',
                f'    filename: "{fname}",',
                '    owner: "xiaomi",',
                f'    src: "proprietary/{dst_rel}",',
                f'    relative_install_path: "{rfsa_rel_dir}",' if rfsa_rel_dir and rfsa_rel_dir != "." else "",
                f"    {part_prop}" if part_prop else "",
                "}",
            ]
            bp_blocks.append("\n".join(x for x in lines if x))
            pkg_lines.append(f"    {mod_name}")
        elif fname.endswith(".apex"):
            mod_name = unique_name(Path(dst_rel).stem, dst_rel)
            lines = [
                "prebuilt_apex {",
                f'    name: "{mod_name}",',
                '    owner: "xiaomi",',
                f'    src: "proprietary/{dst_rel}",',
                f'    filename: "{fname}",',
                f"    {part_prop}" if part_prop else "",
                "}",
            ]
            bp_blocks.append("\n".join(x for x in lines if x))
            pkg_lines.append(f"    {mod_name}")
        elif fname.endswith(".apk"):
            mod_name = unique_name(Path(dst_rel).stem, dst_rel)
            priv = "priv-app/" in rel_in_part
            presigned = "PRESIGNED" in flags
            lines = [
                "android_app_import {",
                f'    name: "{mod_name}",',
                '    owner: "xiaomi",',
                f'    apk: "proprietary/{dst_rel}",',
            ]
            if overrides_vals:
                lines.append("    overrides: [" + ", ".join(f'"{o}"' for o in overrides_vals) + "],")
            if required_vals:
                lines.append("    required: [" + ", ".join(f'"{r}"' for r in required_vals) + "],")
            if presigned:
                lines.append("    presigned: true,")
                lines.append("    preprocessed: true,")
            else:
                lines.append('    certificate: "platform",')
            if priv:
                lines.append("    privileged: true,")
            if part_prop:
                lines.append(f"    {part_prop}")
            lines.append("    dex_preopt: { enabled: false },")
            lines.append("}")
            bp_blocks.append("\n".join(lines))
            pkg_lines.append(f"    {mod_name}")
        elif fname.endswith(".jar"):
            mod_name = unique_name(Path(dst_rel).stem, dst_rel)
            lines = [
                "dex_import {",
                f'    name: "{mod_name}",',
                '    owner: "xiaomi",',
                f'    jars: ["proprietary/{dst_rel}"],',
                f"    {part_prop}" if part_prop else "",
                "}",
            ]
            bp_blocks.append("\n".join(x for x in lines if x))
            pkg_lines.append(f"    {mod_name}")
        elif fname.endswith(".so"):
            stem = fname[:-3]
            sfx_vals = _parse_flag_values(flags, "MODULE_SUFFIX=")
            raw_mod = stem + sfx_vals[0] if sfx_vals else stem
            mod_name = unique_name(raw_mod, dst_rel)
            is_64 = "/lib64/" in f"/{rel_in_part}"
            sub_dir = rel_in_part.split("lib64/" if is_64 else "lib/", 1)[-1]
            rel_path = str(Path(sub_dir).parent) if "/" in sub_dir else ""
            disable_deps = "DISABLE_DEPS" in flags
            deps = [] if disable_deps else filter_deps(_read_dt_needed(file_path), part)
            dep_block = ""
            if deps:
                dep_items = ",\n".join(f'                "{d}"' for d in deps)
                dep_block = f"            shared_libs: [\n{dep_items},\n            ],\n"
            arch_key = "android_arm64" if is_64 else "android_arm"
            lines = [
                "cc_prebuilt_library_shared {",
                f'    name: "{mod_name}",',
                f'    stem: "{stem}",' if sfx_vals else "",
                '    owner: "xiaomi",',
                "    strip: { none: true },",
                "    target: {",
                f"        {arch_key}: {{",
                f'            srcs: ["proprietary/{dst_rel}"],',
                dep_block.rstrip("\n"),
                "        },",
                "    },",
                f'    compile_multilib: "{"64" if is_64 else "32"}",',
                f'    relative_install_path: "{rel_path}",' if rel_path and rel_path != "." else "",
                f'    required: [{", ".join(f"\"{r}\"" for r in required_vals)}],' if required_vals else "",
                "    check_elf_files: false,",
                "    prefer: true,",
                f"    {part_prop}" if part_prop else "",
                "}",
            ]
            bp_blocks.append("\n".join(x for x in lines if x))
            pkg_lines.append(f"    {mod_name}")
        elif rel_in_part.startswith("bin/"):
            bin_sub = rel_in_part[len("bin/") :]
            bin_rel_dir = str(Path(bin_sub).parent) if "/" in bin_sub else ""
            kind = _detect_bin_kind(file_path, fname)
            if kind == "sh":
                mod_name = unique_name(Path(fname).stem, dst_rel)
                lines = [
                    "sh_binary {",
                    f'    name: "{mod_name}",',
                    '    owner: "xiaomi",',
                    f'    src: "proprietary/{dst_rel}",',
                    f'    filename: "{fname}",',
                    f'    sub_dir: "{bin_rel_dir}",' if bin_rel_dir and bin_rel_dir != "." else "",
                    f"    {part_prop}" if part_prop else "",
                    "}",
                ]
            else:
                mod_name = unique_name(fname, dst_rel)
                disable_deps = "DISABLE_DEPS" in flags
                deps = [] if disable_deps else filter_deps(_read_dt_needed(file_path), part)
                dep_block = ""
                if deps:
                    dep_items = ",\n".join(f'                "{d}"' for d in deps)
                    dep_block = f"            shared_libs: [\n{dep_items},\n            ],\n"
                lines = [
                    "cc_prebuilt_binary {",
                    f'    name: "{mod_name}",',
                    '    owner: "xiaomi",',
                    "    target: {",
                    "        android_arm64: {",
                    f'            srcs: ["proprietary/{dst_rel}"],',
                    dep_block.rstrip("\n"),
                    "        },",
                    "    },",
                    '    compile_multilib: "64",',
                    f'    relative_install_path: "{bin_rel_dir}",' if bin_rel_dir and bin_rel_dir != "." else "",
                    "    strip: { none: true },",
                    "    check_elf_files: false,",
                    "    prefer: true,",
                    f"    {part_prop}" if part_prop else "",
                    "}",
                ]
            bp_blocks.append("\n".join(x for x in lines if x))
            pkg_lines.append(f"    {mod_name}")
        elif fname.endswith(".xml") and rel_in_part.startswith("etc/vintf/"):
            sub_dir = str(Path(rel_in_part.split("etc/", 1)[1]).parent)
            mod_name = unique_name(fname, dst_rel)
            lines = [
                "prebuilt_etc_xml {",
                f'    name: "{mod_name}",',
                '    owner: "xiaomi",',
                f'    src: "proprietary/{dst_rel}",',
                "    filename_from_src: true,",
                f'    sub_dir: "{sub_dir}",' if sub_dir and sub_dir != "." else "",
                f"    {part_prop}" if part_prop else "",
                "}",
            ]
            bp_blocks.append("\n".join(x for x in lines if x))
            pkg_lines.append(f"    {mod_name}")
        else:
            if out_var:
                copy_lines.append(f"    vendor/xiaomi/dada/proprietary/{dst_rel}:{out_var}/{rel_in_part}")

    mk_parts = [
        "# Auto-generated unified Xiaomi 15 (dada) proprietary vendor makefile\n",
        "PRODUCT_SOONG_NAMESPACES += \\\n    vendor/xiaomi/dada\n",
    ]
    if copy_lines:
        mk_parts.append("PRODUCT_COPY_FILES += \\\n" + " \\\n".join(copy_lines) + "\n")
    if pkg_lines:
        mk_parts.append("PRODUCT_PACKAGES += \\\n" + " \\\n".join(pkg_lines) + "\n")

    final_bp, final_mk = transform_vendor_blueprints("\n\n".join(bp_blocks), "\n".join(mk_parts), extra_bp, extra_mk)

    # Hard invariant: zero .so/.apk/.apex/etc/vintf/*.xml in PRODUCT_COPY_FILES
    copied_srcs = re.findall(r"vendor/xiaomi/dada/proprietary/([^:\s]+):", final_mk)
    illegal_copies = [
        p for p in copied_srcs
        if p.endswith((".so", ".apk", ".apex")) or ("etc/vintf/" in p and p.endswith(".xml"))
    ]
    if illegal_copies:
        raise RuntimeError(
            f"Generated dada-vendor.mk has {len(illegal_copies)} illegal PRODUCT_COPY_FILES entry(s): {illegal_copies[:10]}"
        )
    return final_bp, final_mk


def merge_seeded_vendor(
    seed_roots: list[Path],
    out_vendor: Path,
    fw_list: Path,
    prop_list: Path | None = None,
    firmware_cache: Path | None = None,
    work_dir: Path | None = None,
) -> None:
    """Assemble unified single-layer vendor/xiaomi/dada from verified extracted seed trees plus stock OTA deltas."""
    script_dir = Path(__file__).resolve().parent
    extra_bp_path = script_dir / "extra_modules.bp"
    extra_mk_path = script_dir / "extra_modules.mk"
    extra_bp = extra_bp_path.read_text(encoding="utf-8") if extra_bp_path.is_file() else ""
    extra_mk = extra_mk_path.read_text(encoding="utf-8") if extra_mk_path.is_file() else ""

    if out_vendor.exists():
        shutil.rmtree(out_vendor)
    out_vendor.mkdir(parents=True)

    prop_dst = out_vendor / "proprietary"
    radio_dst = out_vendor / "radio"
    prop_dst.mkdir(parents=True)
    radio_dst.mkdir(parents=True)

    bp_bodies: list[str] = []
    mk_extra_lines: list[str] = []

    for seed in seed_roots:
        if (seed / "proprietary").is_dir():
            shutil.copytree(seed / "proprietary", prop_dst, dirs_exist_ok=True, symlinks=True)
        if (seed / "radio").is_dir():
            shutil.copytree(seed / "radio", radio_dst, dirs_exist_ok=True)
        bp_file = seed / "Android.bp"
        if bp_file.is_file():
            txt = bp_file.read_text(encoding="utf-8")
            txt = re.sub(r"^//[^\n]*\n", "", txt, flags=re.M)
            txt = re.sub(r"soong_namespace\s*\{[\s\S]*?\n\}\s*", "", txt)
            txt = re.sub(r'android_app_import\s*\{\s*name:\s*"MiuiScanner"[\s\S]*?\n\}\s*', "", txt)
            bp_bodies.append(txt.strip())

        for mk in sorted(seed.glob("*-vendor.mk")):
            txt = mk.read_text(encoding="utf-8")
            txt = txt.replace("vendor/xiaomi/sm8750-common", "vendor/xiaomi/dada")
            mk_extra_lines.append(txt.strip())

    # Backfill any blobs declared in proprietary-files.txt missing from seed trees
    if prop_list is not None and prop_list.is_file():
        missing = [e for e in parse_proprietary_entries(prop_list) if not (prop_dst / str(e["dst"])).exists()]
        if missing:
            if firmware_cache is None or not firmware_cache.is_dir():
                raise FileNotFoundError(
                    f"Seed trees are missing {len(missing)} declared blob(s) (first: {missing[0]['dst']}) "
                    "and no valid --firmware-cache was provided to backfill them."
                )
            print(f"[INFO] Backfilling {len(missing)} blob(s) absent from seeds via {firmware_cache}...")
            still_missing = _extract_missing_from_firmware_cache(missing, firmware_cache, prop_dst, work_dir=work_dir)
            if still_missing:
                raise FileNotFoundError(
                    f"Missing {len(still_missing)} required proprietary blob(s) after backfill: {still_missing[:10]}"
                )

    raw_bp = "// Auto-generated unified Xiaomi 15 (dada) proprietary Android.bp\n\n" + "\n\n".join(bp_bodies) + "\n"
    raw_mk = "# Auto-generated unified Xiaomi 15 (dada) proprietary vendor makefile\n\n" + "\n\n".join(mk_extra_lines) + "\n"
    final_bp, final_mk = transform_vendor_blueprints(raw_bp, raw_mk, extra_bp, extra_mk)
    (out_vendor / "Android.bp").write_text(final_bp, encoding="utf-8")
    (out_vendor / "dada-vendor.mk").write_text(final_mk, encoding="utf-8")

    apply_vendor_fixups(prop_dst, radio_dst, fw_list, out_vendor)


def unpack_stock_otas(
    firmware_cache: Path,
    out_vendor: Path,
    fw_list: Path,
    prop_list: Path,
    work_dir: Path | None = None,
) -> None:
    """Offline stream-unpack HyperOS OTA zips one partition at a time to keep peak disk usage <10 GB."""
    dumper = shutil.which("payload-dumper-go")
    if not dumper:
        raise RuntimeError("payload-dumper-go not found in PATH")
    fsck = shutil.which("fsck.erofs")
    if not fsck:
        raise RuntimeError("fsck.erofs not found in PATH")

    script_dir = Path(__file__).resolve().parent
    extra_bp_path = script_dir / "extra_modules.bp"
    extra_mk_path = script_dir / "extra_modules.mk"
    extra_bp = extra_bp_path.read_text(encoding="utf-8") if extra_bp_path.is_file() else ""
    extra_mk = extra_mk_path.read_text(encoding="utf-8") if extra_mk_path.is_file() else ""

    ota_sources = select_stock_ota_order(firmware_cache)
    fw_entries = parse_firmware_list(fw_list)
    prop_entries = parse_proprietary_entries(prop_list)

    if out_vendor.exists():
        shutil.rmtree(out_vendor)
    prop_dst = out_vendor / "proprietary"
    radio_dst = out_vendor / "radio"
    prop_dst.mkdir(parents=True)
    radio_dst.mkdir(parents=True)

    work_parent = work_dir if work_dir is not None else out_vendor.parent / ".extract-work"
    work_parent.mkdir(parents=True, exist_ok=True)

    fw_remaining = {img_name: expected_sha1 for img_name, expected_sha1 in fw_entries}
    prop_remaining = list(prop_entries)
    extracted = 0

    with tempfile.TemporaryDirectory(prefix="dada_ota_unpack_", dir=str(work_parent)) as tmp:
        tmp_path = Path(tmp)
        for tag, ota_zip in ota_sources:
            # 1. Stream-extract radio firmware partitions needed from this OTA
            fw_parts = sorted({Path(img).stem for img in fw_remaining})
            if tag == "cn" and "modemfirmware" not in fw_parts:
                fw_parts.append("modemfirmware")
            if fw_parts:
                fw_dir = tmp_path / f"{tag}_fw"
                fw_dir.mkdir(parents=True, exist_ok=True)
                try:
                    subprocess.run([dumper, "-p", ",".join(fw_parts), "-o", str(fw_dir), str(ota_zip)], check=True)
                    if tag == "cn" and (fw_dir / "modemfirmware.img").is_file():
                        cn_dst = prop_dst / "vendor/firmware/modemfirmware-cn.img"
                        cn_dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(fw_dir / "modemfirmware.img", cn_dst)
                    for img_name in list(fw_remaining):
                        cand = fw_dir / img_name
                        if not cand.is_file():
                            continue
                        expected_sha1 = fw_remaining[img_name]
                        if not expected_sha1 or sha1_file(cand) == expected_sha1:
                            shutil.copy2(cand, radio_dst / img_name)
                            del fw_remaining[img_name]
                        elif not (radio_dst / img_name).is_file():
                            shutil.copy2(cand, radio_dst / img_name)
                finally:
                    shutil.rmtree(fw_dir, ignore_errors=True)

            # 2. Stream-extract required filesystem partitions one at a time
            needed_fs_parts = sorted({
                str(e["src"]).split("/", 1)[0]
                for e in prop_remaining
                if str(e["src"]).split("/", 1)[0] in UNPACKABLE_FS_PARTITIONS
            })
            if tag == "cn" and any(str(e["dst"]) == "odm/etc/izat_device_cn.conf" for e in prop_remaining):
                if "odm" not in needed_fs_parts:
                    needed_fs_parts.append("odm")

            for part in needed_fs_parts:
                fs_root = _extract_single_fs_partition(dumper, fsck, ota_zip, part, tmp_path / tag)
                if fs_root is None:
                    continue
                try:
                    if tag == "cn" and part == "odm":
                        cn_izat = _resolve_extracted_file(fs_root, "odm/etc/izat_device.conf")
                        if cn_izat is not None:
                            izat_dst = prop_dst / "odm/etc/izat_device_cn.conf"
                            izat_dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(cn_izat, izat_dst)

                    next_remaining: list[dict[str, object]] = []
                    for entry in prop_remaining:
                        src_rel = str(entry["src"])
                        dst_rel = str(entry["dst"])
                        flags = list(entry["flags"])
                        if dst_rel in ("odm/etc/izat_device_cn.conf", "vendor/firmware/modemfirmware-cn.img") and (prop_dst / dst_rel).is_file():
                            extracted += 1
                            continue
                        if src_rel.split("/", 1)[0] != part:
                            next_remaining.append(entry)
                            continue
                        src_file = _resolve_extracted_file(fs_root, src_rel)
                        if src_file is None:
                            next_remaining.append(entry)
                            continue
                        dst_file = prop_dst / dst_rel
                        dst_file.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src_file, dst_file)
                        if "FIX_SONAME" in flags:
                            _fix_elf_soname(dst_file, dst_file.name)
                        extracted += 1
                    prop_remaining = next_remaining
                finally:
                    shutil.rmtree(fs_root, ignore_errors=True)

    missing_fw = [img for img, _ in fw_entries if not (radio_dst / img).is_file()]
    if missing_fw:
        raise FileNotFoundError(f"Missing firmware partition(s) in available HyperOS OTAs: {missing_fw}")

    # Filter out CN special assets that were already copied
    still_missing = [str(e["dst"]) for e in prop_remaining if not (prop_dst / str(e["dst"])).is_file()]
    if still_missing:
        raise FileNotFoundError(
            f"Missing {len(still_missing)} required proprietary blob(s) in unpacked HyperOS OTAs: {still_missing[:15]}"
        )

    final_bp, final_mk = generate_stock_blueprints(prop_list, prop_dst, extra_bp, extra_mk)
    (out_vendor / "Android.bp").write_text(final_bp, encoding="utf-8")
    (out_vendor / "dada-vendor.mk").write_text(final_mk, encoding="utf-8")
    apply_vendor_fixups(prop_dst, radio_dst, fw_list, out_vendor)
    print(f"[INFO] Unpacked {extracted} proprietary files and {len(fw_entries)} verified radio images from stock OTA.")


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract and verify Xiaomi 15 (dada) proprietary blobs and firmware.")
    parser.add_argument("--firmware-cache", required=True, help="Directory holding EEA & CN HyperOS OTA zips")
    parser.add_argument("--out-vendor", required=True, help="Output vendor/xiaomi/dada directory")
    parser.add_argument("--src-root", default="", help="AOSP source root (optional)")
    parser.add_argument(
        "--work-dir",
        default="",
        help="Disk-backed temporary extraction directory (defaults to <out-vendor>/../.extract-work, avoiding /tmp tmpfs)",
    )
    parser.add_argument(
        "--seed-from",
        nargs="*",
        default=[],
        help="Optional local verified extracted vendor trees to repackage into unified vendor/xiaomi/dada",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    script_dir = Path(__file__).resolve().parent
    fw_list = script_dir / "proprietary-firmware.txt"
    prop_list = script_dir / "proprietary-files.txt"
    out_vendor = Path(args.out_vendor)
    fw_cache = Path(args.firmware_cache)
    work_dir = Path(args.work_dir) if args.work_dir else None

    seeds = [Path(s) for s in args.seed_from if Path(s).is_dir()]
    if seeds:
        print(f"[INFO] Repackaging unified vendor/xiaomi/dada from local seeds: {[str(s) for s in seeds]}")
        merge_seeded_vendor(seeds, out_vendor, fw_list, prop_list=prop_list, firmware_cache=fw_cache, work_dir=work_dir)
        return 0

    unpack_stock_otas(fw_cache, out_vendor, fw_list, prop_list, work_dir=work_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
