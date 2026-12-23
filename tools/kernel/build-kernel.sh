#!/usr/bin/env bash
set -euo pipefail

# Standalone deterministic CLO kernel, DTB/DTBO, and 32 out-of-tree module builder
# for Xiaomi 15 (dada). Produces standard AOSP prebuilt kernel artifacts consumed by BoardConfig.mk.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEVICE_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"

SRC_ROOT=""
KERNEL_ROOT=""
OUT_DIR=""
JOBS="8"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --src-root) SRC_ROOT="$2"; shift 2 ;;
    --kernel-root) KERNEL_ROOT="$2"; shift 2 ;;
    --out-dir) OUT_DIR="$2"; shift 2 ;;
    --jobs) JOBS="$2"; shift 2 ;;
    *) echo "[ERROR] Unknown arg: $1" >&2; exit 2 ;;
  esac
done

[[ -n "${SRC_ROOT}" && -n "${KERNEL_ROOT}" && -n "${OUT_DIR}" ]] || {
  echo "Usage: $0 --src-root <aosp-src> --kernel-root <sibling-kernel> --out-dir <dist> [--jobs N]" >&2
  exit 2
}

KSRC="${KERNEL_ROOT}/sm8750"
KMOD="${KERNEL_ROOT}/sm8750-modules"
KOUT="${OUT_DIR}/obj"
ln -sfn ../../../../../sm8750-devicetrees "${KSRC}/arch/arm64/boot/dts/vendor"
STAGE="${OUT_DIR}/staging"

# Resolve AOSP prebuilt clang from CLO tree
CLANG_DIR="$(find "${SRC_ROOT}/prebuilts/clang/host/linux-x86" -maxdepth 1 -type d -name "clang-r*" | sort -V | tail -n 1)"
if [[ -z "${CLANG_DIR}" ]]; then
  echo "[ERROR] Could not locate AOSP prebuilt clang under ${SRC_ROOT}/prebuilts/clang/host/linux-x86" >&2
  exit 1
fi
echo "[INFO] Using Clang toolchain: ${CLANG_DIR}"

HOST_BIN_PATHS=(
  "${CLANG_DIR}/bin"
  "${SRC_ROOT}/prebuilts/build-tools/linux-x86/bin"
  "${SRC_ROOT}/prebuilts/kernel-build-tools/linux-x86/bin"
  "${SRC_ROOT}/out/host/linux-x86/bin"
)
EXTRA_PATH=""
for p in "${HOST_BIN_PATHS[@]}"; do
  [[ -d "$p" ]] && EXTRA_PATH="${EXTRA_PATH:+${EXTRA_PATH}:}$p"
done
export PATH="${EXTRA_PATH}:${PATH}"

mkdir -p "${KOUT}" "${STAGE}" "${OUT_DIR}/dtbs"   "${OUT_DIR}/modules/system_dlkm" "${OUT_DIR}/modules/vendor_dlkm" "${OUT_DIR}/modules/vendor_ramdisk"

MAKE_ARGS=(
  -C "${KSRC}"
  O="${KOUT}"
  ARCH=arm64
  LLVM=1
  LLVM_IAS=1
  CROSS_COMPILE=aarch64-linux-gnu-
  TARGET_PRODUCT=dada
  CONFIG_DADA_DTB=y
)

# 1. Merge defconfig + fragments (gki_defconfig + sun_perf + sm8750 + dada + kernel_opt)
echo "[INFO] Configuring kernel (ThinLTO)..."
make "${MAKE_ARGS[@]}"   gki_defconfig   vendor/sun_perf.config   vendor/xiaomi/sm8750.config   vendor/xiaomi/dada.config

"${KSRC}/scripts/kconfig/merge_config.sh" -m -O "${KOUT}"   "${KOUT}/.config"   "${DEVICE_DIR}/configs/kernel_opt.config"
"${KSRC}/scripts/config" --file "${KOUT}/.config"   -e LTO_CLANG_THIN -d LTO_CLANG_FULL -d LTO_NONE
make "${MAKE_ARGS[@]}" olddefconfig

# 2. Build Image, modules, dtbs
echo "[INFO] Compiling kernel Image, in-tree modules, and DTBs (-j${JOBS})..."
make "${MAKE_ARGS[@]}" -j"${JOBS}" Image modules dtbs

# 3. Install stripped in-tree modules into staging
rm -rf "${STAGE}/lib"
make "${MAKE_ARGS[@]}" INSTALL_MOD_PATH="${STAGE}" INSTALL_MOD_STRIP=1 modules_install

