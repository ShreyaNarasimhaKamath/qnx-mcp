/* Minimal QNX 8.0 program: prints the OS name/release it is running on. */
#include <stdio.h>
#include <sys/utsname.h>

int main(void)
{
    struct utsname u;
    if (uname(&u) != 0) {
        perror("uname");
        return 1;
    }
    printf("Hello from %s %s (%s)\n", u.sysname, u.release, u.machine);
    return 0;
}
