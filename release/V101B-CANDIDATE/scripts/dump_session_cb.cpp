// Dump one resparse session exactly as fastboot TRANSMITS it:
// fastboot uses sparse_file_callback(s, /*sparse=*/true, /*crc=*/false, cb, priv).
// (sparse_file_write() would additionally pre-split blocks at 64 MB -> different bytes!)
#include <sparse/sparse.h>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <fcntl.h>
#include <unistd.h>
struct W { int fd; uint64_t n; };
static int wcb(void* priv, const void* data, size_t len) {
  W* w = (W*)priv;
  if (data && len) { if (write(w->fd, data, len) != (ssize_t)len) return -1; w->n += len; }
  return 0;
}
int main(int argc, char** argv) {
  if (argc < 5) { fprintf(stderr, "usage: %s IMAGE MAX_LEN SESSION_INDEX OUT\n", argv[0]); return 2; }
  int fd = open(argv[1], O_RDONLY);
  if (fd < 0) { perror("open"); return 1; }
  sparse_file* s = sparse_file_import(fd, false, false);
  if (!s) { fprintf(stderr, "import failed\n"); return 1; }
  unsigned int max_len = (unsigned int)strtoul(argv[2], nullptr, 0);
  int files = sparse_file_resparse(s, max_len, nullptr, 0);
  if (files <= 0) { fprintf(stderr, "resparse failed\n"); return 1; }
  std::vector<sparse_file*> out(files, nullptr);
  if (sparse_file_resparse(s, max_len, out.data(), files) < 0) { fprintf(stderr, "resparse2 failed\n"); return 1; }
  int want = atoi(argv[3]);
  if (want < 0) want = files + want;
  if (want < 0 || want >= files) { fprintf(stderr, "session %d out of range (files=%d)\n", want, files); return 1; }
  W w; w.fd = open(argv[4], O_WRONLY | O_CREAT | O_TRUNC, 0644); w.n = 0;
  if (w.fd < 0) { perror("open out"); return 1; }
  int rc = sparse_file_callback(out[want], true, false, wcb, &w);
  close(w.fd);
  printf("sessions=%d dumped=%d rc=%d bytes=%llu sparse_file_len=%lld\n", files, want, rc,
         (unsigned long long)w.n, (long long)sparse_file_len(out[want], true, false));
  return rc == 0 ? 0 : 1;
}