# 4. Build all 31 out-of-tree modules in strict topological order
EXT_MODULES=(
  qcom/opensource/mmrm-driver
  qcom/opensource/mm-drivers/hw_fence
  qcom/opensource/mm-drivers/msm_ext_display
  qcom/opensource/mm-drivers/sync_fence
  qcom/opensource/audio-kernel
  qcom/opensource/securemsm-kernel
  qcom/opensource/synx-kernel
  qcom/opensource/camera-kernel
  qcom/opensource/data-kernel/drivers/smem-mailbox
  qcom/opensource/datarmnet-ext/mem
  qcom/opensource/dataipa/drivers/platform/msm
  qcom/opensource/datarmnet/core
  qcom/opensource/datarmnet-ext/aps
  qcom/opensource/datarmnet-ext/offload
  qcom/opensource/datarmnet-ext/perf
  qcom/opensource/datarmnet-ext/perf_tether
  qcom/opensource/datarmnet-ext/sch
  qcom/opensource/datarmnet-ext/shs
  qcom/opensource/datarmnet-ext/wlan
  qcom/opensource/display-drivers/msm
  qcom/opensource/dsp-kernel
  qcom/opensource/eva-kernel
  qcom/opensource/graphics-kernel
  qcom/opensource/spu-kernel
  qcom/opensource/video-driver
  qcom/opensource/wlan/platform
  qcom/opensource/wlan/qcacld-3.0/.peach_v2
  qcom/opensource/bt-kernel
  st/opensource/driver
  st/opensource/eSE-driver
  xiaomi/touch-driver
)

echo "[INFO] Building ${#EXT_MODULES[@]} out-of-tree modules..."
MOD_MAKE_ARGS=(
  O="${KOUT}"
  OUT_DIR="${KOUT}"
  KERNEL_SRC="${KSRC}"
  ARCH=arm64
  LLVM=1
  LLVM_IAS=1
  CROSS_COMPILE=aarch64-linux-gnu-
  TARGET_PRODUCT=dada
  CONFIG_DADA_DTB=y
)
for mod in "${EXT_MODULES[@]}"; do
  mod_abs="${KMOD}/${mod}"
  if [[ ! -d "${mod_abs}" ]]; then
    echo "[ERROR] Missing external module dir: ${mod_abs}" >&2
    exit 1
  fi
  echo "  [MOD] ${mod}"
  rel_m="../sm8750-modules/${mod}"
  make -C "${mod_abs}" "${MOD_MAKE_ARGS[@]}" M="${rel_m}" -j"${JOBS}"
  make -C "${mod_abs}" "${MOD_MAKE_ARGS[@]}" M="${rel_m}"     INSTALL_MOD_PATH="${STAGE}"     INSTALL_MOD_STRIP=1     KERNEL_UAPI_HEADERS_DIR="${KOUT}"     modules_install
done

# 5. Merge Qualcomm base DTBs + techpack DTBOs and generate dtbo.img
echo "[INFO] Merging Qualcomm DTBs + techpack DTBOs..."
HOST_BIN="${OUT_DIR}/host-bin"
mkdir -p "${HOST_BIN}"
printf '#define DTC_VERSION "DTC 1.7.0"\n' > "${HOST_BIN}/version_gen.h"
if ! command -v fdtget >/dev/null 2>&1 && [[ ! -x "${HOST_BIN}/fdtget" ]]; then
  echo "[INFO] Building host fdtget from external/dtc..."
  DTC_DIR="${SRC_ROOT}/external/dtc"
  cc -O2 -I"${HOST_BIN}" -I"${DTC_DIR}/libfdt" -I"${DTC_DIR}"     "${DTC_DIR}/fdtget.c" "${DTC_DIR}/util.c"     "${DTC_DIR}/libfdt/fdt.c" "${DTC_DIR}/libfdt/fdt_ro.c"     "${DTC_DIR}/libfdt/fdt_wip.c" "${DTC_DIR}/libfdt/fdt_sw.c"     "${DTC_DIR}/libfdt/fdt_rw.c" "${DTC_DIR}/libfdt/fdt_strerror.c"     "${DTC_DIR}/libfdt/fdt_empty_tree.c" "${DTC_DIR}/libfdt/fdt_addresses.c"     "${DTC_DIR}/libfdt/fdt_overlay.c" "${DTC_DIR}/libfdt/fdt_check.c"     -o "${HOST_BIN}/fdtget"
