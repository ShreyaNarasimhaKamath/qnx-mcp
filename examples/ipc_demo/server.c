/* QNX message-passing demo server: registers a name, receives "add" requests
 * with MsgReceive() and answers with MsgReply(). Build: qcc -V<variant> server.c */
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>

#define SERVICE_NAME "mcp_demo"
#define MSG_ADD (_IO_MAX + 1)

typedef struct { uint16_t type; int a; int b; } add_req_t;
typedef struct { int sum; } add_reply_t;

typedef union {
    uint16_t type;
    struct _pulse pulse;
    add_req_t req;
} recv_buf_t;

int main(void)
{
    name_attach_t *attach = name_attach(NULL, SERVICE_NAME, 0);
    if (attach == NULL) {
        perror("name_attach");
        return EXIT_FAILURE;
    }
    printf("server: registered '%s', waiting for requests\n", SERVICE_NAME);
    fflush(stdout);

    for (;;) {
        recv_buf_t msg;
        int rcvid = MsgReceive(attach->chid, &msg, sizeof(msg), NULL);
        if (rcvid == -1) {
            perror("MsgReceive");
            break;
        }
        if (rcvid == 0) { /* pulse */
            if (msg.pulse.code == _PULSE_CODE_DISCONNECT) {
                ConnectDetach(msg.pulse.scoid);
            }
            continue;
        }
        if (msg.type == _IO_CONNECT) { /* name_open() connect request */
            MsgReply(rcvid, EOK, NULL, 0);
            continue;
        }
        if (msg.type > _IO_BASE && msg.type <= _IO_MAX) {
            MsgError(rcvid, ENOSYS);
            continue;
        }
        if (msg.type == MSG_ADD) {
            add_reply_t reply = { .sum = msg.req.a + msg.req.b };
            printf("server: %d + %d = %d\n", msg.req.a, msg.req.b, reply.sum);
            fflush(stdout);
            MsgReply(rcvid, EOK, &reply, sizeof(reply));
        } else {
            MsgError(rcvid, ENOSYS);
        }
    }
    name_detach(attach, 0);
    return EXIT_SUCCESS;
}
