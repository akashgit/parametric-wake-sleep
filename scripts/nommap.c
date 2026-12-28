#define _GNU_SOURCE
#include <dlfcn.h>
#include <sys/mman.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
/* Make mmap of .olean files fail so Lean falls back to reading them into ordinary memory.
   Works around vm.max_map_count=65530 (3 mapped files per imported module in Lean >= 4.2x). */
static void *(*real_mmap)(void*, size_t, int, int, int, off_t);
static int is_olean(int fd) {
  if (fd < 0) return 0;
  char p[64], buf[4096]; snprintf(p, sizeof p, "/proc/self/fd/%d", fd);
  ssize_t n = readlink(p, buf, sizeof buf - 1);
  if (n <= 0) return 0; buf[n] = 0; return strstr(buf, ".olean") != NULL;
}
void *mmap(void *a, size_t l, int pr, int fl, int fd, off_t o) {
  if (!real_mmap) real_mmap = dlsym(RTLD_NEXT, "mmap");
  if (is_olean(fd)) { errno = ENOMEM; return MAP_FAILED; }
  return real_mmap(a, l, pr, fl, fd, o);
}
void *mmap64(void *a, size_t l, int pr, int fl, int fd, off_t o) { return mmap(a, l, pr, fl, fd, o); }
