package com.warfarevehicles.entity.projectile;

import com.warfarevehicles.entity.WarshipEntity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * RGM-184 Naval Strike Missile: thrown out over the ship's side from its canister by a solid
 * booster, then a turbojet carries it to the target faster and lower than a Tomahawk, skimming the
 * waves or following the ground.
 */
public class NavalStrikeMissileEntity extends VlsMissileEntity {

    private static final Flight FLIGHT = new Flight(Path.CRUISE, 5, 0, 22, 0.14, 2.8, 4.2, 0,
            5.5, 0, 0, 1000, false);
    /** Elevation of the canisters (NSM_ELEV in build_independence.py). */
    private static final double CANISTER_ELEVATION = Math.toRadians(20);

    public NavalStrikeMissileEntity(EntityType<? extends NavalStrikeMissileEntity> type, Level level) {
        super(type, level);
    }

    @Override
    protected Flight flight() {
        return FLIGHT;
    }

    /** The canisters lie across the deck: out over the side its muzzle is on. */
    @Override
    protected Vec3 launchHeading() {
        WarshipEntity ship = parentShip();
        if (ship == null) return super.launchHeading();
        double yaw = Math.toRadians(ship.getYRot());
        Vec3 port = new Vec3(Math.cos(yaw), 0, Math.sin(yaw));
        double side = this.position().subtract(ship.position()).dot(port) >= 0 ? 1 : -1;
        return port.scale(side * Math.cos(CANISTER_ELEVATION)).add(0, Math.sin(CANISTER_ELEVATION), 0);
    }

    @Override
    protected double cruiseAltitude() {
        return 5.0;
    }

    @Override
    protected float effectScale() {
        return 0.75f;
    }
}
