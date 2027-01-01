package com.gearfort.sim;

import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.EnumMap;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/** Immutable identity with mutable daily needs/mood owned by the simulation thread. */
public final class ResidentState {
    private final UUID id;
    private final String name;
    private int age;
    private final String occupation;
    private final EnumMap<NeedType, Integer> needs = new EnumMap<>(NeedType.class);
    private int mood;

    public ResidentState(UUID id, String name, int age, String occupation) {
        this.id = Objects.requireNonNull(id, "id");
        this.name = Objects.requireNonNull(name, "name");
        this.age = Math.max(0, Math.min(130, age));
        this.occupation = Objects.requireNonNull(occupation, "occupation");
        for (NeedType type : NeedType.values()) needs.put(type, 20);
        this.mood = 80;
    }

    public static ResidentState create(String name, int age, String occupation) {
        UUID id = UUID.nameUUIDFromBytes(
                ("gearfort:resident:" + name + ":" + occupation).getBytes(StandardCharsets.UTF_8));
        return new ResidentState(id, name, age, occupation);
    }

    public UUID id() {
        return id;
    }

    public String name() {
        return name;
    }

    public int age() {
        return age;
    }

    public String occupation() {
        return occupation;
    }

    public int mood() {
        return mood;
    }

    public void setMood(int mood) {
        this.mood = clamp(mood);
    }

    public Map<NeedType, Integer> needs() {
        return Collections.unmodifiableMap(needs);
    }

    public int need(NeedType type) {
        return needs.getOrDefault(type, 0);
    }

    public void setNeed(NeedType type, int value) {
        needs.put(type, clamp(value));
    }

    public void tickDay() {
        add(NeedType.HUNGER, 22);
        add(NeedType.REST, 18);
        add(NeedType.SOCIAL, 10);
        add(NeedType.SAFETY, 4);
        recomputeMood();
    }

    public boolean isHungry() {
        return need(NeedType.HUNGER) >= 70;
    }

    public void eat(int nutrition) {
        add(NeedType.HUNGER, -Math.max(0, nutrition));
        mood = Math.min(100, mood + 4);
    }

    public void rest(int recovery) {
        add(NeedType.REST, -Math.max(0, recovery));
        mood = Math.min(100, mood + 2);
    }

    public void socialize(int amount) {
        add(NeedType.SOCIAL, -Math.max(0, amount));
        mood = Math.min(100, mood + 1);
    }

    private void add(NeedType type, int delta) {
        needs.put(type, clamp(needs.get(type) + delta));
    }

    private void recomputeMood() {
        int total = 0;
        for (int value : needs.values()) total += value;
        mood = clamp(100 - total / (needs.size() * 2));
    }

    private static int clamp(int value) {
        return Math.max(0, Math.min(100, value));
    }

    public String summary() {
        return name + "(" + occupation + ", age=" + age + ", mood=" + mood
                + ", hunger=" + need(NeedType.HUNGER) + ")";
    }
}
