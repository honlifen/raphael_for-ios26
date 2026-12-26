// Faithful model of libsparse sparse_file_resparse()/move_chunks_up_to_len() for
// boundary search. Validated against the real-libsparse probe before use.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <string>
#include <algorithm>

static const uint32_t BLK = 4096;
static const uint64_t HDR = 28;          // sizeof(sparse_header_t)
static const uint64_t CH = 12;           // sizeof(chunk_header_t)
static const uint64_t OVERHEAD = HDR + 2 * CH + 4;   // 56

struct Blk { uint64_t block; uint64_t len; int type; uint32_t fill; };  // 0 data, 1 fill

struct Sess {
  size_t first_idx, last_idx;    // inclusive indices into blocks
  uint64_t emitted;
  uint32_t n_raw, n_fill, n_dc;
  uint64_t first_block, last_block_end;
  int single_blob;
};

static std::vector<Blk> g_blocks;
static uint64_t g_total_bytes = 0;

static bool load(const char* path) {
  FILE* f = fopen(path, "rb");
  if (!f) return false;
  unsigned char h[28];
  if (fread(h, 1, 28, f) != 28) { fclose(f); return false; }
  uint32_t magic, blk_sz, total_blks, total_chunks;
  memcpy(&magic, h, 4); memcpy(&blk_sz, h + 12, 4);
  memcpy(&total_blks, h + 16, 4); memcpy(&total_chunks, h + 20, 4);
  if (magic != 0xED26FF3A || blk_sz != BLK) { fclose(f); return false; }
  g_total_bytes = (uint64_t)total_blks * BLK;
  uint64_t cur = 0;
  for (uint32_t i = 0; i < total_chunks; i++) {
    unsigned char ch[12];
    if (fread(ch, 1, 12, f) != 12) break;
    uint16_t typ; uint32_t cblocks, ctotal;
    memcpy(&typ, ch, 2); memcpy(&cblocks, ch + 4, 4); memcpy(&ctotal, ch + 8, 4);
    if (typ == 0xCAC1) {
      Blk nb{cur, (uint64_t)cblocks * BLK, 0, 0};
      g_blocks.push_back(nb);
    } else if (typ == 0xCAC2) {
      uint32_t fv = 0;
      if (fread(&fv, 1, 4, f) != 4) { fclose(f); return false; }
      Blk nb{cur, (uint64_t)cblocks * BLK, 1, fv};
      // libsparse queue_bb/merge_bb: adjacent FILL blocks with equal fill value merge
      if (!g_blocks.empty()) {
        Blk& pv = g_blocks.back();
        if (pv.type == 1 && pv.fill == nb.fill && pv.block + pv.len / BLK == nb.block) {
          pv.len += nb.len;
        } else g_blocks.push_back(nb);
      } else g_blocks.push_back(nb);
      fseeko(f, (off_t)(ctotal - 12 - 4), SEEK_CUR);
      cur += cblocks;
      continue;
    } else if (typ == 0xCAC3) { /* dropped by libsparse import */ }
    else { fprintf(stderr, "bad chunk type %04x\n", typ); fclose(f); return false; }
    cur += cblocks;
    fseeko(f, (off_t)(ctotal - 12), SEEK_CUR);
  }
  fclose(f);
  return true;
}

static uint64_t cost(const Blk& b) { return CH + (b.type == 0 ? b.len : 4); }

