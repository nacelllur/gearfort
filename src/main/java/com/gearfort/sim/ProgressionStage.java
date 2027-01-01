package com.gearfort.sim;

/** Gearfort progression: a non-electric Steam start followed by GTM LV through UHV. */
public enum ProgressionStage {
    STEAM(-1),
    LV(1),
    MV(2),
    HV(3),
    EV(4),
    IV(5),
    LuV(6),
    ZPM(7),
    UV(8),
    UHV(9);

    public static final int TOTAL_STAGES = 10;
    private final int gtmTierIndex;

    ProgressionStage(int gtmTierIndex) {
        this.gtmTierIndex = gtmTierIndex;
    }

    public boolean isElectric() {
        return gtmTierIndex >= 0;
    }

    /** GTValues tier index; returns -1 for the non-electric Steam stage. */
    public int gtmTierIndex() {
        return gtmTierIndex;
    }
}
