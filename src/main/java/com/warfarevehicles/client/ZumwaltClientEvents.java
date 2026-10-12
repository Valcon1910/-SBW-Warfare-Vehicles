package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.api.event.ClientVehicleFireEvent;
import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Remembers which weapon a Zumwalt fired last, so its kill-feed icon shows a missile or a gun,
 * and keeps parked aircraft on the pad of the ship as this client sees it.
 */
@Mod.EventBusSubscriber(modid = WarfareVehicles.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE, value = Dist.CLIENT)
public final class ZumwaltClientEvents {

    private ZumwaltClientEvents() {
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null || Minecraft.getInstance().isPaused()) return;
        for (Entity e : level.entitiesForRendering()) {
            if (e instanceof ZumwaltEntity ship) {
                ship.dockStepClient();
                ship.pinToPad();
            }
        }
        sendAim();
    }

    /** The driver's crosshair sits at the screen centre, so missiles fly to what the camera
     * (not the player's eye, which the ship's camera is far from) looks at. */
    private static void sendAim() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || !(mc.player.getVehicle() instanceof ZumwaltEntity ship)
                || ship.getSeatIndex(mc.player) != ZumwaltEntity.SEAT_DRIVER) return;
        Vec3 aim = cameraAim(mc);
        ship.setDriverAim(aim);
        ModNetwork.CHANNEL.sendToServer(new ModNetwork.AimPoint(aim.x, aim.y, aim.z));
    }

    public static Vec3 cameraAim(Minecraft mc) {
        Camera cam = mc.gameRenderer.getMainCamera();
        Vec3 dir = new Vec3(cam.getLookVector());
        Vec3 from = cam.getPosition();
        Vec3 to = from.add(dir.scale(1024));
        // the ray starts past the driver's own ship (the zoomed camera sits in its tower)
        if (mc.player.getVehicle() instanceof ZumwaltEntity ship) {
            for (int i = 0; i < 300 && ship.distanceToHull(from) < 0.5; i++) from = from.add(dir);
        }
        HitResult hit = mc.level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, mc.player));
        return hit.getType() == HitResult.Type.MISS ? to : hit.getLocation();
    }

    @SubscribeEvent
    public static void onVehicleFireAim(ClientVehicleFireEvent event) {
        if (event.getVehicle() instanceof ZumwaltEntity) sendAim();
    }

    @SubscribeEvent
    public static void onVehicleFire(ClientVehicleFireEvent event) {
        if (!(event.getVehicle() instanceof ZumwaltEntity ship)) return;
        String name = event.getWeaponName();
        if (name == null) name = ship.getGunName(ship.getSeatIndex(event.getShooter()));
        ship.setLastFiredWeapon(name);
    }
}
