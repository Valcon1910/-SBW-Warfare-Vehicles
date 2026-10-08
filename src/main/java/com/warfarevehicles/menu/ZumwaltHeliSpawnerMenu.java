package com.warfarevehicles.menu;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.item.common.container.ContainerBlockItem;
import com.atsuishio.superbwarfare.menu.VehicleAssemblingMenu;
import com.atsuishio.superbwarfare.recipe.vehicle.VehicleAssemblingIngredient;
import com.atsuishio.superbwarfare.recipe.vehicle.VehicleAssemblingRecipe;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.warfarevehicles.init.ModMenuTypes;
import net.minecraft.client.Minecraft;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Container;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * Aircraft-only vehicle assembler bound to a {@link ZumwaltEntity}. Subclasses
 * {@link VehicleAssemblingMenu} so it plugs into SW's existing
 * {@code AssembleVehicleMessage} packet → {@code assembleVehicle} dispatch
 * without needing a custom network channel.
 *
 * <p>The ship's Container is added as hidden slots at the end of the slot list so
 * Forge's slot-sync and SW's client-side material count both see the ship's
 * inventory. The {@link #assembleVehicle} override reads/consumes materials from
 * the same Container and attaches the spawned entity to the ship.
 */
public class ZumwaltHeliSpawnerMenu extends VehicleAssemblingMenu {

    private static final Logger LOGGER = LoggerFactory.getLogger("ZumwaltSpawner");

    /** Off-screen coordinate used for the ship's hidden inventory slots. */
    private static final int HIDDEN = -9999;

    /** Resolved on server (via createServer); null on the client. */
    private final ZumwaltEntity ship;

    private ZumwaltHeliSpawnerMenu(int windowId, Inventory playerInv, ZumwaltEntity ship) {
        super(windowId, playerInv);
        this.ship = ship;
        if (ship != null) {
            addShipSlots(ship);
        }
    }

    /**
     * Returns the ship this menu is bound to (server- or client-resolved).
     * May be {@code null} on the client if the entity wasn't loaded when the
     * open-screen packet arrived — callers must null-check.
     */
    @Nullable
    public ZumwaltEntity getShip() {
        return this.ship;
    }

    /** Server-side factory, called from the {@code MenuProvider} in ZumwaltEntity. */
    public static ZumwaltHeliSpawnerMenu createServer(int windowId, Inventory playerInv, ZumwaltEntity ship) {
        return new ZumwaltHeliSpawnerMenu(windowId, playerInv, ship);
    }

    /** Client-side factory — resolves the ship from the client level by entity ID. */
    public static ZumwaltHeliSpawnerMenu createClient(int windowId, Inventory playerInv, int shipEntityId) {
        ZumwaltEntity resolved = null;
        var level = Minecraft.getInstance().level;
        if (level != null) {
            Entity e = level.getEntity(shipEntityId);
            if (e instanceof ZumwaltEntity z) resolved = z;
        }
        return new ZumwaltHeliSpawnerMenu(windowId, playerInv, resolved);
    }

    /** Adds the ship's Container as hidden slots so material counts include ship inventory. */
    private void addShipSlots(Container shipInv) {
        for (int i = 0; i < shipInv.getContainerSize(); i++) {
            this.addSlot(new Slot(shipInv, i, HIDDEN, HIDDEN));
        }
    }

    /**
     * Reports the addon's menu type so the client opens OUR screen rather than
     * SW's default assembling screen. Works because
     * {@code ClientboundOpenScreenPacket} serializes via {@link #getType()}.
     */
    @Override
    public MenuType<?> getType() {
        return ModMenuTypes.HELI_SPAWNER.get();
    }

    /** Menu stays valid while the player is aboard a Zumwalt — no block position required. */
    @Override
    public boolean stillValid(Player player) {
        return player.getVehicle() instanceof ZumwaltEntity;
    }

    // ── Assembly ────────────────────────────────────────────────────────────

    /**
     * Runs when the player clicks Assemble in the GUI. This is the server-side
     * handler for SW's {@code AssembleVehicleMessage}. We do NOT call super —
     * super would consume materials from a block inventory and output the result
     * as an item, neither of which applies here.
     */
    @Override
    public void assembleVehicle(ResourceLocation recipeId, ServerPlayer player) {
        if (!(player.getVehicle() instanceof ZumwaltEntity currentShip)) {
            player.sendSystemMessage(Component.literal("You must be aboard the Zumwalt."));
            return;
        }
        if (currentShip.hasAttachedVehicle()) {
            player.sendSystemMessage(Component.literal(
                    "Helipad is occupied — wait for the aircraft to take off."));
            return;
        }

        RecipeManager rm = player.level().getRecipeManager();
        VehicleAssemblingRecipe recipe = getRecipeById(recipeId, rm);
        if (recipe == null) {
            player.sendSystemMessage(Component.literal("Unknown recipe."));
            return;
        }
        // Defense-in-depth: even though filtered client-side, re-check here.
        if (recipe.getCategory() != VehicleAssemblingRecipe.Category.AIRCRAFT) {
            player.sendSystemMessage(Component.literal("Only aircraft can be spawned here."));
            return;
        }

        String entityTypeStr = recipe.getResult().entityTypeString;
        if (entityTypeStr == null || entityTypeStr.isEmpty()) {
            player.sendSystemMessage(Component.literal(
                    "Recipe has no entity type — can't spawn."));
            return;
        }
        Optional<EntityType<?>> optType = EntityType.byString(entityTypeStr);
        if (optType.isEmpty()) {
            player.sendSystemMessage(Component.literal("Unknown entity: " + entityTypeStr));
            return;
        }
        EntityType<?> targetType = optType.get();

        // Scan order: ship inventory first (stays with the ship), then the player's
        // personal inventory. Ship gets first crack so a cargo run delivers straight
        // into deployable aircraft without the player having to pocket materials.
        List<Container> sources = new ArrayList<>(2);
        sources.add(currentShip);
        sources.add(player.getInventory());

        LOGGER.info("[ZumwaltSpawner] assemble target={} shipContainerSize={} shipItemStacksSize={} playerInvSize={}",
                entityTypeStr,
                currentShip.getContainerSize(),
                currentShip.getItemStacks().size(),
                player.getInventory().getContainerSize());

        // ── Path A: a matching crate exists somewhere ──────────────────────────
        // Consume the crate (1 stack) and skip the materials loop entirely.
        // If the crate carries a serialized Entity, we deserialize from it so
        // upgrades / paint / stored energy carry over.
        CompoundTag crateEntityTag = tryConsumeMatchingCrate(sources, targetType, player.isCreative());
        Entity newEntity;
        if (crateEntityTag != null) {
            newEntity = spawnFromTagOrType(crateEntityTag, targetType, player.level());
            if (newEntity == null) {
                player.sendSystemMessage(Component.literal(
                        "Crate consumed but failed to construct the vehicle."));
                return;
            }
        } else {
            // ── Path B: no crate — fall back to material recipe ───────────────
            List<VehicleAssemblingIngredient> inputs = recipe.getInputs();
            if (!player.isCreative() && !hasMaterials(sources, inputs)) {
                player.sendSystemMessage(Component.literal(
                        "Insufficient materials (checked ship + player inventory). "
                                + "Or provide a matching vehicle crate."));
                return;
            }
            newEntity = targetType.create(player.level());
            if (newEntity == null) {
                player.sendSystemMessage(Component.literal("Failed to create vehicle entity."));
                return;
            }
            // Commit materials BEFORE spawning to mirror the crate path's ordering.
            if (!player.isCreative()) {
                consumeMaterials(sources, inputs);
            }
        }

        // Position on the helipad (local [0, 3.0, -3.5] → world coords).
        double yawRad = Math.toRadians(currentShip.getYRot());
        double localZ = -3.5;
        double worldX = currentShip.getX() - localZ * Math.sin(yawRad);
        double worldZ = currentShip.getZ() + localZ * Math.cos(yawRad);
        newEntity.moveTo(worldX, currentShip.getY() + 3.0, worldZ,
                currentShip.getYRot(), 0f);

        if (player.level() instanceof ServerLevel sl) {
            sl.addFreshEntity(newEntity);
        } else {
            player.level().addFreshEntity(newEntity);
        }

        if (newEntity instanceof VehicleEntity ve) {
            currentShip.setAttachedVehicle(ve);
        }

        player.sendSystemMessage(Component.literal(
                crateEntityTag != null
                        ? "Aircraft unpacked from crate on the helipad."
                        : "Aircraft assembled on the helipad."));
    }

    // ── Crate shortcut ──────────────────────────────────────────────────────

    /**
     * Scans the supplied containers for a {@link ContainerBlockItem} whose stored
     * {@code "EntityType"} NBT matches {@code target}. On hit, shrinks that stack
     * by 1 and returns the {@code "Entity"} subtag (possibly empty) so the caller
     * can restore saved state. Returns {@code null} if no crate matches.
     *
     * <p>If {@code creative == true}, we still return the tag but skip shrinking,
     * mirroring vanilla creative-mode conventions.
     */
    @Nullable
    private static CompoundTag tryConsumeMatchingCrate(
            List<Container> containers, EntityType<?> target, boolean creative) {
        String targetId = EntityType.getKey(target).toString();
        LOGGER.info("[ZumwaltSpawner] crate scan: target={}, {} container(s)", targetId, containers.size());

        for (Container inv : containers) {
            // Use the live NonNullList for VehicleEntity-based containers — this
            // bypasses any Container-size short-circuiting and is the canonical
            // accessor per SW's own code.
            int size = inv.getContainerSize();
            int crateCount = 0;
            for (int i = 0; i < size; i++) {
                ItemStack stack = inv.getItem(i);
                if (stack.isEmpty()) continue;
                boolean isCrate = stack.getItem() instanceof ContainerBlockItem;
                if (!isCrate) continue;
                crateCount++;
                CompoundTag be = BlockItem.getBlockEntityData(stack);
                String storedType = (be == null) ? "<no BE tag>" : be.getString("EntityType");
                boolean match = targetId.equals(storedType);
                LOGGER.info("[ZumwaltSpawner]   slot {} crate item={} storedType='{}' match={}",
                        i, stack.getItem().getClass().getSimpleName(), storedType, match);
                if (!match) continue;

                CompoundTag entityTag = be.contains("Entity")
                        ? be.getCompound("Entity").copy()
                        : new CompoundTag();
                if (!creative) {
                    stack.shrink(1);
                    inv.setItem(i, stack);
                    inv.setChanged();
                }
                LOGGER.info("[ZumwaltSpawner]   CONSUMED crate from slot {}, hasEntityTag={}",
                        i, !entityTag.isEmpty());
                return entityTag;
            }
            LOGGER.info("[ZumwaltSpawner]   scanned {} ({} slots, {} crates found, none matched)",
                    inv.getClass().getSimpleName(), size, crateCount);
        }
        return null;
    }

    /**
     * Deserializes the stored entity tag if present; otherwise falls back to a
     * fresh {@code EntityType.create}. Matches the behavior of SW's
     * {@code ContainerBlock} place-down flow.
     */
    @Nullable
    private static Entity spawnFromTagOrType(CompoundTag entityTag, EntityType<?> type, Level level) {
        if (!entityTag.isEmpty()) {
            Entity loaded = EntityType.loadEntityRecursive(entityTag, level, e -> e);
            if (loaded != null) return loaded;
        }
        return type.create(level);
    }

    // ── Material helpers (multi-container) ──────────────────────────────────

    /**
     * True iff the combined contents of {@code sources} cover every ingredient's
     * required count. Containers are scanned in order (ship first, then player
     * inv) — availability is a simple sum across all of them.
     */
    private static boolean hasMaterials(List<Container> sources, List<VehicleAssemblingIngredient> inputs) {
        for (VehicleAssemblingIngredient input : inputs) {
            int needed = input.getCount();
            for (Container inv : sources) {
                for (int i = 0; i < inv.getContainerSize() && needed > 0; i++) {
                    ItemStack stack = inv.getItem(i);
                    if (input.getIngredient().test(stack)) {
                        needed -= stack.getCount();
                    }
                }
                if (needed <= 0) break;
            }
            if (needed > 0) return false;
        }
        return true;
    }

    /**
     * Shrinks matching stacks across {@code sources} to cover ingredient counts.
     * Caller must have verified availability via {@link #hasMaterials}.
     * Walks sources in the same order as the check, so the ship is drained first.
     */
    private static void consumeMaterials(List<Container> sources, List<VehicleAssemblingIngredient> inputs) {
        for (VehicleAssemblingIngredient input : inputs) {
            int remaining = input.getCount();
            for (Container inv : sources) {
                for (int i = 0; i < inv.getContainerSize() && remaining > 0; i++) {
                    ItemStack stack = inv.getItem(i);
                    if (input.getIngredient().test(stack)) {
                        int take = Math.min(remaining, stack.getCount());
                        stack.shrink(take);
                        inv.setItem(i, stack);
                        remaining -= take;
                    }
                }
                if (remaining <= 0) break;
            }
        }
        for (Container inv : sources) inv.setChanged();
    }
}
