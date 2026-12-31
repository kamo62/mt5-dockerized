/* Read-only Wine 11 X11 probe. One line per scan, no window titles or controls. */
#include <windows.h>
#include <stdio.h>

static const WCHAR terminal_class[] = L"MetaQuotes::MetaTrader::5.00";
static const WCHAR x11_window[] = L"__wine_x11_whole_window";

static BOOL CALLBACK inspect_dialog(HWND dialog, LPARAM unused)
{
    (void)unused;
    WCHAR name[80];
    DWORD pid, owner_pid;

    if (!IsWindowVisible(dialog) || IsIconic(dialog) ||
        !GetClassNameW(dialog, name, 80) || wcscmp(name, L"#32770"))
        return TRUE;

    HWND owner = GetAncestor(dialog, GA_ROOTOWNER);
    if (!owner || owner == dialog || !IsWindowVisible(owner) || IsIconic(owner) ||
        !GetClassNameW(owner, name, 80) || wcscmp(name, terminal_class) ||
        !GetWindowThreadProcessId(owner, &owner_pid) ||
        !GetWindowThreadProcessId(dialog, &pid) || pid != owner_pid)
        return TRUE;

    /* Wine removes this property on X11 DestroyNotify. Require a positive
       mapping on MT5 itself so an unsupported backend cannot trigger alerts. */
    if (GetPropW(owner, x11_window) && !GetPropW(dialog, x11_window))
        printf(" %lu:%p", pid, (void *)dialog);
    return TRUE;
}

int main(void)
{
    while (FindWindowW(terminal_class, NULL)) {
        if (!EnumWindows(inspect_dialog, 0)) return 1;
        putchar('\n');
        if (fflush(stdout) == EOF) return 1;
        Sleep(3000);
    }
    return 0;
}
