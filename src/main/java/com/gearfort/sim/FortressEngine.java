package com.gearfort.sim;

import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/**
 * V0 deterministic day engine. It is intentionally small: later slices replace the
 * placeholder job scheduler with needs-first work selection, reservations and hauling.
 */
public final class FortressEngine {
    private final FortressState state;

    public FortressEngine(FortressState state) {
        this.state = Objects.requireNonNull(state, "state");
    }

    public FortressState state() {
        return state;
    }

    public void advanceDays(int days) {
        int count = Math.max(0, days);
        for (int i = 0; i < count; i++) tickDay();
    }

    public void tickDay() {
        state.advanceDayCounter();
        for (ResidentState resident : state.residents()) {
            resident.tickDay();
            if (resident.isHungry() && state.takeStock("minecraft:bread", 1)) {
                resident.eat(60);
            } else if (resident.need(NeedType.REST) >= 85) {
                resident.rest(50);
            }
        }

        List<JobOrder> ordered = state.jobs().stream()
                .sorted(Comparator.comparingInt(JobOrder::priority).thenComparing(j -> j.id().toString()))
                .toList();
        Set<UUID> workersUsedToday = new HashSet<>();
        for (JobOrder job : ordered) {
            if (job.status() == JobOrder.Status.DONE || job.status() == JobOrder.Status.CANCELLED) continue;

            ResidentState worker = findWorker(job, workersUsedToday);
            if (worker == null) {
                if (job.worker() != null) release(job, true);
                job.setStatus(JobOrder.Status.BLOCKED);
                continue;
            }

            if (job.worker() == null) {
                if (!job.inputItem().isEmpty() && !job.inputReserved()) {
                    if (!state.takeStock(job.inputItem(), job.inputCount())) {
                        job.setStatus(JobOrder.Status.BLOCKED);
                        continue;
                    }
                    job.setInputReserved(true);
                }
                job.setWorker(worker.id());
                job.setStatus(JobOrder.Status.ASSIGNED);
            } else if (!job.inputItem().isEmpty() && !job.inputReserved()) {
                if (!state.takeStock(job.inputItem(), job.inputCount())) {
                    release(job, false);
                    job.setStatus(JobOrder.Status.BLOCKED);
                    continue;
                }
                job.setInputReserved(true);
            }
            workersUsedToday.add(worker.id());

            job.addWork(1);
            if (job.workDone() >= job.workRequired()) {
                if (!job.inputItem().isEmpty() && !job.inputReserved()) {
                    job.setStatus(JobOrder.Status.BLOCKED);
                    continue;
                }
                if (!job.outputItem().isEmpty()) state.addStock(job.outputItem(), job.outputCount());
                job.setInputReserved(false);
                job.setWorker(null);
                job.setStatus(JobOrder.Status.DONE);
            }
        }
        state.touch();
    }

    /** Cancel and refund an order's reserved inputs exactly once. */
    public boolean cancelJob(UUID jobId) {
        for (JobOrder job : state.jobs()) {
            if (!job.id().equals(jobId) || job.status() == JobOrder.Status.DONE
                    || job.status() == JobOrder.Status.CANCELLED) continue;
            release(job, true);
            job.setStatus(JobOrder.Status.CANCELLED);
            state.touch();
            return true;
        }
        return false;
    }

    private ResidentState findWorker(JobOrder job, Set<UUID> workersUsedToday) {
        if (job.worker() != null) {
            ResidentState existing = workerById(job.worker());
            if (eligible(existing, workersUsedToday)) return existing;
            return null;
        }
        return state.residents().stream()
                .filter(resident -> eligible(resident, workersUsedToday))
                .sorted(Comparator.comparingInt((ResidentState resident) -> matchesOccupation(job, resident) ? 0 : 1)
                        .thenComparing(resident -> resident.id().toString()))
                .findFirst().orElse(null);
    }

    private boolean eligible(ResidentState resident, Set<UUID> workersUsedToday) {
        return resident != null && !resident.isHungry() && resident.need(NeedType.REST) < 90
                && !workersUsedToday.contains(resident.id());
    }

    private static boolean matchesOccupation(JobOrder job, ResidentState resident) {
        return switch (job.kind()) {
            case "mine" -> resident.occupation().equals("矿工");
            case "craft" -> resident.occupation().equals("石匠");
            case "farm", "cook" -> resident.occupation().equals("农夫") || resident.occupation().equals("厨师");
            default -> false;
        };
    }

    private ResidentState workerById(UUID id) {
        if (id == null) return null;
        for (ResidentState resident : state.residents()) if (resident.id().equals(id)) return resident;
        return null;
    }

    private void release(JobOrder job, boolean refundInput) {
        if (refundInput && job.inputReserved() && !job.inputItem().isEmpty()) {
            state.addStock(job.inputItem(), job.inputCount());
            job.setInputReserved(false);
        }
        job.setWorker(null);
        if (job.status() != JobOrder.Status.CANCELLED && job.status() != JobOrder.Status.DONE) {
            job.setStatus(JobOrder.Status.OPEN);
        }
    }
}
