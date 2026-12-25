package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.minecraft.core.registries.BuiltInRegistries;
import net.neoforged.neoforge.registries.DeferredHolder;

/** Sprite sets of the weapon effects; client/fx spawns them itself with its own looks. */
public final class ModParticles {

    public static final DeferredRegister<ParticleType<?>> PARTICLES =
            DeferredRegister.create(BuiltInRegistries.PARTICLE_TYPE, WarfareVehicles.MODID);

    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> PLUME = PARTICLES.register("plume", () -> new SimpleParticleType(true));
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> FIRE = PARTICLES.register("fire", () -> new SimpleParticleType(true));
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> SPRAY = PARTICLES.register("spray", () -> new SimpleParticleType(true));
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> GLOW = PARTICLES.register("glow", () -> new SimpleParticleType(true));

    private ModParticles() {
    }
}
