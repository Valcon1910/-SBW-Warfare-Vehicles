package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;

/**
 * Draws the zumwalt with SBW's Bedrock vehicle renderer; model and texture come from
 * assets/warfare_vehicles/sbw/vehicles/zumwalt.json. Scaled up as before.
 */
public class ZumwaltRenderer extends BasicVehicleRenderer {

    public ZumwaltRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public float renderScale() {
        return 3f;
    }
}
