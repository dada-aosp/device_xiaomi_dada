package com.xiaomi.dada.esim;

import android.content.Context;
import android.os.IBinder;
import android.os.RemoteException;
import android.os.ServiceManager;
import android.telephony.SubscriptionInfo;
import android.telephony.SubscriptionManager;
import android.telephony.TelephonyManager;
import android.telephony.UiccSlotInfo;
import android.util.Log;

import vendor.qti.hardware.radio.qtiradioconfig.IQtiRadioConfig;

import java.util.Arrays;
import java.util.List;

final class SimTypeController {
    private static final String TAG = "DadaEsimSwitcher";
    private static final String QTI_RADIO_CONFIG =
            "vendor.qti.hardware.radio.qtiradioconfig.IQtiRadioConfig/default";

    private static final int SIM_TYPE_PHYSICAL = 1;
    private static final int SIM_TYPE_ESIM = 4;

    private final SubscriptionManager mSubscriptionManager;
    private final TelephonyManager mTelephonyManager;
    private final int mEuiccSlot;

    SimTypeController(Context context) {
        mSubscriptionManager = context.getSystemService(SubscriptionManager.class);
        mTelephonyManager = context.getSystemService(TelephonyManager.class);
        int[] euiccSlots = context.getResources().getIntArray(
                com.android.internal.R.array.non_removable_euicc_slots);
        mEuiccSlot = euiccSlots.length > 0 ? euiccSlots[0] : -1;
    }

    boolean isSupported() {
        return mEuiccSlot >= 0;
    }

    boolean isEsimEnabled() {
        UiccSlotInfo[] slots = mTelephonyManager.getUiccSlotsInfo();
        return slots != null && mEuiccSlot >= 0 && mEuiccSlot < slots.length
                && slots[mEuiccSlot] != null && slots[mEuiccSlot].getIsEuicc();
    }

    boolean isEsimInUse() {
        List<SubscriptionInfo> subscriptions = mSubscriptionManager.getActiveSubscriptionInfoList();
        if (subscriptions == null) return false;
        for (SubscriptionInfo subscription : subscriptions) {
            if (subscription.isEmbedded()) return true;
        }
        return false;
    }

    boolean setEsimEnabled(boolean enabled) {
        UiccSlotInfo[] slots = mTelephonyManager.getUiccSlotsInfo();
        if (slots == null || mEuiccSlot < 0 || mEuiccSlot >= slots.length) return false;

        int[] simTypes = new int[slots.length];
        Arrays.fill(simTypes, SIM_TYPE_PHYSICAL);
        simTypes[mEuiccSlot] = enabled ? SIM_TYPE_ESIM : SIM_TYPE_PHYSICAL;

        IBinder binder = ServiceManager.checkService(QTI_RADIO_CONFIG);
        if (binder == null) {
            Log.e(TAG, "IQtiRadioConfig HAL unavailable");
            return false;
        }

        Log.i(TAG, "Switching SIM slot types to " + Arrays.toString(simTypes));
        try {
            IQtiRadioConfig.Stub.asInterface(binder).setSimType(0, simTypes);
            return true;
        } catch (RemoteException e) {
            Log.e(TAG, "Failed to call IQtiRadioConfig.setSimType", e);
            return false;
        }
    }
}
