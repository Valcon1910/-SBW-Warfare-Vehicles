package com.warfarevehicles.client.renderer;

import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;

/**
 * Draws the jetski with SBW's Bedrock vehicle renderer; model and texture come from
 * assets/warfare_vehicles/sbw/vehicles/jetski.json. Scaled up as before.
 */
public class JetskiRenderer extends BasicVehicleRenderer {

    public JetskiRenderer(EntityRendererProvider.Context context) {
        super(context);
    }

    @Override
    public float renderScale() {
        return 2f;
    }
}
