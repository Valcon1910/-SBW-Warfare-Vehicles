#version 150

// The sea from a submarine's outside camera (UnderseaView), drawn over the finished world: water
// swallows light with distance and depth (red first), sunlight comes down in shafts and plays over
// whatever is near the surface, the surface is a rippling mirror with a window of sky in it, and
// specks drift past. Wash is the sheet of water that runs off the lens as the camera breaks the surface.

uniform sampler2D Sampler0;     // the screen
uniform sampler2D Sampler1;     // its depth
uniform mat4 InvViewProj;       // clip space -> blocks from the camera
uniform vec3 CamPos;            // wrapped, for the patterns
uniform vec3 SunDir;            // towards the sun, as seen through the surface
uniform float Seconds;
uniform float Under;            // 1 camera in the water
uniform float Surface;          // water over the camera (blocks)
uniform float Day;              // 0 night, 1 noon
uniform float Reach;            // how far one can see (blocks)
uniform float Wash;             // 1 just broke the surface, 0 lens clear
uniform float Shafts;           // 0 leaves the light shafts out

in vec2 uv;

out vec4 fragColor;

float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

vec3 hash3(vec3 p) {
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.xxy + p.yxx) * p.zyx);
}

float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// thin bright web of light, 0..1
float caustics(vec2 p) {
    float t = Seconds * 0.5;
    vec2 q = p + 1.3 * vec2(noise(p * 0.7 + t * 0.4), noise(p * 0.7 + 9.0 - t * 0.35));
    float a = 1.0 - abs(2.0 * noise(q + vec2(t * 0.3, 0.0)) - 1.0);
    float b = 1.0 - abs(2.0 * noise(q * 1.37 + vec2(4.0, -t * 0.26)) - 1.0);
    return pow(a * b, 5.0) * 1.8;
}

// slope of the swell and ripples at a point of the surface
vec2 slope(vec2 p) {
    float t = Seconds;
    vec2 s = 0.10 * vec2(cos(p.x * 0.31 + p.y * 0.17 + t * 0.9), cos(p.y * 0.27 - p.x * 0.11 + t * 0.7));
    vec2 q = p * 0.55 + vec2(t * 0.35, -t * 0.22);
    float n = noise(q);
    s += 0.55 * vec2(noise(q + vec2(0.35, 0.0)) - n, noise(q + vec2(0.0, 0.35)) - n);
    return s;
}

