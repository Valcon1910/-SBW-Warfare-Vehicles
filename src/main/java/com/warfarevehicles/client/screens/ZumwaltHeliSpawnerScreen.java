package com.warfarevehicles.client.screens;

import com.atsuishio.superbwarfare.client.screens.VehicleAssemblingScreen;
import com.atsuishio.superbwarfare.item.container.ContainerBlockItem;
import com.atsuishio.superbwarfare.inventory.menu.VehicleAssemblingMenu;
import com.atsuishio.superbwarfare.recipe.vehicle.VehicleAssemblingIngredient;
import com.atsuishio.superbwarfare.recipe.vehicle.VehicleAssemblingRecipe;
import com.warfarevehicles.entity.ZumwaltEntity;
import com.warfarevehicles.menu.ZumwaltHeliSpawnerMenu;
import it.unimi.dsi.fastutil.ints.Int2IntArrayMap;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;

import java.lang.reflect.Field;
import java.util.List;
import java.util.Map;

/**
 * Client screen for the Zumwalt's heli spawner. Extends SW's
 * {@link VehicleAssemblingScreen} to inherit the full assembler UI (3D vehicle
 * preview, ingredient display, scale controls, etc.), then:
 *
 * <ol>
 *   <li>Filters visible recipes to the {@code AIRCRAFT} category only.</li>
 *   <li>Counts <em>ship inventory</em> and <em>matching vehicle crates</em>
 *       toward material sufficiency — SW's base screen only looks at the
 *       player's inventory and gates the Assemble button's click on those
 *       counts. Without this override the click is silently swallowed and the
 *       {@code AssembleVehicleMessage} packet never reaches the server.</li>
 * </ol>
 */
public class ZumwaltHeliSpawnerScreen extends VehicleAssemblingScreen {

    public ZumwaltHeliSpawnerScreen(VehicleAssemblingMenu menu, Inventory playerInv, Component title) {
        super(menu, playerInv, title);
    }

    @Override
    protected void init() {
        super.init();
        filterToAircraftOnly();
    }

    // ── Material count override (unblocks the Assemble button click) ────────

    /**
     * Extends the parent's player-inventory material tally with:
     * <ul>
     *   <li>items in the Zumwalt's own inventory,</li>
     *   <li>a saturating bonus when a matching vehicle crate is present in
     *       either the player inventory or the ship inventory.</li>
     * </ul>
     *
     * <p>Writes are pushed via reflection to the private {@code materialCount}
     * field on {@link VehicleAssemblingScreen}. SW's {@code calculateMaterialCount} is final, so
     * {@code VehicleAssemblingScreenMixin} calls this right after it runs.
     */
    public void addShipAndCrateCounts(VehicleAssemblingRecipe recipe) {
        if (recipe == null) return;

        Int2IntArrayMap counts = readMaterialCount();
        if (counts == null) return;

        List<VehicleAssemblingIngredient> inputs = recipe.inputs;

        // Resolve target entity type once — used for crate matching.
        String targetTypeId = recipe.result.entityTypeString;
        ZumwaltEntity ship = (this.menu instanceof ZumwaltHeliSpawnerMenu m) ? m.getShip() : null;

        // 1. Check for a matching crate anywhere we can see it.
        boolean hasCrate = false;
        if (targetTypeId != null && !targetTypeId.isEmpty()) {
            Inventory playerInv = (this.minecraft != null && this.minecraft.player != null)
                    ? this.minecraft.player.getInventory() : null;
            hasCrate = inventoryHasCrate(playerInv, targetTypeId)
                    || (ship != null && shipHasCrate(ship, targetTypeId));
        }

        if (hasCrate) {
            // Saturate every ingredient: button will be clickable.
            for (int i = 0; i < inputs.size(); i++) {
                counts.put(i, inputs.get(i).count);
            }
            writeMaterialCount(counts);
            System.out.println("[ZumwaltSpawner] crate found for " + targetTypeId
                    + " — saturated " + inputs.size() + " ingredient counts");
            return;
        }

        // 2. No crate — add ship inventory contributions to existing counts.
        if (ship != null) {
            for (int i = 0; i < inputs.size(); i++) {
                VehicleAssemblingIngredient input = inputs.get(i);
                int extra = 0;
                for (int s = 0; s < ship.getContainerSize(); s++) {
                    ItemStack stack = ship.getItem(s);
                    if (!stack.isEmpty() && input.getIngredient().test(stack)) {
                        extra += stack.getCount();
                    }
                }
                if (extra > 0) {
                    counts.merge(i, extra, Integer::sum);
                }
            }
            writeMaterialCount(counts);
        }
    }

