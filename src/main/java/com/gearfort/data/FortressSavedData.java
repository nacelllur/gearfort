package com.gearfort.data;

import com.gearfort.GearFort;
import com.gearfort.sim.FortressEngine;
import com.gearfort.sim.FortressState;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

/** World-level persistence boundary; the simulation itself remains pure Java. */
public final class FortressSavedData extends SavedData {
    public static final String NAME = "gearfort_fortress";
    public static final int DATA_VERSION = FortressStateCodec.SCHEMA;

    private FortressState state;
    private FortressEngine engine;
    private boolean faulted;
    private CompoundTag quarantinedState;
    private String faultReason = "";

    public FortressSavedData() {
        this(FortressState.demo("Gearfort", 8));
    }

    public FortressSavedData(FortressState state) {
        this.state = state;
        this.engine = new FortressEngine(state);
        this.quarantinedState = new CompoundTag();
    }

    public static FortressSavedData get(ServerLevel level) {
        return level.getServer().overworld().getDataStorage()
                .computeIfAbsent(FortressSavedData::load, FortressSavedData::new, NAME);
    }

    public FortressState state() {
        return state;
    }

    public boolean advanceDays(int days) {
        if (faulted) return false;
        engine.advanceDays(days);
        setDirty();
        return true;
    }

    public void resetDemo(int population) {
        state = FortressState.demo("Gearfort", Math.max(1, Math.min(64, population)));
        engine = new FortressEngine(state);
        faulted = false;
        faultReason = "";
        setDirty();
    }

    public boolean faulted() {
        return faulted;
    }

    public boolean hasQuarantinedState() {
        return !quarantinedState.isEmpty();
    }

    public String describe() {
        if (faulted) return "存档状态已隔离，原始数据已保留；原因：" + faultReason;
        return "据点 " + state.name() + " | 阶段 " + state.progressionStage()
                + " | 第 " + state.day() + " 天 | 居民 " + state.residents().size()
                + " | 工单 " + state.doneJobs() + "/" + state.jobs().size()
                + " | 库存 " + state.stock().size() + " 类"
                + (hasQuarantinedState() ? " | 已保留隔离档备份" : "");
    }

    @Override
    public CompoundTag save(CompoundTag tag) {
        tag.putInt("DataVersion", DATA_VERSION);
        if (faulted) {
            tag.putBoolean("Faulted", true);
            tag.put("Quarantined", quarantinedState.copy());
            return tag;
        }
        tag.put("State", FortressStateCodec.save(state));
        if (hasQuarantinedState()) tag.put("Quarantined", quarantinedState.copy());
        return tag;
    }

    public static FortressSavedData load(CompoundTag tag) {
        try {
            if (tag.getBoolean("Faulted")) {
                CompoundTag source = tag.contains("Quarantined", Tag.TAG_COMPOUND)
                        ? tag.getCompound("Quarantined").copy() : tag.copy();
                return quarantine(source, "此前已隔离");
            }
            if (tag.contains("State", Tag.TAG_COMPOUND)) {
                FortressSavedData data = new FortressSavedData(FortressStateCodec.load(tag.getCompound("State")));
                if (tag.contains("Quarantined", Tag.TAG_COMPOUND)) {
                    data.quarantinedState = tag.getCompound("Quarantined").copy();
                }
                return data;
            }
            throw new IllegalArgumentException("Missing Gearfort State tag");
        } catch (Throwable error) {
            GearFort.LOGGER.error("Failed to load Gearfort state; preserving original data in quarantine", error);
            return quarantine(tag.copy(), error.getClass().getSimpleName() + ": " + error.getMessage());
        }
    }

    private static FortressSavedData quarantine(CompoundTag original, String reason) {
        FortressSavedData data = new FortressSavedData(FortressState.empty("Gearfort (faulted)"));
        data.faulted = true;
        data.quarantinedState = original.copy();
        data.faultReason = reason == null ? "unknown" : reason;
        return data;
    }
}
