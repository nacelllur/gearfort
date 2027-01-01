package com.gearfort.sim;

/** Headless regression for the pure-Java V0 simulation model. */
public final class GearFortSimSmokeTest {
    private GearFortSimSmokeTest() {
    }

    public static void main(String[] args) {
        FortressState a = FortressState.demo("Gearfort", 8);
        FortressState b = FortressState.demo("Gearfort", 8);
        check(a.residents().size() == 8, "demo population");
        check(a.jobs().size() == 3, "demo jobs");
        check(a.day() == 0 && a.revision() == 0, "initial clock");

        FortressEngine engineA = new FortressEngine(a);
        FortressEngine engineB = new FortressEngine(b);
        engineA.advanceDays(1);
        engineB.advanceDays(1);
        check(a.countStock("minecraft:cobblestone") == 30, "craft inputs reserved once");
        check(a.jobs().stream().map(JobOrder::worker).filter(java.util.Objects::nonNull).distinct().count() == 3,
                "one resident per active job in a day");
        engineA.advanceDays(2);
        engineB.advanceDays(2);

        check(a.day() == 3 && a.revision() == 3, "day/revision counter");
        check(a.summary().equals(b.summary()), "deterministic replay");
        check(a.doneJobs() == 3, "demo jobs complete in three days");
        check(a.countStock("minecraft:stone_pickaxe") == 1, "craft output stock");
        check(a.countStock("minecraft:cobblestone") == 38, "input/output stock arithmetic");
        check(a.countStock("minecraft:bread") > 0, "food stock non-negative");
        FortressState cancelState = FortressState.demo("Gearfort-Cancel", 8);
        FortressEngine cancelEngine = new FortressEngine(cancelState);
        JobOrder craft = cancelState.jobs().stream().filter(job -> job.kind().equals("craft")).findFirst().orElseThrow();
        cancelEngine.advanceDays(1);
        check(cancelState.countStock("minecraft:cobblestone") == 30, "cancel fixture reserves two cobblestone");
        check(cancelEngine.cancelJob(craft.id()), "first cancel accepted");
        check(!cancelEngine.cancelJob(craft.id()), "second cancel is idempotently rejected");
        check(cancelState.countStock("minecraft:cobblestone") == 32, "cancel refunds reservation once");
        check(craft.status() == JobOrder.Status.CANCELLED, "cancel status persists");
        for (ResidentState resident : a.residents()) {
            check(resident.mood() >= 0 && resident.mood() <= 100, "mood bounds");
            for (NeedType type : NeedType.values()) {
                int value = resident.need(type);
                check(value >= 0 && value <= 100, "need bounds " + type);
            }
        }
        System.out.println("GearFort simulation smoke PASS; " + a.summary());
    }

    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}