    private static boolean inventoryHasCrate(Inventory inv, String targetTypeId) {
        if (inv == null) return false;
        for (int i = 0; i < inv.getContainerSize(); i++) {
            if (stackIsMatchingCrate(inv.getItem(i), targetTypeId)) return true;
        }
        return false;
    }

    private static boolean shipHasCrate(ZumwaltEntity ship, String targetTypeId) {
        for (int i = 0; i < ship.getContainerSize(); i++) {
            if (stackIsMatchingCrate(ship.getItem(i), targetTypeId)) return true;
        }
        return false;
    }

    private static boolean stackIsMatchingCrate(ItemStack stack, String targetTypeId) {
        if (stack.isEmpty() || !(stack.getItem() instanceof ContainerBlockItem)) return false;
        CompoundTag be = BlockItem.getBlockEntityData(stack);
        return be != null && targetTypeId.equals(be.getString("EntityType"));
    }

    private Int2IntArrayMap readMaterialCount() {
        try {
            Field f = VehicleAssemblingScreen.class.getDeclaredField("materialCount");
            f.setAccessible(true);
            Object v = f.get(this);
            if (v instanceof Int2IntArrayMap m) return m;
            // Super may leave it null when recipe is null; allocate a fresh one.
            Int2IntArrayMap fresh = new Int2IntArrayMap();
            f.set(this, fresh);
            return fresh;
        } catch (ReflectiveOperationException e) {
            System.err.println("[WarfareVehicles] Couldn't read materialCount: " + e);
            return null;
        }
    }

    private void writeMaterialCount(Int2IntArrayMap counts) {
        try {
            Field f = VehicleAssemblingScreen.class.getDeclaredField("materialCount");
            f.setAccessible(true);
            f.set(this, counts);
        } catch (ReflectiveOperationException e) {
            System.err.println("[WarfareVehicles] Couldn't write materialCount: " + e);
        }
    }

    // ── Aircraft-only filtering (unchanged) ─────────────────────────────────

    @SuppressWarnings("unchecked")
    private void filterToAircraftOnly() {
        try {
            // --- recipes map: keep AIRCRAFT, empty everything else -----------
            Field recipesField = VehicleAssemblingScreen.class.getDeclaredField("recipes");
            recipesField.setAccessible(true);
            Map<VehicleAssemblingRecipe.Category, List<ResourceLocation>> recipes =
                    (Map<VehicleAssemblingRecipe.Category, List<ResourceLocation>>) recipesField.get(this);

            List<ResourceLocation> aircraft = recipes.getOrDefault(
                    VehicleAssemblingRecipe.Category.AIRCRAFT, List.of());

            // Preserve the key set but empty the non-aircraft lists. This means
            // clicking a stale tab shows nothing instead of throwing NPE inside
            // SW's render path.
            for (VehicleAssemblingRecipe.Category cat : VehicleAssemblingRecipe.Category.values()) {
                if (cat == VehicleAssemblingRecipe.Category.AIRCRAFT) {
                    recipes.put(cat, aircraft);
                } else {
                    recipes.put(cat, List.of());
                }
            }

            // --- currentCategory → AIRCRAFT ----------------------------------
            Field currentCatField = VehicleAssemblingScreen.class.getDeclaredField("currentCategory");
            currentCatField.setAccessible(true);
            currentCatField.set(this, VehicleAssemblingRecipe.Category.AIRCRAFT);

            // --- currentRecipes → the aircraft list --------------------------
            Field currentRecipesField = VehicleAssemblingScreen.class.getDeclaredField("currentRecipes");
            currentRecipesField.setAccessible(true);
            currentRecipesField.set(this, aircraft);

            // --- pageIndex → 0 -----------------------------------------------
            Field pageField = VehicleAssemblingScreen.class.getDeclaredField("pageIndex");
            pageField.setAccessible(true);
            pageField.set(this, 0);

        } catch (ReflectiveOperationException e) {
            System.err.println("[WarfareVehicles] Failed to filter heli spawner screen: " + e);
        }
    }
}
