package com.warfarevehicles.client.cloak;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;

/** Asks Iris / Oculus, if installed, about its shader pack (through its public API, by reflection). */
public final class ShaderPacks {

    private static final MethodHandle SHADOW_PASS = find("isRenderingShadowPass"), IN_USE = find("isShaderPackInUse");

    private ShaderPacks() {
    }

    private static MethodHandle find(String method) {
        try {
            Class<?> api = Class.forName("net.irisshaders.iris.api.v0.IrisApi");
            Object instance = api.getMethod("getInstance").invoke(null);
            return MethodHandles.publicLookup().findVirtual(api, method, MethodType.methodType(boolean.class))
                    .bindTo(instance);
        } catch (ReflectiveOperationException | LinkageError e) {
            return null;
        }
    }

    private static boolean ask(MethodHandle question) {
        if (question == null) return false;
        try {
            return (boolean) question.invoke();
        } catch (Throwable t) {
            return false;
        }
    }

    /** It is drawing its shadow map. */
    static boolean shadowPass() {
        return ask(SHADOW_PASS);
    }

    /** A shader pack is on, and draws the world its own way. */
    public static boolean inUse() {
        return ask(IN_USE);
    }
}
