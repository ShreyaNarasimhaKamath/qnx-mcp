/* Client for server.c: usage: client <a> <b> */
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

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <a> <b>\n", argv[0]);
        return EXIT_FAILURE;
    }
    int coid = name_open(SERVICE_NAME, 0);
    if (coid == -1) {
        perror("name_open (is the server running?)");
        return EXIT_FAILURE;
    }
    add_req_t req = { .type = MSG_ADD, .a = atoi(argv[1]), .b = atoi(argv[2]) };
    add_reply_t reply;
    if (MsgSend(coid, &req, sizeof(req), &reply, sizeof(reply)) == -1) {
        perror("MsgSend");
        name_close(coid);
        return EXIT_FAILURE;
    }
    printf("client: %d + %d = %d\n", req.a, req.b, reply.sum);
    name_close(coid);
    return EXIT_SUCCESS;
}
