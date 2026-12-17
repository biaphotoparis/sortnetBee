/* sortnetBee's harness for the hive's common judge (docs/common-judge.md of Bee-ruche/hive).

   Built by the base's build script (build.sh) with the variant's code embedded as bytes (code.S: sn_code to
   sn_code_end), in a container without network, and run only there. It computes nothing and judges nothing: for
   every input the judge lists, it writes the code's bytes, unchanged, to <outputs>/c/<input>, in every mode. The
   plug-in (project.py, on the host) reads them back and figures the code (sortnet.py).

   Usage: execution, without argument; descriptor 0 carries « <mode> <inputs> <outputs> » (modes: verify, echo).
   Before anything else it reads its parameters to the end, copies them, then erases their text, its arguments and its
   environment, as the common judge's contract asks. Exit code: 0 if every output was written, 2 otherwise. */

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

extern char **environ;
extern const unsigned char sn_code[], sn_code_end[];

static char inputs[256], outputs[256];

static void die(const char *message, const char *detail)
{
    fprintf(stderr, "execution: %s: %s\n", message, detail);
    exit(2);
}

static void write_output(const char *name)
{
    char p[4096];
    FILE *f;
    size_t length = (size_t)(sn_code_end - sn_code);
    snprintf(p, sizeof(p), "%s/c", outputs);
    if (mkdir(p, 0777) != 0 && errno != EEXIST)
        die("cannot make the folder", p);
    snprintf(p, sizeof(p), "%s/c/%s", outputs, name);
    f = fopen(p, "wb");
    if (!f || (length && fwrite(sn_code, 1, length, f) != length) || fclose(f) != 0)
        die("cannot write", p);
}

static void parameters(int argc, char **argv)
{
    char text[1024], mode[64];
    size_t n = 0;
    ssize_t got;
    int i, ok;
    char **e;
    while (n < sizeof(text) - 1 && ((got = read(0, text + n, sizeof(text) - 1 - n)) > 0 || (got < 0 && errno == EINTR)))
        n += got > 0 ? (size_t)got : 0;
    text[n] = 0;
    ok = n < sizeof(text) - 1 && sscanf(text, "%63s %255s %255s", mode, inputs, outputs) == 3
         && (strcmp(mode, "verify") == 0 || strcmp(mode, "echo") == 0);
    explicit_bzero(text, sizeof(text));
    explicit_bzero(mode, sizeof(mode));
    for (i = 0; i < argc; i++)
        explicit_bzero(argv[i], strlen(argv[i]));
    for (e = environ; e && *e; e++)
        explicit_bzero(*e, strlen(*e));
    if (environ)
        environ[0] = NULL;
    if (!ok || argc != 1)
        die("usage", "execution, parameters « <mode> <inputs> <outputs> » on descriptor 0");
}

int main(int argc, char **argv)
{
    char p[4096], line[256], type, name[64];
    unsigned long long size;
    FILE *list;
    umask(0); /* the host (another user) must be able to erase what the harness writes */
    parameters(argc, argv);
    snprintf(p, sizeof(p), "%s/list", inputs);
    list = fopen(p, "r");
    if (!list)
        die("unreadable list", p);
    while (fgets(line, sizeof(line), list)) {
        if (sscanf(line, " %c %63s %llu", &type, name, &size) != 3)
            continue;
        if (type == 'f')
            write_output(name);
    }
    fclose(list);
    return 0;
}
