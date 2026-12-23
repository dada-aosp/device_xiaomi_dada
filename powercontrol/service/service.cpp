#define LOG_TAG "vendor.xiaomi.dada.powercontrol-service"

#include "PowerControl.h"

#include <android-base/logging.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>

using aidl::vendor::xiaomi::dada::powercontrol::PowerControl;

int main() {
    ABinderProcess_setThreadPoolMaxThreadCount(0);
    std::shared_ptr<PowerControl> service = ndk::SharedRefBase::make<PowerControl>();
    const std::string instance = std::string(PowerControl::descriptor) + "/default";
    binder_status_t status =
        AServiceManager_addService(service->asBinder().get(), instance.c_str());
    CHECK_EQ(status, STATUS_OK) << "Failed to register " << instance;
    ABinderProcess_joinThreadPool();
    return EXIT_FAILURE;
}
