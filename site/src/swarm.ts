// Two swarms in one sky, like starlings at dusk. Each is a folding sheet of points that follows its own path. Where the
// two meet they part around each other, and never become one. The graphics card places every point from the time alone.
const VERTEX = `
precision highp float;
attribute vec4 seed;   // along the swarm, across it, through it, and a number of its own
attribute float team;
uniform float time, reach, grain;
uniform vec3 mouse;    // where it is, and how much it matters
varying vec4 color;

vec3 path(float t, float team) {
  float a = t * 0.34 + team * 3.1416;
  return vec3(
    reach * (1.02 * sin(a) + 0.24 * sin(2.3 * a + 1.0)),
    0.30 * sin(1.63 * a + 0.6) + 0.13 * cos(3.1 * a + team),
    0.62 * cos(a) + 0.14 * sin(1.9 * a));
}

vec3 wind(vec3 p, float t) {
  return vec3(
    sin(p.y * 4.1 + t * 0.61) + 0.5 * sin(p.z * 8.3 - t * 0.83),
    sin(p.z * 3.7 - t * 0.47 + p.x * 2.2) + 0.5 * sin(p.x * 7.1 + t * 0.71),
    sin(p.x * 3.3 + t * 0.53) + 0.5 * sin(p.y * 7.7 - t * 0.67));
}

void main() {
  float s = seed.x;
  float stretch = 3.1;
  float t = time - s * stretch;
  vec3 middle = path(t, team);
  vec3 ahead = normalize(path(t + 0.05, team) - path(t - 0.05, team));
  vec3 side = normalize(cross(ahead, vec3(0.0, 1.0, 0.25)));
  vec3 up = cross(side, ahead);

  // a sheet, widest before the middle, that turns along its length
  float wide = 0.46 * pow(max(sin(3.1416 * pow(s, 0.8)), 0.0), 0.8) + 0.015;
  float turn = s * 3.4 + time * 0.31 + team * 1.7;
  vec3 a = side * cos(turn) + up * sin(turn);
  vec3 b = up * cos(turn) - side * sin(turn);
  float bend = 0.55 * seed.y * seed.y;
  vec3 p = middle + a * seed.y * wide + b * (seed.z * 0.2 + bend) * wide;
  p += 0.075 * wind(p, time + team * 9.0);
  p += 0.012 * vec3(sin(time * 1.7 + seed.w * 50.0), cos(time * 1.3 + seed.w * 80.0), 0.0);

  // make room for the other swarm
  vec3 gap = p - path(time - 0.45 * stretch, 1.0 - team);
  p += normalize(gap + 0.001) * 0.26 * exp(-dot(gap, gap) * 5.0);

  float near = 2.7 / (2.7 - p.z);
  vec2 spot = vec2(p.x / reach / 1.62, p.y * 1.15) * near * 0.98;
  vec2 away = (spot - mouse.xy) * vec2(reach * 1.9, 1.0);
  spot += normalize(away + 0.0001) * 0.3 * mouse.z * exp(-dot(away, away) * 9.0) / vec2(reach * 1.9, 1.0);

  // bend back softly before the edge
  spot /= pow(1.0 + pow(abs(spot), vec2(5.0)), vec2(0.2)) * 1.05;

  // a wave of turning birds runs through the swarm
  float wave = 0.5 + 0.5 * sin(s * 17.0 - time * 1.9 + seed.y * 2.6);
  float light = smoothstep(-0.95, 0.95, p.z);
  gl_Position = vec4(spot, 0.0, 1.0);
  gl_PointSize = grain * (0.62 + 0.75 * seed.w * seed.w + 0.35 * wave) * near * mix(near, 1.0, team);
  vec3 tone = team < 0.5
    ? mix(vec3(0.99, 0.80, 0.25), mix(vec3(0.93, 0.56, 0.0), vec3(0.97, 0.72, 0.05), wave), light)
    : mix(vec3(0.24, 0.24, 0.28), vec3(0.06, 0.06, 0.09), light);
  color = vec4(tone, mix(0.3 + 0.4 * team, 0.92, light) * (0.6 + 0.4 * wave));
}`;

const FRAGMENT = `
precision mediump float;
varying vec4 color;
void main() {
  float edge = length(gl_PointCoord - 0.5);
  float a = color.a * (1.0 - smoothstep(0.32, 0.5, edge));
  gl_FragColor = vec4(color.rgb * a, a);
}`;

/** points spread over the sheet: even along it, denser in its middle. the same ones on every visit */
function points(count: number) {
  let state = 7;
  const random = () => {
    state = (state * 48271) % 2147483647;
    return state / 2147483647;
  };
  const bell = () => (random() + random() + random()) / 1.5 - 1;
  const out = new Float32Array(count * 5);
  for (let i = 0; i < count; i++) out.set([random() ** 1.1, bell() * 1.25, bell(), random(), i % 2], i * 5);
  return out;
}

export function swarm(canvas: HTMLCanvasElement, calm: boolean) {
  const gl = canvas.getContext("webgl", { alpha: true, antialias: false, premultipliedAlpha: true });
  const program = gl?.createProgram();
  if (!gl || !program) return;
  for (const [kind, source] of [
    [gl.VERTEX_SHADER, VERTEX],
    [gl.FRAGMENT_SHADER, FRAGMENT],
  ] as const) {
    const shader = gl.createShader(kind);
    if (!shader) return;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    console.error(gl.getProgramInfoLog(program));
    return;
  }
  gl.useProgram(program);
  const small = canvas.clientWidth < 560;
  const count = small ? 13000 : 28000;
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, points(count), gl.STATIC_DRAW);
  for (const [name, size, from] of [
    ["seed", 4, 0],
    ["team", 1, 16],
  ] as const) {
    const at = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(at);
    gl.vertexAttribPointer(at, size, gl.FLOAT, false, 20, from);
  }
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  const place = (name: string) => gl.getUniformLocation(program, name);
  const at = { time: place("time"), reach: place("reach"), grain: place("grain"), mouse: place("mouse") };

  let time = 21; // a good moment to start, and the picture for people who ask for less motion
  const mouse = { x: 0, y: 0, now: 0, goal: 0 };
  const draw = () => {
    gl.uniform1f(at.time, time);
    gl.uniform3f(at.mouse, mouse.x, mouse.y, mouse.now);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.POINTS, 0, count);
  };
  new ResizeObserver(() => {
    const scale = Math.min(2, devicePixelRatio);
    canvas.width = Math.round(canvas.clientWidth * scale);
    canvas.height = Math.round(canvas.clientHeight * scale);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform1f(at.reach, Math.max(0.55, canvas.width / canvas.height / 1.9));
    gl.uniform1f(at.grain, 1.75 * scale);
    draw();
  }).observe(canvas);
  if (calm) return;

  canvas.addEventListener("pointermove", (e) => {
    mouse.x = (2 * e.offsetX) / canvas.clientWidth - 1;
    mouse.y = 1 - (2 * e.offsetY) / canvas.clientHeight;
    mouse.goal = 1;
  });
  canvas.addEventListener("pointerleave", () => {
    mouse.goal = 0;
  });
  let last = 0;
  let frame = 0;
  const fly = (now: number) => {
    time += Math.min(0.05, (now - last) / 1000);
    last = now;
    mouse.now += (mouse.goal - mouse.now) * 0.07;
    draw();
    frame = requestAnimationFrame(fly);
  };
  new IntersectionObserver(([seen]) => {
    cancelAnimationFrame(frame);
    if (!seen?.isIntersecting) return;
    last = performance.now();
    frame = requestAnimationFrame(fly);
  }).observe(canvas);
}
