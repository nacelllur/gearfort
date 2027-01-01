package com.gearfort;

import com.gearfort.command.GearFortCommands;
import com.gearfort.gt.GtmBridge;
import com.mojang.logging.LogUtils;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.server.ServerStartedEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;
import org.slf4j.Logger;

@Mod(GearFort.MOD_ID)
public final class GearFort {
    public static final String MOD_ID = "gearfort";
    public static final Logger LOGGER = LogUtils.getLogger();

    public GearFort() {
        IEventBus modBus = FMLJavaModLoadingContext.get().getModEventBus();
        GearFortItems.ITEMS.register(modBus);
        GearFortTabs.TABS.register(modBus);
        MinecraftForge.EVENT_BUS.addListener(GearFortCommands::register);
        MinecraftForge.EVENT_BUS.addListener(GearFort::onServerStarted);
        LOGGER.info("Gearfort development base loaded (Steam + GTM LV-UHV, no GTOE content)");
    }

    private static void onServerStarted(ServerStartedEvent event) {
        LOGGER.info("GEARFORT_SERVER_STARTED {}", GtmBridge.status());
        if (!Boolean.getBoolean("gearfort.smoke")) return;
        LOGGER.info("GEARFORT_SMOKE server ready; requesting client shutdown");
        if (FMLEnvironment.dist == Dist.CLIENT) {
            DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> GearFortSmoke::stopAfterDelay);
        }
    }
}
