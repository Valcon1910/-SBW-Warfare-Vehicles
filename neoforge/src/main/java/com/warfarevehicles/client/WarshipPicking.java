package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.tools.OBB;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.WarshipEntity;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.common.Mod;

/**
 * Right-clicking anywhere on a warship boards it. Vanilla picks entities by their bounding box,
 * which for the ship is only a small box around its origin, so the click is ray-tested here
 * against every one of the ship's hull boxes and sent to the server, which
 * treats it as a normal right-click on the ship (board, crowbar, ...).
 */
@EventBusSubscriber(modid = WarfareVehicles.MODID, bus = EventBusSubscriber.Bus.GAME, value = Dist.CLIENT)
public final class WarshipPicking {

    private WarshipPicking() {
    }

    @SubscribeEvent
    public static void onUse(InputEvent.InteractionKeyMappingTriggered event) {
        if (!event.isUseItem() || event.getHand() != InteractionHand.MAIN_HAND) return;
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null || mc.level == null || player.isPassenger()) return;
        if (mc.hitResult instanceof EntityHitResult hit && hit.getEntity() instanceof WarshipEntity) return;

        double reach = player.entityInteractionRange();
        Vec3 eye = player.getEyePosition();
        Vec3 end = eye.add(player.getViewVector(1f).scale(reach));
        double best = reach * reach;
        if (mc.hitResult != null && mc.hitResult.getType() == HitResult.Type.BLOCK) {
            best = Math.min(best, eye.distanceToSqr(((BlockHitResult) mc.hitResult).getLocation()));
        }
        // something the player is looking at in front of the hull (an aircraft anchored on the
        // pad, a vehicle on deck) gets the click itself, as usual
        if (mc.hitResult instanceof EntityHitResult hit) {
            best = Math.min(best, eye.distanceToSqr(hit.getLocation()));
        }
        WarshipEntity target = null;
        // (the ship's own bounding box is only its small entity box, so search by distance)
        AABB around = player.getBoundingBox().inflate(reach + WarshipEntity.MAX_HALF_LENGTH);
        for (WarshipEntity ship : mc.level.getEntitiesOfClass(WarshipEntity.class, around)) {
            for (OBB obb : ship.getOBBs()) {
                Vec3 at = OBB.Companion.rayIntersect(obb, eye, end);
                if (at == null) continue;
                double d = eye.distanceToSqr(at);
                if (d < best) {
                    best = d;
                    target = ship;
                }
            }
        }
        if (target == null) return;
        ModNetwork.CHANNEL.sendToServer(new ModNetwork.InteractShip(target.getId()));
        event.setSwingHand(false);
        event.setCanceled(true);
    }
}

