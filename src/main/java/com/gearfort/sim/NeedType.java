package com.gearfort.sim;

/** Core needs tracked by the pure-Java settlement model. */
public enum NeedType {
    HUNGER("饥饿"),
    REST("疲劳"),
    SOCIAL("社交"),
    SAFETY("安全");

    private final String label;

    NeedType(String label) {
        this.label = label;
    }

    public String label() {
        return label;
    }
}
