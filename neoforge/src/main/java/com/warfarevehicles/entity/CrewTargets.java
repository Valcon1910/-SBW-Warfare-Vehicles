package com.warfarevehicles.entity;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.tools.SeekTool;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ambient.AmbientCreature;
import net.minecraft.world.entity.animal.AbstractGolem;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.WaterAnimal;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.npc.AbstractVillager;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/** What the target-finding systems of an aircraft (B-52 marking, Longbow radar) take for a target. */
public final class CrewTargets {

    /** Smallest target they see, as SBW's lock-on of the aircraft's weapons. */
    private static final double SMALLEST = 0.9;

    private CrewTargets() {
    }

    /** Everything SBW's lock-on would take, all round ``self``: in range and sight, not friendly, not in smoke, not cloaked. */
    public static List<Entity> search(VehicleEntity self, Entity crew, double range) {
        return new SeekTool.Builder(crew, true).withinRange(range).baseFilter().sizeBiggerThan(SMALLEST).noVehicle()
                .custom((me, e) -> valid(self, e) && !bystander(self, e)).smokeFilter().noClip().build();
    }

    /** Animals, villagers and their golems are left alone unless they are after the crew. */
    private static boolean bystander(VehicleEntity self, Entity e) {
        if (!(e instanceof Animal || e instanceof WaterAnimal || e instanceof AmbientCreature || e instanceof AbstractVillager
                || e instanceof AbstractGolem || e instanceof ArmorStand) || e instanceof Enemy) return false;
        return !(e instanceof Mob mob) || mob.getTarget() == null || mob.getTarget().getRootVehicle() != self;
    }

    /** Something that can be shot at: alive, not ``self`` or its crew, and not on their side. */
    public static boolean valid(VehicleEntity self, @Nullable Entity e) {
        if (e == null || e == self || !e.isAlive() || e.isSpectator() || e.getRootVehicle() == self) return false;
        if (e instanceof VehicleEntity v ? v.isWreck() : !(e instanceof LivingEntity)) return false;
        if (self.getPassengers().isEmpty()) return true;
        Entity crew = self.getPassengers().get(0);
        if (SeekTool.IS_FRIENDLY.test(crew, e)) return false;
        for (Entity rider : e.getPassengers()) if (SeekTool.IS_FRIENDLY.test(crew, rider)) return false;
        return true;
    }

    public static boolean onSurface(Entity e) {
        return e.onGround() || e.isInWater() || e instanceof WarshipEntity;
    }
}
