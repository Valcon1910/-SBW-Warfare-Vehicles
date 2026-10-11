package com.warfarevehicles.client.renderer.item;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.warfarevehicles.entity.JetskiEntity;
import com.warfarevehicles.init.ModEntities;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.BlockEntityWithoutLevelRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/**
 * Draws the jet ski item as the jet ski itself: the vehicle's own 3D model through its entity
 * renderer, shrunk to fit the slot / hand (angles per view come from models/item/jetski.json).
 */
public class JetskiItemRenderer extends BlockEntityWithoutLevelRenderer {

    private JetskiEntity model;
    private Level modelLevel;

    public JetskiItemRenderer() {
        super(Minecraft.getInstance().getBlockEntityRenderDispatcher(), Minecraft.getInstance().getEntityModels());
    }

    @Override
    public void renderByItem(ItemStack stack, ItemDisplayContext context, PoseStack pose, MultiBufferSource buffers,
                             int light, int overlay) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) return;
        if (model == null || modelLevel != mc.level) {
            model = new JetskiEntity(ModEntities.JETSKI.get(), mc.level);
            modelLevel = mc.level;
        }
        pose.pushPose();
        pose.translate(0.5, 0.5, 0.5);
        float s = 0.28f;
        pose.scale(s, s, s);
        pose.mulPose(Axis.YP.rotationDegrees(180));
        pose.translate(0, -0.9, 0);
        mc.getEntityRenderDispatcher().getRenderer(model).render(model, 0f, 0f, pose, buffers, light);
        pose.popPose();
    }
}
