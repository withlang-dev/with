/* A two-resource library in the shape of SQLite's connection and statement:
   an out-parameter producer that hands back a handle even when it fails, a
   message read from the connection, a child produced from it, and statuses
   read against constants. */
#define KV_OK 0
#define KV_ERROR 1
#define KV_CANTOPEN 14
#define KV_ROW 100
#define KV_DONE 101

typedef struct kv { int last; int a; int b; } kv;
typedef struct kv_cur { kv *db; int at; } kv_cur;

static kv kv_pool[4];
static int kv_next;
static kv_cur kv_cur_pool[4];
static int kv_cur_next;

static inline int kv_open(const char *path, kv **out) {
    kv *d = &kv_pool[kv_next++ & 3];
    d->a = 0;
    d->b = 0;
    *out = d;
    if (path[0] == '/') { d->last = KV_CANTOPEN; return KV_CANTOPEN; }
    d->last = KV_OK;
    return KV_OK;
}

static inline int kv_close(kv *d) { (void)d; return KV_OK; }

static inline const char *kv_errmsg(kv *d) {
    if (d->last == KV_ERROR) return "near \"SELEC\": syntax error";
    if (d->last == KV_CANTOPEN) return "unable to open database file";
    return "not an error";
}

/* "put A B" stores two values; anything else is a syntax error. */
static inline int kv_exec(kv *d, const char *text) {
    if (text[0] != 'p') { d->last = KV_ERROR; return KV_ERROR; }
    d->a = 40;
    d->b = 2;
    d->last = KV_OK;
    return KV_OK;
}

/* "all" walks both values; anything else names no table. */
static inline int kv_prepare(kv *d, const char *text, kv_cur **out) {
    *out = 0;
    if (text[0] != 'a') { d->last = KV_ERROR; return KV_ERROR; }
    kv_cur *c = &kv_cur_pool[kv_cur_next++ & 3];
    c->db = d;
    c->at = 0;
    *out = c;
    d->last = KV_OK;
    return KV_OK;
}

static inline int kv_finalize(kv_cur *c) { (void)c; return KV_OK; }

static inline int kv_step(kv_cur *c) {
    if (c->at >= 2) return KV_DONE;
    c->at = c->at + 1;
    return KV_ROW;
}

static inline int kv_value(kv_cur *c) { return c->at == 1 ? c->db->a : c->db->b; }
