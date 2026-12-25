// huff.c - a simple Huffman file compressor.
#include <stdio.h>
#include <string.h>
 
#define MAX_NODES 512 // 511 a utiliser : 256 total value + another 255 new nodes ( 0 exclus )

static unsigned int weight[MAX_NODES]; // static: variables pour ce fichier seulement ; weight: max weight of each node : frequency
static int left_child[MAX_NODES];
static int right_child[MAX_NODES];
static int parent[MAX_NODES];

/* code[s] holds the bits for byte s as text, for example "0110" */
static char code[256][256];

/* state for writing bits */
static FILE *bit_out;
static unsigned int bit_value = 0;
static int bit_count = 0;

/* state for reading bits */
static FILE *bit_in;
static int in_byte = 0;
static int in_left = 0;

/* ---------- Bit output: collect 8 bits, then write one byte ---------- */

static void write_bit(int bit) {
    bit_value = (bit_value << 1) | bit;
    bit_count++;
    if (bit_count == 8) {
        fputc(bit_value, bit_out);
        bit_value = 0;
        bit_count = 0;
    }
}

static void finish_bits(void) {
    while (bit_count != 0)
        write_bit(0);           /* pad the last byte with zeros */
}

/* ---------- Bit input: return the next bit, or -1 at end of file ---------- */

static int read_bit(void) {
    int c;
    if (in_left == 0) {
        c = fgetc(bit_in);
        if (c == EOF)
            return -1;
        in_byte = c;
        in_left = 8;
    }
    in_left--;
    return (in_byte >> in_left) & 1;
}

/* ---------- Build the tree ---------- */

/* Merge the two smallest nodes again and again until one is left.
   Returns the number of the root, or -1 if no byte appears. */
static int build_tree(const unsigned int freq[256]) {
    int roots[256];      /* nodes that do not have a parent yet */
    int nroots = 0;
    int next = 256;      /* number of the next merged node */
    int i, k, ia, ib, a, b;

    for (i = 0; i < MAX_NODES; i++)
        parent[i] = -1;

    for (i = 0; i < 256; i++) {
        weight[i] = freq[i];
        if (freq[i] > 0) {
            roots[nroots] = i;
            nroots++;
        }
    }
    if (nroots == 0)
        return -1;

    while (nroots > 1) {
        /* find the position of the smallest root, then the second smallest */
        ia = 0;
        for (k = 1; k < nroots; k++)
            if (weight[roots[k]] < weight[roots[ia]])
                ia = k;

        ib = (ia == 0) ? 1 : 0;
        for (k = 0; k < nroots; k++)
            if (k != ia && weight[roots[k]] < weight[roots[ib]])
                ib = k;

        a = roots[ia];
        b = roots[ib];

        /* the new node has both as children */
        weight[next] = weight[a] + weight[b];
        left_child[next] = a;
        right_child[next] = b;
        parent[a] = next;
        parent[b] = next;

        /* put the new node in a's place, and move the last root into b's place */
        roots[ia] = next;
        roots[ib] = roots[nroots - 1];
        nroots--;
        next++;
    }
    return roots[0];
}

/* ---------- Make the codes ---------- */

/* For each byte that appears, climb from its leaf up to the root,
   writing 0 or 1 on the way. The climb gives the bits backwards,
   so reverse them at the end. */
static void make_codes(int root, const unsigned int freq[256]) {
    char backwards[256];
    int s, node, n, k;

    for (s = 0; s < 256; s++) {
        if (freq[s] == 0)
            continue;
        n = 0;
        node = s;
        while (node != root) {
            if (left_child[parent[node]] == node)
                backwards[n] = '0';
            else
                backwards[n] = '1';
            n++;
            node = parent[node];
        }
        for (k = 0; k < n; k++)
            code[s][k] = backwards[n - 1 - k];
        code[s][n] = '\0';
    }
}

/* ---------- Compress ---------- */

static int compress(const char *in_name, const char *out_name) {
    FILE *in, *out;
    unsigned int freq[256];
    unsigned int total = 0;
    int i, c, k, root;

    in = fopen(in_name, "rb");
    if (in == NULL) {
        fprintf(stderr, "cannot open %s\n", in_name);
        return 1;
    }
    out = fopen(out_name, "wb");
    if (out == NULL) {
        fprintf(stderr, "cannot create %s\n", out_name);
        fclose(in);
        return 1;
    }

    /* pass 1: count how often each byte appears */
    for (i = 0; i < 256; i++)
        freq[i] = 0;
    while ((c = fgetc(in)) != EOF)
        freq[c]++;

    for (i = 0; i < 256; i++)
        total = total + freq[i];

    /* header: signature, original size, the 256 counts */
    fwrite("HUF1", 1, 4, out);
    fwrite(&total, sizeof total, 1, out);
    fwrite(freq, sizeof freq[0], 256, out);

    /* build the tree and the codes */
    root = build_tree(freq);
    if (root >= 0)
        make_codes(root, freq);

    /* pass 2: write the bits of every byte */
    rewind(in);
    bit_out = out;
    bit_value = 0;
    bit_count = 0;
    while ((c = fgetc(in)) != EOF)
        for (k = 0; code[c][k] != '\0'; k++)
            write_bit(code[c][k] - '0');
    finish_bits();

    printf("%u bytes -> %ld bytes\n", total, ftell(out));
    fclose(in);
    fclose(out);
    return 0;
}

