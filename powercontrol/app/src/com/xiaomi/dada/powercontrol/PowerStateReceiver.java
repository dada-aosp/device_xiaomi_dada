package com.xiaomi.dada.powercontrol;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class PowerStateReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        if (Intent.ACTION_POWER_DISCONNECTED.equals(action)
                || Intent.ACTION_LOCKED_BOOT_COMPLETED.equals(action)) {
            PowerControlClient.setBypassEnabled(false);
        }
    }
}