fi
if ! command -v fdtoverlaymerge >/dev/null 2>&1 && [[ ! -x "${HOST_BIN}/fdtoverlaymerge" ]]; then
  echo "[INFO] Building host fdtoverlaymerge..."
  DTC_DIR="${SRC_ROOT}/external/dtc"
  OVM_DIR="${SCRIPT_DIR}/fdtoverlaymerge"
  cc -O2 -I"${OVM_DIR}" -I"${HOST_BIN}" -I"${DTC_DIR}/libfdt" -I"${DTC_DIR}" \
    "${OVM_DIR}/fdtoverlaymerge.c" "${DTC_DIR}/util.c" \
    "${OVM_DIR}/fdt_overlay.c" "${OVM_DIR}/fdt_rw.c" \
    "${DTC_DIR}/libfdt/fdt.c" "${DTC_DIR}/libfdt/fdt_ro.c" \
    "${DTC_DIR}/libfdt/fdt_wip.c" "${DTC_DIR}/libfdt/fdt_sw.c" \
    "${DTC_DIR}/libfdt/fdt_strerror.c" "${DTC_DIR}/libfdt/fdt_empty_tree.c" \
    "${DTC_DIR}/libfdt/fdt_addresses.c" "${DTC_DIR}/libfdt/fdt_check.c" \
    -o "${HOST_BIN}/fdtoverlaymerge"
fi
export PATH="${HOST_BIN}:${KOUT}/scripts/dtc:${PATH}"

DTB_BASE="${OUT_DIR}/dtb_base"
DTB_TECHPACK="${OUT_DIR}/dtb_techpack"
DTB_STAGE="${OUT_DIR}/dtb_merged"
rm -rf "${DTB_BASE}" "${DTB_TECHPACK}" "${DTB_STAGE}" "${OUT_DIR}/dtbs"
mkdir -p "${DTB_BASE}" "${DTB_TECHPACK}" "${DTB_STAGE}" "${OUT_DIR}/dtbs"

cp -f "${KOUT}/arch/arm64/boot/dts/vendor/qcom/"*.dtb "${DTB_BASE}/"
cp -f "${KOUT}/arch/arm64/boot/dts/vendor/qcom/"*.dtbo "${DTB_BASE}/"
for sub in "${KOUT}/arch/arm64/boot/dts/vendor/qcom/"*; do
  if [[ -d "${sub}" ]]; then
    cp -a "${sub}" "${DTB_TECHPACK}/$(basename "${sub}")"
  fi
done

python3 "${SCRIPT_DIR}/merge_dtbs.py"   -b "${DTB_BASE}"   -t "${DTB_TECHPACK}"   -o "${DTB_STAGE}"

find "${DTB_STAGE}" -maxdepth 2 -name "*.dtb" -exec cp -f {} "${OUT_DIR}/dtbs/" \;
mapfile -t DADA_DTBOS < <(find "${DTB_STAGE}" -maxdepth 2 -name "dada-sm8750-overlay*.dtbo" | sort)
if [[ "${#DADA_DTBOS[@]}" -eq 0 ]]; then
  echo "[ERROR] No merged dada-sm8750-overlay*.dtbo found in ${DTB_STAGE}" >&2
  exit 1
fi
python3 "${SRC_ROOT}/system/libufdt/utils/src/mkdtboimg.py" create "${OUT_DIR}/dtbo.img" --page_size=4096 "${DADA_DTBOS[@]}"
DTBO_BYTES="$(stat -c%s "${OUT_DIR}/dtbo.img")"
if [[ "${DTBO_BYTES}" -lt 300000 ]]; then
  echo "[ERROR] Merged dtbo.img unexpectedly small (${DTBO_BYTES} bytes); techpack overlays may not have merged!" >&2
  exit 1
fi
echo "[INFO] Verified merged dtbo.img size: ${DTBO_BYTES} bytes"

# 5b. Export sanitized UAPI headers for Soong device_kernel_headers / qti_kernel_headers
echo "[INFO] Exporting sanitized kernel UAPI headers..."
rm -rf "${OUT_DIR}/kernel-headers" "${OUT_DIR}/hdr-tmp"
make -C "${KSRC}" O="${KOUT}" ARCH=arm64 LLVM=1 LLVM_IAS=1 headers_install INSTALL_HDR_PATH="${OUT_DIR}/hdr-tmp"
mv "${OUT_DIR}/hdr-tmp/include" "${OUT_DIR}/kernel-headers"
rm -rf "${OUT_DIR}/hdr-tmp"

# Prune standard Linux UAPI headers already provided by bionic/libc/kernel/uapi
# so Soong device_kernel_headers never collides with Bionic sigaction/syscall defs.
if [[ -d "${SRC_ROOT}/bionic/libc/kernel/uapi" ]]; then
  python3 - "${OUT_DIR}/kernel-headers" "${SRC_ROOT}/bionic/libc/kernel/uapi" <<'PYHDR'
