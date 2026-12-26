package com.warfarevehicles.init;

import com.warfarevehicles.WarfareVehicles;
import com.warfarevehicles.entity.FordEntity;
import com.warfarevehicles.entity.IndependenceEntity;
import com.warfarevehicles.entity.AH64Entity;
import com.warfarevehicles.entity.B52Entity;
import com.warfarevehicles.entity.Bell360Entity;
import com.warfarevehicles.entity.IndependenceStrikeEntity;
import com.warfarevehicles.entity.JetskiEntity;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.entity.VirginiaEntity;
import com.warfarevehicles.entity.YamatoEntity;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.warfarevehicles.entity.projectile.AaShellEntity;
import com.warfarevehicles.entity.projectile.AirMissileEntity;
import com.warfarevehicles.entity.projectile.HydraRocketEntity;
import com.warfarevehicles.entity.projectile.CpsMissileEntity;
import com.warfarevehicles.entity.projectile.Mk48TorpedoEntity;
import com.warfarevehicles.entity.projectile.Mk54TorpedoEntity;
import com.warfarevehicles.entity.projectile.Rim162MissileEntity;
import com.warfarevehicles.entity.projectile.Rim174MissileEntity;
import com.warfarevehicles.entity.projectile.AlcmMissileEntity;
import com.warfarevehicles.entity.projectile.NavalStrikeMissileEntity;
import com.warfarevehicles.entity.projectile.TomahawkMissileEntity;
import com.warfarevehicles.entity.projectile.VlAsrocMissileEntity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public class ModEntities {

    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, WarfareVehicles.MODID);

    public static final RegistryObject<EntityType<JetskiEntity>> JETSKI =
            ENTITY_TYPES.register("jetski", () ->
                    EntityType.Builder.<JetskiEntity>of(JetskiEntity::new, MobCategory.MISC)
                            .sized(1.375f, 0.5625f)
                            .clientTrackingRange(10)
                            .build("jetski"));

    public static final RegistryObject<EntityType<RAH66Entity>> RAH66 =
            ENTITY_TYPES.register("rah_66", () ->
                    EntityType.Builder.<RAH66Entity>of(RAH66Entity::new, MobCategory.MISC)
                            .sized(2.5f, 1.5f)
                            .clientTrackingRange(16)
                            .build("rah_66"));

    public static final RegistryObject<EntityType<ZumwaltEntity>> ZUMWALT =
            ENTITY_TYPES.register("zumwalt", () ->
                    EntityType.Builder.<ZumwaltEntity>of(ZumwaltEntity::new, MobCategory.MISC)
                            .sized(5.0f, 3.0f)
                            .clientTrackingRange(24)
                            .build("zumwalt"));

    public static final RegistryObject<EntityType<YamatoEntity>> YAMATO =
            ENTITY_TYPES.register("yamato", () ->
                    EntityType.Builder.<YamatoEntity>of(YamatoEntity::new, MobCategory.MISC)
                            .sized(6.0f, 4.0f)
                            .clientTrackingRange(32)
                            .build("yamato"));

    public static final RegistryObject<EntityType<VirginiaEntity>> VIRGINIA =
            ENTITY_TYPES.register("virginia", () ->
                    EntityType.Builder.<VirginiaEntity>of(VirginiaEntity::new, MobCategory.MISC)
                            .sized(5.0f, 3.0f)
                            .clientTrackingRange(24)
                            .build("virginia"));

    public static final RegistryObject<EntityType<IndependenceEntity>> INDEPENDENCE =
            ENTITY_TYPES.register("independence", () ->
                    EntityType.Builder.<IndependenceEntity>of(IndependenceEntity::new, MobCategory.MISC)
                            .sized(5.0f, 3.0f)
                            .clientTrackingRange(24)
                            .build("independence"));

    public static final RegistryObject<EntityType<IndependenceStrikeEntity>> INDEPENDENCE_STRIKE =
            ENTITY_TYPES.register("independence_strike", () ->
                    EntityType.Builder.<IndependenceStrikeEntity>of(IndependenceStrikeEntity::new, MobCategory.MISC)
                            .sized(5.0f, 3.0f)
                            .clientTrackingRange(24)
                            .build("independence_strike"));

    public static final RegistryObject<EntityType<FordEntity>> FORD =
            ENTITY_TYPES.register("gerald_r_ford", () ->
                    EntityType.Builder.<FordEntity>of(FordEntity::new, MobCategory.MISC)
                            .sized(6.0f, 4.0f)
                            .clientTrackingRange(32)
                            .build("gerald_r_ford"));

    public static final RegistryObject<EntityType<B52Entity>> B52 =
            ENTITY_TYPES.register("b_52h", () ->
                    EntityType.Builder.<B52Entity>of(B52Entity::new, MobCategory.MISC)
                            .sized(6.0f, 5.3f)
                            .clientTrackingRange(24)
                            .build("b_52h"));

    public static final RegistryObject<EntityType<AH64Entity>> AH64 =
            ENTITY_TYPES.register("ah_64e", () ->
                    EntityType.Builder.<AH64Entity>of(AH64Entity::new, MobCategory.MISC)
                            .sized(3.0f, 2.8f)
                            .clientTrackingRange(16)
                            .build("ah_64e"));

    public static final RegistryObject<EntityType<Bell360Entity>> BELL360 =
            ENTITY_TYPES.register("bell_360", () ->
                    EntityType.Builder.<Bell360Entity>of(Bell360Entity::new, MobCategory.MISC)
                            .sized(2.6f, 2.8f)
                            .clientTrackingRange(16)
                            .build("bell_360"));

    /** Proximity-fused anti-aircraft shell (Yamato's 12.7 cm and Type 3 46 cm rounds). */
    public static final RegistryObject<EntityType<AaShellEntity>> AA_SHELL =
            ENTITY_TYPES.register("aa_shell", () ->
                    EntityType.Builder.<AaShellEntity>of(AaShellEntity::new, MobCategory.MISC)
                            .sized(0.5f, 0.5f)
                            .clientTrackingRange(16)
                            .updateInterval(1)
                            .build("aa_shell"));

    /** RAH-66 Hydra rocket: SBW's small rocket that accelerates out of the pod. */
    public static final RegistryObject<EntityType<HydraRocketEntity>> HYDRA_ROCKET =
            ENTITY_TYPES.register("hydra_rocket", () ->
                    EntityType.Builder.<HydraRocketEntity>of(HydraRocketEntity::new, MobCategory.MISC)
                            .sized(0.5f, 0.5f)
                            .clientTrackingRange(16)
                            .updateInterval(1)
                            .build("hydra_rocket"));

    // ── Missiles ────────────────────────────────────────────────────────────

    public static final RegistryObject<EntityType<Rim162MissileEntity>> RIM_162 =
            ENTITY_TYPES.register("rim_162_missile", () ->
                    EntityType.Builder.<Rim162MissileEntity>of(Rim162MissileEntity::new, MobCategory.MISC)
                            .sized(0.25f, 0.25f)
                            .clientTrackingRange(16)
                            .updateInterval(1)
                            .build("rim_162_missile"));

    public static final RegistryObject<EntityType<TomahawkMissileEntity>> TOMAHAWK =
            ENTITY_TYPES.register("tomahawk_missile", () ->
                    EntityType.Builder.<TomahawkMissileEntity>of(TomahawkMissileEntity::new, MobCategory.MISC)
                            .sized(0.35f, 0.35f)
                            .clientTrackingRange(24)
                            .updateInterval(1)
                            .build("tomahawk_missile"));

    public static final RegistryObject<EntityType<NavalStrikeMissileEntity>> NSM =
            ENTITY_TYPES.register("nsm_missile", () ->
                    EntityType.Builder.<NavalStrikeMissileEntity>of(NavalStrikeMissileEntity::new, MobCategory.MISC)
                            .sized(0.35f, 0.35f)
                            .clientTrackingRange(24)
                            .updateInterval(1)
                            .build("nsm_missile"));

    public static final RegistryObject<EntityType<AlcmMissileEntity>> ALCM =
            ENTITY_TYPES.register("alcm_missile", () ->
                    EntityType.Builder.<AlcmMissileEntity>of(AlcmMissileEntity::new, MobCategory.MISC)
                            .sized(0.35f, 0.35f)
                            .clientTrackingRange(24)
                            .updateInterval(1)
                            .build("alcm_missile"));

    public static final RegistryObject<EntityType<Mk48TorpedoEntity>> MK48_TORPEDO =
            ENTITY_TYPES.register("mk48_torpedo", () ->
                    EntityType.Builder.<Mk48TorpedoEntity>of(Mk48TorpedoEntity::new, MobCategory.MISC)
                            .sized(0.4f, 0.4f)
                            .clientTrackingRange(16)
                            .updateInterval(1)
                            .build("mk48_torpedo"));

    public static final RegistryObject<EntityType<Mk54TorpedoEntity>> MK54_TORPEDO =
            ENTITY_TYPES.register("mk54_torpedo", () ->
                    EntityType.Builder.<Mk54TorpedoEntity>of(Mk54TorpedoEntity::new, MobCategory.MISC)
                            .sized(0.4f, 0.4f)
                            .clientTrackingRange(16)
                            .updateInterval(1)
                            .build("mk54_torpedo"));

    public static final RegistryObject<EntityType<AirMissileEntity>> HELLFIRE =
            ENTITY_TYPES.register("hellfire_missile", () ->
                    EntityType.Builder.<AirMissileEntity>of((t, l) -> new AirMissileEntity(t, l, AirMissileEntity.HELLFIRE), MobCategory.MISC)
                            .sized(0.3f, 0.3f)
                            .clientTrackingRange(24)
                            .updateInterval(1)
                            .build("hellfire_missile"));

    public static final RegistryObject<EntityType<AirMissileEntity>> STINGER =
            ENTITY_TYPES.register("stinger_missile", () ->
                    EntityType.Builder.<AirMissileEntity>of((t, l) -> new AirMissileEntity(t, l, AirMissileEntity.STINGER), MobCategory.MISC)
                            .sized(0.25f, 0.25f)
                            .clientTrackingRange(24)
                            .updateInterval(1)
                            .build("stinger_missile"));

    /** Rolling Airframe Missile of the Independence's SeaRAM. */
    public static final RegistryObject<EntityType<AirMissileEntity>> RIM_116 =
            ENTITY_TYPES.register("rim_116_missile", () ->
                    EntityType.Builder.<AirMissileEntity>of((t, l) -> new AirMissileEntity(t, l, AirMissileEntity.RAM), MobCategory.MISC)
                            .sized(0.25f, 0.25f)
                            .clientTrackingRange(24)
                            .updateInterval(1)
                            .build("rim_116_missile"));

    public static final RegistryObject<EntityType<Rim174MissileEntity>> RIM_174 =
            ENTITY_TYPES.register("rim_174_missile", () ->
                    EntityType.Builder.<Rim174MissileEntity>of(Rim174MissileEntity::new, MobCategory.MISC)
                            .sized(0.3f, 0.3f)
                            .clientTrackingRange(20)
                            .updateInterval(1)
                            .build("rim_174_missile"));

    public static final RegistryObject<EntityType<CpsMissileEntity>> CPS =
            ENTITY_TYPES.register("cps_missile", () ->
                    EntityType.Builder.<CpsMissileEntity>of(CpsMissileEntity::new, MobCategory.MISC)
                            .sized(0.4f, 0.4f)
                            .clientTrackingRange(24)
                            .updateInterval(1)
                            .build("cps_missile"));

    public static final RegistryObject<EntityType<VlAsrocMissileEntity>> VL_ASROC =
            ENTITY_TYPES.register("vl_asroc_missile", () ->
                    EntityType.Builder.<VlAsrocMissileEntity>of(VlAsrocMissileEntity::new, MobCategory.MISC)
                            .sized(0.3f, 0.3f)
                            .clientTrackingRange(16)
                            .updateInterval(1)
                            .build("vl_asroc_missile"));
}