void main() {
    vec2 at = uv;
    float run = 0.0;
    if (Wash > 0.0) {                                       // water running down the lens
        vec2 q = vec2(uv.x * 26.0, uv.y * 5.0 + Seconds * 1.6);
        float n = noise(q) * 0.65 + noise(q * 2.3 + 5.0) * 0.35;
        run = smoothstep(0.62 - 0.55 * Wash, 0.95 - 0.35 * Wash, n) * min(1.0, Wash * 1.6);
        at += vec2(n - 0.5, 0.9 * (noise(q + 3.0) - 0.5)) * 0.055 * run;
        at = clamp(at, vec2(0.001), vec2(0.999));
    }
    vec3 c = texture(Sampler0, at).rgb;

    if (Under > 0.5) {
        float z = texture(Sampler1, at).r;
        vec4 h = InvViewProj * vec4(at * 2.0 - 1.0, min(z, 0.99999) * 2.0 - 1.0, 1.0);
        vec3 pos = h.xyz / h.w;
        float dist = z >= 1.0 ? 1.0e4 : length(pos);
        vec3 dir = normalize(pos);
        float light = 0.45 + 0.55 * Day;          // moonlight, and eyes used to the dark

        // colour of the water itself: turquoise near the surface, near black far below; brighter looking up
        float down = exp(-Surface * 0.022);
        vec3 water = mix(vec3(0.016, 0.082, 0.145), vec3(0.075, 0.375, 0.450), down) * light + vec3(0.002, 0.010, 0.018);
        water *= mix(0.42, 1.45, smoothstep(-0.9, 0.9, dir.y));
        float sun = max(dot(dir, SunDir), 0.0);
        water += vec3(0.10, 0.30, 0.30) * pow(sun, 6.0) * Day * down;

        float toSurface = dir.y > 0.0005 ? Surface / dir.y : 1.0e6;
        vec3 face = normalize(cross(dFdx(pos), dFdy(pos)));
        // at a flat angle a few centimetres of height are many blocks of distance: go by the height there
        bool surface = dist > toSurface * 0.985 || dir.y > 0.0 && pos.y > Surface - 0.35 && (dist > 60.0 || abs(face.y) > 0.9);
        if (surface) {
            // the underside of the surface: sky inside Snell's window, the dark deep mirrored outside it
            dist = min(toSurface, 1.0e4);
            float calm = 1.0 / (1.0 + dist * 0.012);
            vec2 s = slope(CamPos.xz + dir.xz * dist) * calm;
            vec3 n = normalize(vec3(s.x, 1.0, s.y));
            float up = dot(dir, n);
            float window = smoothstep(0.60, 0.74, up);
            vec3 mirror = water * (0.75 + 1.6 * max(0.0, s.x + s.y));
            vec3 sky = mix(vec3(0.20, 0.55, 0.62), vec3(0.62, 0.90, 0.95), smoothstep(0.7, 1.0, up)) * light;
            c = mix(mirror, sky, window);
            c += vec3(1.0, 0.97, 0.85) * pow(max(dot(normalize(dir + vec3(s.x, 0.0, s.y) * 0.8), SunDir), 0.0), 90.0) * 1.6 * Day;
        } else if (z < 1.0) {
            // sunlight dancing over whatever faces up, and dimmer the deeper it lies
            float deep = max(0.0, Surface - pos.y);
            if (dot(face, dir) > 0.0) face = -face;
            float lit = smoothstep(0.1, 0.7, face.y) * exp(-deep * 0.075) * Day;
            if (lit > 0.004 && dist < 120.0) {
                vec2 q = CamPos.xz + pos.xz + SunDir.xz / max(SunDir.y, 0.4) * deep;
                c *= 1.0 + lit * (2.4 * caustics(q * 0.55) - 0.12);
            }
            c = c * mix(0.75, 1.35, exp(-deep * 0.028)) * (0.8 + 0.2 * Day) + water * 0.30 * max(face.y, 0.0);
        }

        // what is left of it after the way to the camera (4% of the green at Reach)
        vec3 through = exp(-dist / Reach * vec3(3.6, 2.5, 2.3));
        c = c * through + water * (1.0 - through);

        // light shafts: a pattern on the surface carried down along the sunlight
        if (Shafts > 0.5 && Day * down > 0.02) {
            float span = min(dist, 60.0), stride = span / 9.0, glow = 0.0;
            float s = stride * hash(gl_FragCoord.xy);
            for (int i = 0; i < 9; i++, s += stride) {
                vec3 q = dir * s;
                float deep = max(0.0, Surface - q.y);
                vec2 p = CamPos.xz + q.xz + SunDir.xz / max(SunDir.y, 0.4) * deep;
                float beam = noise(p * 0.16 + vec2(Seconds * 0.05, 0.0)) * noise(p * 0.43 - vec2(0.0, Seconds * 0.09));
                glow += smoothstep(0.26, 0.62, beam) * exp(-deep * 0.045 - s * 0.022);
            }
            float beams = glow * stride * 0.020;
            c += vec3(0.30, 0.62, 0.60) * beams / (1.0 + 1.6 * beams) * Day * (0.45 + 0.55 * pow(sun, 2.0));
        }

        // drifting specks, on shells around the camera
        float specks = 0.0;
        for (int i = 0; i < 4; i++) {
            float r = 1.6 * pow(1.75, float(i));
            if (r > dist) break;
            float size = 0.55 * pow(1.45, float(i));
            vec3 p = (CamPos + dir * r + vec3(0.06, 0.10, 0.04) * Seconds) / size;
            vec3 k = floor(p), o = hash3(k);
            float d = length(p - k - 0.2 - 0.6 * o);
            float dot_ = (0.010 + 0.014 * o.x) * (1.0 + 0.25 * float(i));
            specks += smoothstep(dot_, dot_ * 0.35, d) * (0.35 + 0.65 * o.y) * step(0.45, o.z);
        }
        c += (water * 1.6 + 0.05) * min(specks, 1.0) * 0.55;

        // the lens: a little darker towards the corners; grain so the dark blues don't band
        vec2 v = uv - 0.5;
        c *= 1.0 - 0.75 * dot(v, v);
        c += (hash(gl_FragCoord.xy + fract(Seconds) * 91.0) - 0.5) / 170.0;
    }
    c += vec3(0.16, 0.21, 0.23) * run * (0.35 + 0.65 * Wash) * (0.25 + 0.75 * Day);
    fragColor = vec4(c, 1.0);
}
