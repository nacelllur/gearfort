package com.gearfort;

import com.gearfort.item.FortressCharterItem;
import net.minecraft.world.item.Item;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class GearFortItems {
    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, GearFort.MOD_ID);

    public static final RegistryObject<Item> FORTRESS_CHARTER = ITEMS.register("fortress_charter",
            () -> new FortressCharterItem(new Item.Properties().stacksTo(1)));

    private GearFortItems() {
    }
}
