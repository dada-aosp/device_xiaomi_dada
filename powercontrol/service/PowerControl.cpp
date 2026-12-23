#define LOG_TAG "vendor.xiaomi.dada.powercontrol-service"

#include "PowerControl.h"

#include <android-base/file.h>
#include <android-base/logging.h>
#include <android-base/parseint.h>
#include <android-base/strings.h>

namespace aidl::vendor::xiaomi::dada::powercontrol {

namespace {
constexpr const char* kChargingEnabledPath =
    "/sys/class/xm_power/charger/charge_interface/charging_enabled";
constexpr const char* kReverseChgModePath =
    "/sys/devices/platform/soc/soc:mca_strategy_wireless_revchg_class/reverse_chg_mode";

bool readIntNode(const char* path, int* outValue) {
    std::string raw;
    if (!android::base::ReadFileToString(path, &raw)) {
        PLOG(ERROR) << "Failed to read " << path;
        return false;
    }
    raw = android::base::Trim(raw);
    if (!android::base::ParseInt(raw, outValue)) {
        LOG(ERROR) << "Unexpected integer content in " << path << ": " << raw;
        return false;
    }
    return true;
}

bool writeIntNode(const char* path, int value) {
    if (!android::base::WriteStringToFile(std::to_string(value), path)) {
        PLOG(ERROR) << "Failed to write " << value << " to " << path;
        return false;
    }
    return true;
}
}  // namespace

ndk::ScopedAStatus PowerControl::isBypassChargingEnabled(bool* _aidl_return) {
    int chargingEnabled = 1;
    if (!readIntNode(kChargingEnabledPath, &chargingEnabled)) {
        *_aidl_return = false;
        return ndk::ScopedAStatus::fromServiceSpecificError(-1);
    }
    *_aidl_return = (chargingEnabled == 0);
    return ndk::ScopedAStatus::ok();
}

ndk::ScopedAStatus PowerControl::setBypassChargingEnabled(bool enable, bool* _aidl_return) {
    const int targetChargingEnabled = enable ? 0 : 1;
    if (!writeIntNode(kChargingEnabledPath, targetChargingEnabled)) {
        *_aidl_return = false;
        return ndk::ScopedAStatus::fromServiceSpecificError(-1);
    }
    return isBypassChargingEnabled(_aidl_return);
}

ndk::ScopedAStatus PowerControl::isReverseWirelessChargingEnabled(bool* _aidl_return) {
    int reverseMode = 0;
    if (!readIntNode(kReverseChgModePath, &reverseMode)) {
        *_aidl_return = false;
        return ndk::ScopedAStatus::fromServiceSpecificError(-1);
    }
    *_aidl_return = (reverseMode != 0);
    return ndk::ScopedAStatus::ok();
}

ndk::ScopedAStatus PowerControl::setReverseWirelessChargingEnabled(bool enable, bool* _aidl_return) {
    const int targetReverseMode = enable ? 1 : 0;
    if (!writeIntNode(kReverseChgModePath, targetReverseMode)) {
        *_aidl_return = false;
        return ndk::ScopedAStatus::fromServiceSpecificError(-1);
    }
    return isReverseWirelessChargingEnabled(_aidl_return);
}

}  // namespace aidl::vendor::xiaomi::dada::powercontrol
