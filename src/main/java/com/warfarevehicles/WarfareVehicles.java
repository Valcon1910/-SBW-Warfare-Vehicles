package com.warfarevehicles;

import com.atsuishio.superbwarfare.api.event.RegisterContainersEvent;
import com.mojang.logging.LogUtils;
import com.warfarevehicles.client.hud.RadarHudOverlay;
import com.warfarevehicles.client.hud.ZumwaltRadarHudOverlay;
import com.warfarevehicles.client.renderer.JetskiRenderer;
import com.warfarevehicles.client.renderer.RAH66Renderer;
import com.warfarevehicles.client.renderer.ZumwaltRenderer;
import com.warfarevehicles.client.renderer.projectile.Rim162MissileRenderer;
import com.warfarevehicles.client.renderer.projectile.Rim174MissileRenderer;
import com.warfarevehicles.client.renderer.projectile.TomahawkMissileRenderer;
import com.warfarevehicles.client.renderer.projectile.VlAsrocMissileRenderer;
import com.warfarevehicles.client.screens.ZumwaltHeliSpawnerScreen;
import com.warfarevehicles.entity.RAH66Entity;
import com.warfarevehicles.init.ModCreativeTabs;
import com.warfarevehicles.init.ModEntities;
import com.warfarevehicles.init.ModItems;
import com.warfarevehicles.init.ModMenuTypes;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.inventory.MenuType;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RegisterGuiOverlaysEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import org.slf4j.Logger;

import java.lang.reflect.Field;
import java.util.Map;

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

        MinecraftForge.EVENT_BUS.register(this);
    }

    private void registerContainers(RegisterContainersEvent event) {
        event.add(ModEntities.JETSKI);
        event.add(ModEntities.RAH66);
        event.add(ModEntities.ZUMWALT);
    }

    @SuppressWarnings("unused")
    @Mod.EventBusSubscriber(modid = MODID, bus = Mod.EventBusSubscriber.Bus.FORGE)
    public static class ForgeEvents {

        /**
         * Intercepts projectiles fired by the RAH-66's Stealth Mode weapon.
         * The weapon shoots upward from ShootPos [0, 3.0, 0] in vehicle space,
         * so the projectile's Y will be ≥ 2.5 blocks above the vehicle — well above
         * any other weapon on the helicopter. We cancel the spawn and activate stealth.
         */
        @SubscribeEvent
        public static void onEntityJoin(EntityJoinLevelEvent event) {
            if (event.getLevel().isClientSide()) return;
            Entity entity = event.getEntity();
            if (!(entity instanceof Projectile projectile)) return;
            Entity owner = projectile.getOwner();
            if (!(owner instanceof RAH66Entity rah66)) return;
            double relativeY = entity.getY() - owner.getY();
            if (relativeY > 2.0) {
                event.setCanceled(true);
                rah66.activateStealth();
            }
        }
    }

    @SuppressWarnings({"SpellCheckingInspection", "unused"})
    @Mod.EventBusSubscriber(modid = MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static class ClientEvents {

        @SubscribeEvent
        public static void registerOverlays(RegisterGuiOverlaysEvent event) {
            event.registerAboveAll("radar", RadarHudOverlay.RADAR);
            event.registerAboveAll("zumwalt_radar", ZumwaltRadarHudOverlay.RADAR);
        }

        @SubscribeEvent
        public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
            event.registerEntityRenderer(ModEntities.JETSKI.get(), JetskiRenderer::new);
            event.registerEntityRenderer(ModEntities.RAH66.get(), RAH66Renderer::new);
            event.registerEntityRenderer(ModEntities.ZUMWALT.get(), ZumwaltRenderer::new);
            // Missiles
            event.registerEntityRenderer(ModEntities.RIM_162.get(), Rim162MissileRenderer::new);
            event.registerEntityRenderer(ModEntities.TOMAHAWK.get(), TomahawkMissileRenderer::new);
            event.registerEntityRenderer(ModEntities.RIM_174.get(), Rim174MissileRenderer::new);
            event.registerEntityRenderer(ModEntities.VL_ASROC.get(), VlAsrocMissileRenderer::new);
        }

        @SubscribeEvent
        @SuppressWarnings({"unchecked", "rawtypes"})
        public static void onClientSetup(FMLClientSetupEvent event) {
            event.enqueueWork(() -> {
                // Screen registration — a lambda (not a method reference) sidesteps the
                // generic gap. ZumwaltHeliSpawnerScreen inherits
                // AbstractContainerScreen<VehicleAssemblingMenu>, so its constructor can't
                // be resolved directly against ScreenConstructor's AbstractContainerMenu
                // parameter. The MenuType factory only ever produces ZumwaltHeliSpawnerMenu
                // instances (which extend VehicleAssemblingMenu), so the cast is safe.
                MenuScreens.register(
                        (MenuType) ModMenuTypes.HELI_SPAWNER.get(),
                        (MenuScreens.ScreenConstructor) (menu, inv, title) ->
                                new ZumwaltHeliSpawnerScreen(
                                        (com.atsuishio.superbwarfare.menu.VehicleAssemblingMenu) menu,
                                        inv, title));

                try {
                    Class<?> decoratorClass = Class.forName(
                            "com.atsuishio.superbwarfare.client.decorator.ContainerItemDecorator");
                    Field iconsField = decoratorClass.getDeclaredField("icons");
                    iconsField.setAccessible(true);
                    Map<String, ResourceLocation> icons = (Map<String, ResourceLocation>) iconsField.get(null);
                    icons.put("warfare_vehicles:jetski",
                            new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/water.png"));
                    icons.put("warfare_vehicles:rah_66",
                            new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/aircraft.png"));
                    icons.put("warfare_vehicles:zumwalt",
                            new ResourceLocation("superbwarfare", "textures/gui/vehicle/type/water.png"));
                } catch (Exception e) {
                    LOGGER.error("[WarfareVehicles] Failed to register jetski container icon", e);
                }
            });
        }
    }
}
