#include <stdio.h>
#include "src/sha256.h"
static void hex(const unsigned char *d, char *b) { static const char *H="0123456789abcdef"; for(int i=0;i<32;i++){b[i*2]=H[d[i]>>4];b[i*2+1]=H[d[i]&15];} b[64]=0; }
int main(void) { sha256_ctx c; unsigned char d[32]; char h[65];
  sha256_init(&c); sha256_update(&c,"abc",3); sha256_final(&c,d); hex(d,h); printf("%s\n",h);
  sha256_init(&c); sha256_final(&c,d); hex(d,h); printf("%s\n",h); return 0; }
