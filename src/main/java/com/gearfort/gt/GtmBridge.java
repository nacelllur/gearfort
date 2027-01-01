package com.gearfort.gt;

import com.gearfort.sim.ProgressionStage;
import com.gregtechceu.gtceu.api.GTValues;
import net.minecraftforge.fml.ModList;

/**
 * Soft bridge to GTM. The mod never runs real GTM recipe logic for colony production;
 * this class only reads GTM's voltage table so simulation data stays aligned with GTM.
 */
public final class GtmBridge {
    public static final String GTM_MOD_ID = "gtceu";
    public static final int GTM_TIER_COUNT = 9;
    public static final int TOTAL_PROGRESSION_STAGES = ProgressionStage.TOTAL_STAGES;

    private GtmBridge() {
    }

    public static boolean gtmLoaded() {
        return ModList.get().isLoaded(GTM_MOD_ID);
    }

    public static long euPerTick(ProgressionStage stage) {
        if (stage == null || !stage.isElectric()) {
            throw new IllegalArgumentException("Steam is not an electric voltage tier");
        }
        return GTValues.V[stage.gtmTierIndex()];
    }

    public static String status() {
        if (!gtmLoaded()) return "GTM missing; Gearfort requires GTCEu Modern 7.5.3";
        return "Gearfort progression: Steam + GTM LV-UHV (" + GTM_TIER_COUNT + "/"
                + GTValues.TIER_COUNT + " GTM tiers), LV=" + euPerTick(ProgressionStage.LV)
                + " EU/t .. UHV=" + euPerTick(ProgressionStage.UHV) + " EU/t";
    }
}
