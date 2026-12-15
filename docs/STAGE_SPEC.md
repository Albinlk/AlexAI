# 3D Stage & W Kit Specification

## 1. Overview & Sandboxed Stage Container

The 3D Workshop Stage (`viewer/stage.html`) is an isolated, sandboxed WebGL application hosted within an `<iframe>` on the main page (`viewer/index.html`).

```html
<!-- Inside viewer/index.html -->
<iframe 
  id="workshop-stage" 
  src="stage.html" 
  sandbox="allow-scripts"
  style="position: fixed; inset: 0; width: 100vw; height: 100vh; border: none; z-index: 100; pointer-events: all;">
</iframe>
```

### Security & Header Rules
- **Iframe Attributes**: `sandbox="allow-scripts"`. Omitting `allow-same-origin` ensures the iframe gets an opaque unique origin `null`, preventing access to `localStorage`, cookies, parent DOM, or same-origin network requests.
- **Content-Security-Policy (CSP)**:
  ```http
  Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' https://unpkg.com https://cdnjs.cloudflare.com; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'none';
  ```
- **Origin Isolation**: Any attempt to call `fetch('/config.json')` from inside `stage.html` throws a network security violation.

---

## 2. Rendering Pipeline & Three.js Environment

### 2.1 Pinned Engine Versions
- **Three.js**: `v0.186.0` (Pinned from CDN: `https://unpkg.com/three@0.186.0/build/three.module.js`)
- **Addons**:
  - `OrbitControls`
  - `EffectComposer`
  - `RenderPass`
  - `ShaderPass`
  - `UnrealBloomPass`
  - `OutputPass`
  - `GTAOPass` or `SSAOPass`
  - `STLExporter`

### 2.2 Studio Lighting & Environment Map
1. **Background Backdrop**:
   - Radial vignette gradient shader or sphere hemisphere: deep graphite (`#0b0c10`) transitioning to subtle illumination (`#1f242d`) directly behind the model center.
2. **Environment Reflections**:
   - Synthetic softboxes rendered to a secondary scene:
     - Main top softbox: rectangle light/emissive plane (`intensity: 2.5`, warm white `#fdfbf7`).
     - Fill strip softbox: narrow vertical plane on the right (`intensity: 1.2`, neutral `#ffffff`).
     - Rim softbox: cool blue strip behind/left (`intensity: 3.0`, cool tint `#d8ecf8`).
   - Baked into an equirectangular/cube texture via `THREE.PMREMGenerator(renderer).fromScene(softboxScene).texture`.
   - Assigned to `scene.environment`.
3. **Studio Lights**:
   - One primary Key Light: `THREE.DirectionalLight` (`castShadow: true`, `shadow.mapSize.set(2048, 2048)`, soft PCF bias).
   - One Rim Light: High behind the subject for edge separation.
4. **Reflective Ground Plane**:
   - Mesh positioned at `y = 0` (or lowered dynamically when exploding).
   - Dark glossy material (`MeshStandardMaterial` or custom reflector) that subtly reflects the model above and smoothly fades to black towards the horizon.
5. **Tone Mapping**:
   - `renderer.toneMapping = THREE.NeutralToneMapping;`
   - `renderer.toneMappingExposure = 1.0;`

### 2.3 The Guard Pass Shader
Generated procedural geometry often produces degenerate triangles, divide-by-zero operations, or zero-length normal vectors that create `NaN` or `+Infinity` RGB values. In post-processing, `UnrealBloomPass` spreads `NaN` across downsampled ping-pong blur targets, turning the entire screen pure black.

The **Guard Pass** runs immediately after `RenderPass` and before `UnrealBloomPass`:

```glsl
// GuardPassFragmentShader.glsl
uniform sampler2D tDiffuse;
varying vec2 vUv;

void main() {
    vec4 col = texture2D(tDiffuse, vUv);
    
    // Test for NaN or Infinity
    if (isnan(col.r) || isnan(col.g) || isnan(col.b) || isinf(col.r) || isinf(col.g) || isinf(col.b)) {
        gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0);
        return;
    }
    
    // Clamp extreme highlights to prevent blowout corruption
    col.rgb = clamp(col.rgb, vec3(0.0), vec3(8.0));
    gl_FragColor = col;
}
```

---

## 3. The `W` Kit API Specification

Inside `stage.html`, an instance of the `W` object is exposed globally to dynamically executed part functions.

### 3.1 Scene Assembly & Object Registration
- `W.add(object3D, options)`
  - Registers a component under the currently active part name.
  - **Parameters**:
    - `object3D`: A `THREE.Object3D`, `THREE.Mesh`, or `THREE.Group`.
    - `options.explode`: Vector `[x, y, z]` representing the direction and distance (in stage units) this piece moves when the model is pulled apart.
    - `options.label`: Human-readable label (e.g. `"Balance Wheel"`, `"Rotor"`, `"Living Room"`).
- `W.scale(radius)`: Declares the expected overall radius of the model in world units to normalize initial camera zoom.
- `W.frame(center, radius)`: Programmatically centers the orbit controls target on `center` (`THREE.Vector3` or `[x,y,z]`) and positions camera at an optimal distance.
- `W.onTick(fn)`: Registers an animation loop callback:
  ```javascript
  W.onTick((delta, elapsed) => {
    gearMesh.rotation.y += delta * 1.5;
  });
  ```

### 3.2 Material Presets
AI models generating raw Three.js code frequently stumble on realistic PBR material setup. The `W` kit provides rock-solid physical materials preconfigured for studio lighting:

