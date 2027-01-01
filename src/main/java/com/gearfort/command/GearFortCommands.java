package com.gearfort.command;

import com.gearfort.data.FortressSavedData;
import com.gearfort.gt.GtmBridge;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraftforge.event.RegisterCommandsEvent;

/** Developer commands for the V0 settlement shell and GTM bridge status. */
public final class GearFortCommands {
    private GearFortCommands() {
    }

    public static void register(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("gearfort")
                .then(Commands.literal("status").executes(ctx -> status(ctx.getSource())))
                .then(Commands.literal("advance")
                        .requires(source -> source.hasPermission(2))
                        .executes(ctx -> advance(ctx.getSource(), 1))
                        .then(Commands.argument("days", IntegerArgumentType.integer(1, 365))
                                .executes(ctx -> advance(ctx.getSource(),
                                        IntegerArgumentType.getInteger(ctx, "days")))))
                .then(Commands.literal("reset").requires(source -> source.hasPermission(2))
                        .executes(ctx -> reset(ctx.getSource(), 8))
                        .then(Commands.argument("population", IntegerArgumentType.integer(1, 64))
                                .executes(ctx -> reset(ctx.getSource(),
                                        IntegerArgumentType.getInteger(ctx, "population")))))
                .then(Commands.literal("gt").executes(ctx -> gt(ctx.getSource()))));
    }

    private static int status(CommandSourceStack source) {
        FortressSavedData data = FortressSavedData.get(source.getLevel());
        source.sendSuccess(() -> Component.literal("[Gearfort] " + data.describe()), false);
        return 1;
    }

    private static int advance(CommandSourceStack source, int days) {
        FortressSavedData data = FortressSavedData.get(source.getLevel());
        if (!data.advanceDays(days)) {
            source.sendFailure(Component.literal("[Gearfort] 存档状态已隔离；请检查日志后由 OP 显式执行 /gearfort reset 恢复"));
            return 0;
        }
        source.sendSuccess(() -> Component.literal("[Gearfort] 推进 " + days + " 天后：" + data.describe()), false);
        return 1;
    }

    private static int reset(CommandSourceStack source, int population) {
        FortressSavedData data = FortressSavedData.get(source.getLevel());
        data.resetDemo(population);
        source.sendSuccess(() -> Component.literal("[Gearfort] 已重置演示据点：" + data.describe()), false);
        return 1;
    }

    private static int gt(CommandSourceStack source) {
        source.sendSuccess(() -> Component.literal("[Gearfort] " + GtmBridge.status()), false);
        return 1;
    }
}
