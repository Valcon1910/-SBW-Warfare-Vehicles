package com.warfarevehicles;

import com.atsuishio.superbwarfare.api.event.RegisterContainersEvent;
import com.mojang.logging.LogUtils;
import com.warfarevehicles.client.hud.RadarHudOverlay;
import com.warfarevehicles.client.hud.ZumwaltRadarHudOverlay;
import com.warfarevehicles.client.renderer.JetskiRenderer;
import com.warfarevehicles.client.renderer.RAH66Renderer;
import com.warfarevehicles.client.renderer.ZumwaltRenderer;
import com.warfarevehicles.client.renderer.projectile.Rim162MissileRenderer;
import com.warfarevehicles.client.renderer.projectile.CpsMissileRenderer;
import com.warfarevehicles.client.renderer.projectile.Rim174MissileRenderer;
import com.warfarevehicles.client.renderer.projectile.TomahawkMissileRenderer;
import com.warfarevehicles.client.renderer.projectile.VlAsrocMissileRenderer;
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
        ModCreativeTabs.CREATIVE_TABS.register(modEventBus);
        ModMenuTypes.MENUS.register(modEventBus);

        modEventBus.addListener(this::registerContainers);
        modEventBus.addListener((net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent e) ->
                e.enqueueWork(com.warfarevehicles.network.ModNetwork::register));

        MinecraftForge.EVENT_BUS.register(this);
    }

    private void registerContainers(RegisterContainersEvent event) {
        event.add(ModEntities.JETSKI);
        event.add(ModEntities.RAH66);
        event.add(ModEntities.ZUMWALT);
        event.add(ModEntities.YAMATO);
    }

    @SuppressWarnings({"SpellCheckingInspection", "unused"})
    @Mod.EventBusSubscriber(modid = MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static class ClientEvents {

        @SubscribeEvent
        public static void registerOverlays(RegisterGuiOverlaysEvent event) {
            event.registerAboveAll("radar", RadarHudOverlay.RADAR);
            event.registerAboveAll("zumwalt_radar", ZumwaltRadarHudOverlay.RADAR);
            event.registerAboveAll("zumwalt_aim", com.warfarevehicles.client.hud.ZumwaltAimOverlay.AIM);
            event.registerAboveAll("yamato_aa", com.warfarevehicles.client.hud.YamatoAaOverlay.AA);
            event.registerAboveAll("virginia_depth", com.warfarevehicles.client.hud.VirginiaDepthOverlay.DEPTH);
        }

        @SubscribeEvent
        public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
            event.registerEntityRenderer(ModEntities.JETSKI.get(), JetskiRenderer::new);
            event.registerEntityRenderer(ModEntities.RAH66.get(), RAH66Renderer::new);
            event.registerEntityRenderer(ModEntities.ZUMWALT.get(), ZumwaltRenderer::new);
            event.registerEntityRenderer(ModEntities.YAMATO.get(), com.warfarevehicles.client.renderer.YamatoRenderer::new);
            event.registerEntityRenderer(ModEntities.VIRGINIA.get(), com.warfarevehicles.client.renderer.VirginiaRenderer::new);
            event.registerEntityRenderer(ModEntities.MK48_TORPEDO.get(),
                    com.warfarevehicles.client.renderer.projectile.Mk48TorpedoRenderer::new);
            event.registerEntityRenderer(ModEntities.AA_SHELL.get(),
                    com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer::new);
            event.registerEntityRenderer(ModEntities.HYDRA_ROCKET.get(),
                    com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer::new);
            // Missiles
            event.registerEntityRenderer(ModEntities.RIM_162.get(), Rim162MissileRenderer::new);
            event.registerEntityRenderer(ModEntities.TOMAHAWK.get(), TomahawkMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.RIM_174.get(), Rim174MissileRenderer::new);
            event.registerEntityRenderer(ModEntities.CPS.get(), CpsMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.VL_ASROC.get(), VlAsrocMissileRenderer::new);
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
            });
        }
    }
}
