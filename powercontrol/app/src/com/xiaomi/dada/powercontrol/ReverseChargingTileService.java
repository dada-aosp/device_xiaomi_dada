package com.xiaomi.dada.powercontrol;

import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

public class ReverseChargingTileService extends TileService {
    @Override
    public void onStartListening() {
        super.onStartListening();
        updateTileState();
    }

    @Override
    public void onClick() {
        super.onClick();
        boolean current = PowerControlClient.isReverseEnabled();
        PowerControlClient.setReverseEnabled(!current);
        updateTileState();
    }

    private void updateTileState() {
        Tile tile = getQsTile();
        if (tile == null) return;
        if (PowerControlClient.getService() == null) {
            tile.setState(Tile.STATE_UNAVAILABLE);
        } else {
            tile.setState(PowerControlClient.isReverseEnabled()
                    ? Tile.STATE_ACTIVE : Tile.STATE_INACTIVE);
        }
        tile.updateTile();
    }
}
