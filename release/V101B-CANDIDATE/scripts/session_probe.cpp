// Host-side probe: uses the REAL AOSP libsparse (sparse_file_import + sparse_file_resparse +
// sparse_file_callback) to reproduce exactly what fastboot sends, and reports per session.
#include <sparse/sparse.h>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <string>
#include <vector>
#include <fcntl.h>
#include <unistd.h>

static uint64_t g_blob_start = 0x800000, g_blob_nblocks = 0;
static FILE* g_blobf = nullptr;

struct Ctx {
  // stream parser
  int state = 0;               // 0 header, 1 chunk hdr, 2 data
  unsigned char buf[64]; size_t got = 0;
  uint32_t blk_sz = 0, total_blks = 0, chunk_hdr_sz = 12;
  uint16_t ctype = 0; uint32_t cblocks = 0, ctotal = 0;
  uint64_t cstart = 0, coff = 0, drem = 0;
  uint64_t cursor = 0;
  // stats
  uint64_t emitted = 0;
  uint32_t n_raw = 0, n_fill = 0, n_dc = 0, n_crc = 0;
  uint64_t first_data = ~0ull, last_data = 0;
  int blob_hdr = 0, blob_in_fill = 0;
  uint64_t blob_bytes = 0;
};

static int cb(void* priv, const void* data, size_t len) {
  Ctx* c = (Ctx*)priv;
  const unsigned char* p = (const unsigned char*)data;
  c->emitted += len;
  while (len > 0) {
    if (c->state == 0) {                     // sparse header
      size_t take = 28 - c->got; if (take > len) take = len;
      memcpy(c->buf + c->got, p, take); c->got += take; p += take; len -= take;
      if (c->got == 28) {
        memcpy(&c->blk_sz, c->buf + 12, 4);
        memcpy(&c->total_blks, c->buf + 16, 4);
        c->state = 1; c->got = 0;
      }
    } else if (c->state == 1) {              // chunk header
      size_t take = 12 - c->got; if (take > len) take = len;
      memcpy(c->buf + c->got, p, take); c->got += take; p += take; len -= take;
      if (c->got == 12) {
        memcpy(&c->ctype, c->buf, 2);
        memcpy(&c->cblocks, c->buf + 4, 4);
        memcpy(&c->ctotal, c->buf + 8, 4);
        c->cstart = c->cursor; c->coff = 0; c->got = 0;
        if (c->ctype == 0xCAC1) { c->n_raw++; c->drem = (uint64_t)c->cblocks * c->blk_sz; c->state = 2; }
        else if (c->ctype == 0xCAC2) { c->n_fill++; c->drem = 4; c->state = 2; }
        else if (c->ctype == 0xCAC3) { c->n_dc++; c->cursor += c->cblocks; c->state = 1; }
        else if (c->ctype == 0xCAC4) { c->n_crc++; c->drem = 4; c->state = 2; }
        else { c->state = 1; }
      }
    } else {                                  // chunk payload
      if (c->ctype == 0xCAC1) {
        while (len > 0 && c->drem > 0) {
          uint64_t blk = c->cstart + c->coff / c->blk_sz;
          uint64_t off_in_blk = c->coff % c->blk_sz;
          uint64_t take = c->blk_sz - off_in_blk;
          if (take > len) take = len;
          if (take > c->drem) take = c->drem;
          if (c->first_data == ~0ull) c->first_data = blk;
          c->last_data = blk;
          if (blk >= g_blob_start && blk < g_blob_start + g_blob_nblocks) {
            if (g_blobf) { fseeko(g_blobf, (off_t)((blk - g_blob_start) * c->blk_sz + off_in_blk), SEEK_SET);
                           fwrite(p, 1, take, g_blobf); }
            c->blob_bytes += take;
            if (blk == g_blob_start && off_in_blk == 0 && take >= 8)
              c->blob_hdr = (memcmp(p, "SWBLOB1\0", 8) == 0) ? 1 : 0;
          }
          p += take; len -= take; c->coff += take; c->drem -= take;
        }
        if (c->drem == 0) { c->cursor = c->cstart + c->cblocks; c->state = 1; }
      } else if (c->ctype == 0xCAC2 || c->ctype == 0xCAC4) {
        size_t take = (size_t)(c->drem < len ? c->drem : len);
        if (c->ctype == 0xCAC2) {
          uint64_t b0 = c->cstart, b1 = c->cstart + c->cblocks;
          if (b1 > g_blob_start && b0 < g_blob_start + g_blob_nblocks) c->blob_in_fill = 1;
        }
        p += take; len -= take; c->drem -= take;
        if (c->drem == 0) { if (c->ctype == 0xCAC2) c->cursor = c->cstart + c->cblocks; c->state = 1; }
      } else { len = 0; }
    }
  }
  return 0;
}

int main(int argc, char** argv) {
  if (argc < 4) { fprintf(stderr, "usage: %s IMAGE MAX_LEN BLOB_FILE [BLOB_BLOCKS]\n", argv[0]); return 2; }
  const char* img = argv[1];
  unsigned int max_len = (unsigned int)strtoul(argv[2], nullptr, 0);
  const char* blobpath = argv[3];
  if (argc > 4) g_blob_nblocks = strtoull(argv[4], nullptr, 0);
  int fd = open(img, O_RDONLY);
  if (fd < 0) { perror("open"); return 1; }
  sparse_file* s = sparse_file_import(fd, false, false);
  if (!s) { fprintf(stderr, "sparse_file_import failed\n"); return 1; }
  int files = sparse_file_resparse(s, max_len, nullptr, 0);
  if (files <= 0) { fprintf(stderr, "resparse count failed: %d\n", files); return 1; }
  std::vector<sparse_file*> out(files, nullptr);
  if (sparse_file_resparse(s, max_len, out.data(), files) < 0) { fprintf(stderr, "resparse failed\n"); return 1; }
  g_blobf = fopen(blobpath, "wb+");
  uint64_t total_blob = 0;
  printf("image=%s max_len=%u sessions=%d blob_range=[0x%llx,0x%llx)\n", img, max_len, files,
         (unsigned long long)g_blob_start, (unsigned long long)(g_blob_start + g_blob_nblocks));
  for (int i = 0; i < files; i++) {
    Ctx c;
    if (sparse_file_callback(out[i], true, false, cb, &c) != 0) { fprintf(stderr, "callback failed on %d\n", i); return 1; }
    total_blob += c.blob_bytes;
    printf("SESSION %02d emitted=%llu hdr_total_blks=%u raw=%u fill=%u dc=%u crc=%u first_data=0x%llx last_data=0x%llx blob_hdr=%d blob_in_fill=%d blob_bytes=%llu\n",
           i, (unsigned long long)c.emitted, c.total_blks, c.n_raw, c.n_fill, c.n_dc, c.n_crc,
           (unsigned long long)c.first_data, (unsigned long long)c.last_data, c.blob_hdr, c.blob_in_fill,
           (unsigned long long)c.blob_bytes);
  }
  printf("TOTAL blob_bytes=%llu expected=%llu complete=%d\n", (unsigned long long)total_blob,
         (unsigned long long)(g_blob_nblocks * 4096), total_blob == g_blob_nblocks * 4096 ? 1 : 0);
  fclose(g_blobf);
  return 0;
}
