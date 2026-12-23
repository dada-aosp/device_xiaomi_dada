# Clean Pixel/GMS integration (read-only local vendor/pixel cache)
ifeq ($(DADA_WITH_GMS),true)
ifneq ($(wildcard vendor/pixel/gms/products/gms.mk),)

WITH_GMS := true
WITH_GMS_AICORE := true
TARGET_DOES_NOT_SUPPORT_GOOGLE_BATTERY := true
$(call inherit-product, vendor/pixel/gms/products/gms.mk)

ifneq ($(wildcard vendor/pixel/launcher/products/launcher.mk),)
$(call inherit-product, vendor/pixel/launcher/products/launcher.mk)
endif

# Note: vendor/pixel/sounds/products/sounds.mk is inherited before full_base_telephony.mk
# in dada.mk so Pixel UI sounds win PRODUCT_COPY_FILES over AOSP AllAudio.mk.

# Google Sans & Google Sans Flex fonts (PixelConfigOverlayCommon_GMS maps official typography)
ifneq ($(wildcard vendor/pixel/gsans/common/common-vendor.mk),)
$(call inherit-product, vendor/pixel/gsans/common/common-vendor.mk)
endif

# Pixel ThemePicker, Wallpapers & Magic Portrait
ifneq ($(wildcard vendor/pixel/themepicker/common/common-vendor.mk),)
$(call inherit-product, vendor/pixel/themepicker/common/common-vendor.mk)
PRODUCT_PACKAGES += \
    FrameworkOverlayThemePicker \
    PixelLauncherOverlayThemePicker \
    SettingsOverlayThemePicker \
    SystemUIOverlayThemePicker \
    libtensorflowlite_jni \
    MagicPortraitSymLink

PRODUCT_COPY_FILES += \
    vendor/pixel/themepicker/prebuilt/etc/hiddenapi-package-whitelist-themepicker.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/sysconfig/google-hiddenapi-package-whitelist-themepicker.xml \
    vendor/pixel/themepicker/prebuilt/etc/preinstalled-packages-product-themepicker.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/sysconfig/google-preinstalled-packages-product-themepicker.xml \
    vendor/pixel/themepicker/prebuilt/etc/sysconfig-themepicker.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/sysconfig/sysconfig-themepicker.xml \
    vendor/pixel/themepicker/prebuilt/etc/privapp-permissions-themepicker-se.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/privapp-permissions-themepicker-se.xml
endif

# Pixel Lockscreen Clocks (native Android 17 platform-signed plugins)
ifneq ($(wildcard vendor/pixel/clocks/common/common-vendor.mk),)
$(call inherit-product, vendor/pixel/clocks/common/common-vendor.mk)
PRODUCT_PACKAGES += SystemUIOverlayPixelClocks
endif

# Optional local Pixel dark Google G bootanimation
ifneq ($(wildcard vendor/pixel/bootanimation/bootanimation.zip),)
PRODUCT_COPY_FILES += \
    vendor/pixel/bootanimation/bootanimation.zip:$(TARGET_COPY_OUT_PRODUCT)/media/bootanimation.zip
endif

# Pixel icon mask, round icons, button casing, BT absolute volume & legacy AOSP app suppression
PRODUCT_PACKAGES += \
    FrameworkResOverlayPixelGms \
    DadaModuleMetadata

# Qualcomm SM8750 Hexagon NPU AICore feature & privileged permissions
PRODUCT_COPY_FILES += \
    $(DEVICE_PATH)/configs/sysconfig/google_aicore.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/sysconfig/google_aicore.xml \
    $(DEVICE_PATH)/configs/permissions/privapp-permissions-aicore-product.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/privapp-permissions-aicore-product.xml

# Google Dialer built-in call recording capability
PRODUCT_COPY_FILES += \
    $(DEVICE_PATH)/configs/permissions/com.google.android.apps.dialer.call_recording_audio.features.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/com.google.android.apps.dialer.call_recording_audio.features.xml

PRODUCT_PRODUCT_PROPERTIES += \
    is_expressive_design_enabled=true \
    ro.opa.eligible_device=true \
    ro.com.google.clientidbase=android-xiaomi

endif
endif
