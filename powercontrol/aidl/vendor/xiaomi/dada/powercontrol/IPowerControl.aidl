package vendor.xiaomi.dada.powercontrol;

@VintfStability
interface IPowerControl {
    boolean isBypassChargingEnabled();
    boolean setBypassChargingEnabled(boolean enable);
    boolean isReverseWirelessChargingEnabled();
    boolean setReverseWirelessChargingEnabled(boolean enable);
}
