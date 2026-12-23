package com.xiaomi.dada.powercontrol;

import android.os.Bundle;

import androidx.preference.SwitchPreferenceCompat;

import com.android.settingslib.collapsingtoolbar.CollapsingToolbarBaseActivity;
import com.android.settingslib.widget.SettingsBasePreferenceFragment;

public class PowerControlActivity extends CollapsingToolbarBaseActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) {
            getSupportFragmentManager()
                    .beginTransaction()
                    .replace(
                            com.android.settingslib.collapsingtoolbar.R.id.content_frame,
                            new PowerControlFragment())
                    .commit();
        }
    }

    public static class PowerControlFragment extends SettingsBasePreferenceFragment {
        private SwitchPreferenceCompat mBypassPref;
        private SwitchPreferenceCompat mReversePref;

        @Override
        public void onCreatePreferences(Bundle savedInstanceState, String rootKey) {
            setPreferencesFromResource(R.xml.power_control_preferences, rootKey);
            mBypassPref = findPreference("bypass_charging");
            mReversePref = findPreference("reverse_charging");

            if (mBypassPref != null) {
                mBypassPref.setOnPreferenceChangeListener((pref, newVal) -> {
                    boolean actual = PowerControlClient.setBypassEnabled((Boolean) newVal);
                    mBypassPref.setChecked(actual);
                    return false;
                });
            }
            if (mReversePref != null) {
                mReversePref.setOnPreferenceChangeListener((pref, newVal) -> {
                    boolean actual = PowerControlClient.setReverseEnabled((Boolean) newVal);
                    mReversePref.setChecked(actual);
                    return false;
                });
            }
        }

        @Override
        public void onResume() {
            super.onResume();
            boolean available = PowerControlClient.getService() != null;
            if (mBypassPref != null) {
                mBypassPref.setEnabled(available);
                mBypassPref.setChecked(available && PowerControlClient.isBypassEnabled());
            }
            if (mReversePref != null) {
                mReversePref.setEnabled(available);
                mReversePref.setChecked(available && PowerControlClient.isReverseEnabled());
            }
        }
    }
}
