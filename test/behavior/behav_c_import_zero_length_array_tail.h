/* WSAPOLLDATA's shape (winsock2.h): a zero-length array of a record whose
   alignment is above 1, after fields that leave it naturally placed. */
typedef struct ci_zl_entry { long long handle; short events; short revents; } ci_zl_entry;
typedef struct ci_zl_poll { int result; unsigned fds; int timeout; ci_zl_entry entries[0]; } ci_zl_poll;
static inline int ci_zl_poll_size(void) { return (int)sizeof(ci_zl_poll); }
