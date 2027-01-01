package com.gearfort.data;

import com.gearfort.sim.FortressState;
import com.gearfort.sim.JobOrder;
import com.gearfort.sim.NeedType;
import com.gearfort.sim.ProgressionStage;
import com.gearfort.sim.ResidentState;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;

import java.util.Map;
import java.util.UUID;

/** NBT boundary for the pure-Java state. Keep schema migrations here. */
public final class FortressStateCodec {
    public static final int SCHEMA = 2;

    private FortressStateCodec() {
    }

    public static CompoundTag save(FortressState state) {
        CompoundTag root = new CompoundTag();
        root.putInt("Schema", SCHEMA);
        root.putString("Name", state.name());
        root.putInt("Day", state.day());
        root.putLong("Revision", state.revision());
        root.putString("ProgressionStage", state.progressionStage().name());

        ListTag residents = new ListTag();
        for (ResidentState resident : state.residents()) {
            CompoundTag tag = new CompoundTag();
            tag.putUUID("Id", resident.id());
            tag.putString("Name", resident.name());
            tag.putInt("Age", resident.age());
            tag.putString("Occupation", resident.occupation());
            tag.putInt("Mood", resident.mood());
            CompoundTag needs = new CompoundTag();
            for (NeedType type : NeedType.values()) needs.putInt(type.name(), resident.need(type));
            tag.put("Needs", needs);
            residents.add(tag);
        }
        root.put("Residents", residents);

        ListTag jobs = new ListTag();
        for (JobOrder job : state.jobs()) {
            CompoundTag tag = new CompoundTag();
            tag.putUUID("Id", job.id());
            tag.putString("Kind", job.kind());
            tag.putString("Label", job.label());
            tag.putInt("Priority", job.priority());
            tag.putInt("WorkRequired", job.workRequired());
            tag.putInt("WorkDone", job.workDone());
            tag.putString("Status", job.status().name());
            if (job.worker() != null) tag.putUUID("Worker", job.worker());
            tag.putBoolean("InputReserved", job.inputReserved());
            tag.putString("InputItem", job.inputItem());
            tag.putInt("InputCount", job.inputCount());
            tag.putString("OutputItem", job.outputItem());
            tag.putInt("OutputCount", job.outputCount());
            jobs.add(tag);
        }
        root.put("Jobs", jobs);

        CompoundTag stock = new CompoundTag();
        for (Map.Entry<String, Integer> entry : state.stock().entrySet()) {
            stock.putInt(entry.getKey(), entry.getValue());
        }
        root.put("Stock", stock);
        return root;
    }

    public static FortressState load(CompoundTag root) {
        int schema = root.getInt("Schema");
        if (schema <= 0 || schema > SCHEMA) {
            throw new IllegalArgumentException("Unsupported Gearfort state schema: " + schema);
        }
        FortressState state = FortressState.empty(root.getString("Name"));
        state.setDay(root.getInt("Day"));
        state.setRevision(root.getLong("Revision"));
        if (root.contains("ProgressionStage")) {
            try {
                state.setProgressionStage(ProgressionStage.valueOf(root.getString("ProgressionStage")));
            } catch (IllegalArgumentException badStage) {
                throw new IllegalArgumentException("Invalid progression stage in saved state", badStage);
            }
        }

        ListTag residents = root.getList("Residents", Tag.TAG_COMPOUND);
        for (int i = 0; i < residents.size(); i++) {
            CompoundTag tag = residents.getCompound(i);
            if (!tag.hasUUID("Id")) continue;
            UUID id = tag.getUUID("Id");
            ResidentState resident = new ResidentState(id, tag.getString("Name"), tag.getInt("Age"),
                    tag.getString("Occupation"));
            resident.setMood(tag.getInt("Mood"));
            CompoundTag needs = tag.getCompound("Needs");
            for (NeedType type : NeedType.values()) {
                if (needs.contains(type.name())) resident.setNeed(type, needs.getInt(type.name()));
            }
            state.addResident(resident);
        }

        ListTag jobs = root.getList("Jobs", Tag.TAG_COMPOUND);
        for (int i = 0; i < jobs.size(); i++) {
            CompoundTag tag = jobs.getCompound(i);
            if (!tag.hasUUID("Id")) continue;
            JobOrder.Status status;
            try {
                status = JobOrder.Status.valueOf(tag.getString("Status"));
            } catch (IllegalArgumentException bad) {
                throw new IllegalArgumentException("Invalid work-order status in saved state", bad);
            }
            UUID worker = tag.hasUUID("Worker") ? tag.getUUID("Worker") : null;
            state.addJob(new JobOrder(tag.getUUID("Id"), tag.getString("Kind"), tag.getString("Label"),
                    tag.getInt("Priority"), tag.getInt("WorkRequired"), tag.getInt("WorkDone"), status, worker,
                    tag.getBoolean("InputReserved"),
                    tag.getString("InputItem"), tag.getInt("InputCount"),
                    tag.getString("OutputItem"), tag.getInt("OutputCount")));
        }

        CompoundTag stock = root.getCompound("Stock");
        for (String key : stock.getAllKeys()) state.putStock(key, stock.getInt(key));
        return state;
    }
}
