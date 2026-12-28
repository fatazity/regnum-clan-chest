#include <stdio.h>
void glXSwapBuffers(void *dpy, unsigned long drawable) {
    (void)dpy; (void)drawable;
    puts("dummy glXSwapBuffers called");
}
