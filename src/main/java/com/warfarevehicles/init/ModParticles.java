package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

/** Sprite sets of the weapon effects; client/fx spawns them itself with its own looks. */
public final class ModParticles {

    public static final DeferredRegister<ParticleType<?>> PARTICLES =
            DeferredRegister.create(ForgeRegistries.PARTICLE_TYPES, WarfareVehicles.MODID);

    public static final RegistryObject<SimpleParticleType> PLUME = PARTICLES.register("plume", () -> new SimpleParticleType(true));
    public static final RegistryObject<SimpleParticleType> FIRE = PARTICLES.register("fire", () -> new SimpleParticleType(true));
    public static final RegistryObject<SimpleParticleType> SPRAY = PARTICLES.register("spray", () -> new SimpleParticleType(true));
    public static final RegistryObject<SimpleParticleType> GLOW = PARTICLES.register("glow", () -> new SimpleParticleType(true));

    private ModParticles() {
    }
}
