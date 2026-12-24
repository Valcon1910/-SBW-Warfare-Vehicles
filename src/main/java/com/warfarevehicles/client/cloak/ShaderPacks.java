package com.warfarevehicles.client.cloak;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;

/** Asks Iris / Oculus, if installed, whether it is drawing its shadow map (through its public API, by reflection). */
final class ShaderPacks {

    private static final MethodHandle SHADOW_PASS = find();

    private ShaderPacks() {
    }

    private static MethodHandle find() {
        try {
            Class<?> api = Class.forName("net.irisshaders.iris.api.v0.IrisApi");
            Object instance = api.getMethod("getInstance").invoke(null);
            return MethodHandles.publicLookup().findVirtual(api, "isRenderingShadowPass", MethodType.methodType(boolean.class))
                    .bindTo(instance);
        } catch (ReflectiveOperationException | LinkageError e) {
            return null;
        }
    }

    static boolean shadowPass() {
        if (SHADOW_PASS == null) return false;
        try {
            return (boolean) SHADOW_PASS.invoke();
        } catch (Throwable t) {
            return false;
        }
    }
}
