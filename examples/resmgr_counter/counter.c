/*
 * counter - QNX 8.0 resource manager providing /dev/counter.
 *
 * Every time a client opens and reads /dev/counter it receives the next
 * number as text ("1\n", "2\n", ...). The number is taken on the first
 * read of each open, so `cat /dev/counter` returns one number and then EOF.
 */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/stat.h>

struct counter_ocb;
#define IOFUNC_OCB_T struct counter_ocb
#include <sys/iofunc.h>
#include <sys/dispatch.h>

struct counter_ocb {
    iofunc_ocb_t hdr;     /* must be first */
    int          have;    /* number already assigned for this open */
    size_t       len;
    char         buf[32];
};

static unsigned long long next_value = 1;

static resmgr_connect_funcs_t connect_funcs;
static resmgr_io_funcs_t      io_funcs;
static iofunc_attr_t          attr;

static struct counter_ocb *counter_ocb_calloc(resmgr_context_t *ctp, iofunc_attr_t *a)
{
    (void)ctp; (void)a;
    return calloc(1, sizeof(struct counter_ocb));
}

static void counter_ocb_free(struct counter_ocb *ocb)
{
    free(ocb);
}

static iofunc_funcs_t ocb_funcs = {
    _IOFUNC_NFUNCS,
    counter_ocb_calloc,
    counter_ocb_free
};

static iofunc_mount_t mountpoint = { .funcs = &ocb_funcs };

static int io_read(resmgr_context_t *ctp, io_read_t *msg, struct counter_ocb *ocb)
{
    int status = iofunc_read_verify(ctp, msg, &ocb->hdr, NULL);
    if (status != EOK)
        return status;
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE)
        return ENOSYS;

    if (!ocb->have) {
        int n = snprintf(ocb->buf, sizeof ocb->buf, "%llu\n", next_value++);
        ocb->len  = (n > 0) ? (size_t)n : 0;
        ocb->have = 1;
    }

    size_t nbytes = 0;
    if ((size_t)ocb->hdr.offset < ocb->len) {
        nbytes = ocb->len - (size_t)ocb->hdr.offset;
        if (nbytes > (size_t)msg->i.nbytes)
            nbytes = msg->i.nbytes;
    }

    _IO_SET_READ_NBYTES(ctp, nbytes);
    if (nbytes > 0) {
        SETIOV(ctp->iov, ocb->buf + ocb->hdr.offset, nbytes);
        ocb->hdr.offset += nbytes;
        ocb->hdr.attr->flags |= IOFUNC_ATTR_ATIME;
        return _RESMGR_NPARTS(1);
    }
    return _RESMGR_NPARTS(0);
}

int main(void)
{
    dispatch_t *dpp = dispatch_create();
    if (dpp == NULL) {
        perror("dispatch_create");
        return EXIT_FAILURE;
    }

    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect_funcs,
                     _RESMGR_IO_NFUNCS, &io_funcs);
    io_funcs.read = io_read;

    iofunc_attr_init(&attr, S_IFCHR | 0444, NULL, NULL);
    attr.mount = &mountpoint;

    resmgr_attr_t rattr;
    memset(&rattr, 0, sizeof rattr);
    rattr.nparts_max   = 1;
    rattr.msg_max_size = 2048;

    int id = resmgr_attach(dpp, &rattr, "/dev/counter", _FTYPE_ANY, 0,
                           &connect_funcs, &io_funcs, &attr);
    if (id == -1) {
        perror("resmgr_attach /dev/counter");
        return EXIT_FAILURE;
    }

    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL) {
        perror("dispatch_context_alloc");
        return EXIT_FAILURE;
    }

    printf("counter: serving /dev/counter\n");
    fflush(stdout);

    for (;;) {
        if (dispatch_block(ctp) == NULL) {
            perror("dispatch_block");
            return EXIT_FAILURE;
        }
        dispatch_handler(ctp);
    }
}