static std::vector<Sess> simulate(uint32_t max_len, uint64_t blob_block, uint64_t blob_len, bool verbose) {
  std::vector<Blk> bl = g_blocks;                 // mutable copy (splits)
  std::vector<Sess> out;
  size_t idx = 0;
  uint64_t L = (uint64_t)max_len - OVERHEAD;
  while (idx < bl.size()) {
    size_t start = idx;
    int64_t file_len = 0;
    uint64_t last_block = 0;
    long last_bb = -1;
    uint32_t n_raw = 0, n_fill = 0, n_dc = 0;
    uint64_t first_block = 0, last_block_end = 0;
    bool have_first = false;
    while (idx < bl.size()) {
      Blk b = bl[idx];                      // copy: bl may be mutated (split) below
      uint64_t count = 0;
      if (b.block > last_block) { count += CH; n_dc++; }
      last_block = b.block + (b.len + BLK - 1) / BLK;
      count += cost(b);
      if (file_len + (int64_t)count > (int64_t)L) {
        file_len += CH;
        if (last_bb < 0 || ((int64_t)L - file_len) > (int64_t)(L / 8)) {
          uint64_t maxlen = ((uint64_t)((int64_t)L - file_len) / BLK) * BLK;
          if (b.len > maxlen) {
            Blk rem{b.block + maxlen / BLK, b.len - maxlen, b.type, b.fill};
            bl[idx].len = maxlen;           // mutate via index, never via a held reference
            bl.insert(bl.begin() + (idx + 1), rem);
          }
          last_bb = (long)idx;
          if (b.type == 0) n_raw++; else n_fill++;
          if (!have_first) { first_block = b.block; have_first = true; }
          last_block_end = bl[idx].block + (bl[idx].len + BLK - 1) / BLK;
        }
        break;
      }
      file_len += (int64_t)count;
      last_bb = (long)idx;
      if (b.type == 0) n_raw++; else n_fill++;
      if (!have_first) { first_block = b.block; have_first = true; }
      last_block_end = b.block + (b.len + BLK - 1) / BLK;
      idx++;
    }
    if (last_bb < 0) last_bb = (long)start;
    size_t last_idx = (size_t)last_bb;
    // emitted bytes for this session
    uint64_t emitted = HDR;
    uint64_t lb = 0;
    for (size_t i = start; i <= last_idx; i++) {
      if (bl[i].block > lb) emitted += CH;
      emitted += cost(bl[i]);
      lb = bl[i].block + (bl[i].len + BLK - 1) / BLK;
    }
    uint64_t pad = (g_total_bytes > lb * BLK) ? (g_total_bytes - lb * BLK) : 0;
    if (pad > 0) { emitted += CH; n_dc++; }
    Sess s;
    s.first_idx = start; s.last_idx = last_idx; s.emitted = emitted;
    s.n_raw = n_raw; s.n_fill = n_fill; s.n_dc = n_dc;
    s.first_block = have_first ? first_block : 0;
    s.last_block_end = last_block_end;
    s.single_blob = (last_idx == start && bl[start].type == 0 && bl[start].block == blob_block &&
                     bl[start].len == blob_len) ? 1 : 0;
    out.push_back(s);
    idx = last_idx + 1;
    if (verbose) {
      printf("SESSION %02zu emitted=%llu raw=%u fill=%u dc=%u first_data=0x%llx last_data=0x%llx single_blob=%d\n",
             out.size() - 1, (unsigned long long)s.emitted, s.n_raw, s.n_fill, s.n_dc,
             (unsigned long long)s.first_block, (unsigned long long)(s.last_block_end ? s.last_block_end - 1 : 0),
             s.single_blob);
    }
  }
  return out;
}

int main(int argc, char** argv) {
  if (argc < 3) { fprintf(stderr, "usage:\n  %s IMAGE max_len [blob_block blob_len]\n  %s IMAGE scan LO HI STEP [blob_block blob_len]\n", argv[0], argv[0]); return 2; }
  if (!load(argv[1])) { fprintf(stderr, "load failed\n"); return 1; }
  uint64_t blob_block = 0x800000, blob_len = 172113920;
  bool scan = (strcmp(argv[2], "scan") == 0);
  uint32_t ml = 0; uint64_t lo = 0, hi = 0, step = 4096;
  if (scan) {
    if (argc < 6) { fprintf(stderr, "scan needs LO HI STEP\n"); return 2; }
    lo = strtoull(argv[3], nullptr, 0); hi = strtoull(argv[4], nullptr, 0); step = strtoull(argv[5], nullptr, 0);
    if (argc >= 8) { blob_block = strtoull(argv[6], nullptr, 0); blob_len = strtoull(argv[7], nullptr, 0); }
  } else {
    ml = (uint32_t)strtoul(argv[2], nullptr, 0);
    if (argc >= 5) { blob_block = strtoull(argv[3], nullptr, 0); blob_len = strtoull(argv[4], nullptr, 0); }
  }
  fprintf(stderr, "blocks=%zu total_bytes=%llu blob_block=0x%llx blob_len=%llu\n", g_blocks.size(),
          (unsigned long long)g_total_bytes, (unsigned long long)blob_block, (unsigned long long)blob_len);
  if (!scan) {
    auto ss = simulate(ml, blob_block, blob_len, true);
    printf("sessions=%zu\n", ss.size());
    return 0;
  }
  std::vector<std::pair<uint64_t,uint64_t>> iv;
  uint64_t run_lo = 0, run_hi = 0; bool in_run = false; uint64_t tested = 0, hits = 0;
  for (uint64_t v = lo; v <= hi; v += step) {
    auto ss = simulate((uint32_t)v, blob_block, blob_len, false);
    tested++;
    bool ok = !ss.empty() && ss.back().single_blob == 1;
    if (ok) { hits++; if (!in_run) { in_run = true; run_lo = v; } run_hi = v; }
    else if (in_run) { iv.push_back({run_lo, run_hi}); in_run = false; }
  }
  if (in_run) iv.push_back({run_lo, run_hi});
  printf("tested=%llu hits=%llu intervals=%zu\n", (unsigned long long)tested, (unsigned long long)hits, iv.size());
  for (auto& p : iv) {
    uint64_t mid = p.first + (p.second - p.first) / 2;
    printf("  [0x%llx .. 0x%llx] width=%llu bytes (%llu steps) mid=0x%llx (%llu)\n",
           (unsigned long long)p.first, (unsigned long long)p.second,
           (unsigned long long)(p.second - p.first + 1), (unsigned long long)((p.second - p.first) / step + 1),
           (unsigned long long)mid, (unsigned long long)mid);
  }
  return 0;
}
