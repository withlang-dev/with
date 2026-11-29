#include <stdarg.h>

/* A handle with one callback and its userdata, set through a C variadic
   setter, in the shape of libcurl's easy handle. The setter refuses the
   option XOPT_NOT_AN_OPTION for real. The library keeps a log of how the
   handle was let go, for the test to read afterwards. */
typedef int (*sink_cb)(int n, void *ud);

typedef struct xh { sink_cb cb; void *ud; } xh;

static xh the_xh;
static int xh_resets;
static int xh_frees;
static int xh_reset_came_first;
static int xh_callbacks_at_free;

#define XOPT_CB 1
#define XOPT_UD 2
#define XOPT_NOT_AN_OPTION 99
#define X_OK 0
#define X_UNKNOWN_OPTION 48

static inline xh *xh_new(void) {
    the_xh.cb = 0;
    the_xh.ud = 0;
    return &the_xh;
}

static inline void xh_reset(xh *h) {
    h->cb = 0;
    h->ud = 0;
    xh_resets = xh_resets + 1;
    if (xh_frees == 0) xh_reset_came_first = 1;
}

/* Cleanup calls a callback still installed, as libcurl's may. */
static inline void xh_free(xh *h) {
    if (h->cb) { xh_callbacks_at_free = xh_callbacks_at_free + 1; h->cb(1, h->ud); }
    xh_frees = xh_frees + 1;
}

static inline int xh_set(xh *h, int opt, ...) {
    va_list ap;
    int rc = X_OK;
    va_start(ap, opt);
    if (opt == XOPT_CB) h->cb = (sink_cb)va_arg(ap, void *);
    else if (opt == XOPT_UD) h->ud = va_arg(ap, void *);
    else rc = X_UNKNOWN_OPTION;
    va_end(ap);
    return rc;
}

static inline int xh_run(xh *h) { return h->cb ? h->cb(5, h->ud) : -1; }

static inline int xh_log_resets(void) { return xh_resets; }
static inline int xh_log_frees(void) { return xh_frees; }
static inline int xh_log_reset_came_first(void) { return xh_reset_came_first; }
static inline int xh_log_callbacks_at_free(void) { return xh_callbacks_at_free; }
