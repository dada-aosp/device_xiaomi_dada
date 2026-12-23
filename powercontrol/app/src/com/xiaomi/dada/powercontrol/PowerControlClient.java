package com.xiaomi.dada.powercontrol;

import android.os.IBinder;
import android.os.RemoteException;
import android.os.ServiceManager;
import android.util.Log;

import vendor.xiaomi.dada.powercontrol.IPowerControl;

final class PowerControlClient {
    private static final String TAG = "DadaPowerControl";
    private static final String SERVICE_NAME =
            "vendor.xiaomi.dada.powercontrol.IPowerControl/default";

    private PowerControlClient() {}

    static IPowerControl getService() {
        IBinder binder = ServiceManager.waitForDeclaredService(SERVICE_NAME);
        if (binder == null) {
            binder = ServiceManager.getService(SERVICE_NAME);
        }
        return binder != null ? IPowerControl.Stub.asInterface(binder) : null;
    }

    static boolean isBypassEnabled() {
        IPowerControl hal = getService();
        if (hal == null) return false;
        try {
            return hal.isBypassChargingEnabled();
        } catch (RemoteException e) {
            Log.e(TAG, "isBypassChargingEnabled failed", e);
            return false;
        }
    }

    static boolean setBypassEnabled(boolean enable) {
        IPowerControl hal = getService();
        if (hal == null) return false;
        try {
            return hal.setBypassChargingEnabled(enable);
        } catch (RemoteException e) {
            Log.e(TAG, "setBypassChargingEnabled failed", e);
            return false;
        }
    }

    static boolean isReverseEnabled() {
        IPowerControl hal = getService();
        if (hal == null) return false;
        try {
            return hal.isReverseWirelessChargingEnabled();
        } catch (RemoteException e) {
            Log.e(TAG, "isReverseWirelessChargingEnabled failed", e);
            return false;
        }
    }

    static boolean setReverseEnabled(boolean enable) {
        IPowerControl hal = getService();
        if (hal == null) return false;
        try {
            return hal.setReverseWirelessChargingEnabled(enable);
        } catch (RemoteException e) {
            Log.e(TAG, "setReverseWirelessChargingEnabled failed", e);
            return false;
        }
    }
}
