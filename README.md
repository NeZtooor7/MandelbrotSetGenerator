# Mandelbrot Set — Parallel Python Renderer

## What is the Mandelbrot set?
The Mandelbrot set is the collection of complex numbers \(c\) for which the recurrence

Z<sub>n+1</sub> = Z<sub>n</sub><sup>2</sup> + c, Z<sub>0</sub> = 0

remains bounded (does not diverge) as \($n \to \infty$). In practice, we iterate this formula and treat a point \(c\) as **inside** the set when the magnitude \(|Z<sub>n</sub>|\) never exceeds a chosen “escape radius” within a fixed number of iterations; otherwise it’s **outside**. The classic escape radius is 2, but any value ≥ 2 still correctly detects divergence.  

## How this script generates the image
- **Parameters & viewport.** The script defines image size, center, zoom, and max iterations (e.g., `SIZE = 512`, `CENTER = -0.75+0.0j`, `ZOOM = 1.5`, `MAX_ITERATION = 2000`). These control what part of the complex plane is rendered and the quality/detail.
- **Pixel → complex mapping.** Each pixel \((i,j)\) is mapped to a complex constant \(c\) using the current center and zoom, then iterated with \(z \mapsto z^2 + c\). The code does this per pixel inside the worker function.
- **Escape-time coloring.** If a point escapes before reaching `MAX_ITERATION`, the pixel is colored using an HSL hue based on the iteration count (offset by 270°); points that never escape are painted black. This yields smooth bands outside the set and solid black inside.
- **Image assembly.** Pixels are accumulated in a shared NumPy array of shape `(SIZE, SIZE, 3)` (8-bit RGB). After all workers finish, the main process converts that array to a Pillow image (`Image.fromarray(...)`) and writes `mandelbrot.png`.

## Why parallelism is a good fit here
- **Embarrassingly parallel.** Every pixel can be computed independently, so the workload splits cleanly across cores with no need for locks.  
- **Bypassing the GIL.** The script uses **processes** (`multiprocessing` with the `"spawn"` context), not threads, so it can fully utilize all CPU cores for this CPU-bound task.
- **Low overhead with shared memory.** A single **shared-memory** buffer (`multiprocessing.shared_memory`) holds the entire RGB image. Each worker writes to disjoint columns (ids stride `i = thread_id, thread_id + n_threads, ...`), avoiding overlap and per-pixel IPC. This pattern keeps memory copies minimal and scales well.

## How the work is split
- **Work partitioning.** If there are `N` processes, process `k` computes every `N`-th column, i.e., columns `k, k+N, k+2N, ...`. This guarantees complete coverage with no two processes touching the same pixel.
- **Deterministic assembly.** Because all workers write into the same shared array, the main process can immediately convert that buffer into an image after joining the workers—no stitching or merging needed.

## Tuning & notes
- **Quality vs. speed.** Increase `SIZE` for higher resolution or `MAX_ITERATION` for more detail (especially when zoomed in), at the cost of more compute.
- **Viewport controls.** Adjust `CENTER` and `ZOOM` to explore the set; smaller zoom values see more of the plane, larger zoom values dive deeper.
- **Escape radius.** The code checks `abs(zn) <= 4.0`; using 2.0 is mathematically minimal, but 4.0 is also safe and commonly used in practice.

## Requirements & running
- **Dependencies:** Python 3.x, NumPy, Pillow, Multiprocessing.
- **Run:** `python MandelbrotSet.py` — this generates `mandelbrot.png` in the current directory.

If you’d like, I can also add a short “Parameters” table (with defaults) or a “Gallery” section to showcase interesting centers/zooms.