- `W.metal(kind)`: Returns a high-detail `THREE.MeshStandardMaterial`:
  - `"steel"` / `"brushed-steel"`: `color: 0xcccccc`, `metalness: 0.95`, `roughness: 0.25`.
  - `"brass"` / `"gold"`: `color: 0xe6b450`, `metalness: 0.90`, `roughness: 0.30`.
  - `"rose-gold"`: `color: 0xdf8f79`, `metalness: 0.88`, `roughness: 0.28`.
  - `"titanium"`: `color: 0x8a8a8a`, `metalness: 0.85`, `roughness: 0.40`.
  - `"chrome"`: `color: 0xffffff`, `metalness: 1.00`, `roughness: 0.05`.
  - `"ruby"` (for watch jewels): `color: 0xb30938`, `metalness: 0.1`, `roughness: 0.1`, `transmission: 0.85`.
- `W.glass(options)`:
  - `THREE.MeshPhysicalMaterial` with `transmission: 0.92`, `opacity: 1`, `transparent: true`, `roughness: 0.08`, `ior: 1.52`.
- `W.plastic(colorHex, roughness = 0.4)`:
  - Smooth or matte molded plastic with soft subsurface sheen.
- `W.wood(kind = "walnut")`:
  - PBR wood tone with directional micro-roughness.
- ⚠️ **Anisotropy Rule**: Never enable `roughnessMap` or material anisotropy without full UV unwrapping; non-unwrapped procedural geometry produces corrupted pixels and shader crashes.

### 3.3 Text & Lettering
- `W.text(textString, { size = 0.1, height = 0.02, color = 0xcccccc })`:
  - Returns a `THREE.Mesh` generated via `THREE.FontLoader` and `THREE.TextGeometry`.
  - Automatically records the text into an internal catalog: `W.registeredText.add(textString)`.
  - This catalog is queried by Prompt 14 when dispatching to the image diffusion model to prevent hallucinated engravings.

### 3.4 The Architect Kit (Prompt 12)
- `W.floorplan({ rooms, doors, windows, open })`:
  - `rooms`: Array of `{ name, x0, z0, x1, z1, floor: 'planks' | 'tile' | 'carpet' | 'deck' }` (coordinates in metres).
  - Automatically extrudes exterior walls (0.25m thick) and interior walls (0.12m thick). Shared walls are deduplicated.
  - Generates door openings (with swings) and window cutouts with glass frames.
  - Adds a room label on the floor with dimensions (`"Primary Bedroom (4.2m x 3.8m)"`).
  - `open`: Array of room name pairs with no partition wall.
- `W.furniture(kind, options)`:
  - Generates scaled parametric furniture meshes: `"sofa"`, `"bed"`, `"dining-table"`, `"desk"`, `"kitchen-run"`, `"island"`, `"fridge"`, `"wardrobe"`, `"bath"`, `"shower"`, `"toilet"`, `"basin"`, `"rug"`, `"plant"`.
- `W.roof(bounds, { kind: 'flat' | 'hip' | 'gable' })`:
  - Creates a roof structure. By default, displayed in semi-transparent blueprint glow (`see-through light`).

### 3.5 Hologram Material (Prompt 11)
When streaming builds from 2D images, parts initially render with an additive holographic material:
- `MeshBasicMaterial` with `color: 0x00f0ff`, `wireframe: false`, `transparent: true`, `opacity: 0.45`, `blending: THREE.AdditiveBlending`.
- Combined with a scanning laser line moving along the floor plane.
- Once the final part's `//@end` arrives, all parts smoothly cross-fade to their authentic PBR materials.

### 3.6 Beauty Pass Snapshot
- `W.beauty({ asis = false })`:
  - Captures a high-resolution render (1536 x 1024) for image generation models.
  - If `asis: false` (Architect mode, Prompt 13):
    - Temporarily hides the roof and labels.
    - Moves camera to an elevated 58-degree isometric view framing the entire footprint in the center 16:9 band.
    - Renders the frame to an offscreen buffer.
    - Restores previous user camera position, roof state, and labels.
  - If `asis: true` (Product Photo mode, Prompt 14):
    - Retains current user camera angle, zoom, and exploded state.
    - Renders clean canvas (without UI overlays or HUD text) to high-res PNG blob.
  - Returns: `Promise<Blob>`.

---

## 4. Part Execution Protocol

Parts arrive via postMessage from `index.html`:

```javascript
window.addEventListener('message', async (event) => {
  const { type, name, code } = event.data;
  
  if (type === 'EXECUTE_PART') {
    // 1. Remove existing part if name already exists
    if (stageRegistry.has(name)) {
      stageRegistry.get(name).destroy();
      stageRegistry.delete(name);
    }
    
    // 2. Prepare isolated context
    const partScope = new PartScope(name);
    W.setActiveScope(partScope);
    
    try {
      // 3. Compile and execute as async function
      const AsyncFunction = Object.getPrototypeOf(async function(){}).constructor;
      const fn = new AsyncFunction('THREE', 'W', code);
      await fn(THREE, W);
      
      stageRegistry.set(name, partScope);
      window.parent.postMessage({ type: 'PART_SUCCESS', name }, '*');
    } catch (err) {
      console.error(`Part ${name} execution error:`, err);
      window.parent.postMessage({ 
        type: 'PART_ERROR', 
        name, 
        message: err.message || String(err) 
      }, '*');
    }
  }
});
```
