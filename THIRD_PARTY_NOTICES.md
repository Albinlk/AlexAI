# Third-party notices

Jarvis + Workshop is licensed under the MIT License (see `LICENSE`). It redistributes the third-party
components listed below, each under its own license. Their original license files and in-file headers are kept
unchanged. No other third-party code, fonts, images or models are included in this repository.

## Bundled in `viewer/vendor/`

| Component | Version | License | Copyright | Files |
|---|---|---|---|---|
| [three.js](https://github.com/mrdoob/three.js) | 0.186.0 (r186) | MIT | Copyright © 2010-2026 three.js authors | `viewer/vendor/three/` (license: `viewer/vendor/three/LICENSE`) |
| [3d-force-graph](https://github.com/vasturiano/3d-force-graph) | 1.73.3 (UMD build) | MIT | Copyright (c) 2017 Vasco Asturiano | `viewer/vendor/3d-force-graph.min.js` (license: `viewer/vendor/3d-force-graph.LICENSE`) |

### three.js files

The build files carry `@license Copyright 2010-2026 Three.js Authors / SPDX-License-Identifier: MIT`
headers. The `examples/jsm` add-ons are part of the three.js repository and are covered by the same license:

- `viewer/vendor/three/build/three.core.js`
- `viewer/vendor/three/build/three.module.js`
- `viewer/vendor/three/examples/jsm/controls/OrbitControls.js`
- `viewer/vendor/three/examples/jsm/exporters/STLExporter.js`
- `viewer/vendor/three/examples/jsm/geometries/RoundedBoxGeometry.js`
- `viewer/vendor/three/examples/jsm/math/SimplexNoise.js`
- `viewer/vendor/three/examples/jsm/postprocessing/EffectComposer.js`
- `viewer/vendor/three/examples/jsm/postprocessing/GTAOPass.js`
- `viewer/vendor/three/examples/jsm/postprocessing/MaskPass.js`
- `viewer/vendor/three/examples/jsm/postprocessing/OutputPass.js`
- `viewer/vendor/three/examples/jsm/postprocessing/Pass.js`
- `viewer/vendor/three/examples/jsm/postprocessing/RenderPass.js`
- `viewer/vendor/three/examples/jsm/postprocessing/ShaderPass.js`
- `viewer/vendor/three/examples/jsm/postprocessing/UnrealBloomPass.js`
- `viewer/vendor/three/examples/jsm/shaders/CopyShader.js`
- `viewer/vendor/three/examples/jsm/shaders/GTAOShader.js`
- `viewer/vendor/three/examples/jsm/shaders/LuminosityHighPassShader.js`
- `viewer/vendor/three/examples/jsm/shaders/OutputShader.js`
- `viewer/vendor/three/examples/jsm/shaders/PoissonDenoiseShader.js`
- `viewer/vendor/three/examples/jsm/utils/BufferGeometryUtils.js`

`SimplexNoise.js` is the three.js port of Stefan Gustavson's public-domain "Simplex noise demystified" reference
code; it ships under the three.js MIT license.

### Libraries inside `3d-force-graph.min.js`

The UMD bundle published on npm embeds its dependency tree (including its own copy of three.js r162). The
minified file has no per-library headers, so the notices are reproduced here. The list is derived from the
3d-force-graph 1.73.3 dependency tree; versions inside the bundle are whatever that release was built with.

| Library | License | Copyright |
|---|---|---|
| three.js (r162, embedded copy) | MIT | Copyright © 2010-2024 three.js authors |
| three-forcegraph | MIT | Copyright (c) 2017 Vasco Asturiano |
| three-render-objects | MIT | Copyright (c) 2018 Vasco Asturiano |
| kapsule | MIT | Copyright (c) 2017 Vasco Asturiano |
| accessor-fn | MIT | Copyright (c) 2017 Vasco Asturiano |
| float-tooltip | MIT | Copyright (c) 2022 Vasco Asturiano |
| data-bind-mapper / data-joint | MIT | Copyright (c) 2024 Vasco Asturiano |
| d3-force-3d | MIT | Copyright (c) 2017 Vasco Asturiano |
| d3-octree | MIT | Copyright (c) 2017 Vasco Asturiano |
| d3-binarytree | MIT | Copyright (c) 2017 Vasco Asturiano |
| d3-array, d3-color, d3-dispatch, d3-format, d3-interpolate, d3-quadtree, d3-scale, d3-time, d3-time-format, d3-timer | ISC | Copyright 2010-2026 Mike Bostock |
| d3-scale-chromatic | ISC (+ Apache-2.0 ColorBrewer schemes) | Copyright 2010-2026 Mike Bostock; Copyright 2002 Cynthia Brewer, Mark Harrower, and The Pennsylvania State University |
| internmap | ISC | Copyright 2021 Mike Bostock |
| ngraph.graph | BSD-3-Clause | Copyright (c) 2013 - 2026, Andrei Kashcha |
| ngraph.events | BSD-3-Clause | Copyright (c) 2013-2025 Andrei Kashcha |
| ngraph.random | BSD-3-Clause | Copyright (c) 2013-2025, Andrei Kashcha |
| ngraph.forcelayout | MIT | Copyright (c) 2013 - 2026, Andrei Kashcha |
| ngraph.merge | MIT | Copyright (c) 2013-2019 Andrei Kashcha |
| tinycolor2 | MIT | Copyright (c), Brian Grinstead, http://briangrinstead.com |
| polished | MIT | Copyright (c) 2016-Present Brian Hough and Maximilian Stoiber |
| @tweenjs/tween.js | MIT | Copyright (c) 2010-2012 Tween.js authors; easing equations Copyright (c) 2001 Robert Penner |
| lodash-es (selected functions) | MIT | Copyright OpenJS Foundation and other contributors |

## External services (not bundled)

These are contacted at runtime only if you configure them; you supply your own account and API key.

| Service | How it is used | Notes |
|---|---|---|
| Any OpenAI-compatible chat API (`JARVIS_BASE_URL`) | Chat, part generation, vision | Bring your own key. Subject to that provider's terms. |
| [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) (MIT) | Suggested local default gateway at `127.0.0.1:3001` | Separate project, run separately; not included here. |
| Any provider implementing `/images/edits` (`JARVIS_IMAGE_BASE_URL`) | Product photo and miniature | Optional. Images are sent only after a browser confirmation. |
| Browser Web Speech API (`webkitSpeechRecognition`, `speechSynthesis`) | Voice input/output | In Google Chrome, speech recognition audio is processed by Google's servers. |

## License texts

### MIT License (three.js, 3d-force-graph and the MIT-licensed libraries above)

Applies with each component's own copyright line, as listed above.

```
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### ISC License (d3 modules, internmap)

```
Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

### BSD 3-Clause License (ngraph.graph, ngraph.events, ngraph.random)

```
Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.
3. Neither the name of the copyright holder nor the names of its contributors
   may be used to endorse or promote products derived from this software
   without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

### Apache License 2.0 (ColorBrewer color schemes in d3-scale-chromatic)

Color schemes from ColorBrewer (Copyright 2002 Cynthia Brewer, Mark Harrower, and The Pennsylvania State
University) are licensed under the Apache License, Version 2.0: <https://www.apache.org/licenses/LICENSE-2.0>.
