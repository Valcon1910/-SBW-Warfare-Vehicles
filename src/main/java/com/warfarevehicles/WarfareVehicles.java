package com.warfarevehicles;

import com.atsuishio.superbwarfare.api.event.RegisterContainersEvent;
import com.mojang.logging.LogUtils;
import com.warfarevehicles.client.hud.RadarHudOverlay;
import com.warfarevehicles.client.hud.ZumwaltRadarHudOverlay;
import com.warfarevehicles.client.renderer.JetskiRenderer;
import com.warfarevehicles.client.renderer.RAH66Renderer;
import com.warfarevehicles.client.renderer.ZumwaltRenderer;
import com.warfarevehicles.init.ModCreativeTabs;
import com.warfarevehicles.init.ModEntities;
import com.warfarevehicles.init.ModItems;
import com.warfarevehicles.init.ModMenuTypes;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.world.inventory.MenuType;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RegisterGuiOverlaysEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import com.atsuishio.superbwarfare.resource.vehicle.VehicleResource;
import com.warfarevehicles.client.animation.RAH66AnimationInstance;
import com.warfarevehicles.client.renderer.projectile.GuidedMissileRenderer;
import com.warfarevehicles.entity.RAH66Entity;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import org.slf4j.Logger;


@Mod(WarfareVehicles.MODID)
public class WarfareVehicles {

    @SuppressWarnings("SpellCheckingInspection")
    public static final String MODID = "warfare_vehicles";
    public static final Logger LOGGER = LogUtils.getLogger();

