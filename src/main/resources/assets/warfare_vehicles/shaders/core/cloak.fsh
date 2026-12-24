#version 150

// A cloaked vehicle (CloakRenderer): the screen behind it, bent and blurred, strongest up close and
// at the edges of the shape; its hull shows through while the cloak fades or glitches.

uniform sampler2D Sampler0;     // the vehicle's texture
uniform sampler2D Sampler1;     // the screen before the vehicle was drawn
uniform vec2 ScreenSize;
uniform float GameTime;
uniform float Fade;             // 0 hull, 1 cloaked
uniform float Glitch;           // 0 sound, 1 failing badly
uniform float Hint;             // least strength of the shimmer (the crew's own vehicle)
uniform vec2 HintRange;         // the shimmer starts to fade / is gone (blocks)

in vec3 viewPos;
in vec3 viewNormal;
in vec4 shade;
in vec2 texCoord;

out vec4 fragColor;

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void main() {
    float seconds = GameTime * 1200.0;
    vec2 uv = gl_FragCoord.xy / ScreenSize;
    vec3 n = normalize(viewNormal);
    float rim = 1.0 - abs(dot(n, normalize(viewPos)));
    float hint = max(Hint, 1.0 - smoothstep(HintRange.x, HintRange.y, length(viewPos)));

    // glitch: bands across the screen, new ones 14 times a second
    float beat = floor(seconds * 14.0);
    float band = hash(vec2(floor(gl_FragCoord.y / (4.0 + 14.0 * hash(vec2(beat, 3.0)))), beat));
    bool torn = band < Glitch * 0.6;
    float shift = torn ? (hash(vec2(band, beat)) - 0.5) * 0.06 * Glitch : 0.0;

    // where the hull shows: it dissolves block by block
    float grain = 0.75 * hash(floor(texCoord * 256.0)) + 0.25 * hash(floor(texCoord * 48.0) + 7.0);
    vec4 hull = texture(Sampler0, texCoord);
    bool seen = hull.a > 0.5 && (grain >= Fade || torn && band < Glitch * 0.35);
    if (seen) {
        vec3 c = hull.rgb * shade.rgb;
        if (Fade > 0.0) c += vec3(0.25, 0.65, 0.85) * (1.0 - smoothstep(0.0, 0.10, grain - Fade)) * step(Fade, grain);
        if (torn) c = mix(c, vec3(0.45, 0.85, 1.0), 0.25 + 0.25 * hash(vec2(beat, band)));
        fragColor = vec4(c, 1.0);
        return;
    }
    hint = max(hint, Glitch);
    if (hint < 0.004) discard;

    // bend by the surface, plus a slow ripple like hot air
    vec2 bend = n.xy * (0.010 + 0.022 * rim)
            + 0.0022 * vec2(sin(uv.y * 90.0 + seconds * 3.1), cos(uv.x * 70.0 - seconds * 2.3));
    vec2 at = uv + bend * hint + vec2(shift, 0.0);
    float r = 0.0035 * hint;
    vec3 c = texture(Sampler1, at).rgb * 2.0;
    for (int i = 0; i < 8; i++) {
        float a = 0.785398 * float(i);
        c += texture(Sampler1, at + r * vec2(cos(a) * ScreenSize.y / ScreenSize.x, sin(a))).rgb;
    }
    c *= 0.1;
    c += hint * vec3(0.035, 0.05, 0.06) * rim * rim;
    if (torn) c = vec3(texture(Sampler1, at + vec2(0.012, 0.0) * Glitch).r, c.g, texture(Sampler1, at - vec2(0.012, 0.0) * Glitch).b);
    fragColor = vec4(c, 1.0);
}
