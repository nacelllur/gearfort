package com.gearfort.sim;

import java.util.Objects;
import java.util.UUID;

/** A deterministic work order owned by the colony simulation. */
public final class JobOrder {
    public enum Status {
        OPEN,
        ASSIGNED,
        IN_PROGRESS,
        DONE,
        BLOCKED,
        CANCELLED
    }

    private final UUID id;
    private final String kind;
    private final String label;
    private final int priority;
    private final int workRequired;
    private int workDone;
    private Status status;
    private UUID worker;
    private boolean inputReserved;
    private final String inputItem;
    private final int inputCount;
    private final String outputItem;
    private final int outputCount;

    public JobOrder(UUID id, String kind, String label, int priority, int workRequired,
                    int workDone, Status status, UUID worker,
                    boolean inputReserved, String inputItem, int inputCount, String outputItem, int outputCount) {
        this.id = Objects.requireNonNull(id, "id");
        this.kind = Objects.requireNonNull(kind, "kind");
        this.label = Objects.requireNonNull(label, "label");
        this.priority = priority;
        this.workRequired = Math.max(1, workRequired);
        this.workDone = Math.max(0, Math.min(this.workRequired, workDone));
        this.status = Objects.requireNonNull(status, "status");
        this.worker = worker;
        this.inputReserved = inputReserved;
        this.inputItem = inputItem == null ? "" : inputItem;
        this.inputCount = Math.max(0, inputCount);
        this.outputItem = outputItem == null ? "" : outputItem;
        this.outputCount = Math.max(0, outputCount);
    }

    public static JobOrder create(UUID id, String kind, String label, int priority, int workRequired,
                                  String inputItem, int inputCount, String outputItem, int outputCount) {
        return new JobOrder(id, kind, label, priority, workRequired, 0, Status.OPEN, null, false,
                inputItem, inputCount, outputItem, outputCount);
    }

    public UUID id() {
        return id;
    }

    public String kind() {
        return kind;
    }

    public String label() {
        return label;
    }

    public int priority() {
        return priority;
    }

    public int workRequired() {
        return workRequired;
    }

    public int workDone() {
        return workDone;
    }

    public float progress() {
        return (float) workDone / workRequired;
    }

    public Status status() {
        return status;
    }

    public void setStatus(Status status) {
        this.status = Objects.requireNonNull(status, "status");
    }

    public UUID worker() {
        return worker;
    }

    public void setWorker(UUID worker) {
        this.worker = worker;
    }

    public boolean inputReserved() {
        return inputReserved;
    }

    public void setInputReserved(boolean inputReserved) {
        this.inputReserved = inputReserved;
    }

    public String inputItem() {
        return inputItem;
    }

    public int inputCount() {
        return inputCount;
    }

    public String outputItem() {
        return outputItem;
    }

    public int outputCount() {
        return outputCount;
    }

    public void addWork(int work) {
        if (status == Status.DONE || status == Status.CANCELLED || work <= 0) return;
        if (status == Status.OPEN || status == Status.ASSIGNED) status = Status.IN_PROGRESS;
        workDone = Math.min(workRequired, workDone + work);
    }
}
