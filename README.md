# device/xiaomi/dada

Single-layer Android 17 device tree for Xiaomi 15 (`dada`, Qualcomm Snapdragon 8 Elite, SM8750). It targets Qualcomm CodeLinaro (`LA.QSSI.17.0` and `LA.VENDOR.15.4.0`) and supports CN (`ro.boot.hwc=CN`) and EEA (`ro.boot.hwc=GL`) hardware variants, with region property handling for IN (`ro.boot.hwc=IN`).

## Repository layout

The table below lists the top-level directories in this repository.

| Path | Purpose |
| --- | --- |
| `build/` | Snapdragon LLVM (`sdclang`) configuration files |
| `compat/` | Compatibility shims, `libjson`, `libvmmem`, and Android 14 VNDK libraries |
| `configs/` | Input device exclusions, kernel option fragment, linker config, permissions, sensor HAL list, sysconfig XML, and task profiles |
| `esim/` | Dual-region eSIM slot switcher app |
| `init/` | Init scripts, fstab files, and `ueventd` rules |
| `modulemetadata/` | Mainline module metadata overlay package |
| `nrconfig/` | 5G NR carrier configuration helper app |
| `overlay/` | Resource overlays for CN, EEA, HyperOS signal calibration, and UI defaults |
| `powercontrol/` | Bypass charging and reverse wireless charging AIDL HAL, companion Settings panel, and Quick Settings tile app |
| `properties/` | `system_ext`, `product`, `vendor`, and `odm` property definitions |
| `rfs/` | Remote filesystem firmware symlinks |
| `sepolicy/` | Vendor, `system_ext`, and product SELinux policies |
| `tools/` | Offline stock OTA blob extractor (`extract/`) and standalone kernel build tools (`kernel/`) |
| `udfps/` | Ultrasonic under-display fingerprint helper library |
| `vintf/` | Device VINTF manifests and compatibility matrices |

## Building

Use [dada-aosp/builder](https://github.com/dada-aosp/builder) to sync the workspace, extract stock vendor blobs, build the kernel, and produce signed `dada-cp2a-user` OTA packages.

## Upstream and credits

This device tree builds on the work of the following upstream projects:

- [xiaomi-dada/device_xiaomi_dada](https://github.com/xiaomi-dada/device_xiaomi_dada) and [xiaomi-dada/device_xiaomi_sm8750-common](https://github.com/xiaomi-dada/device_xiaomi_sm8750-common) (including the Xiaomi 15 LineageOS bring-up work and blob patches by Iscle), from which this single-layer tree is derived.
- [The LineageOS Project](https://github.com/LineageOS) for Xiaomi platform compatibility shims, overlays, and device bring-up foundations.
- [Qualcomm CodeLinaro](https://git.codelinaro.org/clo/la) and the [Android Open Source Project](https://source.android.com) for the Android 17 QSSI and SM8750 vendor platform.

## License

This repository is licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE) for the full license text and [NOTICE](NOTICE) for upstream attribution, modification notices, and third-party component notices.
