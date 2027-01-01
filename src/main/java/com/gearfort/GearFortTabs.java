package com.gearfort;

import net.minecraft.network.chat.Component;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.RegistryObject;

public final class GearFortTabs {
    public static final DeferredRegister<CreativeModeTab> TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, GearFort.MOD_ID);

    public static final RegistryObject<CreativeModeTab> MAIN = TABS.register("main", () ->
            CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.gearfort.main"))
                    .icon(() -> GearFortItems.FORTRESS_CHARTER.get().getDefaultInstance())
                    .displayItems((parameters, output) -> output.accept(GearFortItems.FORTRESS_CHARTER.get()))
                    .build());

    private GearFortTabs() {
    }
}
