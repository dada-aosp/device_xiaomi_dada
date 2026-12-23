package com.xiaomi.dada.esim;

import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.SystemProperties;
import android.util.Log;

public class EsimBootReceiver extends BroadcastReceiver {
    private static final String TAG = "DadaEsimPolicy";
    private static final String EUICC_PKG = "com.google.android.euicc";

    @Override
    public void onReceive(Context context, Intent intent) {
        String hwc = SystemProperties.get("ro.boot.hwc", "");
        boolean isCn = "CN".equalsIgnoreCase(hwc);
        PackageManager pm = context.getPackageManager();

        int activityState = isCn
                ? PackageManager.COMPONENT_ENABLED_STATE_DISABLED
                : PackageManager.COMPONENT_ENABLED_STATE_ENABLED;
        try {
            pm.setComponentEnabledSetting(
                    new ComponentName(context, EsimSettingsActivity.class),
                    activityState,
                    PackageManager.DONT_KILL_APP);
        } catch (Exception e) {
            Log.w(TAG, "Failed to update EsimSettingsActivity state", e);
        }

        int euiccState = isCn
                ? PackageManager.COMPONENT_ENABLED_STATE_DISABLED
                : PackageManager.COMPONENT_ENABLED_STATE_DEFAULT;
        try {
            pm.getPackageInfo(EUICC_PKG, PackageManager.MATCH_DISABLED_COMPONENTS);
            if (pm.getApplicationEnabledSetting(EUICC_PKG) != euiccState) {
                pm.setApplicationEnabledSetting(EUICC_PKG, euiccState, 0);
                Log.i(TAG, "Set " + EUICC_PKG + " enabledState=" + euiccState + " for hwc=" + hwc);
            }
        } catch (PackageManager.NameNotFoundException ignored) {
            // EuiccGoogle absent
        } catch (Exception e) {
            Log.w(TAG, "Failed to update " + EUICC_PKG + " state", e);
        }
    }
}