    public WarfareVehicles() {
        IEventBus modEventBus = FMLJavaModLoadingContext.get().getModEventBus();

        ModEntities.ENTITY_TYPES.register(modEventBus);
        ModItems.ITEMS.register(modEventBus);
        com.warfarevehicles.init.ModParticles.PARTICLES.register(modEventBus);
        ModCreativeTabs.CREATIVE_TABS.register(modEventBus);
        ModMenuTypes.MENUS.register(modEventBus);

        modEventBus.addListener(this::registerContainers);
        modEventBus.addListener((net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent e) ->
                e.enqueueWork(com.warfarevehicles.network.ModNetwork::register));

        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.event.level.LevelEvent.Unload e) ->
                com.warfarevehicles.entity.WarshipCollision.forget(e.getLevel()));
        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.event.entity.EntityJoinLevelEvent e) -> {
            if (!e.getLevel().isClientSide()) com.warfarevehicles.entity.KillWeapon.onJoin(e.getEntity());
        });
        MinecraftForge.EVENT_BUS.addListener((com.atsuishio.superbwarfare.api.event.PreKillEvent.SendKillMessage e) ->
                com.warfarevehicles.network.ModNetwork.sendKill(e.getTarget().getId(),
                        com.warfarevehicles.entity.KillWeapon.of(e.getSource(), e.getEntity())));
    }

    private void registerContainers(RegisterContainersEvent event) {
        event.add(ModEntities.JETSKI);
        event.add(ModEntities.RAH66);
        event.add(ModEntities.AH64);
        event.add(ModEntities.BELL360);
        event.add(ModEntities.ZUMWALT);
        event.add(ModEntities.YAMATO);
        event.add(ModEntities.VIRGINIA);
        event.add(ModEntities.INDEPENDENCE);
        event.add(ModEntities.INDEPENDENCE_STRIKE);
        event.add(ModEntities.FORD);
        event.add(ModEntities.B52);
    }

    @SuppressWarnings({"SpellCheckingInspection", "unused"})
    @Mod.EventBusSubscriber(modid = MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static class ClientEvents {

        @SubscribeEvent
        public static void registerOverlays(RegisterGuiOverlaysEvent event) {
            event.registerAboveAll("radar", RadarHudOverlay.RADAR);
            event.registerAboveAll("zumwalt_radar", ZumwaltRadarHudOverlay.RADAR);
            event.registerAboveAll("virginia_helm", com.warfarevehicles.client.hud.VirginiaHelmOverlay.HELM);
            event.registerAboveAll("zumwalt_aim", com.warfarevehicles.client.hud.ZumwaltAimOverlay.AIM);
            event.registerAboveAll("yamato_aa", com.warfarevehicles.client.hud.YamatoAaOverlay.AA);
            event.registerAboveAll("b52_targets", com.warfarevehicles.client.hud.B52TargetOverlay.TARGETS);
            event.registerAboveAll("attack_helicopter", com.warfarevehicles.client.hud.AttackHelicopterOverlay.OVERLAY);
            event.registerAboveAll("virginia_depth", com.warfarevehicles.client.hud.VirginiaDepthOverlay.DEPTH);
            event.registerAboveAll("virginia_sonar", com.warfarevehicles.client.hud.VirginiaSonarOverlay.SONAR);
        }

        @SubscribeEvent
        public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
            event.registerEntityRenderer(ModEntities.JETSKI.get(), JetskiRenderer::new);
            event.registerEntityRenderer(ModEntities.RAH66.get(), RAH66Renderer::new);
            event.registerEntityRenderer(ModEntities.AH64.get(), com.warfarevehicles.client.renderer.AttackHelicopterRenderer::new);
            event.registerEntityRenderer(ModEntities.BELL360.get(), com.warfarevehicles.client.renderer.AttackHelicopterRenderer::new);
            event.registerEntityRenderer(ModEntities.ZUMWALT.get(), ZumwaltRenderer::new);
            event.registerEntityRenderer(ModEntities.YAMATO.get(), com.warfarevehicles.client.renderer.YamatoRenderer::new);
            event.registerEntityRenderer(ModEntities.VIRGINIA.get(), com.warfarevehicles.client.renderer.VirginiaRenderer::new);
            event.registerEntityRenderer(ModEntities.INDEPENDENCE.get(), com.warfarevehicles.client.renderer.IndependenceRenderer::new);
            event.registerEntityRenderer(ModEntities.INDEPENDENCE_STRIKE.get(), com.warfarevehicles.client.renderer.IndependenceRenderer::new);
            event.registerEntityRenderer(ModEntities.FORD.get(), com.warfarevehicles.client.renderer.FordRenderer::new);
            event.registerEntityRenderer(ModEntities.B52.get(), com.warfarevehicles.client.renderer.B52Renderer::new);
            // missiles, rockets, shells and torpedoes: one renderer, a model each
            event.registerEntityRenderer(ModEntities.RIM_162.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.RIM_174.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.TOMAHAWK.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.NSM.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.ALCM.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.CPS.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.VL_ASROC.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.MK48_TORPEDO.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.MK54_TORPEDO.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.HELLFIRE.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.STINGER.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.RIM_116.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.HYDRA_ROCKET.get(), GuidedMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.AA_SHELL.get(), GuidedMissileRenderer::new);
        }

        @SubscribeEvent
        public static void registerParticles(net.minecraftforge.client.event.RegisterParticleProvidersEvent event) {
            var types = java.util.List.of(com.warfarevehicles.init.ModParticles.PLUME, com.warfarevehicles.init.ModParticles.SPRAY);
            for (int i = 0; i < types.size(); i++) {
                int sheet = i;                      // the effects spawn these themselves; only the sprites are needed
                event.registerSpriteSet(types.get(i).get(), sprites -> {
                    com.warfarevehicles.client.fx.Fx.sprites(sheet, sprites);
                    return (type, level, x, y, z, vx, vy, vz) -> null;
                });
            }
        }

        @SubscribeEvent
        @SuppressWarnings({"unchecked", "rawtypes"})
        public static void onClientSetup(FMLClientSetupEvent event) {
            RAH66Entity.clientAnimationFactory = vehicle -> {
                ResourceLocation animation = VehicleResource.compute(vehicle).getAnimation();
                return animation == null ? null : new RAH66AnimationInstance(vehicle, animation);
            };
            event.enqueueWork(() -> {
                MenuScreens.register(ModMenuTypes.HELIPAD.get(),
                        com.warfarevehicles.client.screens.ZumwaltHelipadScreen::new);
                MenuScreens.register(ModMenuTypes.FLIGHT_DECK.get(),
                        com.warfarevehicles.client.screens.CarrierDeckScreen::new);
            });
        }
    }
}
