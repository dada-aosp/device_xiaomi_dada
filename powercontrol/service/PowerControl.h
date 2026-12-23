#pragma once

#include <aidl/vendor/xiaomi/dada/powercontrol/BnPowerControl.h>

namespace aidl::vendor::xiaomi::dada::powercontrol {

class PowerControl : public BnPowerControl {
  public:
    ndk::ScopedAStatus isBypassChargingEnabled(bool* _aidl_return) override;
    ndk::ScopedAStatus setBypassChargingEnabled(bool enable, bool* _aidl_return) override;
    ndk::ScopedAStatus isReverseWirelessChargingEnabled(bool* _aidl_return) override;
    ndk::ScopedAStatus setReverseWirelessChargingEnabled(bool enable, bool* _aidl_return) override;
};

}  // namespace aidl::vendor::xiaomi::dada::powercontrol
