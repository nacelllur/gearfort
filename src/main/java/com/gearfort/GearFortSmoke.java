package com.gearfort;

import net.minecraft.client.Minecraft;

/** Client-only smoke helper loaded only through DistExecutor. */
final class GearFortSmoke {
    private GearFortSmoke() {
    }

    static void stopAfterDelay() {
        Thread thread = new Thread(() -> {
            try {
                Thread.sleep(3000L);
            } catch (InterruptedException ignored) {
                Thread.currentThread().interrupt();
            }
            Minecraft.getInstance().execute(() -> {
                GearFort.LOGGER.info("GEARFORT_SMOKE stopping client");
                Minecraft.getInstance().stop();
            });
        }, "gearfort-smoke-stop");
        thread.setDaemon(true);
        thread.start();
    }
}
