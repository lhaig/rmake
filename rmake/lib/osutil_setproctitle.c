/*
 * Copyright (c) 2010 rPath, Inc.
 * Copyright (c) 2000-2008, PostgreSQL Global Development Group
 *
 * Permission to use, copy, modify, and distribute this software and its
 * documentation for any purpose, without fee, and without a written agreement
 * is hereby granted, provided that the above copyright notice and this
 * paragraph and the following two paragraphs appear in all copies.
 *
 * IN NO EVENT SHALL THE UNIVERSITY OF CALIFORNIA BE LIABLE TO ANY PARTY FOR
 * DIRECT, INDIRECT, SPECIAL, INCIDENTAL, OR CONSEQUENTIAL DAMAGES, INCLUDING
 * LOST PROFITS, ARISING OUT OF THE USE OF THIS SOFTWARE AND ITS
 * DOCUMENTATION, EVEN IF THE UNIVERSITY OF CALIFORNIA HAS BEEN ADVISED OF THE
 * POSSIBILITY OF SUCH DAMAGE.
 *
 * THE UNIVERSITY OF CALIFORNIA SPECIFICALLY DISCLAIMS ANY WARRANTIES,
 * INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY
 * AND FITNESS FOR A PARTICULAR PURPOSE.  THE SOFTWARE PROVIDED HEREUNDER IS
 * ON AN "AS IS" BASIS, AND THE UNIVERSITY OF CALIFORNIA HAS NO OBLIGATIONS TO
 * PROVIDE MAINTENANCE, SUPPORT, UPDATES, ENHANCEMENTS, OR MODIFICATIONS.
 */

#include <Python.h>

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>

#include "pycompat.h"


static char *ps_buffer = 0;
static size_t ps_buffer_size;

extern char **environ;

/* Read the kernel's idea of where the process arguments and environment live
 * from /proc/self/stat (fields 48-51: arg_start, arg_end, env_start, env_end).
 *
 * Py_GetArgcArgv() cannot be used on Python 3: it returns wchar_t copies, not
 * the memory the kernel reads /proc/<pid>/cmdline from.
 */
static int
read_arg_area(unsigned long *vals) {
    char buf[4096], *p;
    FILE *f;
    size_t n;
    int field, i;

    if ((f = fopen("/proc/self/stat", "r")) == NULL) {
        return -1;
    }
    n = fread(buf, 1, sizeof(buf) - 1, f);
    fclose(f);
    buf[n] = 0;

    /* comm (field 2) may contain spaces and parentheses; skip past the last
     * closing parenthesis. Field 3 (state) follows. */
    if ((p = strrchr(buf, ')')) == NULL) {
        return -1;
    }
    p++;
    field = 2;
    i = 0;
    while (*p && i < 4) {
        while (*p == ' ') {
            p++;
        }
        if (!*p) {
            break;
        }
        field++;
        if (field >= 48) {
            char *end;
            vals[i++] = strtoul(p, &end, 10);
            p = end;
        } else {
            while (*p && *p != ' ') {
                p++;
            }
        }
    }
    return i == 4 ? 0 : -1;
}


int
setproctitle_init() {
    unsigned long area[4];
    char **new_environ;
    char *arg_start, *end_of_area;
    int i;

    if (ps_buffer) {
        /* Already done. */
        return 0;
    }

    if (read_arg_area(area) || area[0] == 0 || area[1] <= area[0]) {
        PyErr_SetString(PyExc_RuntimeError,
                "setproctitle_init failed: argument area not available");
        return -1;
    }

    arg_start = (char *)(uintptr_t)area[0];
    end_of_area = (char *)(uintptr_t)area[1];

    /* The environment normally follows the arguments directly. If so, the
     * title may use that space too, but the environment must be moved out
     * of the way first. */
    if (area[2] == area[1] && area[3] > area[2] && environ != NULL
            && (unsigned long)(uintptr_t)environ[0] == area[2]) {
        for (i = 0; environ[i] != NULL; i++)
            ;
        new_environ = malloc((i + 1) * sizeof(char *));
        if (new_environ == NULL) {
            PyErr_NoMemory();
            return -1;
        }
        for (i = 0; environ[i] != NULL; i++) {
            new_environ[i] = strdup(environ[i]);
            if (new_environ[i] == NULL) {
                PyErr_NoMemory();
                return -1;
            }
        }
        new_environ[i] = NULL;
        environ = new_environ;
        end_of_area = (char *)(uintptr_t)area[3];
    }

    ps_buffer = arg_start;
    ps_buffer_size = end_of_area - arg_start;
    return 0;
}


char osutil_setproctitle__doc__[] = PyDoc_STR(
        "osutil_setproctitle(title)\n"
        "Change the current process' title, as it appears in `ps`.");

PyObject *
osutil_setproctitle(PyObject *self, PyObject *args) {
    char *title;

    if (!PyArg_ParseTuple(args, "s", &title)) {
        return NULL;
    }

    if (setproctitle_init()) {
        return NULL;
    }

    /* strncpy pads unused space with null bytes */
    strncpy(ps_buffer, title, ps_buffer_size - 1);
    ps_buffer[ps_buffer_size - 1] = 0;

    /* also change the short name (comm); the kernel truncates it */
    prctl(PR_SET_NAME, (unsigned long)title, 0, 0, 0);

    Py_RETURN_NONE;
}


/* vim: set sts=4 sw=4 expandtab : */