import sys
from pathlib import Path
khdr, buapi = Path(sys.argv[1]), Path(sys.argv[2])
pruned = 0
for f in list(khdr.rglob("*.h")):
    rel = f.relative_to(khdr)
    if (buapi / rel).exists() or (buapi / "asm-arm64" / rel).exists():
        f.unlink()
        pruned += 1
print(f"[INFO] Pruned {pruned} bionic-overlapping standard UAPI headers from kernel-headers.")
PYHDR
fi

# 6. Copy kernel Image & blocklist
cp -f "${KOUT}/arch/arm64/boot/Image" "${OUT_DIR}/Image"
cp -f "${KSRC}/modules.vendor_blocklist.msm.sun" "${OUT_DIR}/modules.vendor_blocklist.msm.sun"

# 7. Partition kernel modules cleanly (system_dlkm signed, vendor_dlkm, vendor_ramdisk)
echo "[INFO] Partitioning and signing kernel modules..."
rm -f "${OUT_DIR}/modules/system_dlkm/"*.ko       "${OUT_DIR}/modules/vendor_dlkm/"*.ko       "${OUT_DIR}/modules/vendor_ramdisk/"*.ko

python3 - "${STAGE}" "${OUT_DIR}" "${SCRIPT_DIR}" "${KOUT}" <<'PYMOD'
import os, shutil, subprocess, sys
from pathlib import Path

stage, out_dir, script_dir, kout = map(Path, sys.argv[1:5])
ko_map = {p.name: p for p in stage.rglob("*.ko")}
print(f"[INFO] Discovered {len(ko_map)} built .ko modules.")

def read_list(name: str) -> list[str]:
    return [line.strip() for line in (script_dir / name).read_text().splitlines() if line.strip() and not line.startswith("#")]

sys_list = read_list("modules.load.system_dlkm")
rec_list = read_list("modules.load.recovery")
sys_set = set(sys_list)
rec_set = set(rec_list)

sign_file = kout / "scripts/sign-file"
sign_key = kout / "certs/signing_key.pem"
sign_cert = kout / "certs/signing_key.x509"

# 7a. system_dlkm (exact 77 modules, GKI signed after strip)
missing_sys = [m for m in sys_list if m not in ko_map]
if missing_sys:
    raise SystemExit(f"[ERROR] Missing system_dlkm modules: {missing_sys[:10]}")
for m in sys_list:
    dst = out_dir / "modules/system_dlkm" / m
    shutil.copy2(ko_map[m], dst)
    if sign_file.exists() and sign_key.exists() and sign_cert.exists():
        subprocess.run([str(sign_file), "sha256", str(sign_key), str(sign_cert), str(dst)], check=True)

# 7b. vendor_dlkm (non-system_dlkm, excluding first-stage boot ramdisk duplicates and wrong-SoC/test modules)
boot_ram_set = set(read_list("modules.list.msm.sun"))
vdlkm_load_set = set(read_list("modules.load"))
def is_pruned_module(mod_name: str) -> bool:
    if mod_name in vdlkm_load_set:
        return False
    low = mod_name.lower()
    return (
        mod_name in boot_ram_set
        or "-tuna.ko" in low
        or "-kera.ko" in low
        or "kunit" in low
        or "_test.ko" in low
        or "-test.ko" in low
        or low in ("kheaders.ko", "ipatestm.ko", "iio-test-format.ko", "soc-topology-test.ko", "soc-utils-test.ko")
    )

vdlkm_count = 0
for name, src in sorted(ko_map.items()):
    if name not in sys_set and not is_pruned_module(name):
        shutil.copy2(src, out_dir / "modules/vendor_dlkm" / name)
        vdlkm_count += 1
missing_vdlkm = [m for m in vdlkm_load_set if not (out_dir / "modules/vendor_dlkm" / m).is_file()]
if missing_vdlkm:
    raise SystemExit(f"[ERROR] Missing required vendor_dlkm modules.load entries: {missing_vdlkm[:10]}")

# 7c. vendor_ramdisk (all recovery superset modules)
missing_rec = [m for m in rec_list if m not in ko_map]
if missing_rec:
    raise SystemExit(f"[ERROR] Missing vendor_ramdisk/recovery modules: {missing_rec[:10]}")
for m in rec_list:
    shutil.copy2(ko_map[m], out_dir / "modules/vendor_ramdisk" / m)

print(f"[INFO] Partitioned: system_dlkm={len(sys_list)}, vendor_dlkm={vdlkm_count}, vendor_ramdisk={len(rec_list)}")
PYMOD

echo "[INFO] Standalone kernel build complete: ${OUT_DIR}"
