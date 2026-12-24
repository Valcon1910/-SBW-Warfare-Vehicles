package com.warfarevehicles.client;

import com.atsuishio.superbwarfare.api.event.ClientVehicleFireEvent;
import com.warfarevehicles.WarfareVehicles;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.warfarevehicles.entity.B52Entity;
import com.warfarevehicles.entity.CrosshairAimed;
import com.warfarevehicles.entity.WarshipEntity;
import com.warfarevehicles.entity.FlightDeckShip;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.warfarevehicles.network.ModNetwork;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.level.material.FogType;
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
            if (e instanceof FlightDeckShip ship) {
                ship.dockStepClient();
                ship.pinToPad();
            }
        }
        sendAim();
    }

    /** A gunner's crosshair sits at the screen centre, so missiles fly and guns lay onto what
     * the camera (not the player's eye, which the ship's camera is far from) looks at. */
    private static void sendAim() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || !(mc.player.getVehicle() instanceof VehicleEntity vehicle)
                || !(vehicle instanceof CrosshairAimed gunner)) return;
        int seat = vehicle.getSeatIndex(mc.player);
        if (!gunner.wantsAim(seat)) return;
        Vec3 aim = cameraAim(mc, !(vehicle instanceof ZumwaltEntity));
        double aaSpeed = vehicle instanceof WarshipEntity ship ? ship.aaShellSpeed(seat) : 0;
        if (aaSpeed > 0) aim = AaLock.aim(vehicle, aaSpeed, aim);
        gunner.setSeatAim(seat, aim);
        // an aircraft's turrets are laid by the server, which leads the locked target itself
        Entity locked = vehicle instanceof B52Entity ? AaLock.target(vehicle) : null;
        ModNetwork.CHANNEL.sendToServer(new ModNetwork.AimPoint(aim.x, aim.y, aim.z, locked == null ? -1 : locked.getId()));
    }

    /** Range (blocks) within which a gunner's crosshair picks out entities as well as blocks. */
    private static final double ENTITY_AIM_RANGE = 600;

    public static Vec3 cameraAim(Minecraft mc) {
        return cameraAim(mc, false);
    }

    /** What the camera centre looks at (1024 blocks along the view when nothing): blocks, and
     * with ``entities`` also any entity the crosshair is on (aircraft for the guns to lay onto). */
    public static Vec3 cameraAim(Minecraft mc, boolean entities) {
        Camera cam = mc.gameRenderer.getMainCamera();
        Vec3 dir = new Vec3(cam.getLookVector());
        Vec3 from = cam.getPosition();
        Vec3 to = from.add(dir.scale(1024));
        // the ray starts past the gunner's own ship (the zoomed camera may sit inside it)
        Entity ship = mc.player.getVehicle();
        if (ship instanceof WarshipEntity w) {
            for (int i = 0; i < 300 && w.distanceToHull(from) < 0.5; i++) from = from.add(dir);
        }
        // from under water (a submerged camera) the ray goes through it; else it stops on the surface
        ClipContext.Fluid fluid = cam.getFluidInCamera() == FogType.WATER ? ClipContext.Fluid.NONE : ClipContext.Fluid.ANY;
        HitResult hit = mc.level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, fluid, mc.player));
        Vec3 end = hit.getType() == HitResult.Type.MISS ? to : hit.getLocation();
        if (entities) {
            Vec3 near = from.distanceToSqr(end) > ENTITY_AIM_RANGE * ENTITY_AIM_RANGE ? from.add(dir.scale(ENTITY_AIM_RANGE)) : end;
            EntityHitResult e = ProjectileUtil.getEntityHitResult(mc.level, mc.player, from, near,
                    new AABB(from, near).inflate(2.0), t -> t != ship && t.getRootVehicle() != ship && !t.isSpectator() && t.isPickable(), 0.5f);
            if (e != null) return e.getEntity().getBoundingBox().getCenter();
            // big ships by their hull boxes: the exact spot under the crosshair
            for (WarshipEntity other : com.warfarevehicles.entity.WarshipCollision.ships(mc.level)) {
                if (other == ship) continue;
                for (com.atsuishio.superbwarfare.tools.OBB obb : other.getOBBs()) {
                    Vec3 at = com.atsuishio.superbwarfare.tools.OBB.Companion.rayIntersect(obb, from, near);
                    if (at != null && from.distanceToSqr(at) < from.distanceToSqr(near)) near = end = at;
                }
            }
        }
        return end;
    }

    @SubscribeEvent
    public static void onVehicleFireAim(ClientVehicleFireEvent event) {
        if (event.getVehicle() instanceof CrosshairAimed) sendAim();
    }

    @SubscribeEvent
    public static void onVehicleFire(ClientVehicleFireEvent event) {
        if (!(event.getVehicle() instanceof ZumwaltEntity ship)) return;
        String name = event.getWeaponName();
        if (name == null) name = ship.getGunName(ship.getSeatIndex(event.getShooter()));
        ship.setLastFiredWeapon(name);
    }
}
