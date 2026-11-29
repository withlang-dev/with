#include <stdarg.h>

typedef int (*chunk_cb)(int n, void *ud);

typedef struct xfer {
    chunk_cb head_cb;
    void *head_ud;
    chunk_cb body_cb;
    void *body_ud;
} xfer;

static xfer the_xfer;

static inline xfer *xfer_new(void) {
    the_xfer.head_cb = 0;
    the_xfer.head_ud = 0;
    the_xfer.body_cb = 0;
    the_xfer.body_ud = 0;
    return &the_xfer;
}

static inline void xfer_free(xfer *x) { (void)x; }

static inline void xfer_reset(xfer *x) {
    x->head_cb = 0;
    x->head_ud = 0;
    x->body_cb = 0;
    x->body_ud = 0;
}

#define XOPT_HEAD_CB 1
#define XOPT_HEAD_UD 2
#define XOPT_BODY_CB 3
#define XOPT_BODY_UD 4
#define X_OK 0

static inline int xfer_set(xfer *x, int opt, ...) {
    va_list ap;
    va_start(ap, opt);
    if (opt == XOPT_HEAD_CB) x->head_cb = (chunk_cb)va_arg(ap, void *);
    else if (opt == XOPT_HEAD_UD) x->head_ud = va_arg(ap, void *);
    else if (opt == XOPT_BODY_CB) x->body_cb = (chunk_cb)va_arg(ap, void *);
    else if (opt == XOPT_BODY_UD) x->body_ud = va_arg(ap, void *);
    va_end(ap);
    return X_OK;
}

/* Two header lines of 3 and 4 bytes, then one body chunk of 20. */
static inline int xfer_run(xfer *x) {
    int total = 0;
    if (x->head_cb) total += x->head_cb(3, x->head_ud) + x->head_cb(4, x->head_ud);
    if (x->body_cb) total += x->body_cb(20, x->body_ud);
    return total;
}
