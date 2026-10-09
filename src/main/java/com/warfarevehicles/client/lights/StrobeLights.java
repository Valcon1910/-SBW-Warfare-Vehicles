package com.warfarevehicles.client.lights;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;

import java.util.Arrays;
import java.util.Locale;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * Flashing anti-collision lights for vehicles drawn by SBW's Bedrock vehicle renderer.
 *
 * <p>Bones whose name ends in {@code strobe} (any case) and that SBW keeps as separate bones
 * (for example {@code move_beaconStrobe}) are drawn normally in the main pass but only take
 * part in the emissive pass during short flashes, about 40 a minute, while someone is aboard.
 */
public final class StrobeLights {

    private static final int PERIOD_TICKS = 30;
    private static final float FLASH_TICKS = 2.5f;
    private static final Map<VehicleModelInstance, int[]> STROBE_BONES = new WeakHashMap<>();

    private StrobeLights() {
    }

    /** Called between SBW's main and emissive passes. */
    public static void beforeEmissivePass(VehicleEntity vehicle, VehicleModelInstance instance, float partialTick) {
        int[] strobes = STROBE_BONES.computeIfAbsent(instance, inst -> Arrays.stream(inst.getBoneIndexes())
                .filter(b -> b != null && b.name().toLowerCase(Locale.ROOT).endsWith("strobe"))
                .mapToInt(BoneState::index)
                .toArray());
        if (strobes.length == 0) return;
        float phase = (vehicle.tickCount + partialTick + (vehicle.getId() * 7) % PERIOD_TICKS) % PERIOD_TICKS;
        boolean lit = vehicle.isVehicle() && !vehicle.isWreck() && phase < FLASH_TICKS;
        if (lit) return;
        for (int index : strobes) {
            instance.getBone(index).visible = false;
        }
    }
}