/* ---------- Decompress ---------- */

static int decompress(const char *in_name, const char *out_name) {
    FILE *in, *out;
    char magic[4];
    unsigned int total;
    unsigned int freq[256];
    unsigned int i;
    int root, node, bit;

    in = fopen(in_name, "rb");
    if (in == NULL) {
        fprintf(stderr, "cannot open %s\n", in_name);
        return 1;
    }

    /* read the header */
    if (fread(magic, 1, 4, in) != 4 || memcmp(magic, "HUF1", 4) != 0) {
        fprintf(stderr, "%s is not a compressed file\n", in_name);
        fclose(in);
        return 1;
    }
    if (fread(&total, sizeof total, 1, in) != 1 ||
        fread(freq, sizeof freq[0], 256, in) != 256) {
        fprintf(stderr, "header is damaged\n");
        fclose(in);
        return 1;
    }

    out = fopen(out_name, "wb");
    if (out == NULL) {
        fprintf(stderr, "cannot create %s\n", out_name);
        fclose(in);
        return 1;
    }

    /* rebuild the same tree the compressor used */
    root = build_tree(freq);
    if (total > 0 && root < 0) {
        fprintf(stderr, "header is damaged\n");
        fclose(in);
        fclose(out);
        return 1;
    }

    /* decode: start at the root, follow the bits, write the leaf's byte */
    bit_in = in;
    in_left = 0;
    for (i = 0; i < total; i++) {
        node = root;
        while (node >= 256) {           /* still inside the tree */
            bit = read_bit();
            if (bit < 0) {
                fprintf(stderr, "file ends too early\n");
                fclose(in);
                fclose(out);
                return 1;
            }
            if (bit == 0)
                node = left_child[node];
            else
                node = right_child[node];
        }
        fputc(node, out);               /* node is now a byte value */
    }

    fclose(in);
    fclose(out);
    printf("restored %u bytes\n", total);
    return 0;
}

/* ---------- Menu and file names ---------- */

/* Removes the end-of-line, spaces, and the quotes that Windows adds
   when you drag a file into the console window. */
static void clean_name(char *s) {
    size_t len = strlen(s);

    while (len > 0 && (s[len - 1] == '\n' || s[len - 1] == '\r' || s[len - 1] == ' '))
        len--;
    s[len] = '\0';

    if (len >= 2 && s[0] == '"' && s[len - 1] == '"') {
        s[len - 1] = '\0';
        memmove(s, s + 1, len - 1);
    }
}

/* Returns 1 if the name ends with .huf */
static int is_huf(const char *name) {
    size_t len = strlen(name);
    return len > 4 && strcmp(name + len - 4, ".huf") == 0;
}

/* Compresses or decompresses one file and chooses the output name:
   "abra.txt"     becomes "abra.txt.huf"
   "abra.txt.huf" becomes "abra.txt_restored" */
static int run_file(const char *name, int compressing) {
    char out_name[1024];
    size_t len = strlen(name);
    int result;

    if (compressing) {
        strcpy(out_name, name);
        strcat(out_name, ".huf");
        result = compress(name, out_name);
    } else {
        if (is_huf(name)) {
            memcpy(out_name, name, len - 4);
            out_name[len - 4] = '\0';
        } else {
            strcpy(out_name, name);
        }
        strcat(out_name, "_restored");
        result = decompress(name, out_name);
    }

    if (result == 0)
        printf("Saved as: %s\n", out_name);
    return result;
}

/* The menu shown when huff.exe is started with no file. */
static void run_menu(void) {
    char line[512];
    int action;

    for (;;) {
        printf("\n=============================\n");
        printf("   Huffman file compressor\n");
        printf("=============================\n");
        printf("  1. Compress a file\n");
        printf("  2. Decompress a file\n");
        printf("  0. Quit\n");
        printf("Your choice: ");

        if (fgets(line, sizeof line, stdin) == NULL)
            return;
        action = line[0];
        if (action == '0')
            return;
        if (action != '1' && action != '2') {
            printf("Please type 1, 2 or 0.\n");
            continue;
        }

        printf("File name (or drag the file into this window, then press Enter): ");
        if (fgets(line, sizeof line, stdin) == NULL)
            return;
        clean_name(line);
        if (line[0] == '\0') {
            printf("No file name given.\n");
            continue;
        }

        run_file(line, action == '1');
    }
}

/* ---------- Main ---------- */

int main(int argc, char *argv[]) {
    int result;

    if (argc == 1) {                    /* double-clicked: show the menu */
        run_menu();
        return 0;
    }

    if (argc == 2) {                    /* a file was dropped onto huff.exe */
        result = run_file(argv[1], !is_huf(argv[1]));
        printf("\nPress Enter to close...");
        getchar();
        return result;
    }

    if (argc == 4) {                    /* command-line mode */
        if (strcmp(argv[1], "c") == 0)
            return compress(argv[2], argv[3]);
        if (strcmp(argv[1], "d") == 0)
            return decompress(argv[2], argv[3]);
        fprintf(stderr, "first argument must be c or d\n");
        return 1;
    }

    fprintf(stderr, "usage: %s  (or drag a file onto it)\n", argv[0]);
    fprintf(stderr, "   or: %s c|d <input> <output>\n", argv[0]);
    return 1;
}
