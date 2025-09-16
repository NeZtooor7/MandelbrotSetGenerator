#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os
import numpy as np
from multiprocessing import get_context
from multiprocessing import shared_memory as shm
from PIL import Image
from PIL import ImageColor
import time

SIZE = 512
CENTER = -0.75+0.0j
# CENTER = -1.768778833+0.001738996j
ZOOM = 1.5
# ZOOM = 5E-7
MAX_ITERATION = 2000
SHARED_MEMORY_NAME = "shared_memory_mandelbrot"

def _mandelbrot(thread_id: int, number_of_threads: int, shape_of_shm_array: tuple):
    global SHARED_MEMORY_NAME
    global SIZE
    global CENTER
    global ZOOM
    global MAX_ITERATION
    start_time = time.time()
    shared_memory = shm.SharedMemory(name = SHARED_MEMORY_NAME)
    shm_array = np.ndarray(shape_of_shm_array, dtype=np.uint8, buffer=shared_memory.buf)
    #~ Going through every row of the future picture.
    #~ Every thread is going to have many portions of the picture to process.
    for i in range(thread_id, SIZE, number_of_threads):
        for j in range(SIZE):
            #~ Initial parameters.
            constant = CENTER + ZOOM * complex(2.0 * i - SIZE, SIZE - 2.0 * j) / SIZE
            zn = 0.0+0.0j
            iteration = 0
            #~ Finding if the complex number converges or diverges.
            while abs(zn) <= 4.0 and iteration < MAX_ITERATION:
                zn = zn**2 + constant
                iteration += 1
            #~ Assigning a color for the pixel.
            color_value = (0.0, 0.0, 0.0)       #~ Black color.
            if iteration != MAX_ITERATION:
                color_value = ImageColor.getrgb(f"hsl({(iteration + 270) % 360}, 50%, 50%)")
            shm_array[j, i] = color_value
    print("Process number: %d\nTime: %.3f secs" % (thread_id, time.time() - start_time))

def main():
    global SHARED_MEMORY_NAME
    global SIZE
    number_of_threads = max(1, os.cpu_count())
    threads = []
    shape = (SIZE, SIZE, 3)
    number_of_bytes = int(np.prod(shape)) * np.dtype(np.uint8).itemsize
    #~ Creating the shared memory structure and getting the context.
    shared_memory = shm.SharedMemory(create=True, size=number_of_bytes, name=SHARED_MEMORY_NAME)
    context = get_context("spawn")
    #~ Creating all the threads.
    for thread_id in range(number_of_threads):
        thread = context.Process(target=_mandelbrot, args=(thread_id, number_of_threads, shape))
        thread.start()
        threads.append(thread)
    #~ Waiting for all of them.
    for thread in threads:
        thread.join()
    #~ Creating the image.
    shm_array = np.ndarray(shape, dtype=np.uint8, buffer=shared_memory.buf)
    im = Image.fromarray(shm_array.copy(), mode="RGB")  #~ copy to detach from shared_memory_threads
    im.save("mandelbrot.png", "PNG")
    #~ Closing the shared memory data structure.
    shared_memory.close(); shared_memory.unlink()

    return 0

if __name__ == '__main__':
    main()