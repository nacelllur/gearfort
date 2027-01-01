package com.gearfort.sim;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.NavigableMap;
import java.util.Objects;
import java.util.TreeMap;
import java.util.UUID;

/** Pure-Java root state for one Gearfort settlement. No Minecraft types may appear here. */
public final class FortressState {
    private String name;
    private int day;
    private long revision;
    private ProgressionStage progressionStage = ProgressionStage.STEAM;
    private final List<ResidentState> residents = new ArrayList<>();
    private final List<JobOrder> jobs = new ArrayList<>();
    private final TreeMap<String, Integer> stock = new TreeMap<>();

    public FortressState(String name) {
        this.name = name == null || name.isBlank() ? "Gearfort" : name;
    }

    public static FortressState empty(String name) {
        return new FortressState(name);
    }

    public static FortressState demo(String name, int population) {
        FortressState state = new FortressState(name);
        int count = Math.max(1, Math.min(64, population));
        String[] occupations = {"矿工", "石匠", "农夫", "学者", "搬运工", "厨师"};
        for (int i = 0; i < count; i++) {
            String occupation = occupations[i % occupations.length];
            String residentName = "居民 " + (i + 1);
            UUID id = UUID.nameUUIDFromBytes(
                    ("gearfort:resident:" + residentName + ":" + occupation).getBytes(StandardCharsets.UTF_8));
            state.addResident(new ResidentState(id, residentName, 18 + (i * 7) % 40, occupation));
        }
        state.putStock("minecraft:bread", 24);
        state.putStock("minecraft:cobblestone", 32);
        state.putStock("gtceu:iron_ingot", 8);
        state.addJob(JobOrder.create(jobId(state, "mine-stone"), "mine", "开采圆石", 2, 3,
                "", 0, "minecraft:cobblestone", 8));
        state.addJob(JobOrder.create(jobId(state, "craft-pickaxe"), "craft", "制作石镐", 1, 2,
                "minecraft:cobblestone", 2, "minecraft:stone_pickaxe", 1));
        state.addJob(JobOrder.create(jobId(state, "bake-bread"), "farm", "烘焙面包", 2, 2,
                "", 0, "minecraft:bread", 4));
        return state;
    }

    private static UUID jobId(FortressState state, String key) {
        return UUID.nameUUIDFromBytes(
                ("gearfort:job:" + state.name + ":" + key).getBytes(StandardCharsets.UTF_8));
    }

    public String name() {
        return name;
    }

    public void setName(String name) {
        if (name != null && !name.isBlank()) this.name = name;
    }

    public int day() {
        return day;
    }

    public void setDay(int day) {
        this.day = Math.max(0, day);
    }

    public long revision() {
        return revision;
    }

    public ProgressionStage progressionStage() {
        return progressionStage;
    }

    public void setProgressionStage(ProgressionStage progressionStage) {
        this.progressionStage = Objects.requireNonNull(progressionStage, "progressionStage");
    }

    public void setRevision(long revision) {
        this.revision = Math.max(0, revision);
    }

    public void touch() {
        revision++;
    }

    public void advanceDayCounter() {
        day = Math.incrementExact(day);
    }

    public List<ResidentState> residents() {
        return Collections.unmodifiableList(residents);
    }

    public void addResident(ResidentState resident) {
        residents.add(Objects.requireNonNull(resident, "resident"));
    }

    public List<JobOrder> jobs() {
        return Collections.unmodifiableList(jobs);
    }

    public void addJob(JobOrder job) {
        jobs.add(Objects.requireNonNull(job, "job"));
    }

    public Map<String, Integer> stock() {
        return Collections.unmodifiableMap(stock);
    }

    public void putStock(String itemId, int count) {
        if (itemId == null || itemId.isBlank()) return;
        if (count <= 0) stock.remove(itemId);
        else stock.put(itemId, count);
    }

    public void addStock(String itemId, int delta) {
        if (itemId == null || itemId.isBlank()) return;
        stock.put(itemId, Math.max(0, stock.getOrDefault(itemId, 0) + delta));
        if (stock.get(itemId) == 0) stock.remove(itemId);
    }

    public int countStock(String itemId) {
        return stock.getOrDefault(itemId, 0);
    }

    public boolean takeStock(String itemId, int amount) {
        if (amount <= 0) return true;
        int current = countStock(itemId);
        if (current < amount) return false;
        addStock(itemId, -amount);
        return true;
    }

    public int activeJobs() {
        int count = 0;
        for (JobOrder job : jobs) {
            if (job.status() != JobOrder.Status.DONE && job.status() != JobOrder.Status.CANCELLED) count++;
        }
        return count;
    }

    public int doneJobs() {
        int count = 0;
        for (JobOrder job : jobs) {
            if (job.status() == JobOrder.Status.DONE) count++;
        }
        return count;
    }

    public String summary() {
        return "name=" + name + " day=" + day + " stage=" + progressionStage
                + " revision=" + revision
                + " residents=" + residents.size() + " jobs=" + doneJobs() + "/" + jobs.size()
                + " stock=" + stock;
    }
}
