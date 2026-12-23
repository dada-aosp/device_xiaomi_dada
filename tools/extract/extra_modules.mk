PRODUCT_PACKAGES += \
    libvui_intf \
    libtinycompress \
    libsndcardparser \
    libagm_compress_plugin \
    libagm_mixer_plugin \
    libagm_pcm_plugin \
    libaudiochargerlistener \
    libbatterylistener \
    libfmpal \
    libhfp_pal \
    libpaleventnotifier \
    libpalipcservice \
    libsoundtriggerhal.qti \
    soundtrigger.qti.xml

PRODUCT_PACKAGES += libwfdaac_vendor

PRODUCT_PACKAGES += libprotobuf-cpp-lite-21.12 libprotobuf-cpp-full-21.12

# Audio, telephony, thermal, haptics, eSIM, and NPU additions
PRODUCT_COPY_FILES += \
    vendor/xiaomi/dada/proprietary/vendor/etc/aidl/le_audio/aidl_audio_set_configurations.json:$(TARGET_COPY_OUT_VENDOR)/etc/aidl/le_audio/aidl_audio_set_configurations.json \
    vendor/xiaomi/dada/proprietary/vendor/etc/aidl/le_audio/aidl_audio_set_scenarios.json:$(TARGET_COPY_OUT_VENDOR)/etc/aidl/le_audio/aidl_audio_set_scenarios.json \
    vendor/xiaomi/dada/proprietary/vendor/etc/xiaomi_ecc_list.xml:$(TARGET_COPY_OUT_VENDOR)/etc/xiaomi_ecc_list.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/xiaomi_ecc_list_preference.xml:$(TARGET_COPY_OUT_VENDOR)/etc/xiaomi_ecc_list_preference.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/perfconfigstore.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/perfconfigstore.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/thermalbreakboostconfig.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/thermalbreakboostconfig.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/thermal-boost.conf:$(TARGET_COPY_OUT_VENDOR)/etc/perf/thermal-boost.conf \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/perfboostselection.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/perfboostselection.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/factorsconfig.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/factorsconfig.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/qapeboostsconfig.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/qapeboostsconfig.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/qapeconfigstore.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/qapeconfigstore.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/qapegameconfig.txt:$(TARGET_COPY_OUT_VENDOR)/etc/perf/qapegameconfig.txt \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/avcsysnodesconfigs.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/avcsysnodesconfigs.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/perf/targetavcsysnodesconfigs.xml:$(TARGET_COPY_OUT_VENDOR)/etc/perf/targetavcsysnodesconfigs.xml \
    vendor/xiaomi/dada/proprietary/odm/etc/thermalbreakboostconfig.xml:$(TARGET_COPY_OUT_ODM)/etc/thermalbreakboostconfig.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/HapticsPolicy.xml:$(TARGET_COPY_OUT_VENDOR)/etc/HapticsPolicy.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/display/sdm_display_resolution_extn.xml:$(TARGET_COPY_OUT_VENDOR)/etc/display/sdm_display_resolution_extn.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/permissions/com.android.se.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/com.android.se.xml \
    vendor/xiaomi/dada/proprietary/odm/etc/backend_conf.xml:$(TARGET_COPY_OUT_ODM)/etc/backend_conf.xml \
    vendor/xiaomi/dada/proprietary/odm/etc/audio/silent-3sec.wav:$(TARGET_COPY_OUT_ODM)/etc/audio/silent-3sec.wav \
    vendor/xiaomi/dada/proprietary/odm/etc/ueventd.rc:$(TARGET_COPY_OUT_ODM)/etc/ueventd.rc \
    vendor/xiaomi/dada/proprietary/odm/etc/izat_device_cn.conf:$(TARGET_COPY_OUT_ODM)/etc/izat_device_cn.conf \
    vendor/xiaomi/dada/proprietary/product/etc/permissions/UimGba.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/UimGba.xml \
    vendor/xiaomi/dada/proprietary/product/etc/permissions/UimGbaManager.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/UimGbaManager.xml \
    vendor/xiaomi/dada/proprietary/product/etc/permissions/EuiccGoogle-permissions.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/EuiccGoogle-permissions.xml \
    vendor/xiaomi/dada/proprietary/product/etc/default-permissions/EuiccGoogle-default-permissions-google.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/default-permissions/EuiccGoogle-default-permissions-google.xml

PRODUCT_PACKAGES += \
    vendor.qti.hardware.lights.service \
    EuiccGoogle_arm64 \
    uimgbaservice \
    libQnnHtpNetRunExtensions \
    libQnnHtpV79CalculatorStub \
    libSnpeHtpV79CalculatorStub \
    libQnnModelDlc \
    uimgbalibrary \
    uimgbamanagerlibrary

# Dolby Audio Codec2 and DMS stack
PRODUCT_COPY_FILES += \
    vendor/xiaomi/dada/proprietary/vendor/etc/media_codecs_dolby_audio.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs_dolby_audio.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/dolby/dax-default.xml:$(TARGET_COPY_OUT_VENDOR)/etc/dolby/dax-default.xml \
    vendor/xiaomi/dada/proprietary/vendor/etc/dolby/dax-default-spatializer.xml:$(TARGET_COPY_OUT_VENDOR)/etc/dolby/dax-default-spatializer.xml \
    vendor/xiaomi/dada/proprietary/odm/etc/dolby/dax-default.xml:$(TARGET_COPY_OUT_ODM)/etc/dolby/dax-default.xml \
    vendor/xiaomi/dada/proprietary/odm/etc/dolby/dax-default-spatializer.xml:$(TARGET_COPY_OUT_ODM)/etc/dolby/dax-default-spatializer.xml

PRODUCT_PACKAGES += \
    vendor.dolby.media.c2-default-service-dax \
    vendor.dolby.dms.service \
    libcodec2_store_dolby \
    libcodec2_soft_ac4dec \
    libcodec2_soft_ddpdec \
    libdeccfg \
    libdmshal \
    libdapparamstorage \
    libdlbdsservice \
    vendor.dolby.dms-V1-ndk \
    vendor.dolby.hardware.dms@2.0

# Trusted VM / OEM VM firmware loader
PRODUCT_COPY_FILES += \
    vendor/xiaomi/dada/proprietary/vendor/etc/vmmgr.conf:$(TARGET_COPY_OUT_VENDOR)/etc/vmmgr.conf

PRODUCT_PACKAGES += \
    vmmgr
